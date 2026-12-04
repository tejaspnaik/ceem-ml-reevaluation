package org.ceemml.sim.policy;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashSet;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.function.ToDoubleFunction;

import org.ceemml.sim.DvfsPowerHost;
import org.ceemml.sim.SimConfig;
import org.ceemml.sim.TaskSpec;
import org.cloudbus.cloudsim.Vm;

/**
 * EAH — Energy-Aware Heuristic (A-60): static double-threshold consolidation on measured utilisation
 * (Beloglazov &amp; Buyya): hosts above U_max shed VMs in minimum-migration-time order, hosts below U_min are evacuated
 * when all their VMs fit elsewhere, placement is power-aware best fit (minimum power increase, waking a sleeping host
 * only when cheapest). Full frequency always (static power management), empty hosts sleep, carbon-agnostic.
 */
public class EahPolicy extends BasePolicy {
    public EahPolicy(List<DvfsPowerHost> hosts, SimConfig cfg, DecisionLog log) {
        super(hosts, cfg, log);
    }

    @Override
    public DvfsPowerHost selectForNew(TaskSpec task, Vm vm, double now) {
        double[] d = hostDemand(x -> measuredDemand(x, now));
        DvfsPowerHost h = choose(vm, priorDemand(vm), d, new Plan(hosts.size()), Set.of(), false, false, now);
        if (h == null) {
            log.log(now, "WAIT task %s: no feasible host", task.id);
        } else {
            log.log(now, "PLACE task %s -> host %d (%s/%s) measured U %.2f", task.id, h.getId(), h.zone, h.type,
                    d[h.getId()] / h.nominalMips());
        }
        return h;
    }

    @Override
    public List<Map<String, Object>> onTick(double now) {
        return consolidate(hostDemand(x -> measuredDemand(x, now)), x -> measuredDemand(x, now), now);
    }

    /** Static threshold (THR): measured load of the VMs staying on h above U_max. */
    protected boolean overloaded(DvfsPowerHost h, double load, Set<Vm> leaving, double now) {
        return load > uMax * h.nominalMips();
    }

    /** Hosts that can take `add` MIPS: reservations fit and planned utilisation stays within U_max. */
    protected List<DvfsPowerHost> feasible(Vm vm, double add, double[] d, Plan plan, Set<DvfsPowerHost> excluded,
                                           boolean activeOnly) {
        List<DvfsPowerHost> out = new ArrayList<>();
        for (DvfsPowerHost h : hosts) {
            if (excluded.contains(h) || (activeOnly && !isActive(h, plan)) || !fitsReservation(h, vm, plan)) {
                continue;
            }
            if (d[h.getId()] + plan.load(h.getId()) + add <= uMax * h.nominalMips()) {
                out.add(h);
            }
        }
        return out;
    }

    /** Power-aware best fit decreasing (PABFD): the feasible host with the smallest power increase. */
    protected DvfsPowerHost choose(Vm vm, double add, double[] d, Plan plan, Set<DvfsPowerHost> excluded,
                                   boolean activeOnly, boolean migration, double now) {
        return pabfd(feasible(vm, add, d, plan, excluded, activeOnly), add, d, plan);
    }

    protected DvfsPowerHost pabfd(List<DvfsPowerHost> candidates, double add, double[] d, Plan plan) {
        return candidates.stream().min(Comparator.comparingDouble(
                h -> deltaPower(h, d[h.getId()] + plan.load(h.getId()), add, isActive(h, plan)))).orElse(null);
    }

    /** Static double-threshold consolidation shared with RLS: overload shedding, then underload evacuation. */
    protected List<Map<String, Object>> consolidate(double[] d, ToDoubleFunction<Vm> estimate, double now) {
        Plan plan = new Plan(hosts.size());
        Set<DvfsPowerHost> overloaded = new LinkedHashSet<>();   // host order: a HashSet of hosts iterates differently per JVM run
        for (DvfsPowerHost h : hosts) {
            if (overloaded(h, d[h.getId()], Set.of(), now)) {
                overloaded.add(h);
            }
        }
        for (DvfsPowerHost h : overloaded) {
            double load = d[h.getId()];
            Set<Vm> leaving = new HashSet<>();
            for (Vm vm : mmtOrder(h)) {
                if (!overloaded(h, load, leaving, now)) {
                    break;
                }
                double dv = estimate.applyAsDouble(vm);
                DvfsPowerHost t = choose(vm, dv, d, plan, overloaded, false, true, now);
                if (t != null) {
                    plan.move(vm, h, t, dv);
                    leaving.add(vm);
                    load -= dv;
                    log.log(now, "OVERLOAD host %d U %.2f > %.2f: vm %d -> host %d (%s)", h.getId(),
                            d[h.getId()] / h.nominalMips(), uMax, vm.getId(), t.getId(), t.zone);
                }
            }
        }
        return evacuate(plan, overloaded, d, estimate, now).moves;
    }

    /** Underload step: empties hosts below U_min onto active hosts, all VMs of a host or none. */
    protected Plan evacuate(Plan plan, Set<DvfsPowerHost> overloaded, double[] d, ToDoubleFunction<Vm> estimate, double now) {
        List<DvfsPowerHost> under = new ArrayList<>();
        for (DvfsPowerHost h : hosts) {
            if (!h.getVmList().isEmpty() && !overloaded.contains(h) && !hasMigration(h)
                    && d[h.getId()] < uMin * h.nominalMips()) {
                under.add(h);
            }
        }
        under.sort(Comparator.comparingDouble(h -> d[h.getId()] / h.nominalMips()));
        Set<DvfsPowerHost> evacuating = new HashSet<>();
        for (DvfsPowerHost h : under) {
            if (plan.touched(h.getId())) {
                continue;
            }
            Set<DvfsPowerHost> excluded = new HashSet<>(overloaded);
            excluded.addAll(evacuating);
            excluded.add(h);
            Plan trial = plan.copy();
            boolean ok = true;
            for (Vm vm : mmtOrder(h)) {
                double dv = estimate.applyAsDouble(vm);
                DvfsPowerHost t = choose(vm, dv, d, trial, excluded, true, true, now);
                if (t == null) {
                    ok = false;
                    break;
                }
                trial.move(vm, h, t, dv);
            }
            if (ok) {
                plan = trial;
                evacuating.add(h);
                log.log(now, "UNDERLOAD host %d U %.2f < %.2f: evacuating %d VMs", h.getId(),
                        d[h.getId()] / h.nominalMips(), uMin, h.getVmList().size());
            }
        }
        return plan;
    }
}
