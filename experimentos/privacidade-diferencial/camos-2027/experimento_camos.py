"""Experimentos acrescentados na revisao do artigo para o CAMoS 2027 (resposta a pre-revisao).

L1  sensibilidade a lambda: perturbacao da funcao objetivo (RL do diffprivlib) com orcamentos por pessoa,
    C em {0,03; 0,1; 0,3; 1}.
L2  DP-SGD com orcamentos por pessoa: modelo linear (RL) e MLP(32), duas estrategias:
      'usuario' = DP-SGD no nivel do usuario (amostragem de Poisson de usuarios, gradiente por usuario = media
                  dos meses desse usuario, recortado por usuario; contabilizacao RDP sobre usuarios, delta=1e-5),
      'k1'      = um mes por usuario + DP-SGD por registro (garantia equivalente por pessoa).
C1  cenario transversal: RL treinada com DP-SGD (mesmas configuracoes da MLP em e7) para separar a
    arquitetura do mecanismo.
R30 30 sementes para as comparacoes longitudinais principais (divisao, privacidade por pessoa,
    pertencimento por pessoa).
S   sensibilidade do gerador (rho, DP do efeito aleatorio, intercepto / prevalencia), um de cada vez.
A   ataque de pertencimento por pessoa calibrado pela dificuldade (modelos de referencia em populacao independente).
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
from gerador import gerar, normalizar
from experimento import modelo, metricas, dividir
from experimento2 import gerar_nl
from experimento3 import gerar_painel, split_usuarios, amostra_meses, rf_controle

warnings.filterwarnings("ignore")
SAIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'resultados')
os.makedirs(SAIDA, exist_ok=True)
DELTA = 1e-5


# ------------------------------------------------------------------ auxiliares
def eps_rdp(sigma, q, passos):
    cont = rdp.RdpAccountant()
    cont.compose(dpa.SelfComposedDpEvent(dpa.PoissonSampledDpEvent(q, dpa.GaussianDpEvent(sigma)), passos))
    return cont.get_epsilon(DELTA)


_SIG = {}
def sigma_para(eps, q, passos):
    chave = (eps, round(q, 8), passos)
    if chave not in _SIG:
        lo, hi = 0.3, 200.0
        for _ in range(45):
            meio = (lo + hi) / 2
            if eps_rdp(meio, q, passos) > eps: lo = meio
            else: hi = meio
        _SIG[chave] = hi
    return _SIG[chave]


class Rede:
    """h=0: regressao logistica; h>0: uma camada oculta ReLU. DP-SGD quando sigma>0.
    grupos: vetor opcional de ids de grupo; nesse caso amostragem, media e recorte sao por grupo (nivel do usuario)."""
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
            membros = [np.flatnonzero(inv == i) for i in range(len(unidades))]
        n = len(unidades); q = lote / n; passos = int(epocas / q)
        for _ in range(passos):
            sel = np.flatnonzero(r.uniform(size=n) < q)
            if len(sel) == 0: continue
            if inv is None:
                idx = sel; G = self._gradientes(X[idx], y[idx])
            else:
                idx = np.concatenate([membros[i] for i in sel])
                Gr = self._gradientes(X[idx], y[idx])
                gid = np.repeat(np.arange(len(sel)), [len(membros[i]) for i in sel])
                cont = np.bincount(gid, minlength=len(sel))[:, None]
                G = {}
                for k_, v in Gr.items():
                    s = np.zeros((len(sel), v.shape[1])); np.add.at(s, gid, v); G[k_] = s / cont
            if sigma > 0:
                norma = np.sqrt(sum((v ** 2).sum(1) for v in G.values()))
                f = np.minimum(1.0, recorte / (norma + 1e-12))
                G = {k_: v * f[:, None] for k_, v in G.items()}
            den = q * n if sigma > 0 else len(sel)
            passo = {k_: (v.sum(0) + (r.normal(0, sigma * recorte, v.shape[1]) if sigma > 0 else 0)) / den for k_, v in G.items()}
            self.w2 -= ta * passo["w2"]; self.b2 -= ta * float(passo["b2"][0])
            if self.h:
                self.W1 -= ta * passo["W1"].reshape(self.W1.shape); self.b1 -= ta * passo["b1"]
        return q, passos


def tpr_a(lab, s, a=0.01):
    fpr, tpr, _ = roc_curve(lab, s)
    return float(np.max(tpr[fpr <= a]))


def mascaras(u, U, seed):
    ua, uv, ut = split_usuarios(U, seed)
    return ua, uv, ut, np.isin(u, ua), np.isin(u, uv), np.isin(u, ut)


# ------------------------------------------------------------------ L1
def L1(sementes=range(30), U=4000):
    linhas = []
    for seed in sementes:
        X, y, u = gerar_painel(U, seed)
        ua, uv, ut, ma, mv, mt = mascaras(u, U, seed)
        Xa, ya, uA = X[ma], y[ma], u[ma]
        rng = np.random.default_rng(900 + seed)
        sub = {k: amostra_meses(uA, k, rng) for k in (1, 3)}
        d = X.shape[1]
        for C in (0.03, 0.1, 0.3, 1.0):
            m = LogisticRegression(max_iter=3000, C=C).fit(Xa, ya)
            r = metricas(y[mv], m.predict_proba(X[mv])[:, 1], y[mt], m.predict_proba(X[mt])[:, 1])
            linhas.append(dict(seed=seed, C=C, eps_pessoa="inf", k=12, **r))
            for eps_p in (1, 2, 4, 8):
                for k in (12, 3, 1):
                    idx = np.arange(len(ya)) if k == 12 else sub[k]
                    m = dp.LogisticRegression(epsilon=eps_p / k, data_norm=np.sqrt(d), C=C, max_iter=3000,
                                              random_state=seed).fit(Xa[idx], ya[idx])
                    r = metricas(y[mv], m.predict_proba(X[mv])[:, 1], y[mt], m.predict_proba(X[mt])[:, 1])
                    linhas.append(dict(seed=seed, C=C, eps_pessoa=eps_p, k=k, **r))
        print("L1", seed, flush=True)
        pd.DataFrame(linhas).to_csv(f"{SAIDA}/l1_lambda.csv", index=False)


# ------------------------------------------------------------------ L2
def L2(sementes=range(30), U=4000):
    linhas = []
    for seed in sementes:
        X, y, u = gerar_painel(U, seed)
        ua, uv, ut, ma, mv, mt = mascaras(u, U, seed)
        Xa, ya, uA = X[ma], y[ma], u[ma]
        rng = np.random.default_rng(900 + seed)
        k1 = amostra_meses(uA, 1, rng)
        d = X.shape[1]
        for h, nome in ((0, "RL-SGD"), (32, "MLP")):
            # referencias sem privacidade
            m = Rede(d, h, seed); m.fit(Xa, ya, lote=256, seed=seed)
            linhas.append(dict(seed=seed, modelo=nome, estrategia="sem PD (12 meses)", eps_pessoa="inf", **metricas(y[mv], m.proba(X[mv]), y[mt], m.proba(X[mt]))))
            for eps_p in (1, 2, 4, 8):
                # DP-SGD no nivel do usuario sobre os 12 meses; 64 usuarios esperados por passo
                n_usuarios = len(ua); q = 64 / n_usuarios; passos = int(20 / q)
                sig = sigma_para(eps_p, q, passos)
                m = Rede(d, h, seed); m.fit(Xa, ya, lote=64, sigma=sig, seed=seed, grupos=uA)
                linhas.append(dict(seed=seed, modelo=nome, estrategia="DP-SGD por usuário (12 meses)", eps_pessoa=eps_p, sigma=sig,
                                   **metricas(y[mv], m.proba(X[mv]), y[mt], m.proba(X[mt]))))
                # um mes por usuario + DP-SGD por registro
                n1 = len(k1); q = 64 / n1; passos = int(20 / q)
                sig = sigma_para(eps_p, q, passos)
                m = Rede(d, h, seed); m.fit(Xa[k1], ya[k1], lote=64, sigma=sig, seed=seed)
                linhas.append(dict(seed=seed, modelo=nome, estrategia="DP-SGD, um mês por usuário", eps_pessoa=eps_p, sigma=sig,
                                   **metricas(y[mv], m.proba(X[mv]), y[mt], m.proba(X[mt]))))
        print("L2", seed, flush=True)
        pd.DataFrame(linhas).to_csv(f"{SAIDA}/l2_dpsgd_pessoa.csv", index=False)


# ------------------------------------------------------------------ C1
def C1(sementes=range(10)):
    linhas = []
    n_tr = 20000; q = 256 / n_tr; passos = int(20 / q)
    for cen, ger in (("logistico", lambda s: gerar(40000, seed=s)), ("nao_linear", lambda s: gerar_nl(40000, seed=s))):
        for seed in sementes:
            df, y = ger(seed); X = normalizar(df)
            (Xa, ya), (Xv, yv), (Xt, yt) = dividir(X, y, seed, n_tr, 4000)
            for eps in (None, 8, 4, 1):
                m = Rede(X.shape[1], 0, seed)
                m.fit(Xa, ya, lote=256, sigma=0.0 if eps is None else sigma_para(eps, q, passos), seed=seed)
                linhas.append(dict(cenario=cen, seed=seed, modelo="RL-SGD", epsilon="inf" if eps is None else eps,
                                   **metricas(yv, m.proba(Xv), yt, m.proba(Xt))))
            print("C1", cen, seed, flush=True)
    pd.DataFrame(linhas).to_csv(f"{SAIDA}/c1_rl_dpsgd_transversal.csv", index=False)


# ------------------------------------------------------------------ R30
def R30(sementes=range(30), U=4000):
    p1l, p2l, p3l = [], [], []
    for seed in sementes:
        X, y, u = gerar_painel(U, seed)
        ua, uv, ut, ma, mv, mt = mascaras(u, U, seed)
        # P1 divisao
        n = len(y)
        (Ra, ra), (Rv, rv), (Rt, rt) = dividir(X, y, seed, n // 2, n // 10)
        for nome in ("RL", "RF", "RFc"):
            for div, (A, V, T) in {"aleatoria": ((Ra, ra), (Rv, rv), (Rt, rt)),
                                   "agrupada": ((X[ma], y[ma]), (X[mv], y[mv]), (X[mt], y[mt]))}.items():
                m = rf_controle(seed) if nome == "RFc" else modelo(nome, None, X.shape[1], seed)
                m.fit(*A)
                p1l.append(dict(seed=seed, modelo=nome, divisao=div, **metricas(V[1], m.predict_proba(V[0])[:, 1], T[1], m.predict_proba(T[0])[:, 1])))
        # P2 por pessoa (RL)
        Xa, ya, uA = X[ma], y[ma], u[ma]
        rng = np.random.default_rng(900 + seed)
        sub = {k: amostra_meses(uA, k, rng) for k in (1, 3)}
        m = modelo("RL", None, X.shape[1], seed).fit(Xa, ya)
        p2l.append(dict(seed=seed, eps_pessoa="inf", k=12, **metricas(y[mv], m.predict_proba(X[mv])[:, 1], y[mt], m.predict_proba(X[mt])[:, 1])))
        for eps_p in (1, 2, 4, 8):
            for k in (12, 3, 1):
                idx = np.arange(len(ya)) if k == 12 else sub[k]
                m = modelo("RL", eps_p / k, X.shape[1], seed).fit(Xa[idx], ya[idx])
                p2l.append(dict(seed=seed, eps_pessoa=eps_p, k=k, **metricas(y[mv], m.predict_proba(X[mv])[:, 1], y[mt], m.predict_proba(X[mt])[:, 1])))
        # P3 pertencimento por pessoa (perda media)
        rng = np.random.default_rng(950 + seed)
        k1 = amostra_meses(uA, 1, rng)
        cand = np.r_[ua, ut]; lab = np.r_[np.ones(len(ua)), np.zeros(len(ut))]
        for nome, eps, k, rot in (("RF", None, 12, "RF, sem PD"), ("RL", None, 12, "RL, sem PD"),
                                  ("RL", 8, 12, "RL, eps_r=8, 12 meses (eps_p=96)"), ("RL", 8, 1, "RL, eps_p=8, um mês")):
            idx = np.arange(len(ya)) if k == 12 else k1
            m = modelo(nome, eps, X.shape[1], seed).fit(Xa[idx], ya[idx])
            pp = np.clip(m.predict_proba(X)[:, 1], 1e-6, 1 - 1e-6)
            perda = -np.log(np.where(y == 1, pp, 1 - pp))
            s = -pd.Series(perda).groupby(u).mean().loc[cand].to_numpy()
            fpr, tpr, _ = roc_curve(lab, s)
            p3l.append(dict(seed=seed, alvo=rot, auc=roc_auc_score(lab, s), vantagem=float(np.max(tpr - fpr)), tpr1=tpr_a(lab, s)))
        print("R30", seed, flush=True)
        pd.DataFrame(p1l).to_csv(f"{SAIDA}/r30_divisao.csv", index=False)
        pd.DataFrame(p2l).to_csv(f"{SAIDA}/r30_pessoa.csv", index=False)
        pd.DataFrame(p3l).to_csv(f"{SAIDA}/r30_pertencimento.csv", index=False)


# ------------------------------------------------------------------ S
def S(sementes=range(10), U=4000):
    linhas = []
    configs = [("base", dict()), ("rho=0.3", dict(rho=0.3)), ("rho=0.9", dict(rho=0.9)),
               ("sd_efeito=0.5", dict(sd_efeito=0.5)), ("sd_efeito=1.3", dict(sd_efeito=1.3)),
               ("intercepto=-1.2", dict(intercepto=-1.2)), ("intercepto=0.0", dict(intercepto=0.0))]
    for nome_cfg, kw in configs:
        for seed in sementes:
            X, y, u = gerar_painel(U, seed, **kw)
            ua, uv, ut, ma, mv, mt = mascaras(u, U, seed)
            Xa, ya, uA = X[ma], y[ma], u[ma]
            rng = np.random.default_rng(900 + seed)
            k1 = amostra_meses(uA, 1, rng)
            base = dict(config=nome_cfg, seed=seed, prevalencia=y.mean())
            for rot, eps, idx in (("RL, sem PD", None, None), ("RL, eps_p=8, 12 meses", 8 / 12, None), ("RL, eps_p=8, um mês", 8, k1)):
                ii = np.arange(len(ya)) if idx is None else idx
                m = modelo("RL", eps, X.shape[1], seed).fit(Xa[ii], ya[ii])
                r = metricas(y[mv], m.predict_proba(X[mv])[:, 1], y[mt], m.predict_proba(X[mt])[:, 1])
                linhas.append(dict(**base, tipo="utilidade", alvo=rot, auc_pr=r["auc_pr"], auc_roc=r["auc_roc"]))
            m = modelo("RF", None, X.shape[1], seed).fit(Xa, ya)
            pp = np.clip(m.predict_proba(X)[:, 1], 1e-6, 1 - 1e-6)
            perda = -np.log(np.where(y == 1, pp, 1 - pp))
            cand = np.r_[ua, ut]; lab = np.r_[np.ones(len(ua)), np.zeros(len(ut))]
            s = -pd.Series(perda).groupby(u).mean().loc[cand].to_numpy()
            linhas.append(dict(**base, tipo="pertencimento", alvo="RF, sem PD", auc=roc_auc_score(lab, s), tpr1=tpr_a(lab, s)))
        print("S", nome_cfg, flush=True)
        pd.DataFrame(linhas).to_csv(f"{SAIDA}/s_sensibilidade.csv", index=False)


# ------------------------------------------------------------------ A
def A(sementes=range(30), U=4000, R=4):
    """Calibracao pela dificuldade (Watson et al. 2022), offline: modelos de referencia treinados em metades
    aleatorias de uma populacao independente do mesmo gerador; escore = perda media de referencia - perda do alvo (por usuario)."""
    linhas = []
    for seed in sementes:
        X, y, u = gerar_painel(U, seed)
        ua, uv, ut, ma, mv, mt = mascaras(u, U, seed)
        Xa, ya, uA = X[ma], y[ma], u[ma]
        Xr, yr, ur = gerar_painel(U, 1000 + seed)          # populacao independente do atacante
        cand = np.r_[ua, ut]; lab = np.r_[np.ones(len(ua)), np.zeros(len(ut))]
        rng = np.random.default_rng(970 + seed)
        k1 = amostra_meses(uA, 1, rng)
        alvos = (("RF, sem PD", "RF", None, False), ("RL, sem PD", "RL", None, False),
                 ("RL, eps_r=8, 12 meses (eps_p=96)", "RL", 8, False), ("RL, eps_p=8, um mês", "RL", 8, True))
        for rot, nome, eps, um_mes in alvos:
            idx = k1 if um_mes else np.arange(len(ya))
            m = modelo(nome, eps, X.shape[1], seed).fit(Xa[idx], ya[idx])
            pp = np.clip(m.predict_proba(X)[:, 1], 1e-6, 1 - 1e-6)
            pa = pd.Series(-np.log(np.where(y == 1, pp, 1 - pp))).groupby(u).mean().loc[cand].to_numpy()
            pref = []
            for j in range(R):
                rr = np.random.default_rng(5000 + 10 * seed + j)
                usuarios = rr.choice(U, U // 2, replace=False); mm = np.isin(ur, usuarios)
                Xm, ym, um = Xr[mm], yr[mm], ur[mm]
                if um_mes:
                    ii = amostra_meses(um, 1, rr); Xm, ym = Xm[ii], ym[ii]
                ref = modelo(nome, eps, X.shape[1], 100 * seed + j).fit(Xm, ym)
                rp = np.clip(ref.predict_proba(X)[:, 1], 1e-6, 1 - 1e-6)
                pref.append(pd.Series(-np.log(np.where(y == 1, rp, 1 - rp))).groupby(u).mean().loc[cand].to_numpy())
            s = np.mean(pref, 0) - pa
            fpr, tpr, _ = roc_curve(lab, s)
            linhas.append(dict(seed=seed, alvo=rot, ataque="calibrado", auc=roc_auc_score(lab, s), vantagem=float(np.max(tpr - fpr)), tpr1=tpr_a(lab, s)))
            s0 = -pa; fpr, tpr, _ = roc_curve(lab, s0)
            linhas.append(dict(seed=seed, alvo=rot, ataque="perda média", auc=roc_auc_score(lab, s0), vantagem=float(np.max(tpr - fpr)), tpr1=tpr_a(lab, s0)))
        print("A", seed, flush=True)
        pd.DataFrame(linhas).to_csv(f"{SAIDA}/a_calibrado.csv", index=False)


if __name__ == "__main__":
    t0 = time.time()
    for f in sys.argv[1:]:
        globals()[f]()
        print(f, "concluído", round(time.time() - t0, 1), flush=True)
