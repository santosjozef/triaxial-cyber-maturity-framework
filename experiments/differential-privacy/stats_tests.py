"""Paired Wilcoxon tests (by seed) with Holm correction for the main comparisons."""
import numpy as np, pandas as pd
from scipy.stats import wilcoxon
R = "results/"
def pair(a, b, name, met):
    a, b = np.asarray(a), np.asarray(b)
    p = wilcoxon(a, b, zero_method="zsplit").pvalue
    return dict(comparison=name, metric=met, mean_a=a.mean(), mean_b=b.mean(), diff=(a - b).mean(), n=len(a), p=p)
L = []
e1 = pd.read_csv(R + "e1_utility.csv"); e1["epsilon"] = e1.epsilon.astype(str)
g = lambda m, e: e1[(e1.model == m) & (e1.epsilon == e)].sort_values("seed")
for e in ["8.0", "4.0", "1.0"]:
    L.append(pair(g("LR", "inf").auc_pr, g("LR", e).auc_pr, f"E1 LR no DP vs LR eps={e}", "AUC-PR"))
for e in ["8.0", "4.0"]:
    L.append(pair(g("LR", e).auc_pr, g("RF", e).auc_pr, f"E1 LR vs RF private eps={e}", "AUC-PR"))
    L.append(pair(g("LR", e).auc_pr, g("NB", e).auc_pr, f"E1 LR vs NB private eps={e}", "AUC-PR"))
rfc = pd.read_csv(R + "e1b_rf_control.csv").sort_values("seed")
L.append(pair(rfc.auc_pr, g("RF", "8.0").auc_pr, "E1b RF 50x6 no DP vs RF 50x6 eps=8", "AUC-PR"))
L.append(pair(rfc.auc_pr, g("RF", "inf").auc_pr, "E1b RF 50x6 vs RF 100 no DP", "AUC-PR"))
e3 = pd.read_csv(R + "e3_minimization.csv"); e3["epsilon"] = e3.epsilon.astype(str)
h = lambda d, e: e3[(e3.dimension == d) & (e3.epsilon == e)].sort_values("seed")
for met in ["auc_roc", "auc_pr"]:
    L.append(pair(h(16, "4.0")[met], h(64, "4.0")[met], "E3 d=16 vs d=64, eps=4", met))
    L.append(pair(h(16, "inf")[met], h(64, "inf")[met], "E3 d=16 vs d=64, no DP", met))
p1 = pd.read_csv(R + "p1_split.csv"); p1["epsilon"] = p1.epsilon.astype(str)
for m, e in [("RF", "inf"), ("RFc", "inf"), ("LR", "inf"), ("LR", "8.0")]:
    s = p1[(p1.model == m) & (p1.epsilon == e)]
    L.append(pair(s[s.split == "random"].sort_values("seed").auc_pr, s[s.split == "grouped"].sort_values("seed").auc_pr,
                  f"P1 {m} eps={e}: random vs grouped", "AUC-PR"))
p2 = pd.read_csv(R + "p2_person.csv"); p2["eps_person"] = p2.eps_person.astype(str)
q = lambda e, k: p2[(p2.model == "LR") & (p2.eps_person == e) & (p2.strategy == k)].sort_values("seed")
L.append(pair(q("8.0", "k=1").auc_pr, q("8.0", "k=12").auc_pr, "P2 LR eps_p=8: k=1 vs k=12", "AUC-PR"))
L.append(pair(q("inf", "no DP (12 months)").auc_pr, q("8.0", "k=1").auc_pr, "P2 LR no DP vs eps_p=8 k=1", "AUC-PR"))
p3 = pd.read_csv(R + "p3_person_membership.csv")
L.append(pair(p3[(p3.model == "RF")].sort_values("seed").auc, np.full(10, 0.5), "P3 RF no DP vs chance", "attack AUC"))
df = pd.DataFrame(L)
# Holm
o = np.argsort(df.p.values); m = len(df); adj = np.empty(m); run = 0
for r, i in enumerate(o):
    run = max(run, min(1, (m - r) * df.p.values[i])); adj[i] = run
df["p_holm"] = adj
df.round(4).to_csv(R + "wilcoxon_tests.csv", index=False)
pd.set_option("display.width", 200); print(df.round(4).to_string())
