package org.ceemml.sim.policy;

import java.io.IOException;
import java.io.PrintWriter;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Locale;

/** Human-readable record of why each scheduling decision was made (enabled per run with decision_log=true). */
public final class DecisionLog implements AutoCloseable {
    private final PrintWriter out;

    private DecisionLog(PrintWriter out) {
        this.out = out;
    }

    public static DecisionLog to(Path file) throws IOException {
        return new DecisionLog(new PrintWriter(Files.newBufferedWriter(file)));
    }

    public static DecisionLog disabled() {
        return new DecisionLog(null);
    }

    public boolean on() {
        return out != null;
    }

    public void log(double t, String format, Object... args) {
        if (out != null) {
            out.printf(Locale.ROOT, "t=%8.1f  " + format + "%n", prepend(t, args));
        }
    }

    private static Object[] prepend(double t, Object[] args) {
        Object[] all = new Object[args.length + 1];
        all[0] = t;
        System.arraycopy(args, 0, all, 1, args.length);
        return all;
    }

    @Override
    public void close() {
        if (out != null) {
            out.close();
        }
    }
}
