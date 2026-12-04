package org.ceemml.sim.policy;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.function.ToDoubleFunction;

import org.ceemml.sim.DvfsPowerHost;
import org.ceemml.sim.SimConfig;
import org.ceemml.sim.TaskSpec;
import org.cloudbus.cloudsim.Vm;

/**
 * CAPS, Carbon-Aware Packing with Slack reclaiming (A-87): the greedy rule with DVFS, built from known techniques and
 * without any ML model.
 * <ul>
 * <li>Weighted sum: a kWh costs its carbon at the latest intensity reading plus `energy_weight` times the dirtiest zone's,
 *     so a slightly cleaner zone does not justify much more electricity. Sending a job to another zone (A-84) costs too.</li>
 * <li>Cost-per-capacity best fit: a job pays for its RAM share of the host's idle power and its dynamic power over the
 *     mean duration of training-period tasks, and equally cheap hosts are filled up before another one is used.</li>
 * <li>Memory-aware consolidation: any host is emptied, not only those below 20 % CPU, when that costs less than keeping
 *     it on. RAM, not CPU, fills these hosts. The VMs may also wake a cheaper host.</li>
 * <li>Slack reclaiming (Pillai and Shin): a CPU may run below a job's demand while the delay stays within
 *     `slack_share` of the deadline slack the job has earned so far. The governor follows the current load, not the last
 *     300 s, because a CPU changes its P-state within milliseconds.</li>
 * </ul>
 */
public final class CapsPolicy extends GreedyMinCiPolicy {
    private final double hours;
    private final double energyWeight;
    private final double slack;

    public CapsPolicy(List<DvfsPowerHost> hosts, SimConfig cfg, DecisionLog log) {
        super(hosts, cfg, log, true);
        hours = cfg.dbl("prior_duration_s") / 3600;
        energyWeight = cfg.dbl("caps.energy_weight");
        slack = cfg.dbl("caps.slack_share") * (cfg.dbl("deadline_factor") - 1);
    }

    @Override
    protected DvfsPowerHost choose(Vm vm, double add, double[] d, Plan plan, Set<DvfsPowerHost> excluded,
                                   boolean activeOnly, boolean migration, double now) {
        double energyPrice = energyPrice(now);
        return feasible(vm, add, d, plan, excluded, activeOnly).stream()
                .min(Comparator.<DvfsPowerHost>comparingDouble(h -> moveCost(vm, h, energyPrice, now)
                                + (h.pIdle * vm.getRam() / h.getRam() + dynamicW(h, add)) * hours / 1000 * price(h, energyPrice, now))
                        .thenComparing(h -> !isActive(h, plan))
                        .thenComparingDouble(h -> h.getRamProvisioner().getAvailableRam() - plan.ram[h.getId()])
                        .thenComparingInt(DvfsPowerHost::getId))
                .orElse(null);
    }

    /** Empties a host when its VMs fit elsewhere and the cost saved over a mean job duration exceeds that of the moves. */
    @Override
    protected Plan evacuate(Plan plan, Set<DvfsPowerHost> overloaded, double[] d, ToDoubleFunction<Vm> estimate, double now) {
        double energyPrice = energyPrice(now);
        List<DvfsPowerHost> sources = new ArrayList<>();
        for (DvfsPowerHost h : hosts) {
            if (!h.getVmList().isEmpty() && !overloaded.contains(h) && !hasMigration(h)) {
                sources.add(h);
            }
        }
        // most idle cost saved per MB to move first
        sources.sort(Comparator.comparingDouble(h -> -price(h, energyPrice, now) * h.pIdle / h.getRamProvisioner().getUsedRam()));
        Set<DvfsPowerHost> excluded = new HashSet<>(overloaded);
        for (DvfsPowerHost h : sources) {
            if (plan.touched(h.getId())) {
                continue;
            }
            excluded.add(h);
            Plan trial = plan.copy();
            double saved = price(h, energyPrice, now) * (h.pIdle + dynamicW(h, d[h.getId()])) * hours / 1000;
            for (Vm vm : mmtOrder(h)) {
                double dv = estimate.applyAsDouble(vm);
                DvfsPowerHost t = choose(vm, dv, d, trial, excluded, true, true, now);
                if (t == null) {
                    t = choose(vm, dv, d, trial, excluded, false, true, now);
                }
                if (t == null) {
                    saved = 0;
                    break;
                }
                saved -= price(t, energyPrice, now) * ((isActive(t, trial) ? 0 : t.pIdle) + dynamicW(t, dv)) * hours / 1000
                        + moveCost(vm, t, energyPrice, now);
                trial.move(vm, h, t, dv);
            }
            if (saved > 1e-9) {
                plan = trial;
                log.log(now, "DRAIN host %d (%s): %d VMs, saves %.3f", h.getId(), h.zone, h.getVmList().size(), saved);
            } else {
                excluded.remove(h);
            }
        }
        return plan;
    }

    /** shortcut: the trace has 300 s means, so load spikes within a window are invisible; revisit with a finer trace. */
    @Override
    protected double governorDemand(Vm vm, double now) {
        TaskSpec t = dc.taskOf(vm);
        return t.demandAt(t.window(now, interval)) * capacity(vm);
    }

    /** Lowest P-state at which the host and every VM have 20 % headroom, or the VM's slack covers the delay. */
    @Override
    protected int governorLevel(DvfsPowerHost h, List<Vm> vms, double now) {
        double demand = vms.stream().mapToDouble(vm -> governorDemand(vm, now)).sum();
        for (int l = h.levels() - 1; l > 0; l--) {
            double f = h.freqRatio(l);
            if (demand <= uMax * h.nominalMips() * f && vms.stream().allMatch(vm -> fastEnough(vm, f, now))) {
                return l;
            }
        }
        return 0;
    }

    private boolean fastEnough(Vm vm, double f, double now) {
        double demand = governorDemand(vm, now);
        if (demand <= uMax * f * capacity(vm)) {
            return true;
        }
        double[] work = dc.workOf(vm, now);
        double lost = work[1] + Math.max(0, demand - f * capacity(vm)) * interval;
        return lost < slack * work[0];      // delay = lost / mean demand, earned slack = slack * elapsed: elapsed cancels
    }

    private double energyPrice(double now) {
        return energyWeight * dc.zones().stream().mapToDouble(z -> dc.carbon().observed(z, now)).max().orElse(0);
    }

    /** Cost (g) of a kWh on this host: its carbon plus the price of electricity itself. */
    private double price(DvfsPowerHost h, double energyPrice, double now) {
        return dc.carbon().observed(h.zone, now) + energyPrice;
    }

    private double moveCost(Vm vm, DvfsPowerHost h, double energyPrice, double now) {
        return dc.moveGrams(vm, h.zone, now) + dc.moveKwh(vm, h.zone) * energyPrice;
    }

    private static double dynamicW(DvfsPowerHost h, double mips) {
        return (h.pMax - h.pIdle) * mips / h.nominalMips();
    }
}
