"""Testes de Wilcoxon pareados (por semente) com correcao de Holm para as comparacoes principais."""
import numpy as np, pandas as pd
from scipy.stats import wilcoxon
R = "resultados/"
def par(a, b, nome, met):
    a, b = np.asarray(a), np.asarray(b)
    p = wilcoxon(a, b, zero_method="zsplit").pvalue
    return dict(comparacao=nome, metrica=met, media_a=a.mean(), media_b=b.mean(), dif=(a - b).mean(), n=len(a), p=p)
L = []
e1 = pd.read_csv(R + "e1_utilidade.csv"); e1["epsilon"] = e1.epsilon.astype(str)
g = lambda m, e: e1[(e1.modelo == m) & (e1.epsilon == e)].sort_values("seed")
for e in ["8.0", "4.0", "1.0"]:
    L.append(par(g("RL", "inf").auc_pr, g("RL", e).auc_pr, f"E1 RL sem PD vs RL eps={e}", "AUC-PR"))
for e in ["8.0", "4.0"]:
    L.append(par(g("RL", e).auc_pr, g("RF", e).auc_pr, f"E1 RL vs RF privados eps={e}", "AUC-PR"))
    L.append(par(g("RL", e).auc_pr, g("NB", e).auc_pr, f"E1 RL vs NB privados eps={e}", "AUC-PR"))
rfc = pd.read_csv(R + "e1b_rf_controle.csv").sort_values("seed")
L.append(par(rfc.auc_pr, g("RF", "8.0").auc_pr, "E1b RF 50x6 sem PD vs RF 50x6 eps=8", "AUC-PR"))
L.append(par(rfc.auc_pr, g("RF", "inf").auc_pr, "E1b RF 50x6 vs RF 100 sem PD", "AUC-PR"))
e3 = pd.read_csv(R + "e3_minimizacao.csv"); e3["epsilon"] = e3.epsilon.astype(str)
h = lambda d, e: e3[(e3.dimensao == d) & (e3.epsilon == e)].sort_values("seed")
for met in ["auc_roc", "auc_pr"]:
    L.append(par(h(16, "4.0")[met], h(64, "4.0")[met], "E3 d=16 vs d=64, eps=4", met))
    L.append(par(h(16, "inf")[met], h(64, "inf")[met], "E3 d=16 vs d=64, sem PD", met))
p1 = pd.read_csv(R + "p1_divisao.csv"); p1["epsilon"] = p1.epsilon.astype(str)
for m, e in [("RF", "inf"), ("RFc", "inf"), ("RL", "inf"), ("RL", "8.0")]:
    s = p1[(p1.modelo == m) & (p1.epsilon == e)]
    L.append(par(s[s.divisao == "aleatoria"].sort_values("seed").auc_pr, s[s.divisao == "agrupada"].sort_values("seed").auc_pr,
                 f"P1 {m} eps={e}: aleatoria vs agrupada", "AUC-PR"))
p2 = pd.read_csv(R + "p2_pessoa.csv"); p2["eps_pessoa"] = p2.eps_pessoa.astype(str)
q = lambda e, k: p2[(p2.modelo == "RL") & (p2.eps_pessoa == e) & (p2.estrategia == k)].sort_values("seed")
L.append(par(q("8.0", "k=1").auc_pr, q("8.0", "k=12").auc_pr, "P2 RL eps_p=8: k=1 vs k=12", "AUC-PR"))
L.append(par(q("inf", "sem PD (12 meses)").auc_pr, q("8.0", "k=1").auc_pr, "P2 RL sem PD vs eps_p=8 k=1", "AUC-PR"))
p3 = pd.read_csv(R + "p3_pertencimento_pessoa.csv")
L.append(par(p3[(p3.modelo == "RF")].sort_values("seed").auc, np.full(10, 0.5), "P3 RF sem PD vs acaso", "AUC ataque"))
df = pd.DataFrame(L)
# Holm
o = np.argsort(df.p.values); m = len(df); adj = np.empty(m); run = 0
for r, i in enumerate(o):
    run = max(run, min(1, (m - r) * df.p.values[i])); adj[i] = run
df["p_holm"] = adj
df.round(4).to_csv(R + "testes_wilcoxon.csv", index=False)
pd.set_option("display.width", 200); print(df.round(4).to_string())
