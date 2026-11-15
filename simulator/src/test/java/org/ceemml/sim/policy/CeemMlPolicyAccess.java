package org.ceemml.sim.policy;

import java.nio.file.Path;

/** Test access to the package-private residual loader of CeemMlPolicy. */
public final class CeemMlPolicyAccess {
    private CeemMlPolicyAccess() {
    }

    public static double[][] loadResiduals(Path file) {
        return CeemMlPolicy.loadResiduals(file);
    }
}
