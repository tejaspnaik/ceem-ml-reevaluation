package org.ceemml.sim;

import java.io.BufferedReader;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;

/**
 * Hourly carbon intensity per zone (gCO2eq/kWh) from data/predictions/carbon_forecasts.csv: observed values for
 * accounting (A-08) and GBR forecasts for decisions: of the next hour, and (if the file has ci_hat_h1..ci_hat_hH
 * columns) of each hour up to H ahead. Simulation time t maps to dataset hour windowStartHour + floor(t / 3600).
 */
public final class CarbonSeries {
    private final Map<String, double[]> observed;
    private final Map<String, double[]> forecastNext;
    private final Map<String, double[][]> ahead = new HashMap<>();   // zone -> [k-1][hour]: forecast of hour+k made at hour
    private final int startHour;
    private final int hours;

    public CarbonSeries(Map<String, double[]> observed, Map<String, double[]> forecastNext, int startHour) {
        this.observed = observed;
        this.forecastNext = forecastNext;
        this.startHour = startHour;
        this.hours = observed.values().iterator().next().length;
    }

    public static CarbonSeries load(Path csv, int windowStartHour) throws IOException {
        Map<String, TreeMap<Integer, double[]>> rows = new HashMap<>();
        List<Integer> aheadCols = new java.util.ArrayList<>();
        try (BufferedReader r = Files.newBufferedReader(csv)) {
            String header = r.readLine();
            if (!header.startsWith("hour,zone,ci_obs,ci_hat_next")) {
                throw new IOException("unexpected carbon header: " + header);
            }
            String[] h = header.split(",");
            for (int k = 1; List.of(h).contains("ci_hat_h" + k); k++) {
                aheadCols.add(List.of(h).indexOf("ci_hat_h" + k));
            }
            for (String line; (line = r.readLine()) != null; ) {
                String[] c = line.split(",");
                double[] v = new double[2 + aheadCols.size()];
                v[0] = Double.parseDouble(c[2]);
                v[1] = Double.parseDouble(c[3]);
                for (int k = 0; k < aheadCols.size(); k++) {
                    v[2 + k] = Double.parseDouble(c[aheadCols.get(k)]);
                }
                rows.computeIfAbsent(c[1], z -> new TreeMap<>()).put(Integer.parseInt(c[0]), v);
            }
        }
        Map<String, double[]> obs = new HashMap<>(), next = new HashMap<>();
        Map<String, double[][]> ahead = new HashMap<>();
        rows.forEach((zone, byHour) -> {
            if (byHour.firstKey() != 0 || byHour.lastKey() != byHour.size() - 1) {
                throw new IllegalStateException("carbon hours of zone " + zone + " are not contiguous from 0");
            }
            obs.put(zone, byHour.values().stream().mapToDouble(v -> v[0]).toArray());
            next.put(zone, byHour.values().stream().mapToDouble(v -> v[1]).toArray());
            double[][] a = new double[aheadCols.size()][];
            for (int k = 0; k < a.length; k++) {
                int col = 2 + k;
                a[k] = byHour.values().stream().mapToDouble(v -> v[col]).toArray();
            }
            ahead.put(zone, a);
        });
        CarbonSeries cs = new CarbonSeries(obs, next, windowStartHour);
        cs.ahead.putAll(ahead);
        return cs;
    }

    /** Longest forecast horizon available (hours); 0 if the file has only ci_hat_next. */
    public int horizon() {
        return ahead.isEmpty() ? 0 : ahead.values().iterator().next().length;
    }

    /**
     * Intensity of the hour containing time `target` as known at time `now`: observed for the current hour (A-08),
     * the k-hour-ahead forecast issued at now's hour otherwise; beyond the horizon the longest forecast is used.
     */
    public double forecastAt(String zone, double now, double target) {
        int k = hour(target) - hour(now);
        if (k <= 0) {
            return observed(zone, now);
        }
        double[][] a = ahead.get(zone);
        if (a == null || a.length == 0) {
            return forecastNext(zone, now);
        }
        return a[Math.min(k, a.length) - 1][hour(now)];
    }

    /** Dataset hour of simulation time t, clamped to the available data. */
    public int hour(double t) {
        return Math.min(hours - 1, Math.max(0, startHour + (int) Math.floor((t + 1e-9) / 3600.0)));
    }

    public double observed(String zone, double t) {
        return series(observed, zone)[hour(t)];
    }

    /** GBR forecast of the next hour's intensity, issued at the hour containing t (uses data up to that hour). */
    public double forecastNext(String zone, double t) {
        return series(forecastNext, zone)[hour(t)];
    }

    /** Integral of the observed intensity over [t0, t1], in (gCO2/kWh)·s, split exactly at hour boundaries. */
    public double integral(String zone, double t0, double t1) {
        double[] s = series(observed, zone);
        double sum = 0;
        for (double a = t0; a < t1 - 1e-12; ) {
            double b = Math.min(t1, (Math.floor((a + 1e-9) / 3600.0) + 1) * 3600.0);
            sum += s[hour(a)] * (b - a);
            a = b;
        }
        return sum;
    }

    /** Mean observed intensity over zones and the 24 hours ending with the current hour (past data only). */
    public double meanObservedLast24h(List<String> zones, double t) {
        int h = hour(t);
        double sum = 0;
        int n = 0;
        for (String z : zones) {
            double[] s = series(observed, z);
            for (int k = Math.max(0, h - 23); k <= h; k++) {
                sum += s[k];
                n++;
            }
        }
        return sum / n;
    }

    private static double[] series(Map<String, double[]> m, String zone) {
        double[] s = m.get(zone);
        if (s == null) {
            throw new IllegalArgumentException("no carbon data for zone " + zone);
        }
        return s;
    }
}
