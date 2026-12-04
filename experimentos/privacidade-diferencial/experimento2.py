"""Experimentos complementares E4-E6 (resposta ao parecer de revisao).

E4: cenario gerador NAO linear (regras com limiares e interacoes de ordem 2 e 3),
    para testar se a vantagem da regressao logistica e artefato do gerador logistico.
E5: auditoria de pertencimento em N = 1.000, 5.000 e 20.000 membros, com
    (a) ataque por limiar de perda (Yeom et al.) e (b) ataque com modelos-sombra
    (Shokri et al.), reportando AUC, vantagem e TPR a 1% de FPR.
E6: escolha privada do limiar de decisao (mecanismo exponencial, eps_t = 0,1 ou 0,5),
    debitada do orcamento, comparada a escolha nao privada.
Saidas: resultados/e4_nao_linear.csv, e5_pertencimento_escala.csv, e6_limiar_privado.csv
"""
import os, sys, time, warnings
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score, roc_curve, f1_score, precision_score, recall_score
from gerador import gerar, normalizar
from experimento import modelo, metricas, dividir

warnings.filterwarnings("ignore")
os.makedirs("resultados", exist_ok=True)


# ---------------------------------------------------------------- E4
def gerar_nl(n, seed=0):
    """Mesmas 16 variaveis; rotulo definido por regras de arvore (premissas de simulacao)."""
    df, _ = gerar(n, seed=seed)
    rng = np.random.default_rng(10_000 + seed)
    r = lambda c: df[c].to_numpy()
    z = (-4.6
         + 2.4 * ((r("P1_taxa_falha_simulacao_phishing") > 0.35) & (r("O1_dias_desde_treinamento") > 300) & (r("P3_autoeficacia") < 3.2))
         + 2.6 * ((r("O2_credencial_exposta_cti") == 1) & (r("T5_mfa_ativo") == 0))
         + 2.3 * ((r("T4_viagem_impossivel") == 1) & (r("T5_mfa_ativo") == 0))
         + 1.6 * ((r("T1_falhas_login") > 5) & (r("D2_sso_adotado") == 0))
         + 1.4 * ((r("T3_novos_dispositivos") >= 2) & (r("D3_byod_nao_gerenciado") == 1))
         + 1.3 * ((r("T6_nivel_privilegio") == 2) & (r("T2_frac_login_fora_horario") > 0.2))
         + 1.1 * (r("D3_byod_nao_gerenciado") != r("D4_shadow_it"))          # XOR
         + 0.9 * (r("P2_tempo_clique_urgente_min") < 8))
    y = rng.binomial(1, 1 / (1 + np.exp(-z)))
    return df, y


def e4():
    linhas = []
    for seed in range(10):
        df, y = gerar_nl(40000, seed=seed)
        X = normalizar(df)
        (Xa, ya), (Xv, yv), (Xt, yt) = dividir(X, y, seed, 20000, 4000)
        for nome in ["RL", "NB", "RF"]:
            for eps in [None, 1, 2, 4, 8]:
                m = modelo(nome, eps, X.shape[1], seed).fit(Xa, ya)
                r = metricas(yv, m.predict_proba(Xv)[:, 1], yt, m.predict_proba(Xt)[:, 1])
                linhas.append(dict(seed=seed, modelo=nome, epsilon=("inf" if eps is None else eps), **r))
        print("E4 seed", seed, flush=True)
    pd.DataFrame(linhas).to_csv("resultados/e4_nao_linear.csv", index=False)


# ---------------------------------------------------------------- E5
def tpr_a_fpr(lab, s, alvo=0.01):
    fpr, tpr, _ = roc_curve(lab, s)
    return float(np.max(tpr[fpr <= alvo])) if np.any(fpr <= alvo) else 0.0


def resumo_ataque(lab, s):
    fpr, tpr, _ = roc_curve(lab, s)
    return roc_auc_score(lab, s), float(np.max(tpr - fpr)), tpr_a_fpr(lab, s)


def atributos(m, X, y):
    p1 = np.clip(m.predict_proba(X)[:, 1], 1e-6, 1 - 1e-6)
    pv = np.where(y == 1, p1, 1 - p1)                       # confianca na classe verdadeira
    return np.c_[pv, np.log(pv), y, p1]


def e5(tamanhos=(1000, 5000, 20000), n_sombras=4):
    linhas = []
    for N in tamanhos:
        sementes = range(10) if N <= 1000 else range(5)
        for seed in sementes:
            total = 2 * N * (1 + n_sombras)
            df, y = gerar(total, seed=7000 + seed + N)
            X = normalizar(df)
            idx = np.random.default_rng(seed).permutation(total)
            blocos = idx.reshape(1 + n_sombras, 2 * N)
            mem, non = blocos[0][:N], blocos[0][N:]
            lab = np.r_[np.ones(N), np.zeros(N)]
            for nome in ["RL", "RF"]:
                for eps in [None, 1, 4, 8]:
                    alvo = modelo(nome, eps, X.shape[1], seed).fit(X[mem], y[mem])
                    # (a) limiar de perda
                    A = np.r_[atributos(alvo, X[mem], y[mem]), atributos(alvo, X[non], y[non])]
                    auc_l, adv_l, tpr_l = resumo_ataque(lab, A[:, 1])
                    # (b) modelos-sombra: o atacante conhece a distribuicao e treina copias do alvo
                    feats, labs = [], []
                    for k in range(1, 1 + n_sombras):
                        sm, sn = blocos[k][:N], blocos[k][N:]
                        som = modelo(nome, eps, X.shape[1], 100 * seed + k).fit(X[sm], y[sm])
                        feats += [atributos(som, X[sm], y[sm]), atributos(som, X[sn], y[sn])]
                        labs += [np.ones(N), np.zeros(N)]
                    atk = HistGradientBoostingClassifier(max_iter=150, max_depth=3, random_state=seed)
                    atk.fit(np.vstack(feats), np.concatenate(labs))
                    auc_s, adv_s, tpr_s = resumo_ataque(lab, atk.predict_proba(A)[:, 1])
                    linhas.append(dict(N=N, seed=seed, modelo=nome, epsilon=("inf" if eps is None else eps),
                                       auc_perda=auc_l, vant_perda=adv_l, tpr1_perda=tpr_l,
                                       auc_sombra=auc_s, vant_sombra=adv_s, tpr1_sombra=tpr_s))
            print("E5 N", N, "seed", seed, flush=True)
        pd.DataFrame(linhas).to_csv("resultados/e5_pertencimento_escala.csv", index=False)


# ---------------------------------------------------------------- E6
GRADE = np.linspace(0.01, 0.60, 120)        # grade publica de limiares


def limiar_privado(y_val, p_val, eps_t, rng, custo_fp=0.15):
    """Mecanismo exponencial; utilidade u(t) = VP(t) - 0,15*FP(t), sensibilidade 1."""
    u = np.array([np.sum((p_val >= t) & (y_val == 1)) - custo_fp * np.sum((p_val >= t) & (y_val == 0)) for t in GRADE])
    w = eps_t * (u - u.max()) / 2.0
    pr = np.exp(w) / np.exp(w).sum()
    return GRADE[rng.choice(len(GRADE), p=pr)]


def e6():
    linhas = []
    for seed in range(10):
        df, y = gerar(40000, seed=seed)
        X = normalizar(df)
        (Xa, ya), (Xv, yv), (Xt, yt) = dividir(X, y, seed, 20000, 4000)
        rng = np.random.default_rng(900 + seed)
        for eps in [1, 2, 4, 8]:
            m = modelo("RL", eps, X.shape[1], seed).fit(Xa, ya)
            pv, pt = m.predict_proba(Xv)[:, 1], m.predict_proba(Xt)[:, 1]
            base = metricas(yv, pv, yt, pt)
            for eps_t in [0.1, 0.5]:
                for rep in range(5):
                    t = limiar_privado(yv, pv, eps_t, rng)
                    yh = pt >= t
                    linhas.append(dict(seed=seed, rep=rep, epsilon=eps, eps_t=eps_t, eps_total=eps + eps_t,
                                       f1_nao_privado=base["f1"], f1_privado=f1_score(yt, yh, zero_division=0),
                                       precisao_privado=precision_score(yt, yh, zero_division=0),
                                       revocacao_privado=recall_score(yt, yh, zero_division=0)))
        print("E6 seed", seed, flush=True)
    pd.DataFrame(linhas).to_csv("resultados/e6_limiar_privado.csv", index=False)


if __name__ == "__main__":
    t0 = time.time()
    for f in sys.argv[1:] or ["e4", "e6", "e5"]:
        globals()[f]()
    print("tempo total (s):", round(time.time() - t0, 1))
