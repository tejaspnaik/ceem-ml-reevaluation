package org.ceemml.sim.policy;

import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

import org.apache.commons.math3.special.Erf;
import org.ceemml.sim.DvfsPowerHost;
import org.ceemml.sim.SimConfig;
import org.ceemml.sim.TaskSpec;
import org.cloudbus.cloudsim.Vm;

/**
 * CEEM-ML scheduler (paper §III, Phase 6).
 * <ul>
 * <li>Workload: per-VM LSTM forecasts of the coming window (Eq. 1) give each host's expected demand.</li>
 * <li>Carbon: GBR forecasts of the next hour per zone (Eq. 2) price each host's emissions.</li>
 * <li>Objective (Eq. 5): every candidate placement is scored by the change it causes in
 *     F = alpha*E + beta*CO2 + gamma*SLA-risk + lambda*E_migration, with dimensionless terms (A-33); the host with the
 *     lowest dF wins, so low-carbon hosts are preferred (Eq. 7) only when the whole objective improves.</li>
 * <li>Consolidation: hosts whose expected utilisation exceeds U_max shed VMs; hosts below U_min are evacuated only
 *     if moving all their VMs and sleeping the host lowers F (§III-E).</li>
 * <li>DVFS (Eq. 6): each host runs at the lowest P-state that keeps expected host and per-vCPU utilisation within
 *     U_max (A-36).</li>
 * <li>Feedback (Eq. 8): alpha, beta, gamma are re-weighted every tick from expected load, carbon level and the online
 *     SLA risk (A-34).</li>
 * <li>Temporal shifting (optional, A-74): a delay-tolerant task may start later, at an hour boundary no later than
 *     deadline - duration, when the multi-hour carbon forecast for its run is lower by at least shift_min_gain.</li>
 * </ul>
 * Only information available at decision time is used: forecasts built from past windows/hours, observed past
 * carbon, and the current state of the simulated data centre.
 */
public final class CeemMlPolicy extends BasePolicy {
    private final double a0;
    private final double b0;
    private final double g0;
    private final double lambda;
    private final double delta;
    private final boolean adaptive;
    private final boolean thresholdDvfs;
    private final double sigmaU;
    private final double sigmaPrior;
    private final double[][] residuals;     // conformal risk (A-79): {bin upper edges, prior residuals, residuals per
                                            // forecast bin...}, each sorted; null = Gaussian risk
    private final boolean perVmRisk;        // A-79: cap every VM's throttle risk at delta, not the host average
    private final boolean temporalShift;
    private final double shiftMinGain;
    private double alpha;
    private double beta;
    private double gamma;
    private double slaRisk;
    private final Map<String, Double> ciHat = new HashMap<>();
    private double cRef = 1;

    private record Eval(DvfsPowerHost h, double f, double dE, double dC, double dR, double mig) {
    }

    public CeemMlPolicy(List<DvfsPowerHost> hosts, SimConfig cfg, DecisionLog log) {
        super(hosts, cfg, log);
        a0 = cfg.dbl("ceem.alpha0");
        b0 = cfg.dbl("ceem.beta0");
        g0 = cfg.dbl("ceem.gamma0");
        lambda = cfg.dbl("ceem.lambda");
        delta = cfg.dbl("sla_delta");
        adaptive = cfg.bool("ceem.adaptive", true);
        thresholdDvfs = cfg.str("ceem.dvfs_rule", "objective").equals("threshold");
        sigmaU = cfg.dbl("ceem.sigma_u");
        sigmaPrior = cfg.dbl("ceem.sigma_prior");
        residuals = cfg.str("ceem.risk_model", "gaussian").equals("conformal")
                ? loadResiduals(Path.of(cfg.str("ceem.residual_file"))) : null;
        perVmRisk = cfg.bool("ceem.risk_per_vm", false);
        temporalShift = cfg.bool("ceem.temporal_shift", false);
        shiftMinGain = cfg.dbl("ceem.shift_min_gain", 0.0);
        double s = a0 + b0 + g0;
        alpha = a0 / s;
        beta = b0 / s;
        gamma = g0 / s;
    }

    @Override
    public DvfsPowerHost selectForNew(TaskSpec task, Vm vm, double now) {
        refreshCarbon(now);
        double[] d = hostDemand(x -> forecastDemand(x, now));
        List<Eval> ranked = rank(vm, priorDemand(vm), d, new Plan(hosts.size()), Set.of(), false);
        if (ranked.isEmpty()) {
            log.log(now, "WAIT task %s: no host satisfies RAM/vCPU/U_max", task.id);
            return null;
        }
        Eval e = ranked.get(0);
        log.log(now, "PLACE task %s -> host %d (%s/%s, C^=%.0f) dF=%.5f [dE %.4f dC %.4f dR %.4f]; next best %s",
                task.id, e.h.getId(), e.h.zone, e.h.type, ciHat.get(e.h.zone), e.f, e.dE, e.dC, e.dR, describe(ranked));
        return e.h;
    }

    /**
     * Temporal shifting (A-74): candidate starts are now and every hour boundary up to deadline - duration (the task
     * must still meet its deadline at full speed). Each is scored by the forecast intensity of the cleanest zone over
     * the task's nominal run, hour by hour (overlap-weighted); the earliest start wins ties. The task is deferred
     * only if the best score is at least shift_min_gain (relative) below starting now.
     */
    @Override
    public double releaseTime(TaskSpec task, double now) {
        if (!temporalShift || !task.flexible) {
            return now;
        }
        double latest = task.deadline - task.duration;
        double nowScore = runIntensity(now, task.duration, now);
        double best = now;
        double bestScore = nowScore;
        for (double s = (Math.floor((now + 1e-6) / 3600.0) + 1) * 3600.0; s <= latest + 1e-6; s += 3600.0) {
            double score = runIntensity(s, task.duration, now);
            if (score < bestScore - 1e-9) {
                best = s;
                bestScore = score;
            }
        }
        if (best > now && bestScore <= (1 - shiftMinGain) * nowScore) {
            log.log(now, "DEFER task %s to t=%.0f: forecast run intensity %.1f vs %.1f now", task.id, best, bestScore,
                    nowScore);
            return best;
        }
        return now;
    }

    /** Overlap-weighted mean over [start, start + duration] of the lowest zone intensity known at `now`. */
    private double runIntensity(double start, double duration, double now) {
        double sum = 0;
        for (double a = start; a < start + duration - 1e-9; ) {
            double b = Math.min(start + duration, (Math.floor((a + 1e-6) / 3600.0) + 1) * 3600.0);
            double c = Double.MAX_VALUE;
            for (String z : dc.zones()) {
                c = Math.min(c, dc.carbon().forecastAt(z, now, a));
            }
            sum += c * (b - a);
            a = b;
        }
        return sum / duration;
    }

    /** A new VM may need a higher frequency than the host's current P-state: raise it if so (never lowered here). */
    @Override
    public void afterStart(DvfsPowerHost h, Vm vm, double now) {
        int l = chooseLevel(h, new ArrayList<>(h.getVmList()), now);
        if (l < h.level()) {
            log.log(now, "DVFS host %d level %d -> %d (f %.3f) after placement", h.getId(), h.level(), l, h.freqRatio(l));
            h.setLevel(l);
        }
    }

    @Override
    public List<Map<String, Object>> onTick(double now) {
        refreshCarbon(now);
        double[] d = hostDemand(x -> forecastDemand(x, now));
        updateWeights(now);
        Plan plan = new Plan(hosts.size());

        // 1. expected overload: shed VMs (smallest RAM first) to the hosts with the lowest dF
        Set<DvfsPowerHost> overloaded = new LinkedHashSet<>();   // host order: a HashSet of hosts iterates differently per JVM run
        for (DvfsPowerHost h : hosts) {
            if (d[h.getId()] > uMax * h.nominalMips()) {
                overloaded.add(h);
            }
        }
        for (DvfsPowerHost h : overloaded) {
            double load = d[h.getId()];
            for (Vm vm : mmtOrder(h)) {
                if (load <= uMax * h.nominalMips()) {
                    break;
                }
                double dv = forecastDemand(vm, now);
                List<Eval> ranked = rank(vm, dv, d, plan, overloaded, true);
                if (!ranked.isEmpty()) {
                    Eval e = ranked.get(0);
                    plan.move(vm, h, e.h, dv);
                    load -= dv;
                    log.log(now, "OVERLOAD host %d expected U %.2f > %.2f: vm %d -> host %d (%s) dF=%.5f", h.getId(),
                            d[h.getId()] / h.nominalMips(), uMax, vm.getId(), e.h.getId(), e.h.zone, e.f);
                }
            }
        }

        // 2. expected underload: evacuate and sleep the host only if the whole objective decreases
        List<DvfsPowerHost> under = new ArrayList<>();
        for (DvfsPowerHost h : hosts) {
            if (!h.getVmList().isEmpty() && !overloaded.contains(h) && !hasMigration(h)
                    && d[h.getId()] < uMin * h.nominalMips()) {
                under.add(h);
            }
        }
        under.sort(Comparator.comparingDouble(h -> d[h.getId()] / h.nominalMips()));
        Set<DvfsPowerHost> evacuating = new HashSet<>();
        for (DvfsPowerHost h : under) {
            if (plan.touched(h.getId())) {
                continue;
            }
            Set<DvfsPowerHost> excluded = new HashSet<>(overloaded);
            excluded.addAll(evacuating);
            excluded.add(h);
            Plan trial = plan.copy();
            double dF = removalTerm(h, d[h.getId()]);
            boolean ok = true;
            for (Vm vm : mmtOrder(h)) {
                double dv = forecastDemand(vm, now);
                List<Eval> ranked = rank(vm, dv, d, trial, excluded, true);
                if (ranked.isEmpty()) {
                    ok = false;
                    break;
                }
                trial.move(vm, h, ranked.get(0).h, dv);
                dF += ranked.get(0).f;
            }
            if (ok && dF < -1e-9) {
                plan = trial;
                evacuating.add(h);
                log.log(now, "EVACUATE host %d (%s, expected U %.2f < %.2f): %d VMs, total dF=%.5f", h.getId(), h.zone,
                        d[h.getId()] / h.nominalMips(), uMin, h.getVmList().size(), dF);
            } else {
                log.log(now, "KEEP host %d (%s, expected U %.2f): %s", h.getId(), h.zone, d[h.getId()] / h.nominalMips(),
                        ok ? String.format("evacuation would not lower F (dF=%.5f)", dF) : "no feasible target for all VMs");
            }
        }

        // 3. DVFS for every host that will run VMs (VMs still migrating out count on their source)
        Map<DvfsPowerHost, List<Vm>> incoming = new HashMap<>();
        for (Map<String, Object> m : plan.moves) {
            incoming.computeIfAbsent((DvfsPowerHost) m.get("host"), k -> new ArrayList<>()).add((Vm) m.get("vm"));
        }
        for (DvfsPowerHost h : hosts) {
            List<Vm> vms = new ArrayList<>(h.getVmList());
            vms.addAll(incoming.getOrDefault(h, List.of()));
            if (vms.isEmpty()) {
                continue;
            }
            int l = chooseLevel(h, vms, now);
            if (l != h.level()) {
                log.log(now, "DVFS host %d level %d -> %d (f %.3f): expected U %.2f, throttle risk %.3f", h.getId(),
                        h.level(), l, h.freqRatio(l), demandOf(vms, now) / h.nominalMips(), throttleRisk(h, vms, l, now));
                h.setLevel(l);
            }
        }
        return plan.moves;
    }

    // ------------------------------------------------------------------ DVFS (Eq. 6)
    /**
     * P-state for a host running `vms`. Default (A-36): Eq. 5 applied to DVFS — a level is admissible only if its
     * expected throttled fraction of VMs is at most delta (the SLA_viol &lt;= delta constraint, or the full-frequency
     * risk if that is already higher); among admissible levels the one minimising alpha*dE + beta*dCO2 + gamma*dRisk
     * relative to full frequency wins, so the SLA weight and its feedback also govern DVFS.
     * "threshold" rule (sensitivity): lowest level keeping expected utilisation within U_max.
     */
    private int chooseLevel(DvfsPowerHost h, List<Vm> vms, double now) {
        double demand = demandOf(vms, now);
        if (thresholdDvfs) {
            double maxU = 0;
            for (Vm vm : vms) {
                maxU = Math.max(maxU, forecastDemand(vm, now) / capacity(vm));
            }
            return h.lowestLevelFor(demand, maxU, uMax);
        }
        double p0 = h.powerAt(demand, 0);
        double r0 = throttleRisk(h, vms, 0, now);
        int best = 0;
        double bestF = 0;
        for (int l = 1; l < h.levels(); l++) {
            double r = throttleRisk(h, vms, l, now);
            if (r > Math.max(delta, r0)) {
                continue;
            }
            double dP = h.powerAt(demand, l) - p0;
            double f = alpha * dP / pRef + beta * dP * ciHat.get(h.zone) / (pRef * cRef) + gamma * (r - r0);
            if (f < bestF - 1e-12) {
                best = l;
                bestF = f;
            }
        }
        return best;
    }

    /**
     * Expected fraction of the host's VMs slowed at P-state l under Gaussian forecast error: host saturation
     * probability + mean probability that a VM's per-vCPU demand exceeds a core. The error spread is the LSTM's
     * validation RMSE for observed VMs and the population spread of utilisation for VMs with no observation yet
     * (their forecast is only the prior).
     */
    private double throttleRisk(DvfsPowerHost h, List<Vm> vms, int l, double now) {
        double f = h.freqRatio(l);
        double demand = 0;
        double var = 0;
        double pVm = 0;
        double pMax = 0;
        for (Vm vm : vms) {
            TaskSpec t = dc.taskOf(vm);
            boolean fresh = t.window(now, interval) < 1;
            double sigma = fresh ? sigmaPrior : sigmaU;
            double u = forecastDemand(vm, now) / capacity(vm);
            double slack = f * h.coreMips / vm.getMips() - u;
            demand += u * capacity(vm);
            var += sigma * sigma * capacity(vm) * capacity(vm);
            double p = residuals == null ? 1 - phi(slack / sigma) : exceedance(calibration(fresh, u), slack);
            pVm += p;
            pMax = Math.max(pMax, p);
        }
        // shortcut: the host-saturation term stays Gaussian (never binding at the main setup's load); make it
        // conformal too (residual sums) if hosts run near capacity.
        double pHost = 1 - phi((f * h.nominalMips() - demand) / Math.sqrt(var));
        return Math.min(1, pHost + (perVmRisk ? pMax : pVm / vms.size()));
    }

    private double demandOf(List<Vm> vms, double now) {
        double d = 0;
        for (Vm vm : vms) {
            d += forecastDemand(vm, now);
        }
        return d;
    }

    /** Split-conformal P(residual &gt; x): share of the calibration quantiles above x. */
    public static double exceedance(double[] sortedResiduals, double x) {
        int i = Arrays.binarySearch(sortedResiduals, x);
        if (i < 0) {
            i = -i - 1;
        } else {
            while (i < sortedResiduals.length && sortedResiduals[i] <= x) {
                i++;
            }
        }
        return (sortedResiduals.length - i) / (double) sortedResiduals.length;
    }

    /** Calibration residuals for a VM: the prior's if it has no history, else those of its forecast's bin (Mondrian). */
    private double[] calibration(boolean fresh, double forecast) {
        if (fresh) {
            return residuals[1];
        }
        int b = 0;
        while (b < residuals[0].length - 1 && forecast >= residuals[0][b]) {
            b++;
        }
        return residuals[2 + b];
    }

    /** residual_quantiles.csv (q, prior, one column per forecast bin named by its upper edge) -> see `residuals`. */
    static double[][] loadResiduals(Path file) {
        try {
            List<String> lines = Files.readAllLines(file);
            String[] head = lines.get(0).split(",");
            double[][] r = new double[head.length][];
            r[0] = new double[head.length - 2];
            for (int j = 2; j < head.length; j++) {
                r[0][j - 2] = head[j].equals("inf") ? Double.POSITIVE_INFINITY : Double.parseDouble(head[j]);
            }
            for (int j = 1; j < head.length; j++) {
                r[j] = new double[lines.size() - 1];
                for (int k = 1; k < lines.size(); k++) {
                    r[j][k - 1] = Double.parseDouble(lines.get(k).split(",")[j]);
                }
                Arrays.sort(r[j]);
            }
            return r;
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }

    private static double phi(double z) {
        return 0.5 * (1 + Erf.erf(z / Math.sqrt(2)));
    }

    @Override
    public double[] intervalExtras(double now) {
        return new double[]{alpha, beta, gamma, slaRisk};
    }

    // ------------------------------------------------------------------ objective
    private void refreshCarbon(double now) {
        cRef = 0;
        for (String z : dc.zones()) {
            double c = dc.carbon().forecastNext(z, now);
            ciHat.put(z, c);
            cRef = Math.max(cRef, c);
        }
    }

    /** Eq. 8 feedback (A-34): weights follow expected load, carbon level vs. the last 24 h, and SLA risk. */
    private void updateWeights(double now) {
        slaRisk = dc.slaRisk(now);
        if (!adaptive) {
            return;
        }
        double demand = 0;
        for (Vm vm : dc.runningVms()) {
            demand += forecastDemand(vm, now);
        }
        double capacity = hosts.stream().mapToDouble(DvfsPowerHost::nominalMips).sum();
        double carbonLevel = ciHat.values().stream().mapToDouble(Double::doubleValue).average().orElse(1)
                / dc.carbon().meanObservedLast24h(dc.zones(), now);
        double a = a0 * (1 + demand / capacity);
        double b = b0 * carbonLevel;
        double g = g0 * (1 + slaRisk / delta);
        double s = a + b + g;
        alpha = a / s;
        beta = b / s;
        gamma = g / s;
        log.log(now, "WEIGHTS alpha %.3f beta %.3f gamma %.3f (expected load %.3f, carbon level %.2f, SLA risk %.3f)",
                alpha, beta, gamma, demand / capacity, carbonLevel, slaRisk);
    }

    /** Power with the P-state DVFS would pick for that demand (keeps the objective DVFS-aware). */
    private double powerStar(DvfsPowerHost h, double demand) {
        return h.powerAt(demand, h.lowestLevelFor(demand, 0, uMax));
    }

    private Eval evaluate(DvfsPowerHost h, Vm vm, double add, double[] d, Plan plan, boolean migration) {
        if (!fitsReservation(h, vm, plan)) {
            return null;
        }
        int i = h.getId();
        double c = h.nominalMips();
        double before = d[i] + plan.load(i);
        double after = before + add;
        if (after > uMax * c) {
            return null;
        }
        boolean wasActive = isActive(h, plan);
        double dP = powerStar(h, after) - (wasActive ? powerStar(h, before) : h.pSleep);
        double dE = dP / pRef;
        double dC = dP * ciHat.get(h.zone) / (pRef * cRef);
        double dR = risk(after / c) - (wasActive ? risk(before / c) : 0);
        double mig = migration ? migrationEnergyJ(vm, h, add) / (pRef * interval) : 0;
        return new Eval(h, alpha * dE + beta * dC + gamma * dR + lambda * mig, dE, dC, dR, mig);
    }

    /** Feasible hosts ordered by dF (lowest first). */
    private List<Eval> rank(Vm vm, double add, double[] d, Plan plan, Set<DvfsPowerHost> excluded, boolean migration) {
        List<Eval> out = new ArrayList<>();
        for (DvfsPowerHost h : hosts) {
            if (!excluded.contains(h)) {
                Eval e = evaluate(h, vm, add, d, plan, migration);
                if (e != null) {
                    out.add(e);
                }
            }
        }
        out.sort(Comparator.comparingDouble(Eval::f).thenComparingInt(e -> e.h.getId()));
        return out;
    }

    /** dF of sleeping host h that currently serves `demand` (its VMs' costs reappear on their targets). */
    private double removalTerm(DvfsPowerHost h, double demand) {
        double dP = h.pSleep - powerStar(h, demand);
        return alpha * dP / pRef + beta * dP * ciHat.get(h.zone) / (pRef * cRef) - gamma * risk(demand / h.nominalMips());
    }

    private String describe(List<Eval> ranked) {
        if (ranked.size() < 2) {
            return "none";
        }
        Eval e = ranked.get(1);
        return String.format("host %d (%s/%s) dF=%.5f", e.h.getId(), e.h.zone, e.h.type, e.f);
    }
}
