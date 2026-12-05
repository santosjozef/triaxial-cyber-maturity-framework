"""Experimentos del trabajo final (respuesta al dictamen, parte 2).

P1: datos longitudinales (12 meses por usuario) -- division aleatoria por registro x
    division agrupada por usuario; mide el optimismo de la division aleatoria.
P2: privacidad por persona -- mismo presupuesto por persona (eps_p), obtenido por
    (a) los 12 meses con eps_r = eps_p/12 (privacidad de grupo),
    (b) limitacion de contribucion a k = 3 meses por usuario con eps_r = eps_p/3,
    (c) k = 1 mes por usuario con eps_r = eps_p.
P3: inferencia de pertenencia a nivel de persona (el atacante decide si el
    usuario participo en el entrenamiento, agregando la perdida de sus meses).
E1b: control de capacidad -- bosque no privado con 50 arboles y profundidad 6.
Salidas en resultados/p1_division.csv, p2_persona.csv, p3_pertenencia_persona.csv, e1b_rf_control.csv
"""
import sys, time, warnings
import numpy as np, pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score, average_precision_score, roc_curve
from generador import generar, normalizar
from experimento import modelo, metricas, dividir

warnings.filterwarnings("ignore")
T = 12
DINAMICAS = ["T1_fallos_login", "T2_frac_login_fuera_horario", "T3_nuevos_dispositivos", "T4_viaje_imposible",
             "P1_tasa_fallo_simulacion_phishing", "P2_tiempo_clic_urgente_min", "D1_tickets_reset_contrasena"]


def logit(df):
    return (-4.35 + 2.2 * df["P1_tasa_fallo_simulacion_phishing"] - 0.006 * df["P2_tiempo_clic_urgente_min"]
            - 0.15 * (df["P3_autoeficacia"] - 3) + 0.0012 * df["O1_dias_desde_capacitacion"]
            + 1.3 * df["O2_credencial_expuesta_cti"] - 0.2 * df["O3_politica_firmada"]
            + 0.12 * df["D1_tickets_reset_contrasena"] - 0.3 * df["D2_sso_adoptado"] + 0.45 * df["D3_byod_no_gestionado"]
            + 0.35 * df["D4_shadow_it"] + 0.06 * df["T1_fallos_login"] + 2.0 * df["T2_frac_login_fuera_horario"]
            + 0.25 * df["T3_nuevos_dispositivos"] + 1.0 * df["T4_viaje_imposible"] - 0.9 * df["T5_mfa_activo"]
            + 0.35 * df["T6_nivel_privilegio"] + 1.2 * df["O2_credencial_expuesta_cti"] * (1 - df["T5_mfa_activo"])
            + 1.5 * df["T4_viaje_imposible"] * (1 - df["T5_mfa_activo"])).to_numpy()


def generar_panel(U, seed=0, rho=0.6, de_efecto=0.9, intercepto=-0.55):
    """U usuarios x 12 meses. Variables estaticas fijas por usuario; dinamicas con persistencia rho;
    la exposicion de credencial es 'pegajosa'; efecto aleatorio del usuario en el logito (supuestos de simulacion)."""
    rng = np.random.default_rng(50_000 + seed)
    base, _ = generar(U, seed=60_000 + seed)
    b = rng.normal(0, de_efecto, U)
    expuesto = base["O2_credencial_expuesta_cti"].to_numpy().copy()
    dias = base["O1_dias_desde_capacitacion"].to_numpy().copy()
    partes = []
    for m in range(T):
        mes, _ = generar(U, seed=70_000 + 100 * seed + m)
        df = base.copy()
        for c in DINAMICAS:
            if c in ("T4_viaje_imposible", "T3_nuevos_dispositivos", "T1_fallos_login", "D1_tickets_reset_contrasena"):
                df[c] = np.where(rng.uniform(size=U) < rho, base[c], mes[c])
            else:
                df[c] = rho * base[c] + (1 - rho) * mes[c]
        expuesto = np.maximum(expuesto, rng.binomial(1, 0.006, U))
        capacitado = rng.uniform(size=U) < 1 / 18
        dias = np.where(capacitado, 0, np.minimum(dias + 30, 730))
        df["O2_credencial_expuesta_cti"] = expuesto
        df["O1_dias_desde_capacitacion"] = dias
        z = logit(df) + b + intercepto
        df["y"] = rng.binomial(1, 1 / (1 + np.exp(-z)))
        df["usuario"] = np.arange(U)
        df["mes"] = m
        partes.append(df)
    d = pd.concat(partes, ignore_index=True)
    y = d.pop("y").to_numpy(); u = d.pop("usuario").to_numpy(); d.pop("mes")
    return normalizar(d), y, u


def dividir_usuarios(U, seed, f_tr=0.5, f_va=0.1):
    rng = np.random.default_rng(800 + seed)
    p = rng.permutation(U)
    a, b = int(f_tr * U), int((f_tr + f_va) * U)
    return p[:a], p[a:b], p[b:]


def p1(U=4000):
    filas = []
    for seed in range(10):
        X, y, u = generar_panel(U, seed)
        # (i) division aleatoria por registro
        n = len(y); n_tr, n_va = n // 2, n // 10
        (Xa, ya), (Xv, yv), (Xt, yt) = dividir(X, y, seed, n_tr, n_va)
        # (ii) division agrupada por usuario
        ua, uv, ut = dividir_usuarios(U, seed)
        ma, mv, mt = np.isin(u, ua), np.isin(u, uv), np.isin(u, ut)
        for nombre, eps in [("RL", None), ("RF", None), ("RFc", None), ("RL", 8), ("RL", 4)]:
            for div, (A, V, Te) in {"aleatoria": ((Xa, ya), (Xv, yv), (Xt, yt)),
                                    "agrupada": ((X[ma], y[ma]), (X[mv], y[mv]), (X[mt], y[mt]))}.items():
                m = rf_control(seed) if nombre == "RFc" else modelo(nombre, eps, X.shape[1], seed)
                m.fit(*A)
                r = metricas(V[1], m.predict_proba(V[0])[:, 1], Te[1], m.predict_proba(Te[0])[:, 1])
                filas.append(dict(seed=seed, modelo=nombre, epsilon=("inf" if eps is None else eps), division=div, **r))
        print("P1 seed", seed, "prev", round(y.mean(), 4), flush=True)
    pd.DataFrame(filas).to_csv("resultados/p1_division.csv", index=False)


def muestrear_meses(u, k, rng):
    """Conserva como maximo k registros (meses) por usuario."""
    idx = []
    for usr in np.unique(u):
        pos = np.flatnonzero(u == usr)
        idx.append(rng.choice(pos, size=min(k, len(pos)), replace=False))
    return np.concatenate(idx)


def p2(U=4000):
    filas = []
    for seed in range(10):
        X, y, u = generar_panel(U, seed)
        ua, uv, ut = dividir_usuarios(U, seed)
        ma, mv, mt = np.isin(u, ua), np.isin(u, uv), np.isin(u, ut)
        Xa, ya, uA = X[ma], y[ma], u[ma]
        rng = np.random.default_rng(900 + seed)
        sub = {k: muestrear_meses(uA, k, rng) for k in (1, 3)}
        for nombre in ["RL", "NB"]:
            m = modelo(nombre, None, X.shape[1], seed).fit(Xa, ya)
            r = metricas(y[mv], m.predict_proba(X[mv])[:, 1], y[mt], m.predict_proba(X[mt])[:, 1])
            filas.append(dict(seed=seed, modelo=nombre, eps_persona="inf", estrategia="sin PD (12 meses)", k=12, eps_registro="inf", **r))
            for eps_p in [1, 2, 4, 8]:
                for k in (12, 3, 1):
                    idx = np.arange(len(ya)) if k == 12 else sub[k]
                    eps_r = eps_p / k
                    m = modelo(nombre, eps_r, X.shape[1], seed).fit(Xa[idx], ya[idx])
                    r = metricas(y[mv], m.predict_proba(X[mv])[:, 1], y[mt], m.predict_proba(X[mt])[:, 1])
                    filas.append(dict(seed=seed, modelo=nombre, eps_persona=eps_p, estrategia=f"k={k}", k=k, eps_registro=eps_r, **r))
        print("P2 seed", seed, flush=True)
    pd.DataFrame(filas).to_csv("resultados/p2_persona.csv", index=False)


def tpr_a_fpr(lab, s, objetivo=0.01):
    fpr, tpr, _ = roc_curve(lab, s)
    return float(np.max(tpr[fpr <= objetivo]))


def p3(U=4000):
    """Pertenencia a nivel de persona: miembros = usuarios de entrenamiento; no miembros = usuarios de prueba."""
    filas = []
    for seed in range(10):
        X, y, u = generar_panel(U, seed)
        ua, uv, ut = dividir_usuarios(U, seed)
        ma = np.isin(u, ua)
        Xa, ya, uA = X[ma], y[ma], u[ma]
        rng = np.random.default_rng(950 + seed)
        k1 = muestrear_meses(uA, 1, rng)
        cand = np.r_[ua, ut]
        lab = np.r_[np.ones(len(ua)), np.zeros(len(ut))]
        configs = [("RF", None, 12, None), ("RL", None, 12, None),
                   ("RL", 8 / 12, 12, "eps_persona=8, k=12"), ("RL", 8, 1, "eps_persona=8, k=1"),
                   ("RL", 8, 12, "eps_registro=8, k=12 (eps_persona=96)")]
        for nombre, eps, k, rot in configs:
            idx = np.arange(len(ya)) if k == 12 else k1
            m = modelo(nombre, eps, X.shape[1], seed).fit(Xa[idx], ya[idx])
            p1_ = np.clip(m.predict_proba(X)[:, 1], 1e-6, 1 - 1e-6)
            perdida = -np.log(np.where(y == 1, p1_, 1 - p1_))
            media = pd.Series(perdida).groupby(u).mean()
            s = -media.loc[cand].to_numpy()            # menor perdida media -> mas probable miembro
            fpr, tpr, _ = roc_curve(lab, s)
            filas.append(dict(seed=seed, modelo=nombre, config=rot or "sin PD", auc=roc_auc_score(lab, s),
                              ventaja=float(np.max(tpr - fpr)), tpr1=tpr_a_fpr(lab, s)))
        print("P3 seed", seed, flush=True)
    pd.DataFrame(filas).to_csv("resultados/p3_pertenencia_persona.csv", index=False)


def rf_control(seed):
    return RandomForestClassifier(n_estimators=50, max_depth=6, random_state=seed, n_jobs=-1)


def e1b():
    filas = []
    for seed in range(10):
        df, y = generar(40000, seed=seed)
        X = normalizar(df)
        (Xa, ya), (Xv, yv), (Xt, yt) = dividir(X, y, seed, 20000, 4000)
        m = rf_control(seed).fit(Xa, ya)
        filas.append(dict(seed=seed, modelo="RF 50x6 sin PD", **metricas(yv, m.predict_proba(Xv)[:, 1], yt, m.predict_proba(Xt)[:, 1])))
    pd.DataFrame(filas).to_csv("resultados/e1b_rf_control.csv", index=False)
    print("E1b ok", flush=True)


if __name__ == "__main__":
    t0 = time.time()
    for f in sys.argv[1:] or ["e1b", "p1", "p2", "p3"]:
        globals()[f]()
    print("tiempo total (s):", round(time.time() - t0, 1))
