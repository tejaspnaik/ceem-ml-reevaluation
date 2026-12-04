package org.ceemml.sim;

import java.io.IOException;
import java.io.PrintWriter;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Deque;
import java.util.HashMap;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.LinkedList;
import java.util.List;
import java.util.Locale;
import java.util.Map;

import org.ceemml.sim.policy.BasePolicy;
import org.cloudbus.cloudsim.Cloudlet;
import org.cloudbus.cloudsim.CloudletScheduler;
import org.cloudbus.cloudsim.DatacenterCharacteristics;
import org.cloudbus.cloudsim.ResCloudlet;
import org.cloudbus.cloudsim.UtilizationModelNull;
import org.cloudbus.cloudsim.Vm;
import org.cloudbus.cloudsim.core.CloudSim;
import org.cloudbus.cloudsim.core.CloudSimTags;
import org.cloudbus.cloudsim.core.SimEvent;
import org.cloudbus.cloudsim.core.predicates.PredicateType;
import org.cloudbus.cloudsim.power.PowerDatacenter;
import org.cloudbus.cloudsim.power.PowerVm;

/**
 * CloudSim 5.0 PowerDatacenter that runs one experiment (D-03):
 * <ul>
 * <li>task arrivals create one VM + one cloudlet at the arrival time; tasks that fit nowhere wait and are retried
 *     at every tick;</li>
 * <li>ticks every {@code interval} seconds, aligned to the trace grid, run the policy's consolidation, migration and
 *     DVFS decisions;</li>
 * <li>exact completion events, so response times are not rounded to ticks;</li>
 * <li>power is constant between events (CloudSim allocations are piecewise constant), so energy and carbon are
 *     integrated exactly per host, with the observed hourly intensity of the host's zone (Eq. 3, 4).</li>
 * </ul>
 */
public final class CeemDatacenter extends PowerDatacenter {
    static final int TASK_ARRIVAL = 900_001;
    static final int TICK = 900_002;
    static final int COMPLETION = 900_003;

    private final List<TaskSpec> tasks;
    private final Map<Integer, TaskSpec> byVm = new HashMap<>();
    private final Map<Integer, Vm> vms = new HashMap<>();
    private final Deque<TaskSpec> waiting = new ArrayDeque<>();
    private final CarbonSeries carbon;
    private final BasePolicy policy;
    private final List<DvfsPowerHost> hosts;
    private final List<String> zones;
    private final double interval;
    private final double runCap;
    private final double vmMips;
    private final long vmBw;
    private final long vmSize;
    private final boolean sleepEmpty;
    private final double[] power;
    private final double[] util;
    private final double[] freq;
    private final boolean[] active;
    private final double[] energyJ;
    private final double[] carbonG;
    private final double[] activeSec;
    private final double[] utilSec;
    private final double[] freqSec;
    private final List<double[]> intervalRows = new ArrayList<>();
    private int completed;
    private double lastAdvance;
    private double makespan;
    private double migrationSeconds;
    private double migrationEnergyJ;
    private int crossZoneMigrations;
    private boolean capped;
    private int deferred;
    private double deferredSeconds;
    private long decisionNs;
    private long decisionMaxNs;
    private int ticks;
    // inter-zone costs (A-84), off unless net.home_zone is set: input data lives in the home zone
    private final String homeZone;
    private final double dataGb;
    private final double kwhPerGb;
    private final double wanMbps;
    private final List<String> foreignZones;
    private double netEnergyJ;
    private double netCarbonG;
    private double netGb;
    private int remoteStarts;

    public CeemDatacenter(String name, DatacenterCharacteristics characteristics, BasePolicy policy,
                          List<TaskSpec> tasks, CarbonSeries carbon, List<String> zones, SimConfig cfg) throws Exception {
        super(name, characteristics, policy, new LinkedList<>(), cfg.dbl("interval_s"));
        this.tasks = tasks;
        this.carbon = carbon;
        this.policy = policy;
        this.zones = zones;
        this.hosts = getHostList();
        this.interval = cfg.dbl("interval_s");
        this.runCap = cfg.dbl("run_cap_s");
        this.vmMips = cfg.dbl("vm_mips");
        this.vmBw = (long) cfg.dbl("vm_bw");
        this.vmSize = (long) cfg.dbl("vm_size_mb");
        this.sleepEmpty = cfg.bool("sleep_empty", true);
        this.homeZone = cfg.str("net.home_zone", "");
        this.dataGb = cfg.dbl("net.data_gb", 0);
        this.kwhPerGb = cfg.dbl("net.kwh_per_gb", 0);
        this.wanMbps = cfg.dbl("net.wan_mbps", 1000);
        this.foreignZones = cfg.str("net.foreign_zones", "").isEmpty() ? List.of() : List.of(cfg.strs("net.foreign_zones"));
        double share = cfg.dbl("net.resident_share", 0);
        for (TaskSpec t : tasks) {      // data-residency: a fixed, seed-independent share of tasks, by task id
            t.resident = share > 0 && new java.util.Random(t.id.hashCode()).nextDouble() < share;
        }
        int n = hosts.size();
        power = new double[n];
        util = new double[n];
        freq = new double[n];
        active = new boolean[n];
        energyJ = new double[n];
        carbonG = new double[n];
        activeSec = new double[n];
        utilSec = new double[n];
        freqSec = new double[n];
        for (int i = 0; i < n; i++) {
            if (!sleepEmpty) {
                hosts.get(i).wake();      // no power management: every host is on from the start (NPA, DVFS-only)
            }
            if (hosts.get(i).getId() != i) {
                throw new IllegalArgumentException("host ids must equal their list position");
            }
            power[i] = hosts.get(i).powerW();
        }
        policy.attach(this);
    }

    // ------------------------------------------------------------------ accessors used by policies
    public TaskSpec taskOf(Vm vm) {
        return byVm.get(vm.getId());
    }

    public CarbonSeries carbon() {
        return carbon;
    }

    public List<String> zones() {
        return zones;
    }

    public List<DvfsPowerHost> hosts() {
        return hosts;
    }

    public List<Vm> runningVms() {
        return getVmList();
    }

    /** Data-residency rule (A-84): a resident task's VM may not run in a foreign zone. */
    public boolean forbidden(Vm vm, DvfsPowerHost h) {
        TaskSpec t = byVm.get(vm.getId());
        return t != null && t.resident && foreignZones.contains(h.zone);
    }

    /** Emissions (g) of sending a VM to `zone`: a new job's input data from the home zone, a running VM's memory and data
     *  from where it is. 0 within a zone or without network costs. */
    public double moveGrams(Vm vm, String zone, double now) {
        double kwh = moveKwh(vm, zone);
        return kwh == 0 ? 0 : kwh * (carbon.observed(sender(vm), now) + carbon.observed(zone, now)) / 2;
    }

    /** Network energy (kWh) behind {@link #moveGrams}. */
    public double moveKwh(Vm vm, String zone) {
        if (homeZone.isEmpty() || sender(vm).equals(zone)) {
            return 0;
        }
        return (dataGb + (vm.getHost() == null ? 0 : vm.getRam() / 1024.0)) * kwhPerGb;
    }

    private String sender(Vm vm) {
        return vm.getHost() == null ? homeZone : ((DvfsPowerHost) vm.getHost()).zone;
    }

    /** CPU work (MI) a running VM has asked for since its start, and the part of it that it did not get. */
    public double[] workOf(Vm vm, double now) {
        TaskSpec t = byVm.get(vm.getId());
        double asked = 0;
        for (int k = 0; k <= t.window(now, interval); k++) {
            double from = Math.max(t.start, (t.startWin + k) * interval);
            double to = Math.min(now, (t.startWin + k + 1) * interval);
            asked += Math.max(0, to - from) * t.demandAt(k) * vm.getNumberOfPes() * vm.getMips();
        }
        List<ResCloudlet> exec = vm.getCloudletScheduler().getCloudletExecList();
        double got = exec.isEmpty() ? asked : t.lengthMi(vmMips, interval) - exec.get(0).getRemainingCloudletLength();
        return new double[]{asked, Math.max(0, asked - got)};
    }

    /** Network energy and carbon of moving `gb` between two zones (intensity: mean of both at `now`). */
    private void chargeTransfer(double gb, String a, String b, double now) {
        double j = gb * kwhPerGb * 3.6e6;
        netGb += gb;
        netEnergyJ += j;
        netCarbonG += j / 3.6e6 * (carbon.observed(a, now) + carbon.observed(b, now)) / 2;
    }

    List<TaskSpec> tasks() {
        return tasks;
    }

    /** Online SLA risk: violated finished tasks + running/waiting tasks projected to miss their deadline (A-34). */
    public double slaRisk(double now) {
        int risky = 0;
        int n = 0;
        for (TaskSpec t : tasks) {
            if (t.finished()) {
                n++;
                risky += t.violated() ? 1 : 0;
            } else if (t.start >= 0) {
                n++;
                risky += estimatedFinish(t, now) > t.deadline ? 1 : 0;
            } else if (t.arrival <= now) {
                n++;
                risky += now + t.duration > t.deadline ? 1 : 0;
            }
        }
        return n == 0 ? 0 : (double) risky / n;
    }

    private double estimatedFinish(TaskSpec t, double now) {
        Vm vm = vms.get(t.index);
        List<ResCloudlet> exec = vm.getCloudletScheduler().getCloudletExecList();
        if (exec.isEmpty()) {
            return now;
        }
        double rate = vm.getHost().getVmScheduler().getTotalAllocatedMipsForVm(vm);
        return rate <= 0 ? Double.POSITIVE_INFINITY : now + exec.get(0).getRemainingCloudletLength() / rate;
    }

    // ------------------------------------------------------------------ events
    @Override
    public void startEntity() {
        super.startEntity();
        for (TaskSpec t : tasks) {
            send(getId(), t.arrival, TASK_ARRIVAL, t);
        }
        send(getId(), 0.0, TICK);
    }

    @Override
    protected void processOtherEvent(SimEvent ev) {
        double now = CloudSim.clock();
        switch (ev.getTag()) {
            case TASK_ARRIVAL -> {
                advance(now);
                TaskSpec t = (TaskSpec) ev.getData();
                double release = t.released ? now : policy.releaseTime(t, now);
                t.released = true;
                if (release > now + 1e-6) {
                    deferred++;
                    deferredSeconds += release - now;
                    send(getId(), release - now, TASK_ARRIVAL, t);   // arrives again, released, at its chosen start
                } else if (!tryStart(t, now)) {
                    waiting.addLast(t);
                }
                settle(now);
            }
            case TICK -> onTick(now);
            case COMPLETION -> {
                advance(now);
                settle(now);
            }
            default -> super.processOtherEvent(ev);
        }
    }

    private void onTick(double now) {
        advance(now);
        int before = getMigrationCount();
        long t0 = System.nanoTime();
        List<Map<String, Object>> moves = policy.onTick(now);
        long dt = System.nanoTime() - t0;
        decisionNs += dt;
        decisionMaxNs = Math.max(decisionMaxNs, dt);
        ticks++;
        for (Map<String, Object> m : moves) {
            startMigration(m, now);
        }
        for (Iterator<TaskSpec> it = waiting.iterator(); it.hasNext(); ) {
            if (tryStart(it.next(), now)) {
                it.remove();
            }
        }
        settle(now);
        recordInterval(now, getMigrationCount() - before);
        if (completed == tasks.size()) {
            return;
        }
        if (now + 1e-6 >= runCap) {
            capped = true;
            CloudSim.abruptallyTerminate();
            return;
        }
        double next = (Math.floor((now + 1e-6) / interval) + 1) * interval;
        schedule(getId(), next - now, TICK);
    }

    private boolean tryStart(TaskSpec t, double now) {
        PowerVm vm = new PowerVm(t.index, getId(), vmMips, t.vcpus, t.ramMb, vmBw, vmSize, 1, "Xen",
                new TaskCloudletScheduler(vmMips, t.vcpus), interval);
        byVm.put(t.index, t);
        DvfsPowerHost host = policy.selectForNew(t, vm, now);
        if (host == null || !policy.allocateHostForVm(vm, host)) {
            byVm.remove(t.index);
            return false;
        }
        host.wake();
        getVmList().add(vm);
        vms.put(t.index, vm);
        vm.setBeingInstantiated(false);
        vm.updateVmProcessing(now, host.getVmScheduler().getAllocatedMipsForVm(vm));   // scheduler clock := now
        t.start = now;
        t.startWin = (int) Math.floor((now + 1e-6) / interval);
        t.zone = host.zone;
        if (!homeZone.isEmpty() && !host.zone.equals(homeZone)) {
            remoteStarts++;
            chargeTransfer(dataGb, homeZone, host.zone, now);
            t.netDelay = dataGb * 8000 / wanMbps;     // input must arrive before the task can complete
        }
        long perPe = Math.max(1, Math.round(t.lengthMi(vmMips, interval) / t.vcpus));
        Cloudlet cl = new Cloudlet(t.index, perPe, t.vcpus, 300, 300, new TraceUtilizationModel(t, interval),
                new UtilizationModelNull(), new UtilizationModelNull());
        cl.setUserId(getId());
        cl.setVmId(vm.getId());
        cl.setResourceParameter(getId(), 0.0, 0.0);
        vm.getCloudletScheduler().cloudletSubmit(cl, 0);
        policy.afterStart(host, vm, now);
        return true;
    }

    private void startMigration(Map<String, Object> m, double now) {
        Vm vm = (Vm) m.get("vm");
        DvfsPowerHost target = (DvfsPowerHost) m.get("host");
        TaskSpec t = byVm.get(vm.getId());
        target.wake();
        target.addMigratingInVm(vm);
        incrementMigrationCount();
        String from = ((DvfsPowerHost) vm.getHost()).zone;
        double delay = vm.getRam() / ((double) target.getBw() / (2 * 8000));   // CloudSim: RAM over half the NIC
        if (!from.equals(target.zone)) {
            crossZoneMigrations++;
            if (!homeZone.isEmpty()) {      // memory and input data cross the WAN instead of the LAN
                double gb = vm.getRam() / 1024.0 + dataGb;
                chargeTransfer(gb, from, target.zone, now);
                delay = gb * 8000 / wanMbps;
            }
        }
        migrationSeconds += delay;
        double demand = t.demandAt(t.window(now, interval)) * vm.getNumberOfPes() * vm.getMips();
        migrationEnergyJ += BasePolicy.migrationEnergyJ(vm, target, demand);
        t.migrations++;
        send(getId(), delay, CloudSimTags.VM_MIGRATE, m);
    }

    @Override
    protected void processVmMigrate(SimEvent ev, boolean ack) {
        double now = CloudSim.clock();
        advance(now);
        @SuppressWarnings("unchecked")
        Map<String, Object> m = (Map<String, Object>) ev.getData();
        Vm vm = (Vm) m.get("vm");
        DvfsPowerHost target = (DvfsPowerHost) m.get("host");
        DvfsPowerHost source = (DvfsPowerHost) vm.getHost();
        getVmAllocationPolicy().deallocateHostForVm(vm);
        // CloudSim 5.0 never clears the source's migrating-out mark; if the VM later migrated back, that host would
        // give it 90 % instead of the 10 % reservation it budgeted and overflow its PEs (NoSuchElementException).
        source.getVmScheduler().getVmsMigratingOut().remove(vm.getUid());
        target.removeMigratingInVm(vm);
        if (!getVmAllocationPolicy().allocateHostForVm(vm, target)) {
            throw new IllegalStateException("migration of VM " + vm.getId() + " to host " + target.getId() + " failed");
        }
        vm.setInMigration(false);
        settle(now);
    }

    // ------------------------------------------------------------------ time advance and accounting
    /** Integrates energy/carbon since the last event with the stored power, then advances all cloudlets to now. */
    private void advance(double now) {
        double dt = now - lastAdvance;
        if (dt <= 0) {
            return;
        }
        for (int i = 0; i < hosts.size(); i++) {
            energyJ[i] += power[i] * dt;
            carbonG[i] += power[i] * carbon.integral(hosts.get(i).zone, lastAdvance, now) / 3.6e6;
            if (active[i]) {
                activeSec[i] += dt;
                utilSec[i] += util[i] * dt;
                freqSec[i] += freq[i] * dt;
            }
        }
        for (DvfsPowerHost h : hosts) {
            h.updateVmsProcessing(now);
        }
        collectFinished(now);
        lastAdvance = now;
    }

    /**
     * After the run: keeps accounting the (sleeping) hosts until `horizon`, the scenario's latest deadline, so every
     * algorithm is measured over the same interval even when sleep power is non-zero. No-op if already past it.
     */
    public void accountUntil(double horizon) {
        advance(horizon);
    }

    /** After all decisions at time now: fresh allocations, sleep empty hosts, power rates, next completion event. */
    private void settle(double now) {
        double next = Double.MAX_VALUE;
        for (DvfsPowerHost h : hosts) {
            next = Math.min(next, h.updateVmsProcessing(now));
        }
        collectFinished(now);
        for (int i = 0; i < hosts.size(); i++) {
            DvfsPowerHost h = hosts.get(i);
            if (h.getVmList().isEmpty() && sleepEmpty) {
                h.sleep();
            }
            power[i] = h.powerW();
            util[i] = h.utilizationNominal();
            freq[i] = h.freqRatio();
            active[i] = !h.getVmList().isEmpty();
        }
        CloudSim.cancelAll(getId(), new PredicateType(COMPLETION));
        if (next < Double.MAX_VALUE) {
            schedule(getId(), Math.max(next - now, CloudSim.getMinTimeBetweenEvents()), COMPLETION);
        }
    }

    /** Records finished cloudlets and removes their VMs (requested MIPS 0, not migrating). */
    private void collectFinished(double now) {
        for (DvfsPowerHost h : hosts) {
            for (Vm vm : h.getVmList()) {
                CloudletScheduler cs = vm.getCloudletScheduler();
                while (cs.isFinishedCloudlets()) {
                    cs.getNextFinishedCloudlet();
                    TaskSpec t = byVm.get(vm.getId());
                    if (!t.finished()) {
                        // shortcut: the input transfer delay shifts completion; the VM's idle wait is not powered
                        t.finish = now + t.netDelay;
                        completed++;
                        makespan = Math.max(makespan, now);
                    }
                }
            }
        }
        for (DvfsPowerHost h : hosts) {
            for (Vm vm : h.getCompletedVms()) {
                getVmAllocationPolicy().deallocateHostForVm(vm);
                getVmList().remove(vm);
                vms.remove(vm.getId());
            }
        }
    }

    private void recordInterval(double now, int migrations) {
        int act = 0;
        int asleep = 0;
        double p = 0;
        double u = 0;
        double f = 0;
        for (int i = 0; i < hosts.size(); i++) {
            p += power[i];
            if (active[i]) {
                act++;
                u += util[i];
                f += freq[i];
            } else if (hosts.get(i).isSleeping()) {
                asleep++;
            }
        }
        double observed = 0;
        double predicted = 0;
        for (Vm vm : getVmList()) {
            TaskSpec t = byVm.get(vm.getId());
            int r = t.window(now, interval);
            observed += t.measured(r, t.forecast(0)) * vm.getNumberOfPes() * vm.getMips();   // forecast(0) = prior
            predicted += t.forecast(r) * vm.getNumberOfPes() * vm.getMips();
        }
        double[] extra = policy.intervalExtras(now);
        double[] row = {now, act, asleep, p, Arrays.stream(energyJ).sum() / 3.6e6, Arrays.stream(carbonG).sum() / 1e3,
                act == 0 ? 0 : u / act, act == 0 ? 1 : f / act, waiting.size(), getVmList().size(), migrations,
                observed, predicted, extra[0], extra[1], extra[2], extra[3]};
        intervalRows.add(row);
    }

    // ------------------------------------------------------------------ results
    public Map<String, Object> summary() {
        double active = Arrays.stream(activeSec).sum();
        int finished = 0;
        int violations = 0;
        double response = 0;
        double queue = 0;
        double slowdown = 0;
        int started = 0;
        for (TaskSpec t : tasks) {
            violations += t.violated() ? 1 : 0;
            if (t.start >= 0) {
                started++;
                queue += t.start - t.arrival;
            }
            if (t.finished()) {
                finished++;
                response += t.finish - t.arrival;
                slowdown += (t.finish - t.arrival) / t.duration;
            }
        }
        Map<String, Object> s = new LinkedHashMap<>();
        double energy = (Arrays.stream(energyJ).sum() + netEnergyJ) / 3.6e6;     // network terms are 0 unless A-84
        double carbonKg = (Arrays.stream(carbonG).sum() + netCarbonG) / 1e3;
        s.put("energy_kwh", energy);
        s.put("carbon_kg", carbonKg);
        s.put("avg_util_active", active == 0 ? 0 : Arrays.stream(utilSec).sum() / active);
        s.put("avg_active_hosts", makespan == 0 ? 0 : active / makespan);
        s.put("mean_freq_ratio_active", active == 0 ? 1 : Arrays.stream(freqSec).sum() / active);
        s.put("makespan_s", makespan);
        s.put("tasks", tasks.size());
        s.put("tasks_finished", finished);
        s.put("tasks_unfinished", tasks.size() - finished);
        s.put("sla_violations", violations);
        s.put("sla_violation_rate", (double) violations / tasks.size());
        s.put("sla_violation_pct", 100.0 * violations / tasks.size());
        s.put("mean_response_s", finished == 0 ? Double.NaN : response / finished);
        s.put("mean_slowdown", finished == 0 ? Double.NaN : slowdown / finished);
        s.put("mean_queue_delay_s", started == 0 ? Double.NaN : queue / started);
        s.put("migrations", getMigrationCount());
        s.put("migrations_cross_zone", crossZoneMigrations);
        s.put("net_energy_kwh", netEnergyJ / 3.6e6);
        s.put("net_carbon_kg", netCarbonG / 1e3);
        s.put("net_gb", netGb);
        s.put("remote_starts", remoteStarts);
        s.put("resident_tasks", (int) tasks.stream().filter(t -> t.resident).count());
        s.put("migration_time_s", migrationSeconds);
        s.put("migration_energy_est_kwh", migrationEnergyJ / 3.6e6);
        s.put("wakeups", hosts.stream().mapToInt(h -> h.wakeups).sum());
        s.put("tasks_deferred", deferred);
        s.put("mean_deferral_s", deferred == 0 ? 0.0 : deferredSeconds / deferred);
        s.put("decision_ms_mean", ticks == 0 ? 0.0 : decisionNs / 1e6 / ticks);
        s.put("decision_ms_max", decisionMaxNs / 1e6);
        s.put("wh_per_task", finished == 0 ? Double.NaN : energy * 1000 / finished);
        s.put("gco2_per_task", finished == 0 ? Double.NaN : carbonKg * 1000 / finished);
        for (String z : zones) {
            double e = 0;
            for (int i = 0; i < hosts.size(); i++) {
                e += hosts.get(i).zone.equals(z) ? energyJ[i] : 0;
            }
            s.put("energy_kwh_" + z, e / 3.6e6);
        }
        s.put("capped", capped);
        return s;
    }

    public void writeTasks(Path file) throws IOException {
        try (PrintWriter w = new PrintWriter(Files.newBufferedWriter(file))) {
            w.println("task_id,arrival_s,start_s,finish_s,deadline_s,duration_s,vcpus,ram_mb,zone,migrations,violated");
            for (TaskSpec t : tasks) {
                w.printf(Locale.ROOT, "%s,%.3f,%.3f,%.3f,%.3f,%.3f,%d,%d,%s,%d,%d%n", t.id, t.arrival, t.start, t.finish,
                        t.deadline, t.duration, t.vcpus, t.ramMb, t.zone, t.migrations, t.violated() ? 1 : 0);
            }
        }
    }

    public void writeIntervals(Path file) throws IOException {
        try (PrintWriter w = new PrintWriter(Files.newBufferedWriter(file))) {
            w.println("t_s,active_hosts,sleeping_hosts,power_w,energy_kwh,carbon_kg,avg_util_active,mean_freq_active,"
                    + "waiting,running_vms,migrations,observed_demand_mips,predicted_demand_mips,alpha,beta,gamma,sla_risk");
            for (double[] r : intervalRows) {
                StringBuilder b = new StringBuilder();
                for (int i = 0; i < r.length; i++) {
                    b.append(i == 0 ? "" : ",").append(String.format(Locale.ROOT, "%.6g", r[i]));
                }
                w.println(b);
            }
        }
    }
}
