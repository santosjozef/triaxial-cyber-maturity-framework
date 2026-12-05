"""Experimentos complementarios (informe de mejoras, dic. 2026).

E7: red neuronal (MLP, 1 capa oculta de 32 unidades) entrenada con DP-SGD (recorte por ejemplo +
    ruido gaussiano, muestreo de Poisson), contabilizada con el contador RDP (dp-accounting) para
    (eps, delta = 1e-5); comparada con la misma red sin PD, en los generadores logistico y no lineal.
E3b: minimizacion con variables irrelevantes CORRELACIONADAS (factor latente comun) y DISPERSAS
    (binarias, p = 0,05), ademas de las uniformes independientes del E3.
Salidas: resultados/e7_dpsgd.csv, resultados/e3b_minimizacion_var.csv
"""
import sys, time, warnings
import numpy as np, pandas as pd
import dp_accounting as dpa
from dp_accounting.rdp import rdp_privacy_accountant as rdp
from generador import generar, normalizar
from experimento import modelo, metricas, dividir
from experimento2 import generar_nl

warnings.filterwarnings("ignore")
DELTA = 1e-5


def eps_rdp(sigma, q, pasos, delta=DELTA):
    acc = rdp.RdpAccountant()
    acc.compose(dpa.SelfComposedDpEvent(dpa.PoissonSampledDpEvent(q, dpa.GaussianDpEvent(sigma)), pasos))
    return acc.get_epsilon(delta)


def sigma_para(eps_objetivo, q, pasos):
    lo, hi = 0.3, 50.0
    for _ in range(40):
        mid = (lo + hi) / 2
        if eps_rdp(mid, q, pasos) > eps_objetivo: lo = mid
        else: hi = mid
    return hi


class MLP:
    """Red de 1 capa oculta (ReLU) y salida sigmoide; DP-SGD cuando sigma > 0."""
    def __init__(self, d, h=32, seed=0):
        r = np.random.default_rng(seed)
        self.W1 = r.normal(0, np.sqrt(2 / d), (d, h)); self.b1 = np.zeros(h)
        self.w2 = r.normal(0, np.sqrt(1 / h), h); self.b2 = 0.0

    def proba(self, X):
        H = np.maximum(X @ self.W1 + self.b1, 0)
        return 1 / (1 + np.exp(-(H @ self.w2 + self.b2)))

    def fit(self, X, y, epocas=20, lote=256, lr=0.5, clip=1.0, sigma=0.0, seed=0):
        r = np.random.default_rng(1000 + seed); n = len(y); q = lote / n
        pasos = int(epocas / q)
        for _ in range(pasos):
            idx = np.flatnonzero(r.uniform(size=n) < q)
            if len(idx) == 0: continue
            Xb, yb = X[idx], y[idx]
            Z = Xb @ self.W1 + self.b1; H = np.maximum(Z, 0)
            p = 1 / (1 + np.exp(-(H @ self.w2 + self.b2)))
            g = (p - yb)                                   # dL/dlogit por ejemplo
            gw2 = g[:, None] * H; gb2 = g
            dH = g[:, None] * self.w2[None, :] * (Z > 0)
            gW1 = Xb[:, :, None] * dH[:, None, :]; gb1 = dH
            if sigma > 0:                                  # recorte por ejemplo
                norma = np.sqrt((gW1 ** 2).sum((1, 2)) + (gb1 ** 2).sum(1) + (gw2 ** 2).sum(1) + gb2 ** 2)
                f = np.minimum(1.0, clip / (norma + 1e-12))
                gW1 *= f[:, None, None]; gb1 *= f[:, None]; gw2 *= f[:, None]; gb2 = gb2 * f
            den = q * n if sigma > 0 else len(idx)
            def suma(G, shape):
                s = G.sum(0)
                return (s + (r.normal(0, sigma * clip, shape) if sigma > 0 else 0)) / den
            self.W1 -= lr * suma(gW1, self.W1.shape); self.b1 -= lr * suma(gb1, self.b1.shape)
            self.w2 -= lr * suma(gw2, self.w2.shape); self.b2 -= lr * float(suma(gb2[:, None], (1,))[0])
        return pasos, q


def e7(semillas=range(10), epocas=20, lote=256):
    filas = []
    n_tr = 20000; q = lote / n_tr; pasos = int(epocas / q)
    sig = {e: sigma_para(e, q, pasos) for e in (1, 4, 8)}
    print("sigmas:", {k: round(v, 3) for k, v in sig.items()}, flush=True)
    for esc, gen in [("logistico", lambda s: generar(40000, seed=s)), ("no_lineal", lambda s: generar_nl(40000, seed=s))]:
        for seed in semillas:
            df, y = gen(seed); X = normalizar(df)
            (Xa, ya), (Xv, yv), (Xt, yt) = dividir(X, y, seed, n_tr, 4000)
            for eps in [None, 8, 4, 1]:
                m = MLP(X.shape[1], seed=seed)
                m.fit(Xa, ya, epocas, lote, sigma=(0.0 if eps is None else sig[eps]), seed=seed)
                r = metricas(yv, m.proba(Xv), yt, m.proba(Xt))
                filas.append(dict(escenario=esc, seed=seed, modelo="MLP DP-SGD" if eps else "MLP sin PD",
                                  epsilon=("inf" if eps is None else eps), delta=(0 if eps is None else DELTA),
                                  sigma=(0 if eps is None else sig[eps]), **r))
            print("E7", esc, seed, flush=True)
    pd.DataFrame(filas).to_csv("resultados/e7_dpsgd.csv", index=False)


def e3b(semillas=range(10)):
    filas = []
    for seed in semillas:
        df, y = generar(40000, seed=seed); X = normalizar(df); n = len(y)
        r = np.random.default_rng(3000 + seed)
        extras = {
            "uniformes": r.uniform(size=(n, 48)),
            "correlacionadas": np.clip(r.uniform(size=(n, 1)) * 0.7 + r.uniform(size=(n, 48)) * 0.3, 0, 1),
            "dispersas": r.binomial(1, 0.05, size=(n, 48)).astype(float),
        }
        for tipo, E in extras.items():
            Xe = np.hstack([X, E])
            (Xa, ya), (Xv, yv), (Xt, yt) = dividir(Xe, y, seed, 20000, 4000)
            for eps in [None, 8, 4]:
                m = modelo("RL", eps, Xe.shape[1], seed).fit(Xa, ya)
                filas.append(dict(seed=seed, tipo=tipo, d=Xe.shape[1], epsilon=("inf" if eps is None else eps),
                                  **metricas(yv, m.predict_proba(Xv)[:, 1], yt, m.predict_proba(Xt)[:, 1])))
        print("E3b", seed, flush=True)
    pd.DataFrame(filas).to_csv("resultados/e3b_minimizacion_var.csv", index=False)


if __name__ == "__main__":
    t0 = time.time()
    for f in sys.argv[1:] or ["e3b", "e7"]:
        globals()[f]()
    print("tiempo total (s):", round(time.time() - t0, 1))
