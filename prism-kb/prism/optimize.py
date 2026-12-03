"""
Quantum-behaved Particle Swarm Optimisation (QPSO; Sun, Feng & Xu 2004) with a
reward-risk objective, used to tune the few PRISM-KB hyper-parameters on the
INNER cross-validation folds only:

    J(theta) = mean_inner_bacc(theta) - kappa * std_inner_bacc(theta)
"""
from __future__ import annotations

import numpy as np


def qpso(f, bounds, n_particles=8, iters=8, alpha=(1.0, 0.5), seed=0, verbose=False):
    rng = np.random.default_rng(seed)
    lo, hi = np.array(bounds, float).T
    X = lo + rng.random((n_particles, len(lo))) * (hi - lo)
    pbest = X.copy()
    pval = np.array([f(x) for x in X])
    g = pbest[pval.argmax()].copy()
    for t in range(iters):
        a = alpha[0] - (alpha[0] - alpha[1]) * t / max(iters - 1, 1)
        mbest = pbest.mean(0)
        for i in range(n_particles):
            phi = rng.random(len(lo))
            p = phi * pbest[i] + (1 - phi) * g
            u = rng.random(len(lo))
            sign = np.where(rng.random(len(lo)) < 0.5, -1, 1)
            X[i] = np.clip(p + sign * a * np.abs(mbest - X[i]) * np.log(1 / u), lo, hi)
            v = f(X[i])
            if v > pval[i]:
                pval[i], pbest[i] = v, X[i].copy()
        g = pbest[pval.argmax()].copy()
        if verbose:
            print(f"  QPSO iter {t}: best J = {pval.max():.4f}  theta = {np.round(g, 3)}")
    return g, float(pval.max())
