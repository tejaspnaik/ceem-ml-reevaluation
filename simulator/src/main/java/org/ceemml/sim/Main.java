package org.ceemml.sim;

import java.nio.file.Path;

/**
 * Entry point.
 * <pre>
 *   java -jar ceem-sim.jar run.properties   # mode=run (default) or mode=train_rls
 *   java -jar ceem-sim.jar --selftest       # hand-checkable 2-host scenario
 * </pre>
 */
public final class Main {
    private Main() {
    }

    public static void main(String[] args) throws Exception {
        if (args.length == 1 && args[0].equals("--selftest")) {
            System.out.println(SelfTest.run());
            return;
        }
        if (args.length != 1) {
            System.err.println("usage: java -jar ceem-sim.jar <run.properties> | --selftest");
            System.exit(2);
        }
        SimConfig cfg = SimConfig.load(Path.of(args[0]));
        if (cfg.str("mode", "run").equals("train_rls")) {
            Simulation.trainRls(cfg);
        } else {
            Simulation.runAndWrite(cfg);
        }
    }
}
