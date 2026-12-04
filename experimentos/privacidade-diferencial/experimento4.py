"""Experimentos complementares (relatorio de melhorias, dez. 2026).

E7: rede neural (MLP, 1 camada oculta de 32 unidades) treinada com DP-SGD (recorte por exemplo +
    ruido gaussiano, amostragem de Poisson), contabilizada pelo contador RDP (dp-accounting) para
    (eps, delta = 1e-5); comparada a mesma rede sem PD, nos geradores logistico e nao linear.
E3b: minimizacao com variaveis irrelevantes CORRELACIONADAS (fator latente comum) e ESPARSAS
    (binarias, p = 0,05), alem das uniformes independentes do E3.
Saidas: resultados/e7_dpsgd.csv, resultados/e3b_minimizacao_var.csv
"""
import sys, time, warnings
import numpy as np, pandas as pd
import dp_accounting as dpa
from dp_accounting.rdp import rdp_privacy_accountant as rdp
from gerador import gerar, normalizar
from experimento import modelo, metricas, dividir
from experimento2 import gerar_nl

warnings.filterwarnings("ignore")
DELTA = 1e-5


def eps_rdp(sigma, q, passos, delta=DELTA):
    acc = rdp.RdpAccountant()
    acc.compose(dpa.SelfComposedDpEvent(dpa.PoissonSampledDpEvent(q, dpa.GaussianDpEvent(sigma)), passos))
    return acc.get_epsilon(delta)


def sigma_para(eps_alvo, q, passos):
    lo, hi = 0.3, 50.0
    for _ in range(40):
        mid = (lo + hi) / 2
        if eps_rdp(mid, q, passos) > eps_alvo: lo = mid
        else: hi = mid
    return hi


class MLP:
    """Rede de 1 camada oculta (ReLU) e saida sigmoide; DP-SGD quando sigma > 0."""
    def __init__(self, d, h=32, seed=0):
        r = np.random.default_rng(seed)
        self.W1 = r.normal(0, np.sqrt(2 / d), (d, h)); self.b1 = np.zeros(h)
        self.w2 = r.normal(0, np.sqrt(1 / h), h); self.b2 = 0.0

    def proba(self, X):
        H = np.maximum(X @ self.W1 + self.b1, 0)
        return 1 / (1 + np.exp(-(H @ self.w2 + self.b2)))

    def fit(self, X, y, epocas=20, lote=256, lr=0.5, clip=1.0, sigma=0.0, seed=0):
        r = np.random.default_rng(1000 + seed); n = len(y); q = lote / n
        passos = int(epocas / q)
        for _ in range(passos):
            idx = np.flatnonzero(r.uniform(size=n) < q)
            if len(idx) == 0: continue
            Xb, yb = X[idx], y[idx]
            Z = Xb @ self.W1 + self.b1; H = np.maximum(Z, 0)
            p = 1 / (1 + np.exp(-(H @ self.w2 + self.b2)))
            g = (p - yb)                                   # dL/dlogit por exemplo
            gw2 = g[:, None] * H; gb2 = g
            dH = g[:, None] * self.w2[None, :] * (Z > 0)
            gW1 = Xb[:, :, None] * dH[:, None, :]; gb1 = dH
            if sigma > 0:                                  # recorte por exemplo
                norma = np.sqrt((gW1 ** 2).sum((1, 2)) + (gb1 ** 2).sum(1) + (gw2 ** 2).sum(1) + gb2 ** 2)
                f = np.minimum(1.0, clip / (norma + 1e-12))
                gW1 *= f[:, None, None]; gb1 *= f[:, None]; gw2 *= f[:, None]; gb2 = gb2 * f
            den = q * n if sigma > 0 else len(idx)
            def soma(G, shape):
                s = G.sum(0)
                return (s + (r.normal(0, sigma * clip, shape) if sigma > 0 else 0)) / den
            self.W1 -= lr * soma(gW1, self.W1.shape); self.b1 -= lr * soma(gb1, self.b1.shape)
            self.w2 -= lr * soma(gw2, self.w2.shape); self.b2 -= lr * float(soma(gb2[:, None], (1,))[0])
        return passos, q


def e7(sementes=range(10), epocas=20, lote=256):
    linhas = []
    n_tr = 20000; q = lote / n_tr; passos = int(epocas / q)
    sig = {e: sigma_para(e, q, passos) for e in (1, 4, 8)}
    print("sigmas:", {k: round(v, 3) for k, v in sig.items()}, flush=True)
    for cen, gen in [("logistico", lambda s: gerar(40000, seed=s)), ("nao_linear", lambda s: gerar_nl(40000, seed=s))]:
        for seed in sementes:
            df, y = gen(seed); X = normalizar(df)
            (Xa, ya), (Xv, yv), (Xt, yt) = dividir(X, y, seed, n_tr, 4000)
            for eps in [None, 8, 4, 1]:
                m = MLP(X.shape[1], seed=seed)
                m.fit(Xa, ya, epocas, lote, sigma=(0.0 if eps is None else sig[eps]), seed=seed)
                r = metricas(yv, m.proba(Xv), yt, m.proba(Xt))
                linhas.append(dict(cenario=cen, seed=seed, modelo="MLP DP-SGD" if eps else "MLP sem PD",
                                   epsilon=("inf" if eps is None else eps), delta=(0 if eps is None else DELTA),
                                   sigma=(0 if eps is None else sig[eps]), **r))
            print("E7", cen, seed, flush=True)
    pd.DataFrame(linhas).to_csv("resultados/e7_dpsgd.csv", index=False)


def e3b(sementes=range(10)):
    linhas = []
    for seed in sementes:
        df, y = gerar(40000, seed=seed); X = normalizar(df); n = len(y)
        r = np.random.default_rng(3000 + seed)
        extras = {
            "uniformes": r.uniform(size=(n, 48)),
            "correlacionadas": np.clip(r.uniform(size=(n, 1)) * 0.7 + r.uniform(size=(n, 48)) * 0.3, 0, 1),
            "esparsas": r.binomial(1, 0.05, size=(n, 48)).astype(float),
        }
        for tipo, E in extras.items():
            Xe = np.hstack([X, E])
            (Xa, ya), (Xv, yv), (Xt, yt) = dividir(Xe, y, seed, 20000, 4000)
            for eps in [None, 8, 4]:
                m = modelo("RL", eps, Xe.shape[1], seed).fit(Xa, ya)
                linhas.append(dict(seed=seed, tipo=tipo, d=Xe.shape[1], epsilon=("inf" if eps is None else eps),
                                   **metricas(yv, m.predict_proba(Xv)[:, 1], yt, m.predict_proba(Xt)[:, 1])))
        print("E3b", seed, flush=True)
    pd.DataFrame(linhas).to_csv("resultados/e3b_minimizacao_var.csv", index=False)


if __name__ == "__main__":
    t0 = time.time()
    for f in sys.argv[1:] or ["e3b", "e7"]:
        globals()[f]()
    print("tempo total (s):", round(time.time() - t0, 1))
