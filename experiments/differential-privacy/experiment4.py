"""Complementary experiments (improvement report, Dec. 2026).

E7: neural network (MLP, 1 hidden layer of 32 units) trained with DP-SGD (per-example clipping +
    Gaussian noise, Poisson sampling), accounted for with the RDP accountant (dp-accounting) for
    (eps, delta = 1e-5); compared with the same network without DP, on the logistic and nonlinear generators.
E3b: minimization with CORRELATED (common latent factor) and SPARSE (binary, p = 0.05)
    irrelevant variables, in addition to the independent uniform ones of E3.
Outputs: results/e7_dpsgd.csv, results/e3b_minimization_var.csv
"""
import sys, time, warnings
import numpy as np, pandas as pd
import dp_accounting as dpa
from dp_accounting.rdp import rdp_privacy_accountant as rdp
from generator import generate, normalize
from experiment import model, metrics, split
from experiment2 import generate_nl

warnings.filterwarnings("ignore")
DELTA = 1e-5


def eps_rdp(sigma, q, steps, delta=DELTA):
    acc = rdp.RdpAccountant()
    acc.compose(dpa.SelfComposedDpEvent(dpa.PoissonSampledDpEvent(q, dpa.GaussianDpEvent(sigma)), steps))
    return acc.get_epsilon(delta)


def sigma_for(eps_target, q, steps):
    lo, hi = 0.3, 50.0
    for _ in range(40):
        mid = (lo + hi) / 2
        if eps_rdp(mid, q, steps) > eps_target: lo = mid
        else: hi = mid
    return hi


class MLP:
    """1-hidden-layer network (ReLU) with sigmoid output; DP-SGD when sigma > 0."""
    def __init__(self, d, h=32, seed=0):
        r = np.random.default_rng(seed)
        self.W1 = r.normal(0, np.sqrt(2 / d), (d, h)); self.b1 = np.zeros(h)
        self.w2 = r.normal(0, np.sqrt(1 / h), h); self.b2 = 0.0

    def proba(self, X):
        H = np.maximum(X @ self.W1 + self.b1, 0)
        return 1 / (1 + np.exp(-(H @ self.w2 + self.b2)))

    def fit(self, X, y, epochs=20, batch=256, lr=0.5, clip=1.0, sigma=0.0, seed=0):
        r = np.random.default_rng(1000 + seed); n = len(y); q = batch / n
        steps = int(epochs / q)
        for _ in range(steps):
            idx = np.flatnonzero(r.uniform(size=n) < q)
            if len(idx) == 0: continue
            Xb, yb = X[idx], y[idx]
            Z = Xb @ self.W1 + self.b1; H = np.maximum(Z, 0)
            p = 1 / (1 + np.exp(-(H @ self.w2 + self.b2)))
            g = (p - yb)                                   # dL/dlogit per example
            gw2 = g[:, None] * H; gb2 = g
            dH = g[:, None] * self.w2[None, :] * (Z > 0)
            gW1 = Xb[:, :, None] * dH[:, None, :]; gb1 = dH
            if sigma > 0:                                  # per-example clipping
                norm = np.sqrt((gW1 ** 2).sum((1, 2)) + (gb1 ** 2).sum(1) + (gw2 ** 2).sum(1) + gb2 ** 2)
                f = np.minimum(1.0, clip / (norm + 1e-12))
                gW1 *= f[:, None, None]; gb1 *= f[:, None]; gw2 *= f[:, None]; gb2 = gb2 * f
            den = q * n if sigma > 0 else len(idx)
            def total(G, shape):
                s = G.sum(0)
                return (s + (r.normal(0, sigma * clip, shape) if sigma > 0 else 0)) / den
            self.W1 -= lr * total(gW1, self.W1.shape); self.b1 -= lr * total(gb1, self.b1.shape)
            self.w2 -= lr * total(gw2, self.w2.shape); self.b2 -= lr * float(total(gb2[:, None], (1,))[0])
        return steps, q


def e7(seeds=range(10), epochs=20, batch=256):
    rows = []
    n_tr = 20000; q = batch / n_tr; steps = int(epochs / q)
    sig = {e: sigma_for(e, q, steps) for e in (1, 4, 8)}
    print("sigmas:", {k: round(v, 3) for k, v in sig.items()}, flush=True)
    for scen, gen in [("logistic", lambda s: generate(40000, seed=s)), ("nonlinear", lambda s: generate_nl(40000, seed=s))]:
        for seed in seeds:
            df, y = gen(seed); X = normalize(df)
            (Xa, ya), (Xv, yv), (Xt, yt) = split(X, y, seed, n_tr, 4000)
            for eps in [None, 8, 4, 1]:
                m = MLP(X.shape[1], seed=seed)
                m.fit(Xa, ya, epochs, batch, sigma=(0.0 if eps is None else sig[eps]), seed=seed)
                r = metrics(yv, m.proba(Xv), yt, m.proba(Xt))
                rows.append(dict(scenario=scen, seed=seed, model="MLP DP-SGD" if eps else "MLP no DP",
                                 epsilon=("inf" if eps is None else eps), delta=(0 if eps is None else DELTA),
                                 sigma=(0 if eps is None else sig[eps]), **r))
            print("E7", scen, seed, flush=True)
    pd.DataFrame(rows).to_csv("results/e7_dpsgd.csv", index=False)


def e3b(seeds=range(10)):
    rows = []
    for seed in seeds:
        df, y = generate(40000, seed=seed); X = normalize(df); n = len(y)
        r = np.random.default_rng(3000 + seed)
        extras = {
            "uniform": r.uniform(size=(n, 48)),
            "correlated": np.clip(r.uniform(size=(n, 1)) * 0.7 + r.uniform(size=(n, 48)) * 0.3, 0, 1),
            "sparse": r.binomial(1, 0.05, size=(n, 48)).astype(float),
        }
        for kind, E in extras.items():
            Xe = np.hstack([X, E])
            (Xa, ya), (Xv, yv), (Xt, yt) = split(Xe, y, seed, 20000, 4000)
            for eps in [None, 8, 4]:
                m = model("LR", eps, Xe.shape[1], seed).fit(Xa, ya)
                rows.append(dict(seed=seed, type=kind, d=Xe.shape[1], epsilon=("inf" if eps is None else eps),
                                 **metrics(yv, m.predict_proba(Xv)[:, 1], yt, m.predict_proba(Xt)[:, 1])))
        print("E3b", seed, flush=True)
    pd.DataFrame(rows).to_csv("results/e3b_minimization_var.csv", index=False)


if __name__ == "__main__":
    t0 = time.time()
    for f in sys.argv[1:] or ["e3b", "e7"]:
        globals()[f]()
    print("total time (s):", round(time.time() - t0, 1))
