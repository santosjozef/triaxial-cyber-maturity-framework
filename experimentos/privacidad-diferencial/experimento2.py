"""Experimentos complementarios E4-E6 (respuesta al dictamen de revision).

E4: escenario generador NO lineal (reglas con umbrales e interacciones de orden 2 y 3),
    para probar si la ventaja de la regresion logistica es un artefacto del generador logistico.
E5: auditoria de pertenencia con N = 1.000, 5.000 y 20.000 miembros, con
    (a) ataque por umbral de perdida (Yeom et al.) y (b) ataque con modelos sombra
    (Shokri et al.), reportando AUC, ventaja y TPR al 1% de FPR.
E6: eleccion privada del umbral de decision (mecanismo exponencial, eps_t = 0,1 o 0,5),
    descontada del presupuesto, comparada con la eleccion no privada.
Salidas: resultados/e4_no_lineal.csv, e5_pertenencia_escala.csv, e6_umbral_privado.csv
"""
import os, sys, time, warnings
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score, roc_curve, f1_score, precision_score, recall_score
from generador import generar, normalizar
from experimento import modelo, metricas, dividir

warnings.filterwarnings("ignore")
os.makedirs("resultados", exist_ok=True)


# ---------------------------------------------------------------- E4
def generar_nl(n, seed=0):
    """Mismas 16 variables; etiqueta definida por reglas de arbol (supuestos de simulacion)."""
    df, _ = generar(n, seed=seed)
    rng = np.random.default_rng(10_000 + seed)
    r = lambda c: df[c].to_numpy()
    z = (-4.6
         + 2.4 * ((r("P1_tasa_fallo_simulacion_phishing") > 0.35) & (r("O1_dias_desde_capacitacion") > 300) & (r("P3_autoeficacia") < 3.2))
         + 2.6 * ((r("O2_credencial_expuesta_cti") == 1) & (r("T5_mfa_activo") == 0))
         + 2.3 * ((r("T4_viaje_imposible") == 1) & (r("T5_mfa_activo") == 0))
         + 1.6 * ((r("T1_fallos_login") > 5) & (r("D2_sso_adoptado") == 0))
         + 1.4 * ((r("T3_nuevos_dispositivos") >= 2) & (r("D3_byod_no_gestionado") == 1))
         + 1.3 * ((r("T6_nivel_privilegio") == 2) & (r("T2_frac_login_fuera_horario") > 0.2))
         + 1.1 * (r("D3_byod_no_gestionado") != r("D4_shadow_it"))          # XOR
         + 0.9 * (r("P2_tiempo_clic_urgente_min") < 8))
    y = rng.binomial(1, 1 / (1 + np.exp(-z)))
    return df, y


def e4():
    filas = []
    for seed in range(10):
        df, y = generar_nl(40000, seed=seed)
        X = normalizar(df)
        (Xa, ya), (Xv, yv), (Xt, yt) = dividir(X, y, seed, 20000, 4000)
        for nombre in ["RL", "NB", "RF"]:
            for eps in [None, 1, 2, 4, 8]:
                m = modelo(nombre, eps, X.shape[1], seed).fit(Xa, ya)
                r = metricas(yv, m.predict_proba(Xv)[:, 1], yt, m.predict_proba(Xt)[:, 1])
                filas.append(dict(seed=seed, modelo=nombre, epsilon=("inf" if eps is None else eps), **r))
        print("E4 seed", seed, flush=True)
    pd.DataFrame(filas).to_csv("resultados/e4_no_lineal.csv", index=False)


# ---------------------------------------------------------------- E5
def tpr_a_fpr(lab, s, objetivo=0.01):
    fpr, tpr, _ = roc_curve(lab, s)
    return float(np.max(tpr[fpr <= objetivo])) if np.any(fpr <= objetivo) else 0.0


def resumen_ataque(lab, s):
    fpr, tpr, _ = roc_curve(lab, s)
    return roc_auc_score(lab, s), float(np.max(tpr - fpr)), tpr_a_fpr(lab, s)


def atributos(m, X, y):
    p1 = np.clip(m.predict_proba(X)[:, 1], 1e-6, 1 - 1e-6)
    pv = np.where(y == 1, p1, 1 - p1)                       # confianza en la clase verdadera
    return np.c_[pv, np.log(pv), y, p1]


def e5(tamanos=(1000, 5000, 20000), n_sombras=4):
    filas = []
    for N in tamanos:
        semillas = range(10) if N <= 1000 else range(5)
        for seed in semillas:
            total = 2 * N * (1 + n_sombras)
            df, y = generar(total, seed=7000 + seed + N)
            X = normalizar(df)
            idx = np.random.default_rng(seed).permutation(total)
            bloques = idx.reshape(1 + n_sombras, 2 * N)
            mem, non = bloques[0][:N], bloques[0][N:]
            lab = np.r_[np.ones(N), np.zeros(N)]
            for nombre in ["RL", "RF"]:
                for eps in [None, 1, 4, 8]:
                    objetivo = modelo(nombre, eps, X.shape[1], seed).fit(X[mem], y[mem])
                    # (a) umbral de perdida
                    A = np.r_[atributos(objetivo, X[mem], y[mem]), atributos(objetivo, X[non], y[non])]
                    auc_l, adv_l, tpr_l = resumen_ataque(lab, A[:, 1])
                    # (b) modelos sombra: el atacante conoce la distribucion y entrena copias del objetivo
                    feats, labs = [], []
                    for k in range(1, 1 + n_sombras):
                        sm, sn = bloques[k][:N], bloques[k][N:]
                        som = modelo(nombre, eps, X.shape[1], 100 * seed + k).fit(X[sm], y[sm])
                        feats += [atributos(som, X[sm], y[sm]), atributos(som, X[sn], y[sn])]
                        labs += [np.ones(N), np.zeros(N)]
                    atk = HistGradientBoostingClassifier(max_iter=150, max_depth=3, random_state=seed)
                    atk.fit(np.vstack(feats), np.concatenate(labs))
                    auc_s, adv_s, tpr_s = resumen_ataque(lab, atk.predict_proba(A)[:, 1])
                    filas.append(dict(N=N, seed=seed, modelo=nombre, epsilon=("inf" if eps is None else eps),
                                      auc_perdida=auc_l, vent_perdida=adv_l, tpr1_perdida=tpr_l,
                                      auc_sombra=auc_s, vent_sombra=adv_s, tpr1_sombra=tpr_s))
            print("E5 N", N, "seed", seed, flush=True)
        pd.DataFrame(filas).to_csv("resultados/e5_pertenencia_escala.csv", index=False)


# ---------------------------------------------------------------- E6
GRILLA = np.linspace(0.01, 0.60, 120)        # grilla publica de umbrales


def umbral_privado(y_val, p_val, eps_t, rng, costo_fp=0.15):
    """Mecanismo exponencial; utilidad u(t) = VP(t) - 0,15*FP(t), sensibilidad 1."""
    u = np.array([np.sum((p_val >= t) & (y_val == 1)) - costo_fp * np.sum((p_val >= t) & (y_val == 0)) for t in GRILLA])
    w = eps_t * (u - u.max()) / 2.0
    pr = np.exp(w) / np.exp(w).sum()
    return GRILLA[rng.choice(len(GRILLA), p=pr)]


def e6():
    filas = []
    for seed in range(10):
        df, y = generar(40000, seed=seed)
        X = normalizar(df)
        (Xa, ya), (Xv, yv), (Xt, yt) = dividir(X, y, seed, 20000, 4000)
        rng = np.random.default_rng(900 + seed)
        for eps in [1, 2, 4, 8]:
            m = modelo("RL", eps, X.shape[1], seed).fit(Xa, ya)
            pv, pt = m.predict_proba(Xv)[:, 1], m.predict_proba(Xt)[:, 1]
            base = metricas(yv, pv, yt, pt)
            for eps_t in [0.1, 0.5]:
                for rep in range(5):
                    t = umbral_privado(yv, pv, eps_t, rng)
                    yh = pt >= t
                    filas.append(dict(seed=seed, rep=rep, epsilon=eps, eps_t=eps_t, eps_total=eps + eps_t,
                                      f1_no_privado=base["f1"], f1_privado=f1_score(yt, yh, zero_division=0),
                                      precision_privado=precision_score(yt, yh, zero_division=0),
                                      exhaustividad_privado=recall_score(yt, yh, zero_division=0)))
        print("E6 seed", seed, flush=True)
    pd.DataFrame(filas).to_csv("resultados/e6_umbral_privado.csv", index=False)


if __name__ == "__main__":
    t0 = time.time()
    for f in sys.argv[1:] or ["e4", "e6", "e5"]:
        globals()[f]()
    print("tiempo total (s):", round(time.time() - t0, 1))
