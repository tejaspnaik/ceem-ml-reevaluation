package org.ceemml.sim.policy;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

import org.ceemml.sim.DvfsPowerHost;
import org.ceemml.sim.SimConfig;
import org.cloudbus.cloudsim.Vm;

/**
 * greedy_min_ci (A-75): the paper's Eq. 7 made capacity-aware. Every placement (arrival or migration) goes to the
 * feasible host in the zone with the lowest forecast intensity for the next hour (the GBR forecast CEEM-ML uses);
 * ties by smallest power increase, then host id. Consolidation triggers, feasibility and measured utilisation are
 * EAH's; no DVFS.
 * <p>
 * With {@code dvfs} (GREEDY_DVFS, A-81) every host that will run VMs also gets DVFS-only's reactive governor at each
 * tick (VMs migrating in count on their target, as in CEEM-ML), and a new VM can raise the frequency at once: the
 * greedy rule plus a forecast-free DVFS, to tell how much of CEEM-ML's lead over greedy is DVFS alone.
 */
public final class GreedyMinCiPolicy extends EahPolicy {
    private final boolean dvfs;

    public GreedyMinCiPolicy(List<DvfsPowerHost> hosts, SimConfig cfg, DecisionLog log, boolean dvfs) {
        super(hosts, cfg, log);
        this.dvfs = dvfs;
    }

    @Override
    protected DvfsPowerHost choose(Vm vm, double add, double[] d, Plan plan, Set<DvfsPowerHost> excluded,
                                   boolean activeOnly, boolean migration, double now) {
        return feasible(vm, add, d, plan, excluded, activeOnly).stream()
                .min(Comparator.<DvfsPowerHost>comparingDouble(h -> dc.carbon().forecastNext(h.zone, now))
                        .thenComparingDouble(h -> deltaPower(h, d[h.getId()] + plan.load(h.getId()), add, isActive(h, plan)))
                        .thenComparingInt(DvfsPowerHost::getId))
                .orElse(null);
    }

    @Override
    public List<Map<String, Object>> onTick(double now) {
        List<Map<String, Object>> moves = super.onTick(now);
        if (dvfs) {
            Map<DvfsPowerHost, List<Vm>> incoming = new HashMap<>();
            for (Map<String, Object> m : moves) {
                incoming.computeIfAbsent((DvfsPowerHost) m.get("host"), k -> new ArrayList<>()).add((Vm) m.get("vm"));
            }
            for (DvfsPowerHost h : hosts) {
                List<Vm> vms = new ArrayList<>(h.getVmList());
                vms.addAll(incoming.getOrDefault(h, List.of()));
                if (!vms.isEmpty()) {
                    h.setLevel(governorLevel(h, vms, now));
                }
            }
        }
        return moves;
    }

    @Override
    public void afterStart(DvfsPowerHost h, Vm vm, double now) {
        if (dvfs) {
            h.setLevel(Math.min(h.level(), governorLevel(h, h.getVmList(), now)));
        }
    }
}
