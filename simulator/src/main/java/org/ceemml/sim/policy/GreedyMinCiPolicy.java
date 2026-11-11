package org.ceemml.sim.policy;

import java.util.Comparator;
import java.util.List;
import java.util.Set;

import org.ceemml.sim.DvfsPowerHost;
import org.ceemml.sim.SimConfig;
import org.cloudbus.cloudsim.Vm;

/**
 * greedy_min_ci (A-75): the paper's Eq. 7 made capacity-aware. Every placement (arrival or migration) goes to the
 * feasible host in the zone with the lowest forecast intensity for the next hour (the GBR forecast CEEM-ML uses);
 * ties by smallest power increase, then host id. Consolidation triggers, feasibility and measured utilisation are
 * EAH's; no DVFS.
 */
public final class GreedyMinCiPolicy extends EahPolicy {
    public GreedyMinCiPolicy(List<DvfsPowerHost> hosts, SimConfig cfg, DecisionLog log) {
        super(hosts, cfg, log);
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
}
