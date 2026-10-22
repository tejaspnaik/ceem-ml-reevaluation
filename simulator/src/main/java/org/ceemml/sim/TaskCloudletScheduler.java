package org.ceemml.sim;

import org.cloudbus.cloudsim.Cloudlet;
import org.cloudbus.cloudsim.CloudletSchedulerDynamicWorkload;

/**
 * CloudSim's dynamic-workload cloudlet scheduler, but the requested-MIPS cache is cleared on submission: CloudSim 5.0
 * caches the request per "previous time", so a VM created and fed a cloudlet at the same instant could otherwise
 * report 0 requested MIPS and be removed as finished by HostDynamicWorkload.getCompletedVms().
 */
final class TaskCloudletScheduler extends CloudletSchedulerDynamicWorkload {
    TaskCloudletScheduler(double mips, int pes) {
        super(mips, pes);
    }

    @Override
    public double cloudletSubmit(Cloudlet cl, double fileTransferTime) {
        double t = super.cloudletSubmit(cl, fileTransferTime);
        setCachePreviousTime(-1);
        return t;
    }
}
