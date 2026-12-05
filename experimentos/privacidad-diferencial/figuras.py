import pandas as pd, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams.update({"font.family": "serif", "font.serif": ["DejaVu Serif"], "font.size": 8,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.6,
                     "xtick.major.width": 0.6, "ytick.major.width": 0.6, "legend.frameon": False,
                     "pdf.fonttype": 42})
AZUL, GRIS, GRIS2 = "#1f5fa8", "#7a7a7a", "#b5b5b5"
EPS = [0.1, 0.25, 0.5, 1, 2, 4, 8]
OUT = "figuras/iniciales/"
import os; os.makedirs(OUT, exist_ok=True)

e1 = pd.read_csv("resultados/e1_utilidad.csv")
e1["eps"] = e1.epsilon.replace("inf", np.inf).astype(float)
nombres = {"RL": "Regresión logística", "RF": "Bosque aleatorio", "NB": "Naive Bayes gaussiano"}
colores = {"RL": AZUL, "RF": GRIS, "NB": GRIS2}
marc = {"RL": "o", "RF": "s", "NB": "^"}

# Figura 2: utilidad x epsilon (AUC-ROC y AUC-PR)
fig, axs = plt.subplots(1, 2, figsize=(7.0, 2.5))
for ax, met, rot in [(axs[0], "auc_roc", "AUC-ROC"), (axs[1], "auc_pr", "AUC-PR")]:
    for m in ["RL", "RF", "NB"]:
        g = e1[(e1.modelo == m) & np.isfinite(e1.eps)].groupby("eps")[met].agg(["mean", "std"])
        ax.errorbar(g.index, g["mean"], yerr=g["std"], color=colores[m], marker=marc[m], ms=3.5, lw=1.1,
                    capsize=2, elinewidth=0.6, label=nombres[m] + " (PD)")
        base = e1[(e1.modelo == m) & ~np.isfinite(e1.eps)][met].mean()
        ax.axhline(base, color=colores[m], lw=0.8, ls="--")
    if met == "auc_pr":
        prev = e1.prevalencia.mean()
        ax.axhline(prev, color="black", lw=0.6, ls=":")
        ax.text(0.105, prev + 0.006, f"clasificador aleatorio = prevalencia ({prev:.3f})", fontsize=6.5)
    else:
        ax.axhline(0.5, color="black", lw=0.6, ls=":")
        ax.text(0.105, 0.505, "clasificador aleatorio", fontsize=6.5)
        ax.set_ylim(0.45, 0.82)
    ax.set_xscale("log"); ax.set_xticks(EPS); ax.set_xticklabels([str(e) for e in EPS])
    ax.set_xlabel("Presupuesto de privacidad ε (escala log)"); ax.set_ylabel(rot)
h, l = axs[0].get_legend_handles_labels()
from matplotlib.lines import Line2D
h.append(Line2D([0], [0], color=GRIS, lw=0.8, ls="--")); l.append("mismo modelo sin PD (ε = ∞)")
fig.legend(h, l, loc="lower center", ncol=4, fontsize=6.8, bbox_to_anchor=(0.5, -0.01))
axs[0].set_title("(a) Discriminación global", fontsize=8, loc="left")
axs[1].set_title("(b) Desempeño en la clase rara (compromiso)", fontsize=8, loc="left")
for a in axs: a.minorticks_off()
fig.tight_layout(rect=(0, 0.08, 1, 1)); fig.savefig(OUT + "fig2_utilidad.pdf"); plt.close()

# Figura 3: ventaja del ataque de pertenencia
e2 = pd.read_csv("resultados/e2_pertenencia.csv")
e2["eps"] = e2.epsilon.replace("inf", np.inf).astype(float)
fig, ax = plt.subplots(figsize=(3.4, 2.4))
etiquetas = ["sin PD"] + [str(e) for e in EPS[::-1]]
x = np.arange(len(etiquetas))
for i, m in enumerate(["RF", "RL"]):
    vals = [e2[(e2.modelo == m) & ~np.isfinite(e2.eps)].ventaja] + \
           [e2[(e2.modelo == m) & (e2.eps == e)].ventaja for e in EPS[::-1]]
    mu = [v.mean() for v in vals]; sd = [v.std() for v in vals]
    ax.bar(x + (i - 0.5) * 0.38, mu, 0.38, yerr=sd, color=(AZUL if m == "RF" else GRIS2),
           error_kw=dict(lw=0.6, capsize=1.5), label=nombres[m])
ax.set_xticks(x); ax.set_xticklabels(etiquetas, fontsize=6.5)
ax.set_xlabel("Entrenamiento (ε decreciente →)"); ax.set_ylabel("Ventaja del atacante (TPR − FPR)")
ax.legend(fontsize=6.5, loc="upper right")
fig.tight_layout(); fig.savefig(OUT + "fig3_pertenencia.pdf"); plt.close()

# Figura 4: minimizacion
e3 = pd.read_csv("resultados/e3_minimizacion.csv")
e3["eps"] = e3.epsilon.replace("inf", np.inf).astype(float)
fig, ax = plt.subplots(figsize=(3.4, 2.4))
for d, c, mk in [(16, AZUL, "o"), (32, GRIS, "s"), (64, GRIS2, "^")]:
    g = e3[(e3.dimension == d) & np.isfinite(e3.eps)].groupby("eps").auc_roc.agg(["mean", "std"])
    ax.errorbar(g.index, g["mean"], yerr=g["std"], color=c, marker=mk, ms=3.5, lw=1.1, capsize=2,
                elinewidth=0.6, label=f"d = {d}" + (" (minimizado)" if d == 16 else f" ({d - 16} irrelevantes)"))
base = e3[~np.isfinite(e3.eps)].auc_roc.mean()
ax.axhline(base, color="black", lw=0.7, ls="--"); ax.text(0.26, base + 0.006, f"sin PD (todas las dimensiones ≈ {base:.3f})", fontsize=6.5)
ax.set_xscale("log"); ax.set_xticks([0.25, 0.5, 1, 2, 4]); ax.set_xticklabels(["0.25", "0.5", "1", "2", "4"])
ax.set_xlabel("Presupuesto de privacidad ε (escala log)"); ax.set_ylabel("AUC-ROC (RL con PD)"); ax.minorticks_off(); ax.set_ylim(0.45, 0.82)
ax.legend(fontsize=6.5, loc="upper left", bbox_to_anchor=(0, 0.93))
fig.tight_layout(); fig.savefig(OUT + "fig4_minimizacion.pdf"); plt.close()
print("ok")
