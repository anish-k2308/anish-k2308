"""
Reward-Risk-Penalty QUBO feature selection solved by Simulated Quantum Annealing
================================================================================

    min_x  E(x) = - sum_i R_i x_i                       (reward: relevance)
                  + rho  * sum_i  sigma_i x_i            (risk: bootstrap instability)
                  + lam  * sum_{i<j} |corr_ij| x_i x_j   (redundancy, mostly cross-modal
                                                         because blocks are whitened)
                  + P    * (sum_i x_i - k)^2             (cardinality penalty)
                  + mu   * sum_m (sum_{i in m} x_i - k/M)^2   (modality-balance penalty)

R_i, sigma_i: mean / std of the eta^2 effect size (between-class / total variance)
over B stratified bootstrap resamples (Markowitz mean-variance view of features).

Solver: path-integral (Suzuki-Trotter) Simulated Quantum Annealing
(Martonak, Santoro & Tosatti 2002) followed by a 1-flip / swap greedy polish.
"""
from __future__ import annotations

import numpy as np


# ---------------------------------------------------------------- statistics
def eta_squared(X: np.ndarray, y: np.ndarray) -> np.ndarray:
    out = np.zeros(X.shape[1])
    for j in range(X.shape[1]):
        ok = ~np.isnan(X[:, j])
        xj, yj = X[ok, j], y[ok]
        if len(xj) < 3:
            continue
        mu = xj.mean()
        sst = ((xj - mu) ** 2).sum() + 1e-12
        ssb = sum(((xj[yj == c].mean() - mu) ** 2) * (yj == c).sum() for c in np.unique(yj))
        out[j] = ssb / sst
    return out


def reward_risk(X, y, n_boot=20, seed=0):
    rng = np.random.default_rng(seed)
    classes = np.unique(y)
    vals = []
    for _ in range(n_boot):
        idx = np.concatenate([rng.choice(np.where(y == c)[0], (y == c).sum()) for c in classes])
        vals.append(eta_squared(X[idx], y[idx]))
    vals = np.array(vals)
    # bias-correct eta^2 for chance level ~ (K-1)/(n-1)
    chance = (len(classes) - 1) / (len(y) - 1)
    return np.clip(vals.mean(0) - chance, 0, None), vals.std(0)


def abs_corr(X):
    Xf = np.where(np.isnan(X), 0.0, X)  # whitened -> mean 0 imputation
    Xf = (Xf - Xf.mean(0)) / (Xf.std(0) + 1e-12)
    C = np.abs(Xf.T @ Xf) / len(Xf)
    np.fill_diagonal(C, 0.0)
    return C


# ---------------------------------------------------------------- QUBO
def build_qubo(reward, risk, redund, k, groups=None, rho=1.0, lam=1.0, mu=0.0, P=None):
    n = len(reward)
    scale = reward.max() + 1e-12
    r = reward / scale
    s = risk / scale
    Q = np.zeros((n, n))
    np.fill_diagonal(Q, -r + rho * s)
    Q += lam * redund / max(k - 1, 1) / 2.0
    if P is None:
        P = 2.0 * (1.0 + lam)
    Q += P * (np.ones((n, n)) - np.eye(n))
    Q[np.diag_indices(n)] += P * (1 - 2 * k)
    if groups is not None and mu > 0:
        M = len(np.unique(groups))
        t = k / M
        for g in np.unique(groups):
            ii = np.where(groups == g)[0]
            Q[np.ix_(ii, ii)] += mu * (1 - np.eye(len(ii)))
            Q[ii, ii] += mu * (1 - 2 * t)
    return Q


def qubo_energy(Q, x):
    return float(x @ Q @ x)


def simulated_quantum_annealing(Q, n_replicas=8, sweeps=300, beta=None,
                                gamma0=3.0, gamma1=1e-3, scale=None, init=None, seed=0):
    """Path-integral Monte-Carlo SQA for  min x^T Q x,  x in {0,1}^n.

    `scale` must be the energy scale of the *objective* terms (reward / risk /
    redundancy), not of the penalty constants: the large one-hot penalty terms
    cancel inside the feasible region, so normalising by max|Q| would hide the
    reward differences below the thermal noise.
    """
    rng = np.random.default_rng(seed)
    n = Q.shape[0]
    if scale is None:
        off = Q - np.diag(np.diag(Q))
        scale = np.median(np.abs(off[off != 0])) if np.any(off != 0) else 1.0
    if beta is None:
        beta = 4.0 * n_replicas          # replica inverse temperature ~4 per objective unit
    Qs = Q / scale
    h = 0.5 * Qs.sum(1)                   # Ising fields  (x = (1+s)/2)
    J = 0.25 * Qs.copy()
    np.fill_diagonal(J, 0.0)
    Pn = n_replicas
    if init is None:
        S = rng.choice([-1.0, 1.0], size=(Pn, n))
    else:  # reverse annealing: every Trotter replica starts in the classical state `init`
        S = np.tile(2.0 * np.asarray(init, float) - 1.0, (Pn, 1))
    F = h[None, :] + 2.0 * S @ J          # local fields  dE/ds_i
    best_x, best_e = (None, np.inf) if init is None else (np.asarray(init, float).copy(), qubo_energy(Q, np.asarray(init, float)))
    gammas = np.geomspace(gamma0, gamma1, sweeps)
    for g in gammas:
        Jperp = 0.5 * np.log(1.0 / np.tanh(beta * g / Pn))
        for i in rng.permutation(n):
            s = S[:, i]
            nb = np.roll(S[:, i], 1) + np.roll(S[:, i], -1)
            dS = (beta / Pn) * (-2.0 * s * F[:, i]) + 2.0 * Jperp * s * nb
            acc = rng.random(Pn) < np.exp(-np.clip(dS, -50, 50))
            if acc.any():
                delta = -2.0 * s[acc]
                S[acc, i] = -s[acc]
                F[acc] += 2.0 * np.outer(delta, J[i])
        X = (S + 1) / 2
        E = np.einsum("pi,ij,pj->p", X, Q, X)
        p = int(np.argmin(E))
        if E[p] < best_e:
            best_e, best_x = E[p], X[p].copy()
    return greedy_polish(Q, best_x)


def greedy_polish(Q, x, max_iter=200):
    x = x.copy()
    e = qubo_energy(Q, x)
    for _ in range(max_iter):
        improved = False
        g = 2 * Q @ x  # gradient-like local field
        # single flips
        d_flip = np.where(x == 1, -g + np.diag(Q), g + np.diag(Q))
        i = int(np.argmin(d_flip))
        if d_flip[i] < -1e-12:
            x[i] = 1 - x[i]
            e = qubo_energy(Q, x)
            improved = True
            continue
        # swaps (keep cardinality)
        on, off = np.where(x == 1)[0], np.where(x == 0)[0]
        if len(on) and len(off):
            best = (0.0, None, None)
            for a in on[np.argsort(-g[on])][:10]:
                for b in off[np.argsort(g[off])][:10]:
                    x2 = x.copy(); x2[a] = 0; x2[b] = 1
                    d = qubo_energy(Q, x2) - e
                    if d < best[0] - 1e-12:
                        best = (d, a, b)
            if best[1] is not None:
                x[best[1]] = 0; x[best[2]] = 1
                e += best[0]
                improved = True
        if not improved:
            break
    return x.astype(bool)


def greedy_qubo(Q, k):
    """Forward greedy (mRMR-like) construction on the QUBO objective."""
    n = Q.shape[0]
    x = np.zeros(n)
    field = np.zeros(n)                       # 2 * Q @ x
    for _ in range(k):
        d = field + np.diag(Q)
        d[x == 1] = np.inf
        i = int(np.argmin(d))
        x[i] = 1
        field += 2 * Q[i]
    return x


class RRPQuboSelector:
    def __init__(self, k=24, rho=1.0, lam=1.0, mu=3.0, n_boot=20, solver="sqa", seed=0):
        self.k, self.rho, self.lam, self.mu = k, rho, lam, mu
        self.n_boot, self.solver, self.seed = n_boot, solver, seed

    def fit(self, X, y, groups=None):
        n = X.shape[1]
        k = min(self.k, n)
        self.reward_, self.risk_ = reward_risk(X, y, self.n_boot, self.seed)
        self.redund_ = abs_corr(X)
        Q = build_qubo(self.reward_, self.risk_, self.redund_, k, groups,
                       self.rho, self.lam, self.mu)
        if self.solver == "sqa":
            # reverse (warm-started) simulated quantum annealing from the greedy state:
            # never worse than greedy in energy, explores the quantum-tunnelling neighbourhood
            x0 = greedy_qubo(Q, k)
            x = simulated_quantum_annealing(Q, scale=1.0, init=x0, gamma0=0.5, seed=self.seed)
        elif self.solver == "sqa_cold":  # forward annealing from random states (ablation)
            x = simulated_quantum_annealing(Q, scale=1.0, seed=self.seed)
        elif self.solver == "greedy":  # mRMR-like forward greedy on the same objective
            x = greedy_qubo(Q, k).astype(bool)
        elif self.solver == "all":
            x = np.ones(n, bool)
        else:
            raise ValueError(self.solver)
        if x.sum() == 0:
            x[np.argmax(self.reward_)] = True
        self.mask_ = x
        self.energy_ = qubo_energy(Q, x.astype(float))
        return self
