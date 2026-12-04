package org.ceemml.sim;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.List;
import java.util.Map;

import org.cloudbus.cloudsim.Pe;
import org.junit.jupiter.api.Test;

/** Phase 5-7/11 checks with hand-computed expectations (see SelfTest for the 2-host scenario). */
class SimulatorTest {
    private static final Map<String, String> TWO_LEVEL = Map.of("dvfs_f", "1.0,0.5", "dvfs_v", "1.0,0.8");

    private static Map<String, Object> summary(String alg, List<String> rows, Map<String, String> overrides) throws Exception {
        return SelfTest.simulate(alg, rows, overrides).dc().summary();
    }

    /** PL/SE carbon file with perfect 1..3 h forecasts: hour 0 both zones at `first`, later hours PL 600, SE 20. */
    private static String carbonFile(double first, double forecastScale) throws Exception {
        java.nio.file.Path f = java.nio.file.Files.createTempFile("ceem-carbon", ".csv");
        StringBuilder b = new StringBuilder("hour,zone,ci_obs,ci_hat_next,split,fallback,ci_hat_h1,ci_hat_h2,ci_hat_h3\n");
        for (int h = 0; h < 48; h++) {
            for (String z : List.of("PL", "SE")) {
                double[] v = new double[4];
                for (int k = 0; k < 4; k++) {
                    v[k] = h + k == 0 ? first : z.equals("PL") ? 600 : 20;
                }
                double s = forecastScale;
                b.append(String.format(java.util.Locale.ROOT, "%d,%s,%s,%s,test,0,%s,%s,%s%n", h, z, v[0], v[1] * s,
                        v[1] * s, v[2] * s, v[3] * s));
            }
        }
        java.nio.file.Files.writeString(f, b);
        return f.toString();
    }

    @Test
    void temporalShiftDefersOnlyFlexibleTasksToACleanerHour() throws Exception {
        String carbon = carbonFile(500, 1);
        Map<String, String> on = Map.of("carbon_file", carbon, "ceem.temporal_shift", "true", "deadline_factor", "8");
        // deadline 8 x 600 = 4800 s, latest start 4200 s: the 3600 s boundary (SE at 20) beats now (500)
        Simulation.Result flex = SelfTest.simulate("CEEM_ML", List.of("t0,0,600,2,2048,0.5;0.5,0.25;0.5,1"), on);
        TaskSpec t = flex.dc().tasks().get(0);
        assertEquals(3600.0, t.start, 1e-6);
        assertFalse(t.violated());
        assertEquals(1, flex.dc().summary().get("tasks_deferred"));
        assertEquals(SelfTest.ENERGY_KWH * 20 / 1000, (double) flex.dc().summary().get("carbon_kg"), 1e-12);
        for (Map<String, String> ov : List.of(on, Map.of("carbon_file", carbon, "deadline_factor", "8"))) {
            String flag = ov == on ? "0" : "1";                // latency-sensitive task, or shifting switched off
            Simulation.Result r = SelfTest.simulate("CEEM_ML", List.of("t0,0,600,2,2048,0.5;0.5,0.25;0.5," + flag), ov);
            assertEquals(0.0, r.dc().tasks().get(0).start, 1e-6);
        }
        Map<String, String> tight = Map.of("carbon_file", carbon, "ceem.temporal_shift", "true");   // latest start 150 s
        assertEquals(0.0, SelfTest.simulate("CEEM_ML", List.of("t0,0,600,2,2048,0.5;0.5,0.25;0.5,1"), tight)
                .dc().tasks().get(0).start, 1e-6);
    }

    @Test
    void emissionsFollowObservedIntensityNotForecasts() throws Exception {
        List<String> rows = List.of("t0,0,600,2,2048,0.5;0.5,0.25;0.5");      // SVC ignores carbon: same decisions
        double base = (double) summary("SVC", rows, Map.of("carbon_file", carbonFile(500, 1))).get("carbon_kg");
        double badForecast = (double) summary("SVC", rows, Map.of("carbon_file", carbonFile(500, 3))).get("carbon_kg");
        double otherActual = (double) summary("SVC", rows, Map.of("carbon_file", carbonFile(250, 1))).get("carbon_kg");
        assertEquals(SelfTest.ENERGY_KWH * 500 / 1000, base, 1e-12);
        assertEquals(base, badForecast, 0.0);
        assertEquals(base / 2, otherActual, 1e-12);
    }

    @Test
    void npaKeepsHostsOnAndDvfsOnlyThrottlesThem() throws Exception {
        List<String> rows = List.of("t0,0,600,2,2048,0.25;0.25,0.25;0.25");
        Map<String, Object> npa = summary("NPA", rows, TWO_LEVEL);
        Map<String, Object> dvfs = summary("DVFS_ONLY", rows, TWO_LEVEL);
        // accounted until the deadline 750 s; the second host idles at 100 W throughout
        assertEquals((112.5 * 600 + 100 * 150 + 100 * 750) / 3.6e6, (double) npa.get("energy_kwh"), 1e-9);
        assertEquals((108.0 * 600 + 100 * 150 + 100 * 750) / 3.6e6, (double) dvfs.get("energy_kwh"), 1e-9);
        assertEquals(0.5, (double) dvfs.get("mean_freq_ratio_active"), 1e-9);
        assertEquals(0, dvfs.get("sla_violations"));
    }

    @Test
    void conformalRiskIsTheShareOfCalibrationResidualsAboveTheSlack() {
        double[] r = {0.1, 0.2, 0.2, 0.3};
        assertEquals(1.0, org.ceemml.sim.policy.CeemMlPolicy.exceedance(r, 0.0), 1e-12);
        assertEquals(0.75, org.ceemml.sim.policy.CeemMlPolicy.exceedance(r, 0.15), 1e-12);
        assertEquals(0.25, org.ceemml.sim.policy.CeemMlPolicy.exceedance(r, 0.2), 1e-12);   // ties count as not above
        assertEquals(0.0, org.ceemml.sim.policy.CeemMlPolicy.exceedance(r, 0.3), 1e-12);
    }

    @Test
    void residualFileHasOneSortedColumnPerForecastBin() throws Exception {
        java.nio.file.Path f = java.nio.file.Files.createTempFile("res", ".csv");
        java.nio.file.Files.writeString(f, "q,prior,0.5,inf\n0,0.3,-0.1,0.2\n1,0.1,0.4,-0.5\n");
        double[][] r = org.ceemml.sim.policy.CeemMlPolicyAccess.loadResiduals(f);
        assertEquals(0.5, r[0][0], 0);
        assertEquals(Double.POSITIVE_INFINITY, r[0][1], 0);
        assertEquals(0.1, r[1][0], 0);                                   // prior, sorted
        assertEquals(-0.5, r[3][0], 0);                                  // forecasts >= 0.5, sorted
    }

    @Test
    void lrMmtExtrapolatesTheHostTrend() {
        double[] rising = new double[10];
        for (int k = 0; k < 10; k++) {
            rising[k] = 1.0 - 0.05 * (k + 1);                           // 0.95 one window ago ... 0.5 ten windows ago
        }
        // a straight line is fitted exactly whatever the weights: x = 11 is the window after the 10 observed ones
        assertEquals(1.0, org.ceemml.sim.policy.LrMmtPolicyAccess.predict(rising, 11), 1e-9);
        double[] jump = {0.9, 0.3, 0.3, 0.3, 0.3, 0.3, 0.3, 0.3, 0.3, 0.3};     // only the latest value is high
        // CloudSim 5.0 applies its tricube weights only if >= 40 % of them are <= 0, never the case: the fit is plain OLS
        assertEquals(0.54, org.ceemml.sim.policy.LrMmtPolicyAccess.predict(jump, 11), 1e-9);
        rising[9] = 0;                                                  // history cut short: fall back to the threshold
        assertEquals(null, org.ceemml.sim.policy.LrMmtPolicyAccess.predict(rising, 11));
    }

    @Test
    void greedyMinCiUsesTheCleanestZone() throws Exception {
        List<String> rows = List.of("a,0,600,1,6144,0.3;0.3,0.3;0.3", "b,1,600,1,6144,0.3;0.3,0.3;0.3");
        Simulation.Result r = SelfTest.simulate("GREEDY_MIN_CI", rows, Map.of());
        assertEquals("SE", r.dc().tasks().get(0).zone);
        assertEquals("PL", r.dc().tasks().get(1).zone);                   // SE is full: next cleanest
    }

    @Test
    void interZoneCostsChargeRemoteStartsAndResidencyKeepsTasksHome() throws Exception {
        List<String> rows = List.of("t0,0,600,2,2048,0.5;0.5,0.25;0.5");
        String carbon = carbonFile(500, 1);                    // hour 0: PL and SE both 500; forecasts: SE cleaner
        Simulation.Result free = SelfTest.simulate("GREEDY_MIN_CI", rows, Map.of("carbon_file", carbon));
        Map<String, String> net = Map.of("carbon_file", carbon, "net.home_zone", "PL", "net.data_gb", "1",
                "net.kwh_per_gb", "0.02", "net.wan_mbps", "100");
        Simulation.Result r = SelfTest.simulate("GREEDY_MIN_CI", rows, net);
        TaskSpec t = r.dc().tasks().get(0);
        assertEquals("SE", t.zone);
        assertEquals(1, r.dc().summary().get("remote_starts"));
        assertEquals(0.02, (double) r.dc().summary().get("net_energy_kwh"), 1e-12);
        assertEquals(0.02 * 500 / 1000, (double) r.dc().summary().get("net_carbon_kg"), 1e-12);
        assertEquals(free.dc().tasks().get(0).finish + 80, t.finish, 1e-6);     // 1 GB at 100 Mbit/s
        assertEquals((double) free.dc().summary().get("energy_kwh") + 0.02, (double) r.dc().summary().get("energy_kwh"), 1e-12);
        Map<String, String> resident = new java.util.HashMap<>(net);
        resident.putAll(Map.of("net.foreign_zones", "SE", "net.resident_share", "1"));
        Simulation.Result home = SelfTest.simulate("GREEDY_MIN_CI", rows, resident);
        assertEquals("PL", home.dc().tasks().get(0).zone);
        assertEquals(0, home.dc().summary().get("remote_starts"));
    }

    @Test
    void greedyDvfsKeepsTheGreedyPlacementAndOnlyAddsTheGovernor() throws Exception {
        List<String> rows = List.of("t0,0,600,2,2048,0.25;0.25,0.25;0.25");
        Simulation.Result plain = SelfTest.simulate("GREEDY_MIN_CI", rows, TWO_LEVEL);
        Simulation.Result dvfs = SelfTest.simulate("GREEDY_DVFS", rows, TWO_LEVEL);
        assertEquals("SE", plain.dc().tasks().get(0).zone);
        assertEquals("SE", dvfs.dc().tasks().get(0).zone);
        assertEquals(1.0, (double) plain.dc().summary().get("mean_freq_ratio_active"), 1e-9);
        assertEquals(0.5, (double) dvfs.dc().summary().get("mean_freq_ratio_active"), 1e-9);
        assertTrue((double) dvfs.dc().summary().get("energy_kwh") < (double) plain.dc().summary().get("energy_kwh"));
        assertEquals(0, dvfs.dc().summary().get("sla_violations"));
    }

    private static Map<String, String> caps(String energyWeight, String slackShare, Map<String, String> more) {
        Map<String, String> m = new java.util.HashMap<>(more);
        m.putAll(Map.of("prior_duration_s", "900", "caps.energy_weight", energyWeight, "caps.slack_share", slackShare));
        return m;
    }

    @Test
    void capsMovesAJobOnlyWhenThatPays() throws Exception {
        // prior 900 s: (100 W * 2048 / 8192 + 100 W * 500 / 4000) * 0.25 h = 9.375 Wh -> 5.625 g in PL, 0.1875 g in SE;
        // sending x GB at 0.02 kWh/GB costs 0.02 * (600 + 20) / 2 = 6.2 g per GB, so moving pays below 0.877 GB;
        // with an energy weight of 0.5 the network electricity costs 0.5 * 600 g/kWh more: 12.2 g per GB, below 0.446 GB
        List<String> rows = List.of("t0,0,600,2,2048,0.5;0.5,0.25;0.5");
        for (String[] c : new String[][]{{"0", "0.85", "SE"}, {"0", "0.9", "PL"}, {"0.5", "0.42", "SE"}, {"0.5", "0.47", "PL"}}) {
            Map<String, String> net = Map.of("net.home_zone", "PL", "net.data_gb", c[1], "net.kwh_per_gb", "0.02");
            assertEquals(c[2], SelfTest.simulate("CAPS", rows, caps(c[0], "0", net)).dc().tasks().get(0).zone, c[0] + ", " + c[1] + " GB");
            assertEquals("SE", SelfTest.simulate("GREEDY_MIN_CI", rows, net).dc().tasks().get(0).zone);    // ignores the transfer
        }
        assertEquals("SE", SelfTest.simulate("CAPS", rows, caps("0.5", "0", Map.of())).dc().tasks().get(0).zone);
    }

    @Test
    void capsNeedsNoForecastAndItsGovernorFollowsTheCurrentLoad() throws Exception {
        // load jumps from 10 % to 90 % at t = 300: a governor that looks back throttles the second window, CAPS does not
        List<String> rows = List.of("t0,0,600,2,2048,0.1;0.9,0.1;0.9");
        Map<String, String> ov = caps("0", "0", TWO_LEVEL);
        Simulation.Result r = SelfTest.simulate("CAPS", rows, ov);
        assertEquals(600.0, r.dc().tasks().get(0).finish, 0.2);
        assertEquals(0.75, (double) r.dc().summary().get("mean_freq_ratio_active"), 1e-3);     // half speed, then full
        assertTrue(SelfTest.simulate("GREEDY_DVFS", rows, ov).dc().tasks().get(0).finish > 700);
        java.nio.file.Path f = java.nio.file.Files.createTempFile("ceem-carbon", ".csv");      // forecasts say PL, readings SE
        StringBuilder b = new StringBuilder("hour,zone,ci_obs,ci_hat_next\n");
        for (int h = 0; h < 48; h++) {
            b.append(h).append(",PL,600,20\n").append(h).append(",SE,20,600\n");
        }
        java.nio.file.Files.writeString(f, b);
        ov.put("carbon_file", f.toString());
        assertEquals("SE", SelfTest.simulate("CAPS", rows, ov).dc().tasks().get(0).zone);
        assertEquals("PL", SelfTest.simulate("GREEDY_DVFS", rows, ov).dc().tasks().get(0).zone);
    }

    @Test
    void capsEmptiesAHostThatIsBusyButHasFreeMemory() throws Exception {
        // t0 and t1 fill one host, t2 wakes another; once t0 has ended, t1 and t2 (25 % CPU each) fit on one host
        List<String> rows = List.of("t0,0,250,2,4096,0.5,0.25", "t1,1,1500,2,4096,0.5;0.5;0.5;0.5;0.5;0.5,0.25;0.5;0.5;0.5;0.5;0.5",
                "t2,2,1500,2,4096,0.5;0.5;0.5;0.5;0.5;0.5,0.25;0.5;0.5;0.5;0.5;0.5");
        Map<String, String> ov = caps("0", "0", Map.of("host.T.per_zone", "2"));
        Map<String, Object> greedy = summary("GREEDY_DVFS", rows, ov);
        Map<String, Object> caps = summary("CAPS", rows, ov);
        assertEquals(0, greedy.get("migrations"));                       // 25 % is above U_min
        assertEquals(1, caps.get("migrations"));
        assertEquals(0, caps.get("sla_violations"));
        // 100 W idle saved for the 1200 s left, less the 4096 MB / 62.5 MB/s = 65.5 s of the move itself
        assertEquals((1200 - 65.5) * 100 / 3.6e6, (double) greedy.get("energy_kwh") - (double) caps.get("energy_kwh"), 5e-4);
    }

    @Test
    void capsSlowsAJobOnlyWithinItsEarnedSlack() throws Exception {
        // half speed loses (0.6 - 0.5) x 300 = 30 s of work; earned by then: 0.5 x 25 % of the 0.3 x 1200 = 360 s done = 45 s
        List<String> rows = List.of("t0,0,1500,2,2048,0.3;0.3;0.3;0.3;0.6,0.25;0.3;0.3;0.3;0.6");
        for (String share : List.of("0.5", "0.3")) {                     // 0.3 earns only 27 s
            Simulation.Result r = SelfTest.simulate("CAPS", rows, caps("0", share, TWO_LEVEL));
            TaskSpec t = r.dc().tasks().get(0);
            assertFalse(t.violated());
            assertEquals(share.equals("0.5") ? 1500 + 30 / 0.36 : 1500, t.finish, 1.0);     // caught up at the mean load 0.36
        }
    }

    @Test
    void selfTestEnergyAndCarbonUnits() throws Exception {
        assertTrue(SelfTest.run().startsWith("selftest OK"));
    }

    @Test
    void sleepPowerIsAccountedUntilTheLatestDeadline() throws Exception {
        // deadline 1.25 x 600 = 750 s. PL host: 125 W for 600 s + 10 W asleep for 150 s; SE host: 10 W asleep for 750 s
        Map<String, Object> s = summary("SVC", List.of("t0,0,600,2,2048,0.5;0.5,0.25;0.5"), Map.of("p_sleep", "10"));
        assertEquals((125.0 * 600 + 10 * 150 + 10 * 750) / 3.6e6, (double) s.get("energy_kwh"), 1e-12);
        assertEquals(((125.0 * 600 + 10 * 150) * 600 + 10 * 750 * 20) / 3.6e6 / 1e3, (double) s.get("carbon_kg"), 1e-12);
        assertEquals(600.0, (double) s.get("makespan_s"), 0.2);                // makespan is not stretched
    }

    @Test
    void dvfsPowerLevelsAndStateTransitions() {
        DvfsPowerHost h = DvfsPowerHost.create(0, "T", "PL", 4, 1000, 8192, 1_000_000, 1_000_000, 100, 200, 5,
                new double[]{1.0, 0.5}, new double[]{1.0, 0.8});
        assertEquals(125.0, h.powerAt(1000, 0), 1e-9);                 // 100 + 100 * 0.25
        assertEquals(116.0, h.powerAt(1000, 1), 1e-9);                 // 100 + 100 * 0.8^2 * 0.25
        assertEquals(132.0, h.powerAt(3000, 1), 1e-9);                 // capped at f = 0.5 of nominal capacity
        assertEquals(1, h.lowestLevelFor(1000, 0.25, 0.8));
        assertEquals(0, h.lowestLevelFor(1700, 0.25, 0.8));            // 1700 > 0.8 * 4000 * 0.5
        assertEquals(0, h.lowestLevelFor(1000, 0.5, 0.8));             // a busy vCPU would be throttled
        assertTrue(h.isSleeping());
        assertEquals(5.0, h.powerW(), 1e-9);                           // sleeping, no VMs
        h.wake();
        assertEquals(100.0, h.powerW(), 1e-9);                         // on, no VMs: idle
        assertEquals(1, h.wakeups);
        h.setLevel(1);
        assertEquals(2000.0, h.getTotalMips(), 1e-9);
        for (Pe pe : h.getPeList()) {
            assertEquals(500.0, pe.getMips(), 1e-9);
        }
        h.sleep();
        assertEquals(0, h.level());                                     // P-state reset on sleep
        assertEquals(4000.0, h.getTotalMips(), 1e-9);
    }

    @Test
    void carbonIntegralUsesEachHoursIntensity() {
        CarbonSeries c = new CarbonSeries(Map.of("Z", new double[]{100, 200, 300}), Map.of("Z", new double[]{110, 210, 310}), 0);
        assertEquals(100 * 600 + 200 * 600, c.integral("Z", 3000, 4200), 1e-6);
        assertEquals(210, c.forecastNext("Z", 3600), 1e-9);
        assertEquals(300, c.observed("Z", 1e6), 1e-9);                 // clamped to the last hour
        CarbonSeries shifted = new CarbonSeries(Map.of("Z", new double[]{100, 200, 300}), Map.of("Z", new double[]{0, 0, 0}), 1);
        assertEquals(200 * 3600, shifted.integral("Z", 0, 3600), 1e-6); // window starting at dataset hour 1
        assertEquals(150, shifted.meanObservedLast24h(List.of("Z"), 3599), 1e-9);   // hours 0..1 only (no future)
    }

    @Test
    void taskLengthAndInformationAccess() {
        TaskSpec t = new TaskSpec(0, "t", 100, 400, 2, 2048, new double[]{0.5, 1.0}, new double[]{0.3, 0.6}, 1.25);
        assertEquals((0.5 * 200 + 1.0 * 200) * 2 * 1000, t.lengthMi(1000, 300), 1e-6);
        assertEquals(100 + 1.25 * 400, t.deadline, 1e-9);
        assertEquals(0.3, t.measured(0, 0.3), 1e-9);                    // nothing observed yet -> prior
        assertEquals(0.5, t.measured(1, 0.3), 1e-9);                    // previous window, never the current one
        assertEquals(0.6, t.forecast(1), 1e-9);
        assertEquals(0.75, t.demandAt(7), 1e-9);                        // trace mean after the trace ends
    }

    @Test
    void dvfsLowersEnergyWithoutMissingDeadlines() throws Exception {
        List<String> rows = List.of("t0,0,600,2,2048,0.25;0.25,0.25;0.25");
        Map<String, Object> ceem = summary("CEEM_ML", rows, TWO_LEVEL);
        Map<String, Object> eah = summary("EAH", rows, TWO_LEVEL);
        assertEquals(108.0 * 600 / 3.6e6, (double) ceem.get("energy_kwh"), 1e-9);   // 100 + 100 * 0.64 * 0.125
        assertEquals(112.5 * 600 / 3.6e6, (double) eah.get("energy_kwh"), 1e-9);    // full frequency
        assertEquals(0.5, (double) ceem.get("mean_freq_ratio_active"), 1e-9);
        assertEquals(0, ceem.get("sla_violations"));
        assertEquals(600.0, (double) ceem.get("makespan_s"), 0.2);
    }

    @Test
    void capacityIsRespectedAndLateTasksViolateSla() throws Exception {
        Map<String, String> oneHost = Map.of("zones", "PL", "host.T.ram_mb", "4096");
        List<String> rows = List.of("t0,0,600,1,4096,0.5;0.5,0.5;0.5", "t1,10,300,1,4096,0.5,0.5");
        for (String alg : List.of("SVC", "EAH", "CEEM_ML")) {
            Simulation.Result r = SelfTest.simulate(alg, rows, oneHost);
            Map<String, Object> s = r.dc().summary();
            TaskSpec t1 = r.dc().tasks().get(1);
            assertEquals(600.0, t1.start, 1e-6, alg);                     // waits for the RAM of t0
            assertEquals(900.0, t1.finish, 0.2, alg);
            assertTrue(t1.violated(), alg);                               // deadline 10 + 1.25 * 300 = 385
            assertEquals(0.5, (double) s.get("sla_violation_rate"), 1e-12, alg);
            assertEquals(295.0, (double) s.get("mean_queue_delay_s"), 1e-6, alg);
        }
    }

    @Test
    void carbonAwarePlacementFallsBackWhenCleanHostIsFull() throws Exception {
        List<String> rows = List.of("a,0,600,1,6144,0.3;0.3,0.3;0.3", "b,1,600,1,6144,0.3;0.3,0.3;0.3");
        Simulation.Result r = SelfTest.simulate("CEEM_ML", rows, Map.of());
        assertEquals("SE", r.dc().tasks().get(0).zone);
        assertEquals("PL", r.dc().tasks().get(1).zone);                   // SE has only 2 GB left
        Simulation.Result first = SelfTest.simulate("EAH", rows, Map.of());
        assertEquals("PL", first.dc().tasks().get(0).zone);               // carbon-agnostic: first equivalent host
    }

    @Test
    void eahMigratesFromUnderloadedHostAndAccountsIt() throws Exception {
        Map<String, String> vcpuBound = Map.of("cpu_ratio", "1");
        List<String> rows = List.of("t0,0,200,3,2048,0.1,0.1", "t1,10,3000,3,2048,0.1;0.1,0.1;0.1",
                "t2,20,3000,1,2048,0.1;0.1,0.1;0.1");
        Simulation.Result eah = SelfTest.simulate("EAH", rows, vcpuBound);
        Simulation.Result svc = SelfTest.simulate("SVC", rows, vcpuBound);
        Map<String, Object> e = eah.dc().summary();
        Map<String, Object> s = svc.dc().summary();
        assertEquals(1, e.get("migrations"));
        assertEquals(1, eah.dc().tasks().get(2).migrations);
        assertEquals(2048 / 62.5, (double) e.get("migration_time_s"), 1e-9);   // RAM / (1 Gbit/s / 2)
        assertEquals(0, s.get("migrations"));
        assertTrue((double) e.get("energy_kwh") < (double) s.get("energy_kwh"));
        assertEquals(0, e.get("sla_violations"));
    }

    @Test
    void vmMigratingBackToItsFormerHostLeavesNoStaleMigrationState() throws Exception {
        // x: host0 -> host1 at t=300 (host0 underloaded after a ends), host1 -> host0 at t=900 (host1 underloaded
        // after b ends while c keeps host0 on). CloudSim alone would leave x marked "migrating out" on host1.
        List<String> rows = List.of("a,0,250,3,2048,0.1,0.1", "x,5,2400,1,2048,0.1,0.1", "b,10,890,3,2048,0.1,0.1",
                "c,600,1800,3,2048,0.1,0.1");
        Simulation.Result r = SelfTest.simulate("EAH", rows, Map.of("cpu_ratio", "1"));
        assertEquals(2, r.dc().summary().get("migrations"));
        assertEquals(2, r.dc().tasks().get(1).migrations);
        for (DvfsPowerHost h : r.dc().hosts()) {
            assertTrue(h.getVmScheduler().getVmsMigratingOut().isEmpty(), "stale migrating-out on host " + h.getId());
        }
    }

    @Test
    void rlsFollowsItsQTableAndLearns() throws Exception {
        List<String> rows = List.of("t0,0,600,2,2048,0.5;0.5,0.25;0.5");
        double[][] clean = new double[12][4];
        double[][] pabfd = new double[12][4];
        for (int s = 0; s < 12; s++) {
            clean[s][1] = 1;
            pabfd[s][0] = 1;
        }
        Simulation.Result rc = SelfTest.simulate("RLS", rows, Map.of(), clean, 0);
        Simulation.Result rp = SelfTest.simulate("RLS", rows, Map.of(), pabfd, 0);
        assertEquals("SE", rc.dc().tasks().get(0).zone);                  // CLEAN action
        assertEquals("PL", rp.dc().tasks().get(0).zone);                  // PABFD: first equivalent host
        // the only decision: empty cluster (load bucket 0), 2-vCPU VM (+2), arrival (+0) -> state 2, terminal update
        assertNotEquals(1.0, clean[2][1]);
        assertFalse(Double.isNaN(clean[2][1]));
        assertEquals(0.0, clean[2][0], 0.0);                              // untaken actions unchanged
    }
}
