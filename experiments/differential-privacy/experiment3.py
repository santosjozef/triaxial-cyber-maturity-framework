"""Experiments of the final paper (response to the review report, part 2).

P1: longitudinal data (12 months per user) -- random per-record split vs.
    user-grouped split; measures the optimism of the random split.
P2: per-person privacy -- same per-person budget (eps_p), obtained by
    (a) all 12 months with eps_r = eps_p/12 (group privacy),
    (b) contribution bounding to k = 3 months per user with eps_r = eps_p/3,
    (c) k = 1 month per user with eps_r = eps_p.
P3: person-level membership inference (the attacker decides whether the
    user took part in training, aggregating the loss over their months).
E1b: capacity control -- non-private forest with 50 trees and depth 6.
Outputs in results/p1_split.csv, p2_person.csv, p3_person_membership.csv, e1b_rf_control.csv
"""
import sys, time, warnings
import numpy as np, pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score, average_precision_score, roc_curve
from generator import generate, normalize
from experiment import model, metrics, split

warnings.filterwarnings("ignore")
T = 12
DYNAMIC = ["T1_failed_logins", "T2_off_hours_login_frac", "T3_new_devices", "T4_impossible_travel",
           "P1_phishing_sim_failure_rate", "P2_urgent_click_time_min", "D1_password_reset_tickets"]


def logit(df):
    return (-4.35 + 2.2 * df["P1_phishing_sim_failure_rate"] - 0.006 * df["P2_urgent_click_time_min"]
            - 0.15 * (df["P3_self_efficacy"] - 3) + 0.0012 * df["O1_days_since_training"]
            + 1.3 * df["O2_cti_exposed_credential"] - 0.2 * df["O3_policy_signed"]
            + 0.12 * df["D1_password_reset_tickets"] - 0.3 * df["D2_sso_adopted"] + 0.45 * df["D3_unmanaged_byod"]
            + 0.35 * df["D4_shadow_it"] + 0.06 * df["T1_failed_logins"] + 2.0 * df["T2_off_hours_login_frac"]
            + 0.25 * df["T3_new_devices"] + 1.0 * df["T4_impossible_travel"] - 0.9 * df["T5_mfa_enabled"]
            + 0.35 * df["T6_privilege_level"] + 1.2 * df["O2_cti_exposed_credential"] * (1 - df["T5_mfa_enabled"])
            + 1.5 * df["T4_impossible_travel"] * (1 - df["T5_mfa_enabled"])).to_numpy()


def generate_panel(U, seed=0, rho=0.6, effect_sd=0.9, intercept=-0.55):
    """U users x 12 months. Static variables fixed per user; dynamic ones with persistence rho;
    credential exposure is 'sticky'; user random effect on the logit (simulation assumptions)."""
    rng = np.random.default_rng(50_000 + seed)
    base, _ = generate(U, seed=60_000 + seed)
    b = rng.normal(0, effect_sd, U)
    exposed = base["O2_cti_exposed_credential"].to_numpy().copy()
    days = base["O1_days_since_training"].to_numpy().copy()
    parts = []
    for m in range(T):
        month, _ = generate(U, seed=70_000 + 100 * seed + m)
        df = base.copy()
        for c in DYNAMIC:
            if c in ("T4_impossible_travel", "T3_new_devices", "T1_failed_logins", "D1_password_reset_tickets"):
                df[c] = np.where(rng.uniform(size=U) < rho, base[c], month[c])
            else:
                df[c] = rho * base[c] + (1 - rho) * month[c]
        exposed = np.maximum(exposed, rng.binomial(1, 0.006, U))
        trained = rng.uniform(size=U) < 1 / 18
        days = np.where(trained, 0, np.minimum(days + 30, 730))
        df["O2_cti_exposed_credential"] = exposed
        df["O1_days_since_training"] = days
        z = logit(df) + b + intercept
        df["y"] = rng.binomial(1, 1 / (1 + np.exp(-z)))
        df["user"] = np.arange(U)
        df["month"] = m
        parts.append(df)
    d = pd.concat(parts, ignore_index=True)
    y = d.pop("y").to_numpy(); u = d.pop("user").to_numpy(); d.pop("month")
    return normalize(d), y, u


def split_users(U, seed, f_tr=0.5, f_va=0.1):
    rng = np.random.default_rng(800 + seed)
    p = rng.permutation(U)
    a, b = int(f_tr * U), int((f_tr + f_va) * U)
    return p[:a], p[a:b], p[b:]


def p1(U=4000):
    rows = []
    for seed in range(10):
        X, y, u = generate_panel(U, seed)
        # (i) random per-record split
        n = len(y); n_tr, n_va = n // 2, n // 10
        (Xa, ya), (Xv, yv), (Xt, yt) = split(X, y, seed, n_tr, n_va)
        # (ii) user-grouped split
        ua, uv, ut = split_users(U, seed)
        ma, mv, mt = np.isin(u, ua), np.isin(u, uv), np.isin(u, ut)
        for name, eps in [("LR", None), ("RF", None), ("RFc", None), ("LR", 8), ("LR", 4)]:
            for div, (A, V, Te) in {"random": ((Xa, ya), (Xv, yv), (Xt, yt)),
                                    "grouped": ((X[ma], y[ma]), (X[mv], y[mv]), (X[mt], y[mt]))}.items():
                m = rf_control(seed) if name == "RFc" else model(name, eps, X.shape[1], seed)
                m.fit(*A)
                r = metrics(V[1], m.predict_proba(V[0])[:, 1], Te[1], m.predict_proba(Te[0])[:, 1])
                rows.append(dict(seed=seed, model=name, epsilon=("inf" if eps is None else eps), split=div, **r))
        print("P1 seed", seed, "prev", round(y.mean(), 4), flush=True)
    pd.DataFrame(rows).to_csv("results/p1_split.csv", index=False)


def sample_months(u, k, rng):
    """Keeps at most k records (months) per user."""
    idx = []
    for usr in np.unique(u):
        pos = np.flatnonzero(u == usr)
        idx.append(rng.choice(pos, size=min(k, len(pos)), replace=False))
    return np.concatenate(idx)


def p2(U=4000):
    rows = []
    for seed in range(10):
        X, y, u = generate_panel(U, seed)
        ua, uv, ut = split_users(U, seed)
        ma, mv, mt = np.isin(u, ua), np.isin(u, uv), np.isin(u, ut)
        Xa, ya, uA = X[ma], y[ma], u[ma]
        rng = np.random.default_rng(900 + seed)
        sub = {k: sample_months(uA, k, rng) for k in (1, 3)}
        for name in ["LR", "NB"]:
            m = model(name, None, X.shape[1], seed).fit(Xa, ya)
            r = metrics(y[mv], m.predict_proba(X[mv])[:, 1], y[mt], m.predict_proba(X[mt])[:, 1])
            rows.append(dict(seed=seed, model=name, eps_person="inf", strategy="no DP (12 months)", k=12, eps_record="inf", **r))
            for eps_p in [1, 2, 4, 8]:
                for k in (12, 3, 1):
                    idx = np.arange(len(ya)) if k == 12 else sub[k]
                    eps_r = eps_p / k
                    m = model(name, eps_r, X.shape[1], seed).fit(Xa[idx], ya[idx])
                    r = metrics(y[mv], m.predict_proba(X[mv])[:, 1], y[mt], m.predict_proba(X[mt])[:, 1])
                    rows.append(dict(seed=seed, model=name, eps_person=eps_p, strategy=f"k={k}", k=k, eps_record=eps_r, **r))
        print("P2 seed", seed, flush=True)
    pd.DataFrame(rows).to_csv("results/p2_person.csv", index=False)


def tpr_at_fpr(lab, s, target=0.01):
    fpr, tpr, _ = roc_curve(lab, s)
    return float(np.max(tpr[fpr <= target]))


def p3(U=4000):
    """Person-level membership: members = training users; non-members = test users."""
    rows = []
    for seed in range(10):
        X, y, u = generate_panel(U, seed)
        ua, uv, ut = split_users(U, seed)
        ma = np.isin(u, ua)
        Xa, ya, uA = X[ma], y[ma], u[ma]
        rng = np.random.default_rng(950 + seed)
        k1 = sample_months(uA, 1, rng)
        cand = np.r_[ua, ut]
        lab = np.r_[np.ones(len(ua)), np.zeros(len(ut))]
        configs = [("RF", None, 12, None), ("LR", None, 12, None),
                   ("LR", 8 / 12, 12, "eps_person=8, k=12"), ("LR", 8, 1, "eps_person=8, k=1"),
                   ("LR", 8, 12, "eps_record=8, k=12 (eps_person=96)")]
        for name, eps, k, lbl in configs:
            idx = np.arange(len(ya)) if k == 12 else k1
            m = model(name, eps, X.shape[1], seed).fit(Xa[idx], ya[idx])
            p1_ = np.clip(m.predict_proba(X)[:, 1], 1e-6, 1 - 1e-6)
            loss = -np.log(np.where(y == 1, p1_, 1 - p1_))
            mean = pd.Series(loss).groupby(u).mean()
            s = -mean.loc[cand].to_numpy()            # lower mean loss -> more likely a member
            fpr, tpr, _ = roc_curve(lab, s)
            rows.append(dict(seed=seed, model=name, config=lbl or "no DP", auc=roc_auc_score(lab, s),
                             advantage=float(np.max(tpr - fpr)), tpr1=tpr_at_fpr(lab, s)))
        print("P3 seed", seed, flush=True)
    pd.DataFrame(rows).to_csv("results/p3_person_membership.csv", index=False)


def rf_control(seed):
    return RandomForestClassifier(n_estimators=50, max_depth=6, random_state=seed, n_jobs=-1)


def e1b():
    rows = []
    for seed in range(10):
        df, y = generate(40000, seed=seed)
        X = normalize(df)
        (Xa, ya), (Xv, yv), (Xt, yt) = split(X, y, seed, 20000, 4000)
        m = rf_control(seed).fit(Xa, ya)
        rows.append(dict(seed=seed, model="RF 50x6 no DP", **metrics(yv, m.predict_proba(Xv)[:, 1], yt, m.predict_proba(Xt)[:, 1])))
    pd.DataFrame(rows).to_csv("results/e1b_rf_control.csv", index=False)
    print("E1b ok", flush=True)


if __name__ == "__main__":
    t0 = time.time()
    for f in sys.argv[1:] or ["e1b", "p1", "p2", "p3"]:
        globals()[f]()
    print("total time (s):", round(time.time() - t0, 1))
