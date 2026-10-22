package org.ceemml.sim.policy;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Locale;
import java.util.Random;
import java.util.Set;

import org.ceemml.sim.DvfsPowerHost;
import org.ceemml.sim.SimConfig;
import org.cloudbus.cloudsim.Vm;

/**
 * RLS — Reinforcement-Learning Scheduling (A-62): tabular Q-learning with an epsilon-greedy policy choosing, for
 * every placement (arrival or migration), one of four host-selection heuristics. Migration triggers are EAH's.
 * State: cluster load bucket {&lt;0.3, 0.3-0.6, &ge;0.6} x VM size {1 vCPU, &ge;2} x decision {arrival, migration}.
 * Reward: -(w_E dE + w_C dCO2 + w_S dRisk) from measured utilisation and the observed current carbon intensity —
 * the same terms CEEM-ML optimises, so the comparison is about learned vs. predictive/objective-driven choice.
 */
public final class RlsPolicy extends EahPolicy {
    public static final int STATES = 12;
    public static final int ACTIONS = 4;
    static final String[] ACTION_NAMES = {"PABFD", "CLEAN", "SPREAD", "PACK"};

    private final double[][] q;
    private final double lr;
    private final double discount;
    private final double epsilon;
    private final double wE;
    private final double wC;
    private final double wS;
    private final Random rng;
    private int prevS = -1;
    private int prevA = -1;
    private double prevR;
    private double rewardSum;
    private int decisions;
    public final int[] actionCounts = new int[ACTIONS];

    public RlsPolicy(List<DvfsPowerHost> hosts, SimConfig cfg, DecisionLog log, double[][] q, double epsilon, long seed) {
        super(hosts, cfg, log);
        this.q = q;
        this.lr = cfg.dbl("rls.lr");
        this.discount = cfg.dbl("rls.discount");
        this.epsilon = epsilon;
        this.wE = cfg.dbl("rls.w_energy");
        this.wC = cfg.dbl("rls.w_carbon");
        this.wS = cfg.dbl("rls.w_risk");
        this.rng = new Random(seed);
    }

    @Override
    protected DvfsPowerHost choose(Vm vm, double add, double[] d, Plan plan, Set<DvfsPowerHost> excluded,
                                   boolean activeOnly, boolean migration, double now) {
        List<DvfsPowerHost> cand = feasible(vm, add, d, plan, excluded, activeOnly);
        if (cand.isEmpty()) {
            return null;
        }
        int s = state(d, vm, migration);
        int a = rng.nextDouble() < epsilon ? rng.nextInt(ACTIONS) : argmax(q[s]);
        DvfsPowerHost h = apply(a, cand, add, d, plan, now);
        int i = h.getId();
        double before = d[i] + plan.load(i);
        boolean wasActive = isActive(h, plan);
        double dP = deltaPower(h, before, add, wasActive);
        double cRef = dc.zones().stream().mapToDouble(z -> dc.carbon().observed(z, now)).max().orElse(1);
        double dRisk = risk((before + add) / h.nominalMips()) - (wasActive ? risk(before / h.nominalMips()) : 0);
        double r = -(wE * dP / pRef + wC * dP * dc.carbon().observed(h.zone, now) / (pRef * cRef) + wS * dRisk);
        if (prevS >= 0) {
            q[prevS][prevA] += lr * (prevR + discount * max(q[s]) - q[prevS][prevA]);
        }
        prevS = s;
        prevA = a;
        prevR = r;
        rewardSum += r;
        decisions++;
        actionCounts[a]++;
        log.log(now, "RL %s vm %d state %d action %s -> host %d (%s) reward %.5f", migration ? "MIGRATE" : "PLACE",
                vm.getId(), s, ACTION_NAMES[a], i, h.zone, r);
        return h;
    }

    @Override
    public void onRunEnd() {
        if (prevS >= 0) {
            q[prevS][prevA] += lr * (prevR - q[prevS][prevA]);   // terminal transition
        }
    }

    public double meanReward() {
        return decisions == 0 ? Double.NaN : rewardSum / decisions;
    }

    public int decisions() {
        return decisions;
    }

    private int state(double[] d, Vm vm, boolean migration) {
        double demand = 0;
        double cap = 0;
        for (DvfsPowerHost h : hosts) {
            if (!h.getVmList().isEmpty()) {
                demand += d[h.getId()];
                cap += h.nominalMips();
            }
        }
        double load = cap == 0 ? 0 : demand / cap;
        int bucket = load < 0.3 ? 0 : load < 0.6 ? 1 : 2;
        return bucket * 4 + (vm.getNumberOfPes() > 1 ? 2 : 0) + (migration ? 1 : 0);
    }

    private DvfsPowerHost apply(int action, List<DvfsPowerHost> cand, double add, double[] d, Plan plan, double now) {
        List<DvfsPowerHost> active = new ArrayList<>();
        for (DvfsPowerHost h : cand) {
            if (isActive(h, plan)) {
                active.add(h);
            }
        }
        Comparator<DvfsPowerHost> utilAfter = Comparator.comparingDouble(
                h -> (d[h.getId()] + plan.load(h.getId()) + add) / h.nominalMips());
        return switch (action) {
            case 1 -> cand.stream().min(Comparator.<DvfsPowerHost>comparingDouble(h -> dc.carbon().observed(h.zone, now))
                    .thenComparing(h -> isActive(h, plan) ? 0 : 1).thenComparing(utilAfter.reversed())).orElseThrow();
            case 2 -> active.isEmpty() ? pabfd(cand, add, d, plan) : active.stream().min(utilAfter).orElseThrow();
            case 3 -> active.isEmpty() ? pabfd(cand, add, d, plan) : active.stream().max(utilAfter).orElseThrow();
            default -> pabfd(cand, add, d, plan);
        };
    }

    private static int argmax(double[] v) {
        int best = 0;
        for (int i = 1; i < v.length; i++) {
            if (v[i] > v[best]) {
                best = i;
            }
        }
        return best;
    }

    private static double max(double[] v) {
        return v[argmax(v)];
    }

    public static double[][] loadQ(Path file) throws IOException {
        List<String> lines = Files.readAllLines(file);
        double[][] q = new double[STATES][ACTIONS];
        for (int s = 0; s < STATES; s++) {
            String[] c = lines.get(s + 1).split(",");
            for (int a = 0; a < ACTIONS; a++) {
                q[s][a] = Double.parseDouble(c[a + 1]);
            }
        }
        return q;
    }

    public static void saveQ(Path file, double[][] q) throws IOException {
        StringBuilder b = new StringBuilder("state," + String.join(",", ACTION_NAMES) + "\n");
        for (int s = 0; s < STATES; s++) {
            b.append(s);
            for (int a = 0; a < ACTIONS; a++) {
                b.append(String.format(Locale.ROOT, ",%.8g", q[s][a]));
            }
            b.append('\n');
        }
        Files.writeString(file, b);
    }
}
