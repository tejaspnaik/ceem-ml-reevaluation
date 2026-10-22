package org.ceemml.sim.policy;

import java.util.List;
import java.util.Map;

import org.ceemml.sim.DvfsPowerHost;
import org.ceemml.sim.SimConfig;
import org.ceemml.sim.TaskSpec;
import org.cloudbus.cloudsim.Vm;

/**
 * SVC — Static VM Consolidation (A-61): online first-fit on reserved resources (RAM, vCPU ratio) in host order.
 * No utilisation input, no migration, no DVFS, carbon-agnostic; hosts left empty sleep.
 */
public final class SvcPolicy extends BasePolicy {
    public SvcPolicy(List<DvfsPowerHost> hosts, SimConfig cfg, DecisionLog log) {
        super(hosts, cfg, log);
    }

    @Override
    public DvfsPowerHost selectForNew(TaskSpec task, Vm vm, double now) {
        Plan none = new Plan(hosts.size());
        for (DvfsPowerHost h : hosts) {
            if (fitsReservation(h, vm, none)) {
                log.log(now, "PLACE task %s -> host %d (%s/%s): first fit", task.id, h.getId(), h.zone, h.type);
                return h;
            }
        }
        log.log(now, "WAIT task %s: no host has free reservation", task.id);
        return null;
    }

    @Override
    public List<Map<String, Object>> onTick(double now) {
        return List.of();
    }
}
