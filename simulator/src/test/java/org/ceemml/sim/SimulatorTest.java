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
