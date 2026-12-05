"""Figuras nuevas del trabajo final (etiquetas en espanol): E3 con AUC-PR, P2 (persona) y filtracion (E5/P3)."""
import pandas as pd, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"font.family": "serif", "font.serif": ["DejaVu Serif"], "font.size": 8,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.6,
                     "legend.frameon": False, "pdf.fonttype": 42})
AZUL, GRIS, GRIS2, NARANJA = "#1f5fa8", "#7a7a7a", "#b5b5b5", "#c0602a"
OUT = "figuras/ieee/"
import os; os.makedirs(OUT, exist_ok=True)

# E3: AUC-ROC y AUC-PR x eps para d = 16, 32, 64
e3 = pd.read_csv("resultados/e3_minimizacion.csv"); e3["eps"] = e3.epsilon.replace("inf", np.inf).astype(float)
fig, axs = plt.subplots(1, 2, figsize=(7.0, 2.3))
for ax, met, rot in [(axs[0], "auc_roc", "AUC-ROC"), (axs[1], "auc_pr", "AUC-PR")]:
    for d, c, mk in [(16, AZUL, "o"), (32, GRIS, "s"), (64, GRIS2, "^")]:
        g = e3[(e3.dimension == d) & np.isfinite(e3.eps)].groupby("eps")[met].agg(["mean", "std"])
        ax.errorbar(g.index, g["mean"], yerr=g["std"], color=c, marker=mk, ms=3.5, lw=1.1, capsize=2, elinewidth=0.6,
                    label={16: "d = 16 (minimizado)", 32: "d = 32 (16 irrelevantes)", 64: "d = 64 (48 irrelevantes)"}[d])
    base = e3[(e3.dimension == 16) & ~np.isfinite(e3.eps)][met].mean()
    ax.axhline(base, color="black", lw=0.7, ls="--", label="sin PD (todas las dimensiones)")
    ax.set_xscale("log"); ax.minorticks_off(); ax.set_xticks([0.25, 0.5, 1, 2, 4]); ax.set_xticklabels(["0,25", "0,5", "1", "2", "4"])
    ax.set_xlabel("Presupuesto de privacidad ε (escala log)"); ax.set_ylabel(rot + " (RL privada)")
axs[0].legend(fontsize=6.5, loc="upper left")
fig.tight_layout(); fig.savefig(OUT + "fig_e3.pdf"); plt.close(fig)

# P2: AUC-PR por eps_persona y estrategia
p2 = pd.read_csv("resultados/p2_persona.csv", dtype={"eps_persona": str}); p2 = p2[p2.modelo == "RL"]
base = p2[p2.eps_persona == "inf"].auc_pr.mean()
fig, ax = plt.subplots(figsize=(3.4, 2.7))
eps = ["1", "2", "4", "8"]; x = np.arange(len(eps)); w = 0.26
for i, (k, c, rot) in enumerate([("k=12", GRIS2, "12 meses/persona, ε_r = ε_p/12"), ("k=3", GRIS, "3 meses/persona, ε_r = ε_p/3"),
                                 ("k=1", AZUL, "1 mes/persona, ε_r = ε_p")]):
    g = p2[p2.estrategia == k].groupby("eps_persona").auc_pr.agg(["mean", "std"]).loc[eps]
    ax.bar(x + (i - 1) * w, g["mean"], w, yerr=g["std"], color=c, capsize=1.5, error_kw=dict(lw=0.6), label=rot)
ax.axhline(base, color="black", ls="--", lw=0.7, label=f"sin PD, 12 meses ({base:.3f})")
ax.axhline(0.045, color="black", ls=":", lw=0.6, label="azar (prevalencia 0,045)")
ax.set_xticks(x); ax.set_xticklabels(["1", "2", "4", "8"]); ax.set_xlabel("Presupuesto por persona ε_p")
ax.set_ylabel("AUC-PR (RL, prueba agrupada)"); ax.set_ylim(0, 0.3); ax.legend(fontsize=6, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2)
fig.tight_layout(); fig.savefig(OUT + "fig_p2.pdf"); plt.close(fig)

# Filtracion: TPR al 1% de FPR -- registro (E5) y persona (P3)
e5 = pd.read_csv("resultados/e5_pertenencia_escala.csv"); e5["epsilon"] = e5.epsilon.astype(str)
p3 = pd.read_csv("resultados/p3_pertenencia_persona.csv")
fig, ax = plt.subplots(figsize=(3.4, 2.3))
rot = ["RF sin PD\nregistro\nN=1.000", "RF sin PD\nregistro\nN=20.000", "RF sin PD\npersona\n2.000 usuarios", "todas las\nversiones\nprivadas"]
val = [e5[(e5.N == 1000) & (e5.modelo == "RF") & (e5.epsilon == "inf")].tpr1_sombra,
       e5[(e5.N == 20000) & (e5.modelo == "RF") & (e5.epsilon == "inf")].tpr1_sombra,
       p3[p3.modelo == "RF"].tpr1,
       pd.concat([e5[e5.epsilon != "inf"].tpr1_sombra, p3[p3.config != "sin PD"].tpr1])]
ax.bar(range(4), [v.mean() * 100 for v in val], yerr=[v.std() * 100 for v in val], color=[GRIS, GRIS, NARANJA, AZUL],
       capsize=2, error_kw=dict(lw=0.6))
ax.axhline(1, color="black", ls=":", lw=0.6, label="azar (1%)"); ax.legend(fontsize=6.5, loc="upper right")
ax.set_xticks(range(4)); ax.set_xticklabels(rot, fontsize=6.5); ax.set_ylabel("TPR al 1% de FPR (%)")
fig.tight_layout(); fig.savefig(OUT + "fig_filtracion.pdf"); plt.close(fig)
print("ok")
