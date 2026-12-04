"""Experimentos E1-E3 do artigo.

E1: utilidade de deteccao vs. orcamento de privacidade (epsilon), 3 familias de modelo.
E2: vazamento empirico por ataque de inferencia de pertencimento (perda, Yeom et al.).
E3: minimizacao de dados (variaveis irrelevantes) x privacidade diferencial.
Saidas: resultados/*.csv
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
from gerador import gerar, normalizar

warnings.filterwarnings("ignore")
os.makedirs("resultados", exist_ok=True)
EPS = [0.1, 0.25, 0.5, 1, 2, 4, 8]
SEEDS = list(range(10))


def modelo(nome, eps, d, seed):
    if nome == "RL":
        return LogisticRegression(max_iter=3000, C=1.0) if eps is None else \
            dp.LogisticRegression(epsilon=eps, data_norm=np.sqrt(d), C=1.0, max_iter=3000, random_state=seed)
    if nome == "NB":
        return GaussianNB() if eps is None else \
            dp.GaussianNB(epsilon=eps, bounds=(np.zeros(d), np.ones(d)), random_state=seed)
    if nome == "RF":
        return RandomForestClassifier(n_estimators=100, random_state=seed, n_jobs=-1) if eps is None else \
            dp.RandomForestClassifier(epsilon=eps, n_estimators=50, max_depth=6, bounds=(np.zeros(d), np.ones(d)),
                                      classes=[0, 1], random_state=seed)
    raise ValueError(nome)


def metricas(y_val, p_val, y_te, p_te):
    # limiar escolhido no conjunto de validacao (maximiza F1)
    ths = np.unique(np.quantile(p_val, np.linspace(0.5, 0.999, 200)))
    f1s = [f1_score(y_val, p_val >= t, zero_division=0) for t in ths]
    t = ths[int(np.argmax(f1s))]
    yh = p_te >= t
    return dict(auc_roc=roc_auc_score(y_te, p_te), auc_pr=average_precision_score(y_te, p_te),
                f1=f1_score(y_te, yh, zero_division=0), precisao=precision_score(y_te, yh, zero_division=0),
                revocacao=recall_score(y_te, yh, zero_division=0), acuracia=accuracy_score(y_te, yh),
                prevalencia=y_te.mean())


def dividir(X, y, seed, n_treino, n_val):
    rng = np.random.default_rng(1000 + seed)
    idx = rng.permutation(len(y))
    a, b = idx[:n_treino], idx[n_treino:n_treino + n_val]
    c = idx[n_treino + n_val:]
    return (X[a], y[a]), (X[b], y[b]), (X[c], y[c])


def e1():
    linhas = []
    for seed in SEEDS:
        df, y = gerar(40000, seed=seed)
        X = normalizar(df)
        (Xa, ya), (Xv, yv), (Xt, yt) = dividir(X, y, seed, 20000, 4000)
        d = X.shape[1]
        for nome in ["RL", "NB", "RF"]:
            for eps in [None] + EPS:
                m = modelo(nome, eps, d, seed).fit(Xa, ya)
                r = metricas(yv, m.predict_proba(Xv)[:, 1], yt, m.predict_proba(Xt)[:, 1])
                linhas.append(dict(seed=seed, modelo=nome, epsilon=("inf" if eps is None else eps), **r))
        print("E1 seed", seed, flush=True)
    pd.DataFrame(linhas).to_csv("resultados/e1_utilidade.csv", index=False)


def ataque_pertencimento(m, Xm, ym, Xn, yn):
    """Ataque por limiar de perda (Yeom et al., 2018): menor perda => 'membro'."""
    def perda(X, y):
        p = np.clip(m.predict_proba(X)[:, 1], 1e-6, 1 - 1e-6)
        return -(y * np.log(p) + (1 - y) * np.log(1 - p))
    s = np.r_[-perda(Xm, ym), -perda(Xn, yn)]
    lab = np.r_[np.ones(len(ym)), np.zeros(len(yn))]
    fpr, tpr, _ = roc_curve(lab, s)
    return roc_auc_score(lab, s), float(np.max(tpr - fpr))


def e2():
    linhas = []
    for seed in range(20):
        df, y = gerar(6000, seed=500 + seed)
        X = normalizar(df)
        rng = np.random.default_rng(seed)
        idx = rng.permutation(len(y))
        mem, non = idx[:1000], idx[1000:2000]
        d = X.shape[1]
        for nome in ["RL", "RF"]:
            for eps in [None] + EPS:
                m = modelo(nome, eps, d, seed).fit(X[mem], y[mem])
                auc_mia, adv = ataque_pertencimento(m, X[mem], y[mem], X[non], y[non])
                p = m.predict_proba(X[2000:])[:, 1]
                linhas.append(dict(seed=seed, modelo=nome, epsilon=("inf" if eps is None else eps),
                                   auc_ataque=auc_mia, vantagem=adv,
                                   auc_roc_teste=roc_auc_score(y[2000:], p)))
        print("E2 seed", seed, flush=True)
    pd.DataFrame(linhas).to_csv("resultados/e2_pertencimento.csv", index=False)


def e3():
    linhas = []
    for seed in SEEDS:
        for k in [0, 16, 48]:
            df, y = gerar(40000, n_irrelevantes=k, seed=seed)
            X = normalizar(df)
            (Xa, ya), (Xv, yv), (Xt, yt) = dividir(X, y, seed, 20000, 4000)
            d = X.shape[1]
            for eps in [None, 0.25, 0.5, 1, 2, 4]:
                m = modelo("RL", eps, d, seed).fit(Xa, ya)
                r = metricas(yv, m.predict_proba(Xv)[:, 1], yt, m.predict_proba(Xt)[:, 1])
                linhas.append(dict(seed=seed, dimensao=d, irrelevantes=k,
                                   epsilon=("inf" if eps is None else eps), **r))
        print("E3 seed", seed, flush=True)
    pd.DataFrame(linhas).to_csv("resultados/e3_minimizacao.csv", index=False)


if __name__ == "__main__":
    t0 = time.time()
    for f in sys.argv[1:] or ["e1", "e2", "e3"]:
        globals()[f]()
    print("tempo total (s):", round(time.time() - t0, 1))
