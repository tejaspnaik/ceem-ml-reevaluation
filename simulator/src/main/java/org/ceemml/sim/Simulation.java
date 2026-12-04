package org.ceemml.sim;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Calendar;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Random;

import org.ceemml.sim.policy.BasePolicy;
import org.ceemml.sim.policy.CeemMlPolicy;
import org.ceemml.sim.policy.DecisionLog;
import org.ceemml.sim.policy.DvfsOnlyPolicy;
import org.ceemml.sim.policy.EahPolicy;
import org.ceemml.sim.policy.GreedyMinCiPolicy;
import org.ceemml.sim.policy.GreedyV2Policy;
import org.ceemml.sim.policy.LrMmtPolicy;
import org.ceemml.sim.policy.RlsPolicy;
import org.ceemml.sim.policy.SvcPolicy;
import org.cloudbus.cloudsim.DatacenterCharacteristics;
import org.cloudbus.cloudsim.Log;
import org.cloudbus.cloudsim.core.CloudSim;

/** Builds and runs one CloudSim 5.0 simulation; also the RLS training loop (mode=train_rls). */
public final class Simulation {
    public record Result(CeemDatacenter dc, BasePolicy policy) {
    }

    private Simulation() {
    }

    public static Result run(SimConfig cfg, Path scenario, int windowStartHour, double[][] q, double epsilon,
                             DecisionLog log) throws Exception {
        List<TaskSpec> tasks = TaskSpec.load(scenario, cfg.dbl("deadline_factor"));
        if (List.of("NPA", "DVFS_ONLY").contains(cfg.str("algorithm"))) {
            cfg = cfg.with("sleep_empty", "false");          // no power management: hosts are never switched off
        }
        CloudSim.init(1, Calendar.getInstance(), false);
        Log.disable();
        List<DvfsPowerHost> hosts = buildHosts(cfg);
        BasePolicy policy = switch (cfg.str("algorithm")) {
            case "CEEM_ML" -> new CeemMlPolicy(hosts, cfg, log);
            case "EAH" -> new EahPolicy(hosts, cfg, log);
            case "SVC" -> new SvcPolicy(hosts, cfg, log);
            case "RLS" -> new RlsPolicy(hosts, cfg, log, q, epsilon, cfg.integer("seed"));
            case "NPA" -> new SvcPolicy(hosts, cfg, log);
            case "DVFS_ONLY" -> new DvfsOnlyPolicy(hosts, cfg, log);
            case "LR_MMT" -> new LrMmtPolicy(hosts, cfg, log);
            case "GREEDY_MIN_CI" -> new GreedyMinCiPolicy(hosts, cfg, log, false);
            case "GREEDY_DVFS" -> new GreedyMinCiPolicy(hosts, cfg, log, true);
            case "GREEDY_V2" -> new GreedyV2Policy(hosts, cfg, log);
            default -> throw new IllegalArgumentException("unknown algorithm " + cfg.str("algorithm"));
        };
        DatacenterCharacteristics ch = new DatacenterCharacteristics("x86", "Linux", "Xen", hosts, 10.0, 3.0, 0.05,
                0.001, 0.0);
        CarbonSeries carbon = CarbonSeries.load(Path.of(cfg.str("carbon_file")), windowStartHour);
        CeemDatacenter dc = new CeemDatacenter("ceem-dc", ch, policy, tasks, carbon, List.of(cfg.strs("zones")), cfg);
        CloudSim.startSimulation();
        dc.accountUntil(tasks.stream().mapToDouble(t -> t.deadline).max().orElse(0));
        policy.onRunEnd();
        return new Result(dc, policy);
    }

    /** zones x types x per-zone counts, shuffled per seed so that host order carries no zone bias (A-07). */
    static List<DvfsPowerHost> buildHosts(SimConfig cfg) {
        List<String[]> layout = new ArrayList<>();
        for (String zone : cfg.strs("zones")) {
            for (String type : cfg.strs("host_types")) {
                String n = "host." + type + ".per_zone";
                for (int k = 0; k < Integer.parseInt(cfg.str(n + "." + zone, cfg.str(n))); k++) {   // per-zone override
                    layout.add(new String[]{zone, type});
                }
            }
        }
        if (cfg.bool("shuffle_hosts", true)) {
            Collections.shuffle(layout, new Random(cfg.integer("seed")));
        }
        double[] f = cfg.dbls("dvfs_f");
        double[] v = cfg.dbls("dvfs_v");
        List<DvfsPowerHost> hosts = new ArrayList<>();
        for (String[] zt : layout) {
            String t = zt[1];
            hosts.add(DvfsPowerHost.create(hosts.size(), t, zt[0], cfg.integer("host." + t + ".cores"),
                    cfg.dbl("host." + t + ".mips"), cfg.integer("host." + t + ".ram_mb"), (long) cfg.dbl("host_bw"),
                    (long) cfg.dbl("host_storage_mb"), cfg.dbl("host." + t + ".p_idle"), cfg.dbl("host." + t + ".p_max"),
                    cfg.dbl("p_sleep"), f, v));
        }
        return hosts;
    }

    /** mode=run: one evaluation run, writing summary.json, tasks.csv, intervals.csv (+ decisions.log). */
    public static void runAndWrite(SimConfig cfg) throws Exception {
        Path out = Path.of(cfg.str("output_dir"));
        Files.createDirectories(out);
        long t0 = System.nanoTime();
        Map<String, Object> s = new LinkedHashMap<>();
        for (String k : new String[]{"run_id", "config_id", "algorithm", "source", "n_tasks", "seed", "window_start_hour"}) {
            s.put(k, cfg.str(k, ""));
        }
        try (DecisionLog log = cfg.bool("decision_log", false) ? DecisionLog.to(out.resolve("decisions.log")) : DecisionLog.disabled()) {
            boolean rls = cfg.str("algorithm").equals("RLS");
            double[][] q = rls ? RlsPolicy.loadQ(Path.of(cfg.str("qtable_in"))) : null;
            Result r = run(cfg, Path.of(cfg.str("scenario_file")), cfg.integer("window_start_hour"), q,
                    cfg.dbl("rls.epsilon", 0), log);
            s.putAll(r.dc().summary());
            if (r.policy() instanceof RlsPolicy p) {
                s.put("rls_mean_reward", p.meanReward());
                s.put("rls_action_counts", Arrays.toString(p.actionCounts));
            }
            r.dc().writeTasks(out.resolve("tasks.csv"));
            r.dc().writeIntervals(out.resolve("intervals.csv"));
            s.put("status", "ok");
        } catch (Exception e) {
            s.put("status", "error");
            s.put("error", e.toString());
            throw e;
        } finally {
            s.put("runtime_s", (System.nanoTime() - t0) / 1e9);
            writeJson(out.resolve("summary.json"), s);
        }
    }

    /** mode=train_rls: Q-learning over training-period episodes, epsilon decaying linearly (A-62). */
    public static void trainRls(SimConfig cfg) throws Exception {
        String[] episodes = cfg.str("train_scenarios").split(";");
        double e0 = cfg.dbl("rls.epsilon_start");
        double e1 = cfg.dbl("rls.epsilon_end");
        double[][] q = new double[RlsPolicy.STATES][RlsPolicy.ACTIONS];
        StringBuilder curve = new StringBuilder("episode,scenario,window_start_hour,epsilon,energy_kwh,carbon_kg,"
                + "sla_violation_pct,migrations,mean_reward,decisions\n");
        for (int k = 0; k < episodes.length; k++) {
            String[] sc = episodes[k].split("\\|");
            double eps = e0 + (e1 - e0) * k / Math.max(1, episodes.length - 1);
            Result r = run(cfg.with("seed", Integer.toString(k)), Path.of(sc[0]), Integer.parseInt(sc[1]), q, eps,
                    DecisionLog.disabled());
            Map<String, Object> s = r.dc().summary();
            RlsPolicy p = (RlsPolicy) r.policy();
            curve.append(String.format(Locale.ROOT, "%d,%s,%s,%.4f,%.6f,%.6f,%.4f,%s,%.6f,%d%n", k + 1,
                    Path.of(sc[0]).getFileName(), sc[1], eps, s.get("energy_kwh"), s.get("carbon_kg"),
                    s.get("sla_violation_pct"), s.get("migrations"), p.meanReward(), p.decisions()));
            System.out.printf(Locale.ROOT, "episode %d/%d eps %.3f energy %.3f kWh reward %.5f%n", k + 1,
                    episodes.length, eps, (double) s.get("energy_kwh"), p.meanReward());
        }
        RlsPolicy.saveQ(Path.of(cfg.str("qtable_out")), q);
        Files.writeString(Path.of(cfg.str("training_log")), curve);
    }

    static void writeJson(Path file, Map<String, Object> m) throws IOException {
        StringBuilder b = new StringBuilder("{\n");
        int i = 0;
        for (Map.Entry<String, Object> e : m.entrySet()) {
            b.append("  \"").append(e.getKey()).append("\": ");
            Object v = e.getValue();
            if (v instanceof Integer || v instanceof Long) {
                b.append(v);
            } else if (v instanceof Number n) {
                b.append(Double.isFinite(n.doubleValue()) ? String.format(Locale.ROOT, "%.10g", n.doubleValue()) : "null");
            } else if (v instanceof Boolean) {
                b.append(v);
            } else {
                b.append('"').append(String.valueOf(v).replace("\\", "\\\\").replace("\"", "\\\"")).append('"');
            }
            b.append(++i < m.size() ? ",\n" : "\n");
        }
        Files.writeString(file, b.append("}\n"));
    }
}
