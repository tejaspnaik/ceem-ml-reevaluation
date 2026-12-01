package org.ceemml.sim;

import java.io.BufferedReader;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

/**
 * One task of a scenario, run as one VM with one cloudlet (A-29). Times are seconds since the scenario window start;
 * utilisation series are indexed by 300 s windows counted from the window in which the VM started.
 */
public final class TaskSpec {
    public final int index;
    public final String id;
    public final double arrival;
    public final double duration;
    public final int vcpus;
    public final int ramMb;
    final double[] u;
    final double[] uHat;
    final double tail;
    public final double deadline;
    public final boolean flexible;

    public double start = -1;
    public boolean released;
    public double finish = Double.NaN;
    public int startWin = -1;
    public int migrations;
    public String zone = "";
    public boolean resident;        // may not leave the home country (A-84)
    public double netDelay;         // input-data transfer time when started outside the home zone (A-84)

    public TaskSpec(int index, String id, double arrival, double duration, int vcpus, int ramMb, double[] u,
                    double[] uHat, double deadlineFactor) {
        this(index, id, arrival, duration, vcpus, ramMb, u, uHat, deadlineFactor, false);
    }

    public TaskSpec(int index, String id, double arrival, double duration, int vcpus, int ramMb, double[] u,
                    double[] uHat, double deadlineFactor, boolean flexible) {
        this.index = index;
        this.id = id;
        this.arrival = arrival;
        this.duration = duration;
        this.vcpus = vcpus;
        this.ramMb = ramMb;
        this.u = u;
        this.uHat = uHat;
        this.tail = Arrays.stream(u).average().orElse(u[0]);
        this.deadline = arrival + deadlineFactor * duration;
        this.flexible = flexible;
    }

    /** CPU utilisation the task demands in its r-th window; the trace mean once the trace has ended. */
    public double demandAt(int r) {
        return r < u.length ? u[Math.max(r, 0)] : tail;
    }

    /** What a monitor has observed for window r: the previous window's value (D-04), or the prior if none. */
    public double measured(int r, double prior) {
        return r >= 1 ? demandAt(r - 1) : prior;
    }

    /** LSTM forecast for window r, computed from windows before r only (uHat[0] = prior). */
    public double forecast(int r) {
        return r < uHat.length ? uHat[Math.max(r, 0)] : tail;
    }

    /** Index of the task's window containing time t (0 = the window in which the VM started). */
    public int window(double t, double interval) {
        return (int) Math.floor((t + 1e-6) / interval) - startWin;
    }

    /** Planned work in MI over all vCPUs, so that an un-throttled, un-delayed task finishes at arrival + duration. */
    public double lengthMi(double vmMips, double interval) {
        int w0 = (int) Math.floor((arrival + 1e-6) / interval);
        double end = arrival + duration;
        double mi = 0;
        for (int k = 0; (w0 + k) * interval < end; k++) {
            double overlap = Math.min(end, (w0 + k + 1) * interval) - Math.max(arrival, (w0 + k) * interval);
            mi += Math.max(0, overlap) * demandAt(k) * vcpus * vmMips;
        }
        return mi;
    }

    public boolean finished() {
        return !Double.isNaN(finish);
    }

    public boolean violated() {
        return !finished() || finish > deadline + 1e-6;
    }

    /** Reads data/processed/scenarios/<id>.csv: task_id,arrival_s,duration_s,vcpus,ram_mb,u,u_hat[,flex]. */
    public static List<TaskSpec> load(Path file, double deadlineFactor) throws IOException {
        List<TaskSpec> out = new ArrayList<>();
        try (BufferedReader r = Files.newBufferedReader(file)) {
            String header = r.readLine();
            if (!header.startsWith("task_id,arrival_s,duration_s,vcpus,ram_mb,u,u_hat")) {
                throw new IOException("unexpected scenario header: " + header);
            }
            for (String line; (line = r.readLine()) != null; ) {
                String[] c = line.split(",");
                out.add(new TaskSpec(out.size(), c[0], Double.parseDouble(c[1]), Double.parseDouble(c[2]),
                        Integer.parseInt(c[3]), Integer.parseInt(c[4]), series(c[5]), series(c[6]), deadlineFactor,
                        c.length > 7 && c[7].equals("1")));
            }
        }
        return out;
    }

    private static double[] series(String s) {
        return Arrays.stream(s.split(";")).mapToDouble(Double::parseDouble).toArray();
    }
}
