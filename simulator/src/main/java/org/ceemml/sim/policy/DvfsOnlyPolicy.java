package org.ceemml.sim.policy;

import java.util.List;
import java.util.Map;

import org.ceemml.sim.DvfsPowerHost;
import org.ceemml.sim.SimConfig;
import org.cloudbus.cloudsim.Vm;

/**
 * DVFS-only (A-75, Beloglazov &amp; Buyya's DVFS baseline): SVC's first-fit placement, no migration, hosts never sleep;
 * every tick each host runs at the lowest P-state whose capacity keeps the measured host and per-vCPU utilisation
 * within U_max (reactive governor). A new VM can only raise the frequency until the next tick.
 */
public final class DvfsOnlyPolicy extends SvcPolicy {
    public DvfsOnlyPolicy(List<DvfsPowerHost> hosts, SimConfig cfg, DecisionLog log) {
        super(hosts, cfg, log);
    }

    @Override
    public List<Map<String, Object>> onTick(double now) {
        for (DvfsPowerHost h : hosts) {
            if (!h.getVmList().isEmpty()) {
                h.setLevel(level(h, now));
            }
        }
        return List.of();
    }

    @Override
    public void afterStart(DvfsPowerHost h, Vm vm, double now) {
        h.setLevel(Math.min(h.level(), level(h, now)));
    }

    private int level(DvfsPowerHost h, double now) {
        double demand = 0;
        double maxU = 0;
        for (Vm vm : h.getVmList()) {
            double dv = measuredDemand(vm, now);
            demand += dv;
            maxU = Math.max(maxU, dv / capacity(vm));
        }
        return h.lowestLevelFor(demand, maxU, uMax);
    }
}
