package org.ceemml.sim;

import java.util.ArrayList;
import java.util.List;

import org.cloudbus.cloudsim.Pe;
import org.cloudbus.cloudsim.Vm;
import org.cloudbus.cloudsim.VmSchedulerTimeSharedOverSubscription;
import org.cloudbus.cloudsim.power.PowerHost;
import org.cloudbus.cloudsim.power.models.PowerModelLinear;
import org.cloudbus.cloudsim.provisioners.BwProvisionerSimple;
import org.cloudbus.cloudsim.provisioners.PeProvisionerSimple;
import org.cloudbus.cloudsim.provisioners.RamProvisionerSimple;

/**
 * CloudSim PowerHost with explicit power states, DVFS P-states (D-02) and the carbon zone it is located in.
 *
 * Power (A-23, A-24): active = P_idle + (P_max - P_idle) * (V_l/V_0)^2 * (f_l/f_0) * U_l, with U_l the utilisation of
 * the frequency-scaled capacity, i.e. P_idle + (P_max - P_idle) * (V_l/V_0)^2 * min(f_l/f_0, used MIPS / nominal MIPS).
 * A host without VMs sleeps (P_sleep) when the policy allows it, otherwise idles at P_idle.
 */
public final class DvfsPowerHost extends PowerHost {
    public final String type;
    public final String zone;
    public final int cores;
    public final double coreMips;
    public final double pIdle;
    public final double pMax;
    public final double pSleep;
    private final double[] f;
    private final double[] v;
    private int level;
    private boolean sleeping = true;
    public int wakeups;

    private DvfsPowerHost(int id, String type, String zone, List<Pe> pes, double coreMips, int ramMb, long bw,
                          long storage, double pIdle, double pMax, double pSleep, double[] f, double[] v) {
        super(id, new RamProvisionerSimple(ramMb), new BwProvisionerSimple(bw), storage, pes,
                new VmSchedulerTimeSharedOverSubscription(pes), new PowerModelLinear(pMax, pIdle / pMax));
        if (f.length != v.length || f[0] != 1.0 || v[0] != 1.0) {
            throw new IllegalArgumentException("DVFS levels must start at (f, V) = (1, 1)");
        }
        this.type = type;
        this.zone = zone;
        this.cores = pes.size();
        this.coreMips = coreMips;
        this.pIdle = pIdle;
        this.pMax = pMax;
        this.pSleep = pSleep;
        this.f = f;
        this.v = v;
    }

    public static DvfsPowerHost create(int id, String type, String zone, int cores, double coreMips, int ramMb,
                                       long bw, long storage, double pIdle, double pMax, double pSleep,
                                       double[] f, double[] v) {
        List<Pe> pes = new ArrayList<>();
        for (int i = 0; i < cores; i++) {
            pes.add(new Pe(i, new PeProvisionerSimple(coreMips)));
        }
        return new DvfsPowerHost(id, type, zone, pes, coreMips, ramMb, bw, storage, pIdle, pMax, pSleep, f, v);
    }

    public double nominalMips() {
        return cores * coreMips;
    }

    public int level() {
        return level;
    }

    public int levels() {
        return f.length;
    }

    public double freqRatio() {
        return f[level];
    }

    public double freqRatio(int l) {
        return f[l];
    }

    public boolean isSleeping() {
        return sleeping;
    }

    /** Switches P-state: every core runs at f_l and VM shares are recomputed against the new capacity. */
    public void setLevel(int l) {
        if (l == level) {
            return;
        }
        level = l;
        for (Pe pe : getPeList()) {
            pe.setMips(coreMips * f[l]);
        }
        getVmScheduler().deallocatePesForAllVms();
        for (Vm vm : getVmList()) {
            getVmScheduler().allocatePesForVm(vm, vm.getCurrentRequestedMips());
        }
    }

    public void sleep() {
        if (!sleeping) {
            sleeping = true;
            setLevel(0);
        }
    }

    public void wake() {
        if (sleeping) {
            sleeping = false;
            wakeups++;
        }
    }

    /** Current electrical power in W. */
    public double powerW() {
        if (!getVmList().isEmpty()) {
            return powerAt(getUtilizationMips(), level);
        }
        return sleeping ? pSleep : pIdle;
    }

    /** Power of this host when powered on, serving demandMips at P-state l. */
    public double powerAt(double demandMips, int l) {
        return pIdle + (pMax - pIdle) * v[l] * v[l] * Math.min(f[l], demandMips / nominalMips());
    }

    /** Lowest-frequency P-state keeping host and per-vCPU utilisation within uMax (A-36). */
    public int lowestLevelFor(double demandMips, double maxVcpuUtil, double uMax) {
        for (int l = f.length - 1; l > 0; l--) {
            if (demandMips <= uMax * nominalMips() * f[l] && maxVcpuUtil <= uMax * f[l]) {
                return l;
            }
        }
        return 0;
    }

    /** CPU utilisation relative to the nominal (maximum-frequency) capacity. */
    public double utilizationNominal() {
        return Math.min(1.0, getUtilizationMips() / nominalMips());
    }

    /**
     * HostDynamicWorkload.updateVmsProcessing without logging, except that a VM migrating in is advanced only by its
     * source host. CloudSim would advance it from whichever host comes first in the host list, i.e. sometimes at the
     * 10 % share reserved on the target instead of the 90 % share it keeps on the source.
     */
    @Override
    public double updateVmsProcessing(double currentTime) {
        double smallerTime = Double.MAX_VALUE;
        for (Vm vm : getVmList()) {
            if (getVmsMigratingIn().contains(vm)) {
                continue;
            }
            double time = vm.updateVmProcessing(currentTime, getVmScheduler().getAllocatedMipsForVm(vm));
            if (time > 0.0 && time < smallerTime) {
                smallerTime = time;
            }
        }
        setPreviousUtilizationMips(getUtilizationMips());
        for (Vm vm : getVmList()) {
            getVmScheduler().deallocatePesForVm(vm);
        }
        for (Vm vm : getVmList()) {
            getVmScheduler().allocatePesForVm(vm, vm.getCurrentRequestedMips());
        }
        double used = 0;
        double requested = 0;
        for (Vm vm : getVmList()) {
            double req = vm.getCurrentRequestedTotalMips();
            double alloc = getVmScheduler().getTotalAllocatedMipsForVm(vm);
            if (!getVmsMigratingIn().contains(vm)) {
                vm.addStateHistoryEntry(currentTime, alloc, req, vm.isInMigration());
                if (vm.isInMigration()) {
                    alloc /= 0.9;      // CloudSim: the source also spends the 10 % migration overhead
                }
            }
            used += alloc;
            requested += req;
        }
        setUtilizationMips(used);
        addStateHistoryEntry(currentTime, used, requested, used > 0);
        return smallerTime;
    }
}
