package org.ceemml.sim.policy;

import java.util.Comparator;
import java.util.List;
import java.util.Set;

import org.ceemml.sim.DvfsPowerHost;
import org.ceemml.sim.SimConfig;
import org.ceemml.sim.TaskSpec;
import org.cloudbus.cloudsim.Vm;

/**
 * greedy_v2 (A-87): GREEDY_DVFS without any ML model and with two changes.
 * <ul>
 * <li>Zones are ranked by the carbon of running the job there plus that of sending it there, from the latest
 *     intensity reading instead of the GBR forecast; a running VM changes zone only if that saves carbon. Without
 *     network costs (A-84 off) this is the plain cleanest-zone rule.</li>
 * <li>The governor follows the current load instead of the last 300 s: a CPU changes its P-state within
 *     milliseconds, so it need not wait for the scheduler's tick.</li>
 * </ul>
 * A job's energy is estimated before it runs: its share of an average host's power (RAM for the idle part, CPU for the
 * dynamic part) times the mean duration of training-period tasks.
 */
public final class GreedyV2Policy extends GreedyMinCiPolicy {
    private final double hours;
    private final double idleWPerMb;
    private final double dynWPerMips;

    public GreedyV2Policy(List<DvfsPowerHost> hosts, SimConfig cfg, DecisionLog log) {
        super(hosts, cfg, log, true);
        this.hours = cfg.dbl("prior_duration_s") / 3600;
        this.idleWPerMb = hosts.stream().mapToDouble(h -> h.pIdle).sum() / hosts.stream().mapToDouble(DvfsPowerHost::getRam).sum();
        this.dynWPerMips = hosts.stream().mapToDouble(h -> h.pMax - h.pIdle).sum()
                / hosts.stream().mapToDouble(DvfsPowerHost::nominalMips).sum();
    }

    @Override
    protected DvfsPowerHost choose(Vm vm, double add, double[] d, Plan plan, Set<DvfsPowerHost> excluded,
                                   boolean activeOnly, boolean migration, double now) {
        return feasible(vm, add, d, plan, excluded, activeOnly).stream()
                .filter(h -> !migration || worthMoving(vm, h, add, now))
                .min(Comparator.<DvfsPowerHost>comparingDouble(h -> runGrams(vm, h.zone, add, now) + dc.moveGrams(vm, h.zone, now))
                        .thenComparingDouble(h -> deltaPower(h, d[h.getId()] + plan.load(h.getId()), add, isActive(h, plan)))
                        .thenComparingInt(DvfsPowerHost::getId))
                .orElse(null);
    }

    private boolean worthMoving(Vm vm, DvfsPowerHost h, double add, double now) {
        double move = dc.moveGrams(vm, h.zone, now);
        return move == 0 || runGrams(vm, h.zone, add, now) + move < runGrams(vm, ((DvfsPowerHost) vm.getHost()).zone, add, now);
    }

    /** Expected emissions (g) of running the job in a zone at its current intensity. */
    private double runGrams(Vm vm, String zone, double add, double now) {
        return (idleWPerMb * vm.getRam() + dynWPerMips * add) * hours / 1000 * dc.carbon().observed(zone, now);
    }

    /** shortcut: the trace has 300 s means, so load spikes within a window are invisible; revisit with a finer trace. */
    @Override
    protected double governorDemand(Vm vm, double now) {
        TaskSpec t = dc.taskOf(vm);
        return t.demandAt(t.window(now, interval)) * capacity(vm);
    }
}
