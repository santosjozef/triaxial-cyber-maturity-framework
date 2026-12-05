"""Complementary experiments E4-E6 (response to the review report).

E4: NONLINEAR generator scenario (threshold rules and 2nd- and 3rd-order interactions),
    to test whether the advantage of logistic regression is an artifact of the logistic generator.
E5: membership audit with N = 1,000, 5,000 and 20,000 members, using
    (a) the loss-threshold attack (Yeom et al.) and (b) the shadow-model attack
    (Shokri et al.), reporting AUC, advantage and TPR at 1% FPR.
E6: private choice of the decision threshold (exponential mechanism, eps_t = 0.1 or 0.5),
    charged to the budget, compared with the non-private choice.
Outputs: results/e4_nonlinear.csv, e5_membership_scale.csv, e6_private_threshold.csv
"""
import os, sys, time, warnings
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score, roc_curve, f1_score, precision_score, recall_score
from generator import generate, normalize
from experiment import model, metrics, split

warnings.filterwarnings("ignore")
os.makedirs("results", exist_ok=True)


# ---------------------------------------------------------------- E4
def generate_nl(n, seed=0):
    """Same 16 variables; label defined by tree-like rules (simulation assumptions)."""
    df, _ = generate(n, seed=seed)
    rng = np.random.default_rng(10_000 + seed)
    r = lambda c: df[c].to_numpy()
    z = (-4.6
         + 2.4 * ((r("P1_phishing_sim_failure_rate") > 0.35) & (r("O1_days_since_training") > 300) & (r("P3_self_efficacy") < 3.2))
         + 2.6 * ((r("O2_cti_exposed_credential") == 1) & (r("T5_mfa_enabled") == 0))
         + 2.3 * ((r("T4_impossible_travel") == 1) & (r("T5_mfa_enabled") == 0))
         + 1.6 * ((r("T1_failed_logins") > 5) & (r("D2_sso_adopted") == 0))
         + 1.4 * ((r("T3_new_devices") >= 2) & (r("D3_unmanaged_byod") == 1))
         + 1.3 * ((r("T6_privilege_level") == 2) & (r("T2_off_hours_login_frac") > 0.2))
         + 1.1 * (r("D3_unmanaged_byod") != r("D4_shadow_it"))          # XOR
         + 0.9 * (r("P2_urgent_click_time_min") < 8))
    y = rng.binomial(1, 1 / (1 + np.exp(-z)))
    return df, y


def e4():
    rows = []
    for seed in range(10):
        df, y = generate_nl(40000, seed=seed)
        X = normalize(df)
        (Xa, ya), (Xv, yv), (Xt, yt) = split(X, y, seed, 20000, 4000)
        for name in ["LR", "NB", "RF"]:
            for eps in [None, 1, 2, 4, 8]:
                m = model(name, eps, X.shape[1], seed).fit(Xa, ya)
                r = metrics(yv, m.predict_proba(Xv)[:, 1], yt, m.predict_proba(Xt)[:, 1])
                rows.append(dict(seed=seed, model=name, epsilon=("inf" if eps is None else eps), **r))
        print("E4 seed", seed, flush=True)
    pd.DataFrame(rows).to_csv("results/e4_nonlinear.csv", index=False)


# ---------------------------------------------------------------- E5
def tpr_at_fpr(lab, s, target=0.01):
    fpr, tpr, _ = roc_curve(lab, s)
    return float(np.max(tpr[fpr <= target])) if np.any(fpr <= target) else 0.0


def attack_summary(lab, s):
    fpr, tpr, _ = roc_curve(lab, s)
    return roc_auc_score(lab, s), float(np.max(tpr - fpr)), tpr_at_fpr(lab, s)


def features(m, X, y):
    p1 = np.clip(m.predict_proba(X)[:, 1], 1e-6, 1 - 1e-6)
    pv = np.where(y == 1, p1, 1 - p1)                       # confidence in the true class
    return np.c_[pv, np.log(pv), y, p1]


def e5(sizes=(1000, 5000, 20000), n_shadows=4):
    rows = []
    for N in sizes:
        seeds = range(10) if N <= 1000 else range(5)
        for seed in seeds:
            total = 2 * N * (1 + n_shadows)
            df, y = generate(total, seed=7000 + seed + N)
            X = normalize(df)
            idx = np.random.default_rng(seed).permutation(total)
            blocks = idx.reshape(1 + n_shadows, 2 * N)
            mem, non = blocks[0][:N], blocks[0][N:]
            lab = np.r_[np.ones(N), np.zeros(N)]
            for name in ["LR", "RF"]:
                for eps in [None, 1, 4, 8]:
                    target = model(name, eps, X.shape[1], seed).fit(X[mem], y[mem])
                    # (a) loss threshold
                    A = np.r_[features(target, X[mem], y[mem]), features(target, X[non], y[non])]
                    auc_l, adv_l, tpr_l = attack_summary(lab, A[:, 1])
                    # (b) shadow models: the attacker knows the distribution and trains copies of the target
                    feats, labs = [], []
                    for k in range(1, 1 + n_shadows):
                        sm, sn = blocks[k][:N], blocks[k][N:]
                        sha = model(name, eps, X.shape[1], 100 * seed + k).fit(X[sm], y[sm])
                        feats += [features(sha, X[sm], y[sm]), features(sha, X[sn], y[sn])]
                        labs += [np.ones(N), np.zeros(N)]
                    atk = HistGradientBoostingClassifier(max_iter=150, max_depth=3, random_state=seed)
                    atk.fit(np.vstack(feats), np.concatenate(labs))
                    auc_s, adv_s, tpr_s = attack_summary(lab, atk.predict_proba(A)[:, 1])
                    rows.append(dict(N=N, seed=seed, model=name, epsilon=("inf" if eps is None else eps),
                                     auc_loss=auc_l, adv_loss=adv_l, tpr1_loss=tpr_l,
                                     auc_shadow=auc_s, adv_shadow=adv_s, tpr1_shadow=tpr_s))
            print("E5 N", N, "seed", seed, flush=True)
        pd.DataFrame(rows).to_csv("results/e5_membership_scale.csv", index=False)


# ---------------------------------------------------------------- E6
GRID = np.linspace(0.01, 0.60, 120)        # public grid of thresholds


def private_threshold(y_val, p_val, eps_t, rng, fp_cost=0.15):
    """Exponential mechanism; utility u(t) = TP(t) - 0.15*FP(t), sensitivity 1."""
    u = np.array([np.sum((p_val >= t) & (y_val == 1)) - fp_cost * np.sum((p_val >= t) & (y_val == 0)) for t in GRID])
    w = eps_t * (u - u.max()) / 2.0
    pr = np.exp(w) / np.exp(w).sum()
    return GRID[rng.choice(len(GRID), p=pr)]


def e6():
    rows = []
    for seed in range(10):
        df, y = generate(40000, seed=seed)
        X = normalize(df)
        (Xa, ya), (Xv, yv), (Xt, yt) = split(X, y, seed, 20000, 4000)
        rng = np.random.default_rng(900 + seed)
        for eps in [1, 2, 4, 8]:
            m = model("LR", eps, X.shape[1], seed).fit(Xa, ya)
            pv, pt = m.predict_proba(Xv)[:, 1], m.predict_proba(Xt)[:, 1]
            base = metrics(yv, pv, yt, pt)
            for eps_t in [0.1, 0.5]:
                for rep in range(5):
                    t = private_threshold(yv, pv, eps_t, rng)
                    yh = pt >= t
                    rows.append(dict(seed=seed, rep=rep, epsilon=eps, eps_t=eps_t, eps_total=eps + eps_t,
                                     f1_non_private=base["f1"], f1_private=f1_score(yt, yh, zero_division=0),
                                     precision_private=precision_score(yt, yh, zero_division=0),
                                     recall_private=recall_score(yt, yh, zero_division=0)))
        print("E6 seed", seed, flush=True)
    pd.DataFrame(rows).to_csv("results/e6_private_threshold.csv", index=False)


if __name__ == "__main__":
    t0 = time.time()
    for f in sys.argv[1:] or ["e4", "e6", "e5"]:
        globals()[f]()
    print("total time (s):", round(time.time() - t0, 1))
