package org.ceemml.sim.policy;

import java.util.List;
import java.util.Set;

import org.ceemml.sim.DvfsPowerHost;
import org.ceemml.sim.SimConfig;
import org.ceemml.sim.TaskSpec;
import org.cloudbus.cloudsim.Vm;
import org.cloudbus.cloudsim.util.MathUtil;

/**
 * LR-MMT (A-75, Beloglazov &amp; Buyya 2012), detection as in CloudSim 5.0's
 * PowerVmAllocationPolicyMigrationLocalRegression: CloudSim's own MathUtil.getLoessParameterEstimates through the
 * host's last `lr.window` utilisation values (its tricube weights only take effect if >= 40 % of them are <= 0, which
 * never happens, so the fit is ordinary least squares), extrapolated by
 * window + ceil(max VM migration time / interval); overloaded if safety x prediction &gt;= 1. As in CloudSim's
 * PowerHostUtilizationHistory, the host's history is the sum of the histories of the VMs still on it (VMs leaving are
 * excluded) and is cut at the first zero; a shorter history falls back to static-threshold detection (EAH's U_max;
 * CloudSim's example uses 0.7). Underload, MMT selection and PABFD placement are EAH's.
 */
public final class LrMmtPolicy extends EahPolicy {
    private final int window;
    private final double safety;

    public LrMmtPolicy(List<DvfsPowerHost> hosts, SimConfig cfg, DecisionLog log) {
        super(hosts, cfg, log);
        window = cfg.integer("lr.window");
        safety = cfg.dbl("lr.safety");
    }

    @Override
    protected boolean overloaded(DvfsPowerHost h, double load, Set<Vm> leaving, double now) {
        double[] y = new double[window];                         // y[k]: utilisation k + 1 windows ago
        double migrationSeconds = 0;
        for (Vm vm : h.getVmList()) {
            if (leaving.contains(vm)) {
                continue;
            }
            TaskSpec t = dc.taskOf(vm);
            int r = t.window(now, interval);
            for (int k = 0; k < window; k++) {
                y[k] += r - 1 - k >= 0 ? t.demandAt(r - 1 - k) * capacity(vm) / h.nominalMips() : 0;
            }
            migrationSeconds = Math.max(migrationSeconds, vm.getRam() / ((double) h.getBw() / (2 * 8000)));
        }
        Double predicted = predict(y, window + Math.ceil(migrationSeconds / interval));
        return predicted == null ? super.overloaded(h, load, leaving, now) : safety * predicted >= 1;
    }

    /** CloudSim's LR estimate at x (x = 1 is the oldest of the n values); null if the history is cut short by a zero. */
    static Double predict(double[] newestFirst, double x) {
        int n = newestFirst.length;
        double[] oldestFirst = new double[n];
        for (int k = 0; k < n; k++) {
            if (newestFirst[k] <= 0) {
                return null;                                     // CloudSim trims the history at its first zero
            }
            oldestFirst[n - 1 - k] = newestFirst[k];
        }
        try {
            double[] est = MathUtil.getLoessParameterEstimates(oldestFirst);
            return est[0] + est[1] * x;
        } catch (IllegalArgumentException e) {
            return null;                                         // CloudSim: regression failure -> fallback
        }
    }
}
