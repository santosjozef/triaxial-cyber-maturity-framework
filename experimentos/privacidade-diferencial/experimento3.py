"""Experimentos do trabalho final (resposta ao parecer, parte 2).

P1: dados longitudinais (12 meses por usuario) -- divisao aleatoria por registro x
    divisao agrupada por usuario; mede o otimismo da divisao aleatoria.
P2: privacidade por pessoa -- mesmo orcamento por pessoa (eps_p), obtido por
    (a) todos os 12 meses com eps_r = eps_p/12 (privacidade de grupo),
    (b) limitacao de contribuicao a k = 3 meses por usuario com eps_r = eps_p/3,
    (c) k = 1 mes por usuario com eps_r = eps_p.
P3: inferencia de pertencimento no nivel da pessoa (o atacante decide se o
    usuario participou do treino, agregando a perda dos seus meses).
E1b: controle de capacidade -- floresta nao privada com 50 arvores e profundidade 6.
Saidas em resultados/p1_divisao.csv, p2_pessoa.csv, p3_pertencimento_pessoa.csv, e1b_rf_controle.csv
"""
import sys, time, warnings
import numpy as np, pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score, average_precision_score, roc_curve
from gerador import gerar, normalizar
from experimento import modelo, metricas, dividir

warnings.filterwarnings("ignore")
T = 12
DINAMICAS = ["T1_falhas_login", "T2_frac_login_fora_horario", "T3_novos_dispositivos", "T4_viagem_impossivel",
             "P1_taxa_falha_simulacao_phishing", "P2_tempo_clique_urgente_min", "D1_chamados_reset_senha"]


def logit(df):
    return (-4.35 + 2.2 * df["P1_taxa_falha_simulacao_phishing"] - 0.006 * df["P2_tempo_clique_urgente_min"]
            - 0.15 * (df["P3_autoeficacia"] - 3) + 0.0012 * df["O1_dias_desde_treinamento"]
            + 1.3 * df["O2_credencial_exposta_cti"] - 0.2 * df["O3_politica_assinada"]
            + 0.12 * df["D1_chamados_reset_senha"] - 0.3 * df["D2_sso_adotado"] + 0.45 * df["D3_byod_nao_gerenciado"]
            + 0.35 * df["D4_shadow_it"] + 0.06 * df["T1_falhas_login"] + 2.0 * df["T2_frac_login_fora_horario"]
            + 0.25 * df["T3_novos_dispositivos"] + 1.0 * df["T4_viagem_impossivel"] - 0.9 * df["T5_mfa_ativo"]
            + 0.35 * df["T6_nivel_privilegio"] + 1.2 * df["O2_credencial_exposta_cti"] * (1 - df["T5_mfa_ativo"])
            + 1.5 * df["T4_viagem_impossivel"] * (1 - df["T5_mfa_ativo"])).to_numpy()


def gerar_painel(U, seed=0, rho=0.6, sd_efeito=0.9, intercepto=-0.55):
    """U usuarios x 12 meses. Variaveis estaticas fixas por usuario; dinamicas com persistencia rho;
    exposicao de credencial e 'pegajosa'; efeito aleatorio do usuario no logito (premissas de simulacao)."""
    rng = np.random.default_rng(50_000 + seed)
    base, _ = gerar(U, seed=60_000 + seed)
    b = rng.normal(0, sd_efeito, U)
    exposto = base["O2_credencial_exposta_cti"].to_numpy().copy()
    dias = base["O1_dias_desde_treinamento"].to_numpy().copy()
    partes = []
    for m in range(T):
        mes, _ = gerar(U, seed=70_000 + 100 * seed + m)
        df = base.copy()
        for c in DINAMICAS:
            if c in ("T4_viagem_impossivel", "T3_novos_dispositivos", "T1_falhas_login", "D1_chamados_reset_senha"):
                df[c] = np.where(rng.uniform(size=U) < rho, base[c], mes[c])
            else:
                df[c] = rho * base[c] + (1 - rho) * mes[c]
        exposto = np.maximum(exposto, rng.binomial(1, 0.006, U))
        treinou = rng.uniform(size=U) < 1 / 18
        dias = np.where(treinou, 0, np.minimum(dias + 30, 730))
        df["O2_credencial_exposta_cti"] = exposto
        df["O1_dias_desde_treinamento"] = dias
        z = logit(df) + b + intercepto
        df["y"] = rng.binomial(1, 1 / (1 + np.exp(-z)))
        df["usuario"] = np.arange(U)
        df["mes"] = m
        partes.append(df)
    d = pd.concat(partes, ignore_index=True)
    y = d.pop("y").to_numpy(); u = d.pop("usuario").to_numpy(); d.pop("mes")
    return normalizar(d), y, u


def split_usuarios(U, seed, f_tr=0.5, f_va=0.1):
    rng = np.random.default_rng(800 + seed)
    p = rng.permutation(U)
    a, b = int(f_tr * U), int((f_tr + f_va) * U)
    return p[:a], p[a:b], p[b:]


def p1(U=4000):
    linhas = []
    for seed in range(10):
        X, y, u = gerar_painel(U, seed)
        # (i) divisao aleatoria por registro
        n = len(y); n_tr, n_va = n // 2, n // 10
        (Xa, ya), (Xv, yv), (Xt, yt) = dividir(X, y, seed, n_tr, n_va)
        # (ii) divisao agrupada por usuario
        ua, uv, ut = split_usuarios(U, seed)
        ma, mv, mt = np.isin(u, ua), np.isin(u, uv), np.isin(u, ut)
        for nome, eps in [("RL", None), ("RF", None), ("RFc", None), ("RL", 8), ("RL", 4)]:
            for div, (A, V, Te) in {"aleatoria": ((Xa, ya), (Xv, yv), (Xt, yt)),
                                    "agrupada": ((X[ma], y[ma]), (X[mv], y[mv]), (X[mt], y[mt]))}.items():
                m = rf_controle(seed) if nome == "RFc" else modelo(nome, eps, X.shape[1], seed)
                m.fit(*A)
                r = metricas(V[1], m.predict_proba(V[0])[:, 1], Te[1], m.predict_proba(Te[0])[:, 1])
                linhas.append(dict(seed=seed, modelo=nome, epsilon=("inf" if eps is None else eps), divisao=div, **r))
        print("P1 seed", seed, "prev", round(y.mean(), 4), flush=True)
    pd.DataFrame(linhas).to_csv("resultados/p1_divisao.csv", index=False)


def amostra_meses(u, k, rng):
    """Mantem no maximo k registros (meses) por usuario."""
    idx = []
    for usr in np.unique(u):
        pos = np.flatnonzero(u == usr)
        idx.append(rng.choice(pos, size=min(k, len(pos)), replace=False))
    return np.concatenate(idx)


def p2(U=4000):
    linhas = []
    for seed in range(10):
        X, y, u = gerar_painel(U, seed)
        ua, uv, ut = split_usuarios(U, seed)
        ma, mv, mt = np.isin(u, ua), np.isin(u, uv), np.isin(u, ut)
        Xa, ya, uA = X[ma], y[ma], u[ma]
        rng = np.random.default_rng(900 + seed)
        sub = {k: amostra_meses(uA, k, rng) for k in (1, 3)}
        for nome in ["RL", "NB"]:
            m = modelo(nome, None, X.shape[1], seed).fit(Xa, ya)
            r = metricas(y[mv], m.predict_proba(X[mv])[:, 1], y[mt], m.predict_proba(X[mt])[:, 1])
            linhas.append(dict(seed=seed, modelo=nome, eps_pessoa="inf", estrategia="sem PD (12 meses)", k=12, eps_registro="inf", **r))
            for eps_p in [1, 2, 4, 8]:
                for k in (12, 3, 1):
                    idx = np.arange(len(ya)) if k == 12 else sub[k]
                    eps_r = eps_p / k
                    m = modelo(nome, eps_r, X.shape[1], seed).fit(Xa[idx], ya[idx])
                    r = metricas(y[mv], m.predict_proba(X[mv])[:, 1], y[mt], m.predict_proba(X[mt])[:, 1])
                    linhas.append(dict(seed=seed, modelo=nome, eps_pessoa=eps_p, estrategia=f"k={k}", k=k, eps_registro=eps_r, **r))
        print("P2 seed", seed, flush=True)
    pd.DataFrame(linhas).to_csv("resultados/p2_pessoa.csv", index=False)


def tpr_a_fpr(lab, s, alvo=0.01):
    fpr, tpr, _ = roc_curve(lab, s)
    return float(np.max(tpr[fpr <= alvo]))


def p3(U=4000):
    """Pertencimento no nivel da pessoa: membros = usuarios de treino; nao membros = usuarios de teste."""
    linhas = []
    for seed in range(10):
        X, y, u = gerar_painel(U, seed)
        ua, uv, ut = split_usuarios(U, seed)
        ma = np.isin(u, ua)
        Xa, ya, uA = X[ma], y[ma], u[ma]
        rng = np.random.default_rng(950 + seed)
        k1 = amostra_meses(uA, 1, rng)
        cand = np.r_[ua, ut]
        lab = np.r_[np.ones(len(ua)), np.zeros(len(ut))]
        configs = [("RF", None, 12, None), ("RL", None, 12, None),
                   ("RL", 8 / 12, 12, "eps_pessoa=8, k=12"), ("RL", 8, 1, "eps_pessoa=8, k=1"),
                   ("RL", 8, 12, "eps_registro=8, k=12 (eps_pessoa=96)")]
        for nome, eps, k, rot in configs:
            idx = np.arange(len(ya)) if k == 12 else k1
            m = modelo(nome, eps, X.shape[1], seed).fit(Xa[idx], ya[idx])
            p1_ = np.clip(m.predict_proba(X)[:, 1], 1e-6, 1 - 1e-6)
            perda = -np.log(np.where(y == 1, p1_, 1 - p1_))
            media = pd.Series(perda).groupby(u).mean()
            s = -media.loc[cand].to_numpy()            # menor perda media -> mais provavel membro
            fpr, tpr, _ = roc_curve(lab, s)
            linhas.append(dict(seed=seed, modelo=nome, config=rot or "sem PD", auc=roc_auc_score(lab, s),
                               vantagem=float(np.max(tpr - fpr)), tpr1=tpr_a_fpr(lab, s)))
        print("P3 seed", seed, flush=True)
    pd.DataFrame(linhas).to_csv("resultados/p3_pertencimento_pessoa.csv", index=False)


def rf_controle(seed):
    return RandomForestClassifier(n_estimators=50, max_depth=6, random_state=seed, n_jobs=-1)


def e1b():
    linhas = []
    for seed in range(10):
        df, y = gerar(40000, seed=seed)
        X = normalizar(df)
        (Xa, ya), (Xv, yv), (Xt, yt) = dividir(X, y, seed, 20000, 4000)
        m = rf_controle(seed).fit(Xa, ya)
        linhas.append(dict(seed=seed, modelo="RF 50x6 sem PD", **metricas(yv, m.predict_proba(Xv)[:, 1], yt, m.predict_proba(Xt)[:, 1])))
    pd.DataFrame(linhas).to_csv("resultados/e1b_rf_controle.csv", index=False)
    print("E1b ok", flush=True)


if __name__ == "__main__":
    t0 = time.time()
    for f in sys.argv[1:] or ["e1b", "p1", "p2", "p3"]:
        globals()[f]()
    print("tempo total (s):", round(time.time() - t0, 1))
