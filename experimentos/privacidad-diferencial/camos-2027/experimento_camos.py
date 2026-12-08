"""Experimentos anadidos en la revision del articulo para el CAMoS 2027 (respuesta a la pre-revision).

L1  sensibilidad a lambda: perturbacion de la funcion objetivo (RL de diffprivlib) con presupuestos por persona,
    C em {0,03; 0,1; 0,3; 1}.
L2  DP-SGD con presupuestos por persona: modelo lineal (RL) y MLP(32), dos estrategias:
      'usuario' = DP-SGD a nivel de usuario (muestreo de Poisson de usuarios, gradiente por usuario = media
                  de los meses de ese usuario, recortado por usuario; contabilidad RDP sobre usuarios, delta=1e-5),
      'k1'      = un mes por usuario + DP-SGD por registro (garantia equivalente por persona).
C1  escenario transversal: RL entrenada con DP-SGD (misma configuracion que la MLP en e7) para separar la
    arquitectura del mecanismo.
R30 30 semillas para las comparaciones longitudinales principales (division, privacidad por persona,
    pertenencia por persona).
S   sensibilidad del generador (rho, DE del efecto aleatorio, intercepto / prevalencia), uno a la vez.
A   ataque de pertenencia por persona calibrado por la dificultad (modelos de referencia en una poblacion independiente).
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
from generador import generar, normalizar
from experimento import modelo, metricas, dividir
from experimento2 import generar_nl
from experimento3 import generar_panel, dividir_usuarios, muestrear_meses, rf_control

warnings.filterwarnings("ignore")
SALIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'resultados')
os.makedirs(SALIDA, exist_ok=True)
DELTA = 1e-5


# ------------------------------------------------------------------ auxiliares
def eps_rdp(sigma, q, pasos):
    cont = rdp.RdpAccountant()
    cont.compose(dpa.SelfComposedDpEvent(dpa.PoissonSampledDpEvent(q, dpa.GaussianDpEvent(sigma)), pasos))
    return cont.get_epsilon(DELTA)


_SIG = {}
def sigma_para(eps, q, pasos):
    clave = (eps, round(q, 8), pasos)
    if clave not in _SIG:
        lo, hi = 0.3, 200.0
        for _ in range(45):
            medio = (lo + hi) / 2
            if eps_rdp(medio, q, pasos) > eps: lo = medio
            else: hi = medio
        _SIG[clave] = hi
    return _SIG[clave]


class Red:
    """h=0: regresion logistica; h>0: una capa oculta ReLU. DP-SGD cuando sigma>0.
    grupos: vector opcional de ids de grupo; en ese caso muestreo, media y recorte son por grupo (nivel de usuario)."""
    def __init__(self, d, h=32, seed=0):
        r = np.random.default_rng(seed); self.h = h
        if h:
            self.W1 = r.normal(0, np.sqrt(2 / d), (d, h)); self.b1 = np.zeros(h)
            self.w2 = r.normal(0, np.sqrt(1 / h), h)
        else:
            self.w2 = np.zeros(d)
        self.b2 = 0.0

    def _oculta(self, X):
        if not self.h: return X, None
        Z = X @ self.W1 + self.b1
        return np.maximum(Z, 0), Z

    def proba(self, X):
        H, _ = self._oculta(X)
        return 1 / (1 + np.exp(-(H @ self.w2 + self.b2)))

    def _gradientes(self, Xb, yb):
        H, Z = self._oculta(Xb)
        p = 1 / (1 + np.exp(-(H @ self.w2 + self.b2)))
        g = p - yb
        G = {"w2": g[:, None] * H, "b2": g[:, None]}
        if self.h:
            dH = g[:, None] * self.w2[None, :] * (Z > 0)
            G["W1"] = (Xb[:, :, None] * dH[:, None, :]).reshape(len(yb), -1)
            G["b1"] = dH
        return G

    def fit(self, X, y, epocas=20, lote=256, ta=0.5, recorte=1.0, sigma=0.0, seed=0, grupos=None):
        r = np.random.default_rng(1000 + seed)
        if grupos is None:
            unidades = np.arange(len(y)); inv = None
        else:
            unidades, inv = np.unique(grupos, return_inverse=True)
            miembros = [np.flatnonzero(inv == i) for i in range(len(unidades))]
        n = len(unidades); q = lote / n; pasos = int(epocas / q)
        for _ in range(pasos):
            sel = np.flatnonzero(r.uniform(size=n) < q)
            if len(sel) == 0: continue
            if inv is None:
                idx = sel; G = self._gradientes(X[idx], y[idx])
            else:
                idx = np.concatenate([miembros[i] for i in sel])
                Gr = self._gradientes(X[idx], y[idx])
                gid = np.repeat(np.arange(len(sel)), [len(miembros[i]) for i in sel])
                cnt = np.bincount(gid, minlength=len(sel))[:, None]
                G = {}
                for k_, v in Gr.items():
                    s = np.zeros((len(sel), v.shape[1])); np.add.at(s, gid, v); G[k_] = s / cnt
            if sigma > 0:
                norma = np.sqrt(sum((v ** 2).sum(1) for v in G.values()))
                f = np.minimum(1.0, recorte / (norma + 1e-12))
                G = {k_: v * f[:, None] for k_, v in G.items()}
            den = q * n if sigma > 0 else len(sel)
            paso = {k_: (v.sum(0) + (r.normal(0, sigma * recorte, v.shape[1]) if sigma > 0 else 0)) / den for k_, v in G.items()}
            self.w2 -= ta * paso["w2"]; self.b2 -= ta * float(paso["b2"][0])
            if self.h:
                self.W1 -= ta * paso["W1"].reshape(self.W1.shape); self.b1 -= ta * paso["b1"]
        return q, pasos


def tpr_a(lab, s, a=0.01):
    fpr, tpr, _ = roc_curve(lab, s)
    return float(np.max(tpr[fpr <= a]))


def mascaras(u, U, seed):
    ua, uv, ut = dividir_usuarios(U, seed)
    return ua, uv, ut, np.isin(u, ua), np.isin(u, uv), np.isin(u, ut)


# ------------------------------------------------------------------ L1
def L1(semillas=range(30), U=4000):
    filas = []
    for seed in semillas:
        X, y, u = generar_panel(U, seed)
        ua, uv, ut, ma, mv, mt = mascaras(u, U, seed)
        Xa, ya, uA = X[ma], y[ma], u[ma]
        rng = np.random.default_rng(900 + seed)
        sub = {k: muestrear_meses(uA, k, rng) for k in (1, 3)}
        d = X.shape[1]
        for C in (0.03, 0.1, 0.3, 1.0):
            m = LogisticRegression(max_iter=3000, C=C).fit(Xa, ya)
            r = metricas(y[mv], m.predict_proba(X[mv])[:, 1], y[mt], m.predict_proba(X[mt])[:, 1])
            filas.append(dict(seed=seed, C=C, eps_persona="inf", k=12, **r))
            for eps_p in (1, 2, 4, 8):
                for k in (12, 3, 1):
                    idx = np.arange(len(ya)) if k == 12 else sub[k]
                    m = dp.LogisticRegression(epsilon=eps_p / k, data_norm=np.sqrt(d), C=C, max_iter=3000,
                                              random_state=seed).fit(Xa[idx], ya[idx])
                    r = metricas(y[mv], m.predict_proba(X[mv])[:, 1], y[mt], m.predict_proba(X[mt])[:, 1])
                    filas.append(dict(seed=seed, C=C, eps_persona=eps_p, k=k, **r))
        print("L1", seed, flush=True)
        pd.DataFrame(filas).to_csv(f"{SALIDA}/l1_lambda.csv", index=False)


# ------------------------------------------------------------------ L2
def L2(semillas=range(30), U=4000):
    filas = []
    for seed in semillas:
        X, y, u = generar_panel(U, seed)
        ua, uv, ut, ma, mv, mt = mascaras(u, U, seed)
        Xa, ya, uA = X[ma], y[ma], u[ma]
        rng = np.random.default_rng(900 + seed)
        k1 = muestrear_meses(uA, 1, rng)
        d = X.shape[1]
        for h, nombre in ((0, "RL-SGD"), (32, "MLP")):
            # referencias sin privacidad
            m = Red(d, h, seed); m.fit(Xa, ya, lote=256, seed=seed)
            filas.append(dict(seed=seed, modelo=nombre, estrategia="sin PD (12 meses)", eps_persona="inf", **metricas(y[mv], m.proba(X[mv]), y[mt], m.proba(X[mt]))))
            for eps_p in (1, 2, 4, 8):
                # DP-SGD a nivel de usuario sobre los 12 meses; 64 usuarios esperados por paso
                n_usuarios = len(ua); q = 64 / n_usuarios; pasos = int(20 / q)
                sig = sigma_para(eps_p, q, pasos)
                m = Red(d, h, seed); m.fit(Xa, ya, lote=64, sigma=sig, seed=seed, grupos=uA)
                filas.append(dict(seed=seed, modelo=nombre, estrategia="DP-SGD por usuario (12 meses)", eps_persona=eps_p, sigma=sig,
                                   **metricas(y[mv], m.proba(X[mv]), y[mt], m.proba(X[mt]))))
                # un mes por usuario + DP-SGD por registro
                n1 = len(k1); q = 64 / n1; pasos = int(20 / q)
                sig = sigma_para(eps_p, q, pasos)
                m = Red(d, h, seed); m.fit(Xa[k1], ya[k1], lote=64, sigma=sig, seed=seed)
                filas.append(dict(seed=seed, modelo=nombre, estrategia="DP-SGD, un mes por usuario", eps_persona=eps_p, sigma=sig,
                                   **metricas(y[mv], m.proba(X[mv]), y[mt], m.proba(X[mt]))))
        print("L2", seed, flush=True)
        pd.DataFrame(filas).to_csv(f"{SALIDA}/l2_dpsgd_persona.csv", index=False)


# ------------------------------------------------------------------ C1
def C1(semillas=range(10)):
    filas = []
    n_tr = 20000; q = 256 / n_tr; pasos = int(20 / q)
    for esc, gen in (("logistico", lambda s: generar(40000, seed=s)), ("no_lineal", lambda s: generar_nl(40000, seed=s))):
        for seed in semillas:
            df, y = gen(seed); X = normalizar(df)
            (Xa, ya), (Xv, yv), (Xt, yt) = dividir(X, y, seed, n_tr, 4000)
            for eps in (None, 8, 4, 1):
                m = Red(X.shape[1], 0, seed)
                m.fit(Xa, ya, lote=256, sigma=0.0 if eps is None else sigma_para(eps, q, pasos), seed=seed)
                filas.append(dict(escenario=esc, seed=seed, modelo="RL-SGD", epsilon="inf" if eps is None else eps,
                                   **metricas(yv, m.proba(Xv), yt, m.proba(Xt))))
            print("C1", esc, seed, flush=True)
    pd.DataFrame(filas).to_csv(f"{SALIDA}/c1_rl_dpsgd_transversal.csv", index=False)


# ------------------------------------------------------------------ R30
def R30(semillas=range(30), U=4000):
    p1l, p2l, p3l = [], [], []
    for seed in semillas:
        X, y, u = generar_panel(U, seed)
        ua, uv, ut, ma, mv, mt = mascaras(u, U, seed)
        # P1 division
        n = len(y)
        (Ra, ra), (Rv, rv), (Rt, rt) = dividir(X, y, seed, n // 2, n // 10)
        for nombre in ("RL", "RF", "RFc"):
            for div, (A, V, T) in {"aleatoria": ((Ra, ra), (Rv, rv), (Rt, rt)),
                                   "agrupada": ((X[ma], y[ma]), (X[mv], y[mv]), (X[mt], y[mt]))}.items():
                m = rf_control(seed) if nombre == "RFc" else modelo(nombre, None, X.shape[1], seed)
                m.fit(*A)
                p1l.append(dict(seed=seed, modelo=nombre, division=div, **metricas(V[1], m.predict_proba(V[0])[:, 1], T[1], m.predict_proba(T[0])[:, 1])))
        # P2 por persona (RL)
        Xa, ya, uA = X[ma], y[ma], u[ma]
        rng = np.random.default_rng(900 + seed)
        sub = {k: muestrear_meses(uA, k, rng) for k in (1, 3)}
        m = modelo("RL", None, X.shape[1], seed).fit(Xa, ya)
        p2l.append(dict(seed=seed, eps_persona="inf", k=12, **metricas(y[mv], m.predict_proba(X[mv])[:, 1], y[mt], m.predict_proba(X[mt])[:, 1])))
        for eps_p in (1, 2, 4, 8):
            for k in (12, 3, 1):
                idx = np.arange(len(ya)) if k == 12 else sub[k]
                m = modelo("RL", eps_p / k, X.shape[1], seed).fit(Xa[idx], ya[idx])
                p2l.append(dict(seed=seed, eps_persona=eps_p, k=k, **metricas(y[mv], m.predict_proba(X[mv])[:, 1], y[mt], m.predict_proba(X[mt])[:, 1])))
        # P3 pertenencia por persona (perdida media)
        rng = np.random.default_rng(950 + seed)
        k1 = muestrear_meses(uA, 1, rng)
        cand = np.r_[ua, ut]; lab = np.r_[np.ones(len(ua)), np.zeros(len(ut))]
        for nombre, eps, k, rot in (("RF", None, 12, "RF, sin PD"), ("RL", None, 12, "RL, sin PD"),
                                  ("RL", 8, 12, "RL, eps_r=8, 12 meses (eps_p=96)"), ("RL", 8, 1, "RL, eps_p=8, un mes")):
            idx = np.arange(len(ya)) if k == 12 else k1
            m = modelo(nombre, eps, X.shape[1], seed).fit(Xa[idx], ya[idx])
            pp = np.clip(m.predict_proba(X)[:, 1], 1e-6, 1 - 1e-6)
            perdida = -np.log(np.where(y == 1, pp, 1 - pp))
            s = -pd.Series(perdida).groupby(u).mean().loc[cand].to_numpy()
            fpr, tpr, _ = roc_curve(lab, s)
            p3l.append(dict(seed=seed, objetivo=rot, auc=roc_auc_score(lab, s), ventaja=float(np.max(tpr - fpr)), tpr1=tpr_a(lab, s)))
        print("R30", seed, flush=True)
        pd.DataFrame(p1l).to_csv(f"{SALIDA}/r30_division.csv", index=False)
        pd.DataFrame(p2l).to_csv(f"{SALIDA}/r30_persona.csv", index=False)
        pd.DataFrame(p3l).to_csv(f"{SALIDA}/r30_pertenencia.csv", index=False)


# ------------------------------------------------------------------ S
def S(semillas=range(10), U=4000):
    filas = []
    configs = [("base", dict()), ("rho=0.3", dict(rho=0.3)), ("rho=0.9", dict(rho=0.9)),
               ("de_efecto=0.5", dict(de_efecto=0.5)), ("de_efecto=1.3", dict(de_efecto=1.3)),
               ("intercepto=-1.2", dict(intercepto=-1.2)), ("intercepto=0.0", dict(intercepto=0.0))]
    for nombre_cfg, kw in configs:
        for seed in semillas:
            X, y, u = generar_panel(U, seed, **kw)
            ua, uv, ut, ma, mv, mt = mascaras(u, U, seed)
            Xa, ya, uA = X[ma], y[ma], u[ma]
            rng = np.random.default_rng(900 + seed)
            k1 = muestrear_meses(uA, 1, rng)
            base = dict(config=nombre_cfg, seed=seed, prevalencia=y.mean())
            for rot, eps, idx in (("RL, sin PD", None, None), ("RL, eps_p=8, 12 meses", 8 / 12, None), ("RL, eps_p=8, un mes", 8, k1)):
                ii = np.arange(len(ya)) if idx is None else idx
                m = modelo("RL", eps, X.shape[1], seed).fit(Xa[ii], ya[ii])
                r = metricas(y[mv], m.predict_proba(X[mv])[:, 1], y[mt], m.predict_proba(X[mt])[:, 1])
                filas.append(dict(**base, tipo="utilidad", objetivo=rot, auc_pr=r["auc_pr"], auc_roc=r["auc_roc"]))
            m = modelo("RF", None, X.shape[1], seed).fit(Xa, ya)
            pp = np.clip(m.predict_proba(X)[:, 1], 1e-6, 1 - 1e-6)
            perdida = -np.log(np.where(y == 1, pp, 1 - pp))
            cand = np.r_[ua, ut]; lab = np.r_[np.ones(len(ua)), np.zeros(len(ut))]
            s = -pd.Series(perdida).groupby(u).mean().loc[cand].to_numpy()
            filas.append(dict(**base, tipo="pertenencia", objetivo="RF, sin PD", auc=roc_auc_score(lab, s), tpr1=tpr_a(lab, s)))
        print("S", nombre_cfg, flush=True)
        pd.DataFrame(filas).to_csv(f"{SALIDA}/s_sensibilidad.csv", index=False)


# ------------------------------------------------------------------ A
def A(semillas=range(30), U=4000, R=4):
    """Calibracion por la dificultad (Watson et al. 2022), offline: modelos de referencia entrenados en mitades
    aleatorias de una poblacion independiente del mismo generador; puntaje = perdida media de referencia - perdida del objetivo (por usuario)."""
    filas = []
    for seed in semillas:
        X, y, u = generar_panel(U, seed)
        ua, uv, ut, ma, mv, mt = mascaras(u, U, seed)
        Xa, ya, uA = X[ma], y[ma], u[ma]
        Xr, yr, ur = generar_panel(U, 1000 + seed)          # poblacion independiente del atacante
        cand = np.r_[ua, ut]; lab = np.r_[np.ones(len(ua)), np.zeros(len(ut))]
        rng = np.random.default_rng(970 + seed)
        k1 = muestrear_meses(uA, 1, rng)
        objetivos = (("RF, sin PD", "RF", None, False), ("RL, sin PD", "RL", None, False),
                 ("RL, eps_r=8, 12 meses (eps_p=96)", "RL", 8, False), ("RL, eps_p=8, un mes", "RL", 8, True))
        for rot, nombre, eps, un_mes in objetivos:
            idx = k1 if un_mes else np.arange(len(ya))
            m = modelo(nombre, eps, X.shape[1], seed).fit(Xa[idx], ya[idx])
            pp = np.clip(m.predict_proba(X)[:, 1], 1e-6, 1 - 1e-6)
            pa = pd.Series(-np.log(np.where(y == 1, pp, 1 - pp))).groupby(u).mean().loc[cand].to_numpy()
            pref = []
            for j in range(R):
                rr = np.random.default_rng(5000 + 10 * seed + j)
                usuarios = rr.choice(U, U // 2, replace=False); mm = np.isin(ur, usuarios)
                Xm, ym, um = Xr[mm], yr[mm], ur[mm]
                if un_mes:
                    ii = muestrear_meses(um, 1, rr); Xm, ym = Xm[ii], ym[ii]
                ref = modelo(nombre, eps, X.shape[1], 100 * seed + j).fit(Xm, ym)
                rp = np.clip(ref.predict_proba(X)[:, 1], 1e-6, 1 - 1e-6)
                pref.append(pd.Series(-np.log(np.where(y == 1, rp, 1 - rp))).groupby(u).mean().loc[cand].to_numpy())
            s = np.mean(pref, 0) - pa
            fpr, tpr, _ = roc_curve(lab, s)
            filas.append(dict(seed=seed, objetivo=rot, ataque="calibrado", auc=roc_auc_score(lab, s), ventaja=float(np.max(tpr - fpr)), tpr1=tpr_a(lab, s)))
            s0 = -pa; fpr, tpr, _ = roc_curve(lab, s0)
            filas.append(dict(seed=seed, objetivo=rot, ataque="pérdida media", auc=roc_auc_score(lab, s0), ventaja=float(np.max(tpr - fpr)), tpr1=tpr_a(lab, s0)))
        print("A", seed, flush=True)
        pd.DataFrame(filas).to_csv(f"{SALIDA}/a_calibrado.csv", index=False)


if __name__ == "__main__":
    t0 = time.time()
    for f in sys.argv[1:]:
        globals()[f]()
        print(f, "terminado", round(time.time() - t0, 1), flush=True)
