import pandas as pd, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams.update({"font.family": "serif", "font.serif": ["DejaVu Serif"], "font.size": 8,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.6,
                     "xtick.major.width": 0.6, "ytick.major.width": 0.6, "legend.frameon": False,
                     "pdf.fonttype": 42})
BLUE, GRAY, GRAY2 = "#1f5fa8", "#7a7a7a", "#b5b5b5"
EPS = [0.1, 0.25, 0.5, 1, 2, 4, 8]
OUT = "figures/early/"
import os; os.makedirs(OUT, exist_ok=True)

e1 = pd.read_csv("results/e1_utility.csv")
e1["eps"] = e1.epsilon.replace("inf", np.inf).astype(float)
names = {"LR": "Logistic regression", "RF": "Random forest", "NB": "Gaussian naive Bayes"}
colors = {"LR": BLUE, "RF": GRAY, "NB": GRAY2}
marks = {"LR": "o", "RF": "s", "NB": "^"}

# Figure 2: utility x epsilon (AUC-ROC and AUC-PR)
fig, axs = plt.subplots(1, 2, figsize=(7.0, 2.5))
for ax, met, lbl in [(axs[0], "auc_roc", "AUC-ROC"), (axs[1], "auc_pr", "AUC-PR")]:
    for m in ["LR", "RF", "NB"]:
        g = e1[(e1.model == m) & np.isfinite(e1.eps)].groupby("eps")[met].agg(["mean", "std"])
        ax.errorbar(g.index, g["mean"], yerr=g["std"], color=colors[m], marker=marks[m], ms=3.5, lw=1.1,
                    capsize=2, elinewidth=0.6, label=names[m] + " (DP)")
        base = e1[(e1.model == m) & ~np.isfinite(e1.eps)][met].mean()
        ax.axhline(base, color=colors[m], lw=0.8, ls="--")
    if met == "auc_pr":
        prev = e1.prevalence.mean()
        ax.axhline(prev, color="black", lw=0.6, ls=":")
        ax.text(0.105, prev + 0.006, f"random classifier = prevalence ({prev:.3f})", fontsize=6.5)
    else:
        ax.axhline(0.5, color="black", lw=0.6, ls=":")
        ax.text(0.105, 0.505, "random classifier", fontsize=6.5)
        ax.set_ylim(0.45, 0.82)
    ax.set_xscale("log"); ax.set_xticks(EPS); ax.set_xticklabels([str(e) for e in EPS])
    ax.set_xlabel("Privacy budget ε (log scale)"); ax.set_ylabel(lbl)
h, l = axs[0].get_legend_handles_labels()
from matplotlib.lines import Line2D
h.append(Line2D([0], [0], color=GRAY, lw=0.8, ls="--")); l.append("same model without DP (ε = ∞)")
fig.legend(h, l, loc="lower center", ncol=4, fontsize=6.8, bbox_to_anchor=(0.5, -0.01))
axs[0].set_title("(a) Overall discrimination", fontsize=8, loc="left")
axs[1].set_title("(b) Performance on the rare class (compromise)", fontsize=8, loc="left")
for a in axs: a.minorticks_off()
fig.tight_layout(rect=(0, 0.08, 1, 1)); fig.savefig(OUT + "fig2_utility.pdf"); plt.close()

# Figure 3: membership-attack advantage
e2 = pd.read_csv("results/e2_membership.csv")
e2["eps"] = e2.epsilon.replace("inf", np.inf).astype(float)
fig, ax = plt.subplots(figsize=(3.4, 2.4))
labels = ["no DP"] + [str(e) for e in EPS[::-1]]
x = np.arange(len(labels))
for i, m in enumerate(["RF", "LR"]):
    vals = [e2[(e2.model == m) & ~np.isfinite(e2.eps)].advantage] + \
           [e2[(e2.model == m) & (e2.eps == e)].advantage for e in EPS[::-1]]
    mu = [v.mean() for v in vals]; sd = [v.std() for v in vals]
    ax.bar(x + (i - 0.5) * 0.38, mu, 0.38, yerr=sd, color=(BLUE if m == "RF" else GRAY2),
           error_kw=dict(lw=0.6, capsize=1.5), label=names[m])
ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=6.5)
ax.set_xlabel("Training (decreasing ε →)"); ax.set_ylabel("Attacker advantage (TPR − FPR)")
ax.legend(fontsize=6.5, loc="upper right")
fig.tight_layout(); fig.savefig(OUT + "fig3_membership.pdf"); plt.close()

# Figure 4: minimization
e3 = pd.read_csv("results/e3_minimization.csv")
e3["eps"] = e3.epsilon.replace("inf", np.inf).astype(float)
fig, ax = plt.subplots(figsize=(3.4, 2.4))
for d, c, mk in [(16, BLUE, "o"), (32, GRAY, "s"), (64, GRAY2, "^")]:
    g = e3[(e3.dimension == d) & np.isfinite(e3.eps)].groupby("eps").auc_roc.agg(["mean", "std"])
    ax.errorbar(g.index, g["mean"], yerr=g["std"], color=c, marker=mk, ms=3.5, lw=1.1, capsize=2,
                elinewidth=0.6, label=f"d = {d}" + (" (minimized)" if d == 16 else f" ({d - 16} irrelevant)"))
base = e3[~np.isfinite(e3.eps)].auc_roc.mean()
ax.axhline(base, color="black", lw=0.7, ls="--"); ax.text(0.26, base + 0.006, f"no DP (all dimensions ≈ {base:.3f})", fontsize=6.5)
ax.set_xscale("log"); ax.set_xticks([0.25, 0.5, 1, 2, 4]); ax.set_xticklabels(["0.25", "0.5", "1", "2", "4"])
ax.set_xlabel("Privacy budget ε (log scale)"); ax.set_ylabel("AUC-ROC (DP logistic regression)"); ax.minorticks_off(); ax.set_ylim(0.45, 0.82)
ax.legend(fontsize=6.5, loc="upper left", bbox_to_anchor=(0, 0.93))
fig.tight_layout(); fig.savefig(OUT + "fig4_minimization.pdf"); plt.close()
print("ok")
