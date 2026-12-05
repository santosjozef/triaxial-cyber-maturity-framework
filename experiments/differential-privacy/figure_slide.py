import pandas as pd, numpy as np, matplotlib
import os; os.makedirs("figures", exist_ok=True)
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"font.family": "serif", "font.serif": ["DejaVu Serif"], "font.size": 9,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.6, "legend.frameon": False})
BLUE, GRAY, GRAY2, ORANGE = "#1f5fa8", "#7a7a7a", "#b5b5b5", "#c0602a"
fig, (a, b) = plt.subplots(1, 2, figsize=(7.0, 2.5), gridspec_kw=dict(width_ratios=[1.25, 1]))
p2 = pd.read_csv("results/p2_person.csv", dtype={"eps_person": str}); p2 = p2[p2.model == "LR"]
base = p2[p2.eps_person == "inf"].auc_pr.mean(); eps = ["1", "2", "4", "8"]; x = np.arange(4); w = 0.26
for i, (k, c, lbl) in enumerate([("k=12", GRAY2, "12 months per person"), ("k=3", GRAY, "3 months per person"), ("k=1", BLUE, "1 month per person")]):
    g = p2[p2.strategy == k].groupby("eps_person").auc_pr.agg(["mean", "std"]).loc[eps]
    a.bar(x + (i - 1) * w, g["mean"], w, yerr=g["std"], color=c, capsize=1.5, error_kw=dict(lw=0.6), label=lbl)
a.axhline(base, color="black", ls="--", lw=0.8, label=f"no DP ({base:.2f})")
a.set_xticks(x); a.set_xticklabels(eps); a.set_xlabel("Per-person budget ε"); a.set_ylabel("AUC-PR")
a.set_ylim(0, 0.32); a.legend(fontsize=7, loc="upper left", ncol=2); a.set_title("(a) Protecting the person costs more", fontsize=9)
e5 = pd.read_csv("results/e5_membership_scale.csv"); e5["epsilon"] = e5.epsilon.astype(str)
p3 = pd.read_csv("results/p3_person_membership.csv")
val = [e5[(e5.N == 20000) & (e5.model == "RF") & (e5.epsilon == "inf")].tpr1_shadow, p3[p3.model == "RF"].tpr1,
       pd.concat([e5[e5.epsilon != "inf"].tpr1_shadow, p3[p3.config != "no DP"].tpr1])]
b.bar(range(3), [v.mean() * 100 for v in val], yerr=[v.std() * 100 for v in val], color=[GRAY, ORANGE, BLUE], capsize=2, error_kw=dict(lw=0.6))
b.axhline(1, color="black", ls=":", lw=0.7, label="chance (1%)"); b.legend(fontsize=7, loc="upper right", bbox_to_anchor=(1.0, 0.9))
b.set_xticks(range(3)); b.set_xticklabels(["Forest\nno DP\nper record", "Forest\nno DP\nper person", "Versions\nwith DP"], fontsize=7.5)
b.set_ylabel("Attacker hit rate\nat 1% false positives (%)"); b.set_ylim(0, 17.5); b.set_title("(b) Leakage when aggregating the person", fontsize=9)
for i, v in enumerate(val): b.text(i, v.mean() * 100 + v.std() * 100 + 0.4, f"{v.mean()*100:.1f}%", ha="center", fontsize=7.5)
fig.tight_layout(); fig.savefig("figures/fig_slide_person.png", dpi=250, facecolor="white"); print("ok")
