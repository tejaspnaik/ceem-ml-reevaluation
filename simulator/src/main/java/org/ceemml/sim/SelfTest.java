package org.ceemml.sim;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Properties;

import org.ceemml.sim.policy.DecisionLog;

/**
 * Hand-checkable scenario behind {@code --selftest} and the unit tests.
 * Two identical hosts (4 cores x 1000 MIPS, P_idle 100 W, P_max 200 W), PL listed before SE (600 vs 20 gCO2/kWh).
 * One 2-vCPU task at t = 0 for 600 s at 50 % VM utilisation: host U = 1000 / 4000 = 0.25, P = 100 + 100 x 0.25 = 125 W,
 * E = 125 W x 600 s = 75 kJ = 0.0208333 kWh; carbon = E x 600 = 12.5 g on PL or E x 20 = 0.41667 g on SE.
 * SVC (first fit) and EAH (equal power increase, first host) use PL; CEEM-ML uses SE because only carbon differs.
 */
final class SelfTest {
    static final double ENERGY_KWH = 125.0 * 600 / 3.6e6;

    private SelfTest() {
    }

    static String run() throws Exception {
        StringBuilder out = new StringBuilder("selftest OK");
        String task = "t0,0,600,2,2048,0.5;0.5,0.25;0.5";
        for (String[] c : new String[][]{{"SVC", "600"}, {"EAH", "600"}, {"CEEM_ML", "20"}}) {
            Map<String, Object> s = simulate(c[0], List.of(task), Map.of()).dc().summary();
            double e = (double) s.get("energy_kwh");
            double co2 = (double) s.get("carbon_kg");
            double expectCo2 = ENERGY_KWH * Double.parseDouble(c[1]) / 1000;
            check(Math.abs(e - ENERGY_KWH) < 1e-9, c[0] + " energy " + e + " != " + ENERGY_KWH);
            check(Math.abs(co2 - expectCo2) < 1e-9, c[0] + " carbon " + co2 + " != " + expectCo2);
            check(Math.abs((double) s.get("makespan_s") - 600) < 0.2, c[0] + " finish " + s.get("makespan_s"));
            check((int) s.get("sla_violations") == 0, c[0] + " violations " + s.get("sla_violations"));
            out.append(String.format(Locale.ROOT, " | %s E=%.7f kWh CO2=%.4f g", c[0], e, co2 * 1000));
        }
        return out.toString();
    }

    static Simulation.Result simulate(String algorithm, List<String> taskRows, Map<String, String> overrides)
            throws Exception {
        return simulate(algorithm, taskRows, overrides, new double[12][4], 0);
    }

    /** Runs `algorithm` on the 2-host test data centre with the given scenario rows and property overrides. */
    static Simulation.Result simulate(String algorithm, List<String> taskRows, Map<String, String> overrides,
                                      double[][] q, double epsilon) throws Exception {
        Path dir = Files.createTempDirectory("ceem-selftest");
        Path scenario = dir.resolve("scenario.csv");
        Files.writeString(scenario, "task_id,arrival_s,duration_s,vcpus,ram_mb,u,u_hat\n" + String.join("\n", taskRows) + "\n");
        Path carbon = dir.resolve("carbon.csv");
        StringBuilder c = new StringBuilder("hour,zone,ci_obs,ci_hat_next,split,fallback\n");
        for (int h = 0; h < 48; h++) {
            c.append(h).append(",PL,600,600,test,0\n").append(h).append(",SE,20,20,test,0\n");
        }
        Files.writeString(carbon, c);
        Properties p = new Properties();
        String[] kv = {"algorithm", algorithm, "seed", "0", "interval_s", "300", "run_cap_s", "86400", "vm_mips", "1000",
                "vm_bw", "1000", "vm_size_mb", "100", "prior_u", "0.25", "deadline_factor", "1.25", "zones", "PL,SE",
                "host_types", "T", "host.T.cores", "4", "host.T.mips", "1000", "host.T.ram_mb", "8192", "host.T.p_idle", "100",
                "host.T.p_max", "200", "host.T.per_zone", "1", "host_bw", "1000000", "host_storage_mb", "1000000",
                "p_sleep", "0", "shuffle_hosts", "false", "dvfs_f", "1.0", "dvfs_v", "1.0", "u_min", "0.2", "u_max", "0.8",
                "cpu_ratio", "4", "ram_ratio", "1", "sla_delta", "0.05", "p_ref", "200", "ceem.alpha0", "0.4",
                "ceem.beta0", "0.4", "ceem.gamma0", "0.2", "ceem.lambda", "0.1", "ceem.adaptive", "true", "ceem.sigma_u", "0.142", "ceem.sigma_prior", "0.142",
                "rls.lr", "0.1", "rls.discount", "0.9", "rls.w_energy", "0.4", "rls.w_carbon", "0.4", "rls.w_risk", "0.2"};
        for (int i = 0; i < kv.length; i += 2) {
            p.setProperty(kv[i], kv[i + 1]);
        }
        p.setProperty("carbon_file", carbon.toString());
        overrides.forEach(p::setProperty);                 // a test may bring its own carbon_file
        return Simulation.run(new SimConfig(p), scenario, 0, q, epsilon, DecisionLog.disabled());
    }

    private static void check(boolean ok, String message) {
        if (!ok) {
            throw new IllegalStateException("selftest failed: " + message);
        }
    }
}
