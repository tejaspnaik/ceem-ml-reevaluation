package org.ceemml.sim.policy;

/** Test access to the package-private regression of LrMmtPolicy. */
public final class LrMmtPolicyAccess {
    private LrMmtPolicyAccess() {
    }

    public static Double predict(double[] newestFirst, double x) {
        return LrMmtPolicy.predict(newestFirst, x);
    }
}
