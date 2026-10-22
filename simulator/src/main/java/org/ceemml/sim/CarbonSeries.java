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
 * accounting (A-08) and GBR forecasts of the next hour for decisions. Simulation time t maps to dataset hour
 * windowStartHour + floor(t / 3600).
 */
public final class CarbonSeries {
    private final Map<String, double[]> observed;
    private final Map<String, double[]> forecastNext;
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
        try (BufferedReader r = Files.newBufferedReader(csv)) {
            String header = r.readLine();
            if (!header.startsWith("hour,zone,ci_obs,ci_hat_next")) {
                throw new IOException("unexpected carbon header: " + header);
            }
            for (String line; (line = r.readLine()) != null; ) {
                String[] c = line.split(",");
                rows.computeIfAbsent(c[1], z -> new TreeMap<>())
                        .put(Integer.parseInt(c[0]), new double[]{Double.parseDouble(c[2]), Double.parseDouble(c[3])});
            }
        }
        Map<String, double[]> obs = new HashMap<>(), next = new HashMap<>();
        rows.forEach((zone, byHour) -> {
            if (byHour.firstKey() != 0 || byHour.lastKey() != byHour.size() - 1) {
                throw new IllegalStateException("carbon hours of zone " + zone + " are not contiguous from 0");
            }
            obs.put(zone, byHour.values().stream().mapToDouble(v -> v[0]).toArray());
            next.put(zone, byHour.values().stream().mapToDouble(v -> v[1]).toArray());
        });
        return new CarbonSeries(obs, next, windowStartHour);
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
