"""Experiments added in the paper's revision for CAMoS 2027 (response to pre-review).

L1  lambda sensitivity: objective perturbation (diffprivlib LR) under per-person budgets, C in {0.03,0.1,0.3,1}.
L2  DP-SGD under per-person budgets: linear model (LR) and MLP(32), two strategies:
      'user'  = user-level DP-SGD (Poisson sampling of users, per-user gradient = mean over that user's
                months, clipped per user; RDP accounting over users, delta=1e-5),
      'k1'    = one month per user + record-level DP-SGD (equivalent person-level guarantee).
C1  cross-sectional: LR trained with DP-SGD (same settings as the MLP in e7) to separate architecture
    from mechanism.
R30 30 seeds for the main longitudinal comparisons (split, per-person privacy, person-level membership).
S   generator sensitivity (rho, random-effect SD, intercept / prevalence), one at a time.
A   difficulty-calibrated person-level membership attack (reference models on an independent population).
"""
import sys, os, time, warnings
REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, REPO)
import numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score, roc_curve
from sklearn.linear_model import LogisticRegression
import diffprivlib.models as dp
import dp_accounting as dpa
from dp_accounting.rdp import rdp_privacy_accountant as rdp
from generator import generate, normalize
from experiment import model, metrics, split
from experiment2 import generate_nl
from experiment3 import generate_panel, split_users, sample_months, rf_control

warnings.filterwarnings("ignore")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results')
os.makedirs(OUT, exist_ok=True)
DELTA = 1e-5


# ------------------------------------------------------------------ helpers
def eps_rdp(sigma, q, steps):
    acc = rdp.RdpAccountant()
    acc.compose(dpa.SelfComposedDpEvent(dpa.PoissonSampledDpEvent(q, dpa.GaussianDpEvent(sigma)), steps))
    return acc.get_epsilon(DELTA)


_SIG = {}
def sigma_for(eps, q, steps):
    key = (eps, round(q, 8), steps)
    if key not in _SIG:
        lo, hi = 0.3, 200.0
        for _ in range(45):
            mid = (lo + hi) / 2
            if eps_rdp(mid, q, steps) > eps: lo = mid
            else: hi = mid
        _SIG[key] = hi
    return _SIG[key]


class Net:
    """h=0: logistic regression; h>0: one hidden ReLU layer. DP-SGD when sigma>0.
    groups: optional array of group ids; then sampling, averaging and clipping are per group (user-level)."""
    def __init__(self, d, h=32, seed=0):
        r = np.random.default_rng(seed); self.h = h
        if h:
            self.W1 = r.normal(0, np.sqrt(2 / d), (d, h)); self.b1 = np.zeros(h)
            self.w2 = r.normal(0, np.sqrt(1 / h), h)
        else:
            self.w2 = np.zeros(d)
        self.b2 = 0.0

    def _hid(self, X):
        if not self.h: return X, None
        Z = X @ self.W1 + self.b1
        return np.maximum(Z, 0), Z

    def proba(self, X):
        H, _ = self._hid(X)
        return 1 / (1 + np.exp(-(H @ self.w2 + self.b2)))

    def _grads(self, Xb, yb):
        H, Z = self._hid(Xb)
        p = 1 / (1 + np.exp(-(H @ self.w2 + self.b2)))
        g = p - yb
        G = {"w2": g[:, None] * H, "b2": g[:, None]}
        if self.h:
            dH = g[:, None] * self.w2[None, :] * (Z > 0)
            G["W1"] = (Xb[:, :, None] * dH[:, None, :]).reshape(len(yb), -1)
            G["b1"] = dH
        return G

    def fit(self, X, y, epochs=20, batch=256, lr=0.5, clip=1.0, sigma=0.0, seed=0, groups=None):
        r = np.random.default_rng(1000 + seed)
        if groups is None:
            units = np.arange(len(y)); inv = None
        else:
            units, inv = np.unique(groups, return_inverse=True)
            members = [np.flatnonzero(inv == i) for i in range(len(units))]
        n = len(units); q = batch / n; steps = int(epochs / q)
        for _ in range(steps):
            sel = np.flatnonzero(r.uniform(size=n) < q)
            if len(sel) == 0: continue
            if inv is None:
                idx = sel; G = self._grads(X[idx], y[idx])
            else:
                idx = np.concatenate([members[i] for i in sel])
                Gr = self._grads(X[idx], y[idx])
                gid = np.repeat(np.arange(len(sel)), [len(members[i]) for i in sel])
                cnt = np.bincount(gid, minlength=len(sel))[:, None]
                G = {}
                for k_, v in Gr.items():
                    s = np.zeros((len(sel), v.shape[1])); np.add.at(s, gid, v); G[k_] = s / cnt
            if sigma > 0:
                norm = np.sqrt(sum((v ** 2).sum(1) for v in G.values()))
                f = np.minimum(1.0, clip / (norm + 1e-12))
                G = {k_: v * f[:, None] for k_, v in G.items()}
            den = q * n if sigma > 0 else len(sel)
            upd = {k_: (v.sum(0) + (r.normal(0, sigma * clip, v.shape[1]) if sigma > 0 else 0)) / den for k_, v in G.items()}
            self.w2 -= lr * upd["w2"]; self.b2 -= lr * float(upd["b2"][0])
            if self.h:
                self.W1 -= lr * upd["W1"].reshape(self.W1.shape); self.b1 -= lr * upd["b1"]
        return q, steps


def tpr_at(lab, s, a=0.01):
    fpr, tpr, _ = roc_curve(lab, s)
    return float(np.max(tpr[fpr <= a]))


def split_masks(u, U, seed):
    ua, uv, ut = split_users(U, seed)
    return ua, uv, ut, np.isin(u, ua), np.isin(u, uv), np.isin(u, ut)


# ------------------------------------------------------------------ L1
def L1(seeds=range(30), U=4000):
    rows = []
    for seed in seeds:
        X, y, u = generate_panel(U, seed)
        ua, uv, ut, ma, mv, mt = split_masks(u, U, seed)
        Xa, ya, uA = X[ma], y[ma], u[ma]
        rng = np.random.default_rng(900 + seed)
        sub = {k: sample_months(uA, k, rng) for k in (1, 3)}
        d = X.shape[1]
        for C in (0.03, 0.1, 0.3, 1.0):
            m = LogisticRegression(max_iter=3000, C=C).fit(Xa, ya)
            r = metrics(y[mv], m.predict_proba(X[mv])[:, 1], y[mt], m.predict_proba(X[mt])[:, 1])
            rows.append(dict(seed=seed, C=C, eps_p="inf", k=12, **r))
            for eps_p in (1, 2, 4, 8):
                for k in (12, 3, 1):
                    idx = np.arange(len(ya)) if k == 12 else sub[k]
                    m = dp.LogisticRegression(epsilon=eps_p / k, data_norm=np.sqrt(d), C=C, max_iter=3000,
                                              random_state=seed).fit(Xa[idx], ya[idx])
                    r = metrics(y[mv], m.predict_proba(X[mv])[:, 1], y[mt], m.predict_proba(X[mt])[:, 1])
                    rows.append(dict(seed=seed, C=C, eps_p=eps_p, k=k, **r))
        print("L1", seed, flush=True)
        pd.DataFrame(rows).to_csv(f"{OUT}/l1_lambda.csv", index=False)


# ------------------------------------------------------------------ L2
def L2(seeds=range(30), U=4000):
    rows = []
    for seed in seeds:
        X, y, u = generate_panel(U, seed)
        ua, uv, ut, ma, mv, mt = split_masks(u, U, seed)
        Xa, ya, uA = X[ma], y[ma], u[ma]
        rng = np.random.default_rng(900 + seed)
        k1 = sample_months(uA, 1, rng)
        d = X.shape[1]
        for h, name in ((0, "LR-SGD"), (32, "MLP")):
            # non-private references
            m = Net(d, h, seed); m.fit(Xa, ya, batch=256, seed=seed)
            rows.append(dict(seed=seed, model=name, strategy="no DP (12 months)", eps_p="inf", **metrics(y[mv], m.proba(X[mv]), y[mt], m.proba(X[mt]))))
            for eps_p in (1, 2, 4, 8):
                # user-level DP-SGD over all 12 months; expected 64 users per step
                n_users = len(ua); q = 64 / n_users; steps = int(20 / q)
                sig = sigma_for(eps_p, q, steps)
                m = Net(d, h, seed); m.fit(Xa, ya, batch=64, sigma=sig, seed=seed, groups=uA)
                rows.append(dict(seed=seed, model=name, strategy="user-level DP-SGD (12 months)", eps_p=eps_p, sigma=sig,
                                 **metrics(y[mv], m.proba(X[mv]), y[mt], m.proba(X[mt]))))
                # one month per user + record-level DP-SGD
                n1 = len(k1); q = 64 / n1; steps = int(20 / q)
                sig = sigma_for(eps_p, q, steps)
                m = Net(d, h, seed); m.fit(Xa[k1], ya[k1], batch=64, sigma=sig, seed=seed)
                rows.append(dict(seed=seed, model=name, strategy="DP-SGD, one month per user", eps_p=eps_p, sigma=sig,
                                 **metrics(y[mv], m.proba(X[mv]), y[mt], m.proba(X[mt]))))
        print("L2", seed, flush=True)
        pd.DataFrame(rows).to_csv(f"{OUT}/l2_dpsgd_person.csv", index=False)


# ------------------------------------------------------------------ C1
def C1(seeds=range(10)):
    rows = []
    n_tr = 20000; q = 256 / n_tr; steps = int(20 / q)
    for scen, gen in (("logistic", lambda s: generate(40000, seed=s)), ("non-linear", lambda s: generate_nl(40000, seed=s))):
        for seed in seeds:
            df, y = gen(seed); X = normalize(df)
            (Xa, ya), (Xv, yv), (Xt, yt) = split(X, y, seed, n_tr, 4000)
            for eps in (None, 8, 4, 1):
                m = Net(X.shape[1], 0, seed)
                m.fit(Xa, ya, batch=256, sigma=0.0 if eps is None else sigma_for(eps, q, steps), seed=seed)
                rows.append(dict(scenario=scen, seed=seed, model="LR-SGD", epsilon="inf" if eps is None else eps,
                                 **metrics(yv, m.proba(Xv), yt, m.proba(Xt))))
            print("C1", scen, seed, flush=True)
    pd.DataFrame(rows).to_csv(f"{OUT}/c1_lr_dpsgd_cross.csv", index=False)


# ------------------------------------------------------------------ R30
def R30(seeds=range(30), U=4000):
    p1r, p2r, p3r = [], [], []
    for seed in seeds:
        X, y, u = generate_panel(U, seed)
        ua, uv, ut, ma, mv, mt = split_masks(u, U, seed)
        # P1 split
        n = len(y)
        (Ra, ra), (Rv, rv), (Rt, rt) = split(X, y, seed, n // 2, n // 10)
        for nm in ("LR", "RF", "RFc"):
            for div, (A, V, T) in {"random": ((Ra, ra), (Rv, rv), (Rt, rt)),
                                   "grouped": ((X[ma], y[ma]), (X[mv], y[mv]), (X[mt], y[mt]))}.items():
                m = rf_control(seed) if nm == "RFc" else model(nm, None, X.shape[1], seed)
                m.fit(*A)
                p1r.append(dict(seed=seed, model=nm, split=div, **metrics(V[1], m.predict_proba(V[0])[:, 1], T[1], m.predict_proba(T[0])[:, 1])))
        # P2 per person (RL)
        Xa, ya, uA = X[ma], y[ma], u[ma]
        rng = np.random.default_rng(900 + seed)
        sub = {k: sample_months(uA, k, rng) for k in (1, 3)}
        m = model("LR", None, X.shape[1], seed).fit(Xa, ya)
        p2r.append(dict(seed=seed, eps_p="inf", k=12, **metrics(y[mv], m.predict_proba(X[mv])[:, 1], y[mt], m.predict_proba(X[mt])[:, 1])))
        for eps_p in (1, 2, 4, 8):
            for k in (12, 3, 1):
                idx = np.arange(len(ya)) if k == 12 else sub[k]
                m = model("LR", eps_p / k, X.shape[1], seed).fit(Xa[idx], ya[idx])
                p2r.append(dict(seed=seed, eps_p=eps_p, k=k, **metrics(y[mv], m.predict_proba(X[mv])[:, 1], y[mt], m.predict_proba(X[mt])[:, 1])))
        # P3 person-level membership (mean loss)
        rng = np.random.default_rng(950 + seed)
        k1 = sample_months(uA, 1, rng)
        cand = np.r_[ua, ut]; lab = np.r_[np.ones(len(ua)), np.zeros(len(ut))]
        for nm, eps, k, lbl in (("RF", None, 12, "RF, no DP"), ("LR", None, 12, "LR, no DP"),
                                ("LR", 8, 12, "LR, eps_r=8, 12 months (eps_p=96)"), ("LR", 8, 1, "LR, eps_p=8, one month")):
            idx = np.arange(len(ya)) if k == 12 else k1
            m = model(nm, eps, X.shape[1], seed).fit(Xa[idx], ya[idx])
            pp = np.clip(m.predict_proba(X)[:, 1], 1e-6, 1 - 1e-6)
            loss = -np.log(np.where(y == 1, pp, 1 - pp))
            s = -pd.Series(loss).groupby(u).mean().loc[cand].to_numpy()
            fpr, tpr, _ = roc_curve(lab, s)
            p3r.append(dict(seed=seed, target=lbl, auc=roc_auc_score(lab, s), adv=float(np.max(tpr - fpr)), tpr1=tpr_at(lab, s)))
        print("R30", seed, flush=True)
        pd.DataFrame(p1r).to_csv(f"{OUT}/r30_split.csv", index=False)
        pd.DataFrame(p2r).to_csv(f"{OUT}/r30_person.csv", index=False)
        pd.DataFrame(p3r).to_csv(f"{OUT}/r30_membership.csv", index=False)


# ------------------------------------------------------------------ S
def S(seeds=range(10), U=4000):
    rows = []
    configs = [("base", dict()), ("rho=0.3", dict(rho=0.3)), ("rho=0.9", dict(rho=0.9)),
               ("sd=0.5", dict(effect_sd=0.5)), ("sd=1.3", dict(effect_sd=1.3)),
               ("intercept=-1.2", dict(intercept=-1.2)), ("intercept=0.0", dict(intercept=0.0))]
    for name, kw in configs:
        for seed in seeds:
            X, y, u = generate_panel(U, seed, **kw)
            ua, uv, ut, ma, mv, mt = split_masks(u, U, seed)
            Xa, ya, uA = X[ma], y[ma], u[ma]
            rng = np.random.default_rng(900 + seed)
            k1 = sample_months(uA, 1, rng)
            base = dict(config=name, seed=seed, prevalence=y.mean())
            for lbl, eps, idx in (("LR, no DP", None, None), ("LR, eps_p=8, 12 months", 8 / 12, None), ("LR, eps_p=8, one month", 8, k1)):
                ii = np.arange(len(ya)) if idx is None else idx
                m = model("LR", eps, X.shape[1], seed).fit(Xa[ii], ya[ii])
                r = metrics(y[mv], m.predict_proba(X[mv])[:, 1], y[mt], m.predict_proba(X[mt])[:, 1])
                rows.append(dict(**base, kind="utility", target=lbl, auc_pr=r["auc_pr"], auc_roc=r["auc_roc"]))
            m = model("RF", None, X.shape[1], seed).fit(Xa, ya)
            pp = np.clip(m.predict_proba(X)[:, 1], 1e-6, 1 - 1e-6)
            loss = -np.log(np.where(y == 1, pp, 1 - pp))
            cand = np.r_[ua, ut]; lab = np.r_[np.ones(len(ua)), np.zeros(len(ut))]
            s = -pd.Series(loss).groupby(u).mean().loc[cand].to_numpy()
            rows.append(dict(**base, kind="membership", target="RF, no DP", auc=roc_auc_score(lab, s), tpr1=tpr_at(lab, s)))
        print("S", name, flush=True)
        pd.DataFrame(rows).to_csv(f"{OUT}/s_sensitivity.csv", index=False)


# ------------------------------------------------------------------ A
def A(seeds=range(30), U=4000, R=4):
    """Difficulty calibration (Watson et al. 2022), offline: reference models trained on random halves of an
    independent population drawn from the same generator; score = mean reference loss - target loss (per user)."""
    rows = []
    for seed in seeds:
        X, y, u = generate_panel(U, seed)
        ua, uv, ut, ma, mv, mt = split_masks(u, U, seed)
        Xa, ya, uA = X[ma], y[ma], u[ma]
        Xr, yr, ur = generate_panel(U, 1000 + seed)          # attacker's independent population
        cand = np.r_[ua, ut]; lab = np.r_[np.ones(len(ua)), np.zeros(len(ut))]
        rng = np.random.default_rng(970 + seed)
        k1 = sample_months(uA, 1, rng)
        targets = (("RF, no DP", "RF", None, False), ("LR, no DP", "LR", None, False),
                   ("LR, eps_r=8, 12 months (eps_p=96)", "LR", 8, False), ("LR, eps_p=8, one month", "LR", 8, True))
        for lbl, nm, eps, one in targets:
            idx = k1 if one else np.arange(len(ya))
            m = model(nm, eps, X.shape[1], seed).fit(Xa[idx], ya[idx])
            pp = np.clip(m.predict_proba(X)[:, 1], 1e-6, 1 - 1e-6)
            tl = pd.Series(-np.log(np.where(y == 1, pp, 1 - pp))).groupby(u).mean().loc[cand].to_numpy()
            refl = []
            for j in range(R):
                rr = np.random.default_rng(5000 + 10 * seed + j)
                users = rr.choice(U, U // 2, replace=False); mm = np.isin(ur, users)
                Xm, ym, um = Xr[mm], yr[mm], ur[mm]
                if one:
                    ii = sample_months(um, 1, rr); Xm, ym = Xm[ii], ym[ii]
                ref = model(nm, eps, X.shape[1], 100 * seed + j).fit(Xm, ym)
                rp = np.clip(ref.predict_proba(X)[:, 1], 1e-6, 1 - 1e-6)
                refl.append(pd.Series(-np.log(np.where(y == 1, rp, 1 - rp))).groupby(u).mean().loc[cand].to_numpy())
            s = np.mean(refl, 0) - tl
            fpr, tpr, _ = roc_curve(lab, s)
            rows.append(dict(seed=seed, target=lbl, attack="calibrated", auc=roc_auc_score(lab, s), adv=float(np.max(tpr - fpr)), tpr1=tpr_at(lab, s)))
            s0 = -tl; fpr, tpr, _ = roc_curve(lab, s0)
            rows.append(dict(seed=seed, target=lbl, attack="mean loss", auc=roc_auc_score(lab, s0), adv=float(np.max(tpr - fpr)), tpr1=tpr_at(lab, s0)))
        print("A", seed, flush=True)
        pd.DataFrame(rows).to_csv(f"{OUT}/a_calibrated.csv", index=False)


if __name__ == "__main__":
    t0 = time.time()
    for f in sys.argv[1:]:
        globals()[f]()
        print(f, "done", round(time.time() - t0, 1), flush=True)
