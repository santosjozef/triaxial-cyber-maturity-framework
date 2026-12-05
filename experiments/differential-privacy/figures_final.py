"""New figures of the final paper (English labels): E3 with AUC-PR, P2 (person) and leakage (E5/P3)."""
import pandas as pd, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"font.family": "serif", "font.serif": ["DejaVu Serif"], "font.size": 8,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.6,
                     "legend.frameon": False, "pdf.fonttype": 42})
BLUE, GRAY, GRAY2, ORANGE = "#1f5fa8", "#7a7a7a", "#b5b5b5", "#c0602a"
OUT = "figures/ieee/"
import os; os.makedirs(OUT, exist_ok=True)

# E3: AUC-ROC and AUC-PR x eps for d = 16, 32, 64
e3 = pd.read_csv("results/e3_minimization.csv"); e3["eps"] = e3.epsilon.replace("inf", np.inf).astype(float)
fig, axs = plt.subplots(1, 2, figsize=(7.0, 2.3))
for ax, met, lbl in [(axs[0], "auc_roc", "AUC-ROC"), (axs[1], "auc_pr", "AUC-PR")]:
    for d, c, mk in [(16, BLUE, "o"), (32, GRAY, "s"), (64, GRAY2, "^")]:
        g = e3[(e3.dimension == d) & np.isfinite(e3.eps)].groupby("eps")[met].agg(["mean", "std"])
        ax.errorbar(g.index, g["mean"], yerr=g["std"], color=c, marker=mk, ms=3.5, lw=1.1, capsize=2, elinewidth=0.6,
                    label={16: "d = 16 (minimized)", 32: "d = 32 (16 irrelevant)", 64: "d = 64 (48 irrelevant)"}[d])
    base = e3[(e3.dimension == 16) & ~np.isfinite(e3.eps)][met].mean()
    ax.axhline(base, color="black", lw=0.7, ls="--", label="no DP (all dimensions)")
    ax.set_xscale("log"); ax.minorticks_off(); ax.set_xticks([0.25, 0.5, 1, 2, 4]); ax.set_xticklabels(["0.25", "0.5", "1", "2", "4"])
    ax.set_xlabel("Privacy budget ε (log scale)"); ax.set_ylabel(lbl + " (private LR)")
axs[0].legend(fontsize=6.5, loc="upper left")
fig.tight_layout(); fig.savefig(OUT + "fig_e3.pdf"); plt.close(fig)

# P2: AUC-PR by eps_person and strategy
p2 = pd.read_csv("results/p2_person.csv", dtype={"eps_person": str}); p2 = p2[p2.model == "LR"]
base = p2[p2.eps_person == "inf"].auc_pr.mean()
fig, ax = plt.subplots(figsize=(3.4, 2.7))
eps = ["1", "2", "4", "8"]; x = np.arange(len(eps)); w = 0.26
for i, (k, c, lbl) in enumerate([("k=12", GRAY2, "12 months/person, ε_r = ε_p/12"), ("k=3", GRAY, "3 months/person, ε_r = ε_p/3"),
                                 ("k=1", BLUE, "1 month/person, ε_r = ε_p")]):
    g = p2[p2.strategy == k].groupby("eps_person").auc_pr.agg(["mean", "std"]).loc[eps]
    ax.bar(x + (i - 1) * w, g["mean"], w, yerr=g["std"], color=c, capsize=1.5, error_kw=dict(lw=0.6), label=lbl)
ax.axhline(base, color="black", ls="--", lw=0.7, label=f"no DP, 12 months ({base:.3f})")
ax.axhline(0.045, color="black", ls=":", lw=0.6, label="chance (prevalence 0.045)")
ax.set_xticks(x); ax.set_xticklabels(["1", "2", "4", "8"]); ax.set_xlabel("Per-person budget ε_p")
ax.set_ylabel("AUC-PR (LR, grouped test)"); ax.set_ylim(0, 0.3); ax.legend(fontsize=6, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2)
fig.tight_layout(); fig.savefig(OUT + "fig_p2.pdf"); plt.close(fig)

# Leakage: TPR at 1% FPR -- record (E5) and person (P3)
e5 = pd.read_csv("results/e5_membership_scale.csv"); e5["epsilon"] = e5.epsilon.astype(str)
p3 = pd.read_csv("results/p3_person_membership.csv")
fig, ax = plt.subplots(figsize=(3.4, 2.3))
lbl = ["RF no DP\nrecord\nN=1,000", "RF no DP\nrecord\nN=20,000", "RF no DP\nperson\n2,000 users", "all\nprivate\nversions"]
val = [e5[(e5.N == 1000) & (e5.model == "RF") & (e5.epsilon == "inf")].tpr1_shadow,
       e5[(e5.N == 20000) & (e5.model == "RF") & (e5.epsilon == "inf")].tpr1_shadow,
       p3[p3.model == "RF"].tpr1,
       pd.concat([e5[e5.epsilon != "inf"].tpr1_shadow, p3[p3.config != "no DP"].tpr1])]
ax.bar(range(4), [v.mean() * 100 for v in val], yerr=[v.std() * 100 for v in val], color=[GRAY, GRAY, ORANGE, BLUE],
       capsize=2, error_kw=dict(lw=0.6))
ax.axhline(1, color="black", ls=":", lw=0.6, label="chance (1%)"); ax.legend(fontsize=6.5, loc="upper right")
ax.set_xticks(range(4)); ax.set_xticklabels(lbl, fontsize=6.5); ax.set_ylabel("TPR at 1% FPR (%)")
fig.tight_layout(); fig.savefig(OUT + "fig_leakage.pdf"); plt.close(fig)
print("ok")
