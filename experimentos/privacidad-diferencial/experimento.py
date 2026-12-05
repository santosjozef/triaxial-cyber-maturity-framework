"""Experimentos E1-E3 del articulo.

E1: utilidad de deteccion vs. presupuesto de privacidad (epsilon), 3 familias de modelo.
E2: filtracion empirica por ataque de inferencia de pertenencia (perdida, Yeom et al.).
E3: minimizacion de datos (variables irrelevantes) x privacidad diferencial.
Salidas: resultados/*.csv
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
from generador import generar, normalizar

warnings.filterwarnings("ignore")
os.makedirs("resultados", exist_ok=True)
EPS = [0.1, 0.25, 0.5, 1, 2, 4, 8]
SEEDS = list(range(10))


def modelo(nombre, eps, d, seed):
    if nombre == "RL":
        return LogisticRegression(max_iter=3000, C=1.0) if eps is None else \
            dp.LogisticRegression(epsilon=eps, data_norm=np.sqrt(d), C=1.0, max_iter=3000, random_state=seed)
    if nombre == "NB":
        return GaussianNB() if eps is None else \
            dp.GaussianNB(epsilon=eps, bounds=(np.zeros(d), np.ones(d)), random_state=seed)
    if nombre == "RF":
        return RandomForestClassifier(n_estimators=100, random_state=seed, n_jobs=-1) if eps is None else \
            dp.RandomForestClassifier(epsilon=eps, n_estimators=50, max_depth=6, bounds=(np.zeros(d), np.ones(d)),
                                      classes=[0, 1], random_state=seed)
    raise ValueError(nombre)


def metricas(y_val, p_val, y_te, p_te):
    # umbral elegido en el conjunto de validacion (maximiza F1)
    ths = np.unique(np.quantile(p_val, np.linspace(0.5, 0.999, 200)))
    f1s = [f1_score(y_val, p_val >= t, zero_division=0) for t in ths]
    t = ths[int(np.argmax(f1s))]
    yh = p_te >= t
    return dict(auc_roc=roc_auc_score(y_te, p_te), auc_pr=average_precision_score(y_te, p_te),
                f1=f1_score(y_te, yh, zero_division=0), precision=precision_score(y_te, yh, zero_division=0),
                exhaustividad=recall_score(y_te, yh, zero_division=0), exactitud=accuracy_score(y_te, yh),
                prevalencia=y_te.mean())


def dividir(X, y, seed, n_entren, n_val):
    rng = np.random.default_rng(1000 + seed)
    idx = rng.permutation(len(y))
    a, b = idx[:n_entren], idx[n_entren:n_entren + n_val]
    c = idx[n_entren + n_val:]
    return (X[a], y[a]), (X[b], y[b]), (X[c], y[c])


def e1():
    filas = []
    for seed in SEEDS:
        df, y = generar(40000, seed=seed)
        X = normalizar(df)
        (Xa, ya), (Xv, yv), (Xt, yt) = dividir(X, y, seed, 20000, 4000)
        d = X.shape[1]
        for nombre in ["RL", "NB", "RF"]:
            for eps in [None] + EPS:
                m = modelo(nombre, eps, d, seed).fit(Xa, ya)
                r = metricas(yv, m.predict_proba(Xv)[:, 1], yt, m.predict_proba(Xt)[:, 1])
                filas.append(dict(seed=seed, modelo=nombre, epsilon=("inf" if eps is None else eps), **r))
        print("E1 seed", seed, flush=True)
    pd.DataFrame(filas).to_csv("resultados/e1_utilidad.csv", index=False)


def ataque_pertenencia(m, Xm, ym, Xn, yn):
    """Ataque por umbral de perdida (Yeom et al., 2018): menor perdida => 'miembro'."""
    def perdida(X, y):
        p = np.clip(m.predict_proba(X)[:, 1], 1e-6, 1 - 1e-6)
        return -(y * np.log(p) + (1 - y) * np.log(1 - p))
    s = np.r_[-perdida(Xm, ym), -perdida(Xn, yn)]
    lab = np.r_[np.ones(len(ym)), np.zeros(len(yn))]
    fpr, tpr, _ = roc_curve(lab, s)
    return roc_auc_score(lab, s), float(np.max(tpr - fpr))


def e2():
    filas = []
    for seed in range(20):
        df, y = generar(6000, seed=500 + seed)
        X = normalizar(df)
        rng = np.random.default_rng(seed)
        idx = rng.permutation(len(y))
        mem, non = idx[:1000], idx[1000:2000]
        d = X.shape[1]
        for nombre in ["RL", "RF"]:
            for eps in [None] + EPS:
                m = modelo(nombre, eps, d, seed).fit(X[mem], y[mem])
                auc_mia, adv = ataque_pertenencia(m, X[mem], y[mem], X[non], y[non])
                p = m.predict_proba(X[2000:])[:, 1]
                filas.append(dict(seed=seed, modelo=nombre, epsilon=("inf" if eps is None else eps),
                                  auc_ataque=auc_mia, ventaja=adv,
                                  auc_roc_prueba=roc_auc_score(y[2000:], p)))
        print("E2 seed", seed, flush=True)
    pd.DataFrame(filas).to_csv("resultados/e2_pertenencia.csv", index=False)


def e3():
    filas = []
    for seed in SEEDS:
        for k in [0, 16, 48]:
            df, y = generar(40000, n_irrelevantes=k, seed=seed)
            X = normalizar(df)
            (Xa, ya), (Xv, yv), (Xt, yt) = dividir(X, y, seed, 20000, 4000)
            d = X.shape[1]
            for eps in [None, 0.25, 0.5, 1, 2, 4]:
                m = modelo("RL", eps, d, seed).fit(Xa, ya)
                r = metricas(yv, m.predict_proba(Xv)[:, 1], yt, m.predict_proba(Xt)[:, 1])
                filas.append(dict(seed=seed, dimension=d, irrelevantes=k,
                                  epsilon=("inf" if eps is None else eps), **r))
        print("E3 seed", seed, flush=True)
    pd.DataFrame(filas).to_csv("resultados/e3_minimizacion.csv", index=False)


if __name__ == "__main__":
    t0 = time.time()
    for f in sys.argv[1:] or ["e1", "e2", "e3"]:
        globals()[f]()
    print("tiempo total (s):", round(time.time() - t0, 1))
