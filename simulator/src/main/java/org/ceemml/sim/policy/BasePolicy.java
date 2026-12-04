package org.ceemml.sim.policy;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.function.ToDoubleFunction;

import org.ceemml.sim.CeemDatacenter;
import org.ceemml.sim.DvfsPowerHost;
import org.ceemml.sim.SimConfig;
import org.ceemml.sim.TaskSpec;
import org.cloudbus.cloudsim.Vm;
import org.cloudbus.cloudsim.power.PowerHost;
import org.cloudbus.cloudsim.power.PowerVmAllocationPolicyAbstract;

/**
 * Common part of the four scheduling policies. Every policy sees the same infrastructure constraints (R16):
 * RAM (allocation ratio 1.0) and a vCPU:core ratio (A-30). What differs is the information used (A-63) and how a
 * host is chosen. Placement of new VMs goes through {@link #selectForNew}; consolidation runs at each tick through
 * {@link #onTick}, returning migrations in CloudSim's {"vm", "host"} map format.
 */
public abstract class BasePolicy extends PowerVmAllocationPolicyAbstract {
    protected final List<DvfsPowerHost> hosts;
    protected final double uMin;
    protected final double uMax;
    protected final double cpuRatio;
    protected final double interval;
    protected final double prior;
    protected final double pRef;
    protected final DecisionLog log;
    protected CeemDatacenter dc;

    protected BasePolicy(List<DvfsPowerHost> hosts, SimConfig cfg, DecisionLog log) {
        super(hosts);
        this.hosts = hosts;
        this.uMin = cfg.dbl("u_min");
        this.uMax = cfg.dbl("u_max");
        this.cpuRatio = cfg.dbl("cpu_ratio");
        this.interval = cfg.dbl("interval_s");
        this.prior = cfg.dbl("prior_u");
        this.pRef = cfg.dbl("p_ref");
        this.log = log;
        if (cfg.dbl("ram_ratio", 1.0) != 1.0) {
            throw new IllegalArgumentException("ram_ratio must be 1.0: CloudSim's RAM provisioner cannot overcommit");
        }
    }

    public void attach(CeemDatacenter dc) {
        this.dc = dc;
    }

    /** Host for a newly arrived task, or null when no host can take it (the task then waits for the next tick). */
    public abstract DvfsPowerHost selectForNew(TaskSpec task, Vm vm, double now);

    /** Consolidation/migration/DVFS decisions at a tick. */
    public abstract List<Map<String, Object>> onTick(double now);

    public void afterStart(DvfsPowerHost host, Vm vm, double now) {
    }

    /** Time at which an arriving task is released for placement; later than now = deferred (temporal shifting). */
    public double releaseTime(TaskSpec task, double now) {
        return now;
    }

    /** alpha, beta, gamma, SLA risk for intervals.csv (NaN where a policy has none). */
    public double[] intervalExtras(double now) {
        return new double[]{Double.NaN, Double.NaN, Double.NaN, Double.NaN};
    }

    public void onRunEnd() {
    }

    /** Not used: CeemDatacenter calls onTick instead of CloudSim's optimizeAllocation. */
    @Override
    public List<Map<String, Object>> optimizeAllocation(List<? extends Vm> vmList) {
        return null;
    }

    /** Not used: CeemDatacenter calls selectForNew. */
    @Override
    public PowerHost findHostForVm(Vm vm) {
        throw new UnsupportedOperationException("use selectForNew");
    }

    // ------------------------------------------------------------------ demand estimates (MIPS)
    protected static double capacity(Vm vm) {
        return vm.getNumberOfPes() * vm.getMips();
    }

    protected double priorDemand(Vm vm) {
        return prior * capacity(vm);
    }

    /** Last completed window's utilisation (D-04). */
    protected double measuredDemand(Vm vm, double now) {
        TaskSpec t = dc.taskOf(vm);
        return t.measured(t.window(now, interval), prior) * capacity(vm);
    }

    /** Load the governor sees: the last completed window, as every other decision (GREEDY_V2: the current one). */
    protected double governorDemand(Vm vm, double now) {
        return measuredDemand(vm, now);
    }

    /** Reactive governor (DVFS-only, Greedy+DVFS): lowest P-state keeping host and per-vCPU load within U_max. */
    protected int governorLevel(DvfsPowerHost h, List<Vm> vms, double now) {
        double demand = 0;
        double maxU = 0;
        for (Vm vm : vms) {
            double dv = governorDemand(vm, now);
            demand += dv;
            maxU = Math.max(maxU, dv / capacity(vm));
        }
        return h.lowestLevelFor(demand, maxU, uMax);
    }

    /** LSTM forecast for the coming window. */
    protected double forecastDemand(Vm vm, double now) {
        TaskSpec t = dc.taskOf(vm);
        return t.forecast(t.window(now, interval)) * capacity(vm);
    }

    /** Estimated demand per host (index = host id); a migrating VM counts on its source and its target. */
    protected double[] hostDemand(ToDoubleFunction<Vm> estimate) {
        double[] d = new double[hosts.size()];
        for (DvfsPowerHost h : hosts) {
            for (Vm vm : h.getVmList()) {
                d[h.getId()] += estimate.applyAsDouble(vm);
            }
        }
        return d;
    }

    // ------------------------------------------------------------------ constraints and cost terms
    /** RAM and vCPU reservations, including VMs migrating in and moves planned in this round. */
    protected boolean fitsReservation(DvfsPowerHost h, Vm vm, Plan plan) {
        if (dc.forbidden(vm, h)) {
            return false;
        }
        int i = h.getId();
        int vcpus = plan.vcpus[i] + vm.getNumberOfPes();
        for (Vm x : h.getVmList()) {
            vcpus += x.getNumberOfPes();
        }
        return h.getRamProvisioner().getAvailableRam() - plan.ram[i] >= vm.getRam() && vcpus <= cpuRatio * h.cores;
    }

    protected boolean isActive(DvfsPowerHost h, Plan plan) {
        return !h.getVmList().isEmpty() || plan.vcpus[h.getId()] > 0;
    }

    /** Power increase at full frequency when `add` MIPS join a host currently serving `before` (wake-up included). */
    protected double deltaPower(DvfsPowerHost h, double before, double add, boolean wasActive) {
        return h.powerAt(before + add, 0) - (wasActive ? h.powerAt(before, 0) : h.pSleep);
    }

    /** SLA-risk proxy of a host utilisation: 0 below U_min, 1 at U_max (A-33). */
    protected double risk(double u) {
        double x = Math.max(0, Math.min(1, (u - uMin) / (uMax - uMin)));
        return x * x;
    }

    /** Energy overhead of a live migration under CloudSim's model: 10 % of the VM's demand on the target (A-35). */
    public static double migrationEnergyJ(Vm vm, DvfsPowerHost target, double demandMips) {
        double seconds = vm.getRam() / ((double) target.getBw() / (2 * 8000));
        return seconds * 0.1 * demandMips / target.nominalMips() * (target.pMax - target.pIdle);
    }

    /** VMs of a host that can be migrated, smallest RAM first (minimum migration time, Beloglazov & Buyya). */
    protected List<Vm> mmtOrder(DvfsPowerHost h) {
        List<Vm> out = new ArrayList<>();
        for (Vm vm : h.getVmList()) {
            if (!vm.isInMigration()) {
                out.add(vm);
            }
        }
        out.sort(Comparator.comparingInt(Vm::getRam).thenComparingInt(Vm::getId));
        return out;
    }

    protected boolean hasMigration(DvfsPowerHost h) {
        return h.getVmList().stream().anyMatch(Vm::isInMigration);
    }

    /** Moves tentatively decided during one round: reservations on targets and demand leaving sources. */
    protected static final class Plan {
        final double[] in;
        final double[] out;
        final double[] ram;
        final int[] vcpus;
        final double[] maxVcpuUtil;
        final List<Map<String, Object>> moves = new ArrayList<>();

        Plan(int n) {
            in = new double[n];
            out = new double[n];
            ram = new double[n];
            vcpus = new int[n];
            maxVcpuUtil = new double[n];
        }

        private Plan(Plan p) {
            in = p.in.clone();
            out = p.out.clone();
            ram = p.ram.clone();
            vcpus = p.vcpus.clone();
            maxVcpuUtil = p.maxVcpuUtil.clone();
            moves.addAll(p.moves);
        }

        Plan copy() {
            return new Plan(this);
        }

        /** Net planned demand change of host i (incoming minus outgoing). */
        double load(int i) {
            return in[i] - out[i];
        }

        boolean touched(int i) {
            return vcpus[i] > 0;
        }

        void move(Vm vm, DvfsPowerHost from, DvfsPowerHost to, double demand) {
            int t = to.getId();
            in[t] += demand;
            ram[t] += vm.getRam();
            vcpus[t] += vm.getNumberOfPes();
            maxVcpuUtil[t] = Math.max(maxVcpuUtil[t], demand / capacity(vm));
            if (from != null) {
                out[from.getId()] += demand;
            }
            Map<String, Object> m = new HashMap<>();
            m.put("vm", vm);
            m.put("host", to);
            moves.add(m);
        }
    }
}
