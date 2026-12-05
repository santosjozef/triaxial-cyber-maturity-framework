import pandas as pd, numpy as np, matplotlib
import os; os.makedirs("figuras", exist_ok=True)
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"font.family": "serif", "font.serif": ["DejaVu Serif"], "font.size": 9,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.6, "legend.frameon": False})
AZUL, GRIS, GRIS2, NARANJA = "#1f5fa8", "#7a7a7a", "#b5b5b5", "#c0602a"
fig, (a, b) = plt.subplots(1, 2, figsize=(7.0, 2.5), gridspec_kw=dict(width_ratios=[1.25, 1]))
p2 = pd.read_csv("resultados/p2_persona.csv", dtype={"eps_persona": str}); p2 = p2[p2.modelo == "RL"]
base = p2[p2.eps_persona == "inf"].auc_pr.mean(); eps = ["1", "2", "4", "8"]; x = np.arange(4); w = 0.26
for i, (k, c, rot) in enumerate([("k=12", GRIS2, "12 meses por persona"), ("k=3", GRIS, "3 meses por persona"), ("k=1", AZUL, "1 mes por persona")]):
    g = p2[p2.estrategia == k].groupby("eps_persona").auc_pr.agg(["mean", "std"]).loc[eps]
    a.bar(x + (i - 1) * w, g["mean"], w, yerr=g["std"], color=c, capsize=1.5, error_kw=dict(lw=0.6), label=rot)
a.axhline(base, color="black", ls="--", lw=0.8, label=f"sin PD ({base:.2f})".replace(".", ","))
a.set_xticks(x); a.set_xticklabels(eps); a.set_xlabel("Presupuesto por persona ε"); a.set_ylabel("AUC-PR")
a.set_ylim(0, 0.32); a.legend(fontsize=7, loc="upper left", ncol=2); a.set_title("(a) Proteger a la persona cuesta más", fontsize=9)
e5 = pd.read_csv("resultados/e5_pertenencia_escala.csv"); e5["epsilon"] = e5.epsilon.astype(str)
p3 = pd.read_csv("resultados/p3_pertenencia_persona.csv")
val = [e5[(e5.N == 20000) & (e5.modelo == "RF") & (e5.epsilon == "inf")].tpr1_sombra, p3[p3.modelo == "RF"].tpr1,
       pd.concat([e5[e5.epsilon != "inf"].tpr1_sombra, p3[p3.config != "sin PD"].tpr1])]
b.bar(range(3), [v.mean() * 100 for v in val], yerr=[v.std() * 100 for v in val], color=[GRIS, NARANJA, AZUL], capsize=2, error_kw=dict(lw=0.6))
b.axhline(1, color="black", ls=":", lw=0.7, label="azar (1%)"); b.legend(fontsize=7, loc="upper right", bbox_to_anchor=(1.0, 0.9))
b.set_xticks(range(3)); b.set_xticklabels(["Bosque\nsin PD\npor registro", "Bosque\nsin PD\npor persona", "Versiones\ncon PD"], fontsize=7.5)
b.set_ylabel("Acierto del atacante\nal 1% de falsos positivos (%)"); b.set_ylim(0, 17.5); b.set_title("(b) Filtración al agregar la persona", fontsize=9)
for i, v in enumerate(val): b.text(i, v.mean() * 100 + v.std() * 100 + 0.4, f"{v.mean()*100:.1f}%".replace(".", ","), ha="center", fontsize=7.5)
fig.tight_layout(); fig.savefig("figuras/fig_diapositiva_persona.png", dpi=250, facecolor="white"); print("ok")
