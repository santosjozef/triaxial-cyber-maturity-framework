"""Figuras 1 y 2 del articulo (CAMoS 2027), con etiquetas en espanol. Salida en figuras/ (no versionada)."""
import os
import pandas as pd, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

AQUI = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(AQUI, 'resultados') + '/'
O = os.path.join(AQUI, 'figuras') + '/'
os.makedirs(O, exist_ok=True)
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9})

# ---- Figura 2: utilidad x presupuesto por persona
l1 = pd.read_csv(R + 'l1_lambda.csv'); l1['eps_persona'] = l1.eps_persona.astype(str)
l2 = pd.read_csv(R + 'l2_dpsgd_persona.csv'); l2['eps_persona'] = l2.eps_persona.astype(str)
E = [1, 2, 4, 8]; S = [f'{e}.0' for e in E]


def media_de(df):
    return (np.array([df[df.eps_persona == s].auc_pr.mean() for s in S]),
            np.array([df[df.eps_persona == s].auc_pr.std() for s in S]))


USUARIO, UN_MES = 'DP-SGD por usuario (12 meses)', 'DP-SGD, un mes por usuario'
series = [('Perturbación de la función objetivo, λ = 1, 12 meses', l1[(l1.C == 1) & (l1.k == 12)], 'o', ':'),
          ('Perturbación de la función objetivo, λ = 1, un mes', l1[(l1.C == 1) & (l1.k == 1)], 's', ':'),
          ('Perturbación de la función objetivo, λ ≈ 33, un mes', l1[(l1.C == 0.03) & (l1.k == 1)], '^', '--'),
          ('DP-SGD, un mes por usuario (RL)', l2[(l2.modelo == 'RL-SGD') & (l2.estrategia == UN_MES)], 'v', '-.'),
          ('DP-SGD por usuario, 12 meses (RL)', l2[(l2.modelo == 'RL-SGD') & (l2.estrategia == USUARIO)], 'D', '-'),
          ('DP-SGD por usuario, 12 meses (MLP)', l2[(l2.modelo == 'MLP') & (l2.estrategia == USUARIO)], 'P', '-')]
fig, ax = plt.subplots(figsize=(6.3, 4.3))
colores = ['#9e9e9e', '#6d6d6d', '#3d3d3d', '#7a5c3a', '#1f4e79', '#2e7d32']
for (rot, df, mk, ls), c in zip(series, colores):
    m, s = media_de(df); ax.errorbar(E, m, yerr=s, marker=mk, ls=ls, color=c, capsize=2, lw=1.3, ms=4, label=rot)
sin_pd = l1[(l1.C == 1) & (l1.eps_persona == 'inf')].auc_pr.mean()
ax.axhline(sin_pd, color='black', lw=0.9, ls='--')
ax.text(1.03, sin_pd + 0.004, f'RL sin PD ({sin_pd:.3f})'.replace('.', ','), fontsize=7.5)
ax.axhline(0.044, color='#b00020', lw=0.8, ls=':'); ax.text(1.03, 0.047, 'Azar (prevalencia 0,044)', fontsize=7.5, color='#b00020')
ax.set_xscale('log', base=2); ax.set_xticks(E); ax.set_xticklabels([str(e) for e in E])
ax.set_xlabel('Presupuesto de privacidad por persona εₚ (escala log)'); ax.set_ylabel('AUC-PR (prueba agrupada por usuario)')
ax.set_ylim(0.02, 0.27); ax.legend(fontsize=7, loc='upper center', bbox_to_anchor=(0.5, -0.17), ncol=2, frameon=False); ax.grid(alpha=0.25)
fig.tight_layout(); fig.savefig(O + 'fig2.png', dpi=220); plt.close()

# ---- Figura 1: arquitectura (pipeline)
fig, ax = plt.subplots(figsize=(6.3, 2.7)); ax.set_xlim(0, 100); ax.set_ylim(0, 44); ax.axis('off')


def caja(x, y, w, h, t, fc='#eef2f7', ec='#1f4e79', fs=7.3):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.4,rounding_size=1.2', fc=fc, ec=ec, lw=1))
    ax.text(x + w / 2, y + h / 2, t, ha='center', va='center', fontsize=fs, wrap=True)


def flecha(x1, y1, x2, y2, ls='-'):
    ax.annotate('', xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle='->', lw=1, ls=ls, color='#333333'))


caja(1, 36, 98, 6.5, 'Capa de gobernanza: minimización · unidad de privacidad (registro o persona) · presupuesto aprobado\n'
      'y su contabilidad a lo largo de los reentrenamientos · auditoría de filtración · registrados en la EIPD', fc='#fdf3e1', ec='#b26a00')
for i, t in enumerate(['Telemetría\ntécnica', 'Señales\npsicológicas', 'Señales\norganizacionales', 'Señales de\ndiseño']):
    caja(1, 26 - i * 7.2, 15, 5.4, t, fs=6.8)
caja(22, 10, 15, 16, 'Normalización\ncon límites\npúblicos\n+ límite de\ncontribución\npor persona')
caja(43, 10, 16, 16, 'Entrenamiento\ncon PD\n(perturbación\nde la función\nobjetivo o\nDP-SGD por\nusuario)')
caja(65, 10, 14, 16, 'Puntaje de\nriesgo\nindividual')
caja(84, 10, 15, 16, 'Alerta con\nexplicación\ny revisión\nhumana')
for x1, x2 in [(37.8, 42.2), (59.8, 64.2), (79.8, 83.2)]: flecha(x1, 18, x2, 18)
for i in range(4): flecha(16.8, 28.7 - i * 7.2, 21.2, 18)
caja(36, 0.5, 52, 5.5, 'Auditoría de pertenencia por persona (pérdida media y calibrado)', fc='#f3eefa', ec='#5b3c88', fs=6.8)
flecha(72, 9.5, 72, 6.6); flecha(35.5, 3.2, 30, 9.3, ls='--')
for x in (29, 51, 91): flecha(x, 35.4, x, 26.8, ls='--')
fig.tight_layout(); fig.savefig(O + 'fig1.png', dpi=220); plt.close()
print('ok')
