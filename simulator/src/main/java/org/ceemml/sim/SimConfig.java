package org.ceemml.sim;

import java.io.IOException;
import java.io.Reader;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Arrays;
import java.util.Properties;

/** Flat run configuration; experiments/run_experiments.py writes one properties file per simulation run. */
public final class SimConfig {
    private final Properties p;

    public SimConfig(Properties p) {
        this.p = p;
    }

    public static SimConfig load(Path file) throws IOException {
        Properties p = new Properties();
        try (Reader r = Files.newBufferedReader(file)) {
            p.load(r);
        }
        return new SimConfig(p);
    }

    public String str(String key) {
        String v = p.getProperty(key);
        if (v == null) {
            throw new IllegalArgumentException("missing run property: " + key);
        }
        return v.trim();
    }

    public String str(String key, String def) {
        String v = p.getProperty(key);
        return v == null ? def : v.trim();
    }

    public double dbl(String key) {
        return Double.parseDouble(str(key));
    }

    public double dbl(String key, double def) {
        return p.containsKey(key) ? dbl(key) : def;
    }

    public int integer(String key) {
        return Integer.parseInt(str(key));
    }

    public boolean bool(String key, boolean def) {
        return p.containsKey(key) ? Boolean.parseBoolean(str(key)) : def;
    }

    public double[] dbls(String key) {
        return Arrays.stream(str(key).split(",")).mapToDouble(s -> Double.parseDouble(s.trim())).toArray();
    }

    public String[] strs(String key) {
        return Arrays.stream(str(key).split(",")).map(String::trim).toArray(String[]::new);
    }

    public SimConfig with(String key, String value) {
        Properties q = new Properties();
        q.putAll(p);
        q.setProperty(key, value);
        return new SimConfig(q);
    }
}
