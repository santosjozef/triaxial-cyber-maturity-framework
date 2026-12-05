"""Experiments E1-E3 of the paper.

E1: detection utility vs. privacy budget (epsilon), 3 model families.
E2: empirical leakage via membership-inference attack (loss threshold, Yeom et al.).
E3: data minimization (irrelevant variables) x differential privacy.
Outputs: results/*.csv
"""
import os, sys, time, warnings, json
import numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.naive_bayes import GaussianNB
from sklearn.metrics import (roc_auc_score, average_precision_score, f1_score,
                             precision_score, recall_score, accuracy_score, roc_curve)
import diffprivlib.models as dp
from diffprivlib.utils import PrivacyLeakWarning, DiffprivlibCompatibilityWarning
from generator import generate, normalize

warnings.filterwarnings("ignore")
os.makedirs("results", exist_ok=True)
EPS = [0.1, 0.25, 0.5, 1, 2, 4, 8]
SEEDS = list(range(10))


def model(name, eps, d, seed):
    if name == "LR":
        return LogisticRegression(max_iter=3000, C=1.0) if eps is None else \
            dp.LogisticRegression(epsilon=eps, data_norm=np.sqrt(d), C=1.0, max_iter=3000, random_state=seed)
    if name == "NB":
        return GaussianNB() if eps is None else \
            dp.GaussianNB(epsilon=eps, bounds=(np.zeros(d), np.ones(d)), random_state=seed)
    if name == "RF":
        return RandomForestClassifier(n_estimators=100, random_state=seed, n_jobs=-1) if eps is None else \
            dp.RandomForestClassifier(epsilon=eps, n_estimators=50, max_depth=6, bounds=(np.zeros(d), np.ones(d)),
                                      classes=[0, 1], random_state=seed)
    raise ValueError(name)


def metrics(y_val, p_val, y_te, p_te):
    # threshold chosen on the validation set (maximizes F1)
    ths = np.unique(np.quantile(p_val, np.linspace(0.5, 0.999, 200)))
    f1s = [f1_score(y_val, p_val >= t, zero_division=0) for t in ths]
    t = ths[int(np.argmax(f1s))]
    yh = p_te >= t
    return dict(auc_roc=roc_auc_score(y_te, p_te), auc_pr=average_precision_score(y_te, p_te),
                f1=f1_score(y_te, yh, zero_division=0), precision=precision_score(y_te, yh, zero_division=0),
                recall=recall_score(y_te, yh, zero_division=0), accuracy=accuracy_score(y_te, yh),
                prevalence=y_te.mean())


def split(X, y, seed, n_train, n_val):
    rng = np.random.default_rng(1000 + seed)
    idx = rng.permutation(len(y))
    a, b = idx[:n_train], idx[n_train:n_train + n_val]
    c = idx[n_train + n_val:]
    return (X[a], y[a]), (X[b], y[b]), (X[c], y[c])


def e1():
    rows = []
    for seed in SEEDS:
        df, y = generate(40000, seed=seed)
        X = normalize(df)
        (Xa, ya), (Xv, yv), (Xt, yt) = split(X, y, seed, 20000, 4000)
        d = X.shape[1]
        for name in ["LR", "NB", "RF"]:
            for eps in [None] + EPS:
                m = model(name, eps, d, seed).fit(Xa, ya)
                r = metrics(yv, m.predict_proba(Xv)[:, 1], yt, m.predict_proba(Xt)[:, 1])
                rows.append(dict(seed=seed, model=name, epsilon=("inf" if eps is None else eps), **r))
        print("E1 seed", seed, flush=True)
    pd.DataFrame(rows).to_csv("results/e1_utility.csv", index=False)


def membership_attack(m, Xm, ym, Xn, yn):
    """Loss-threshold attack (Yeom et al., 2018): lower loss => 'member'."""
    def loss(X, y):
        p = np.clip(m.predict_proba(X)[:, 1], 1e-6, 1 - 1e-6)
        return -(y * np.log(p) + (1 - y) * np.log(1 - p))
    s = np.r_[-loss(Xm, ym), -loss(Xn, yn)]
    lab = np.r_[np.ones(len(ym)), np.zeros(len(yn))]
    fpr, tpr, _ = roc_curve(lab, s)
    return roc_auc_score(lab, s), float(np.max(tpr - fpr))


def e2():
    rows = []
    for seed in range(20):
        df, y = generate(6000, seed=500 + seed)
        X = normalize(df)
        rng = np.random.default_rng(seed)
        idx = rng.permutation(len(y))
        mem, non = idx[:1000], idx[1000:2000]
        d = X.shape[1]
        for name in ["LR", "RF"]:
            for eps in [None] + EPS:
                m = model(name, eps, d, seed).fit(X[mem], y[mem])
                auc_mia, adv = membership_attack(m, X[mem], y[mem], X[non], y[non])
                p = m.predict_proba(X[2000:])[:, 1]
                rows.append(dict(seed=seed, model=name, epsilon=("inf" if eps is None else eps),
                                 auc_attack=auc_mia, advantage=adv,
                                 auc_roc_test=roc_auc_score(y[2000:], p)))
        print("E2 seed", seed, flush=True)
    pd.DataFrame(rows).to_csv("results/e2_membership.csv", index=False)


def e3():
    rows = []
    for seed in SEEDS:
        for k in [0, 16, 48]:
            df, y = generate(40000, n_irrelevant=k, seed=seed)
            X = normalize(df)
            (Xa, ya), (Xv, yv), (Xt, yt) = split(X, y, seed, 20000, 4000)
            d = X.shape[1]
            for eps in [None, 0.25, 0.5, 1, 2, 4]:
                m = model("LR", eps, d, seed).fit(Xa, ya)
                r = metrics(yv, m.predict_proba(Xv)[:, 1], yt, m.predict_proba(Xt)[:, 1])
                rows.append(dict(seed=seed, dimension=d, irrelevant=k,
                                 epsilon=("inf" if eps is None else eps), **r))
        print("E3 seed", seed, flush=True)
    pd.DataFrame(rows).to_csv("results/e3_minimization.csv", index=False)


if __name__ == "__main__":
    t0 = time.time()
    for f in sys.argv[1:] or ["e1", "e2", "e3"]:
        globals()[f]()
    print("total time (s):", round(time.time() - t0, 1))
