"""Figuras 1 e 2 do artigo (CAMoS 2027), com rotulos em portugues. Saida em figuras/ (nao versionada)."""
import os
import pandas as pd, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

AQUI = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(AQUI, 'resultados') + '/'
O = os.path.join(AQUI, 'figuras') + '/'
os.makedirs(O, exist_ok=True)
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9})

# ---- Figura 2: utilidade x orcamento por pessoa
l1 = pd.read_csv(R + 'l1_lambda.csv'); l1['eps_pessoa'] = l1.eps_pessoa.astype(str)
l2 = pd.read_csv(R + 'l2_dpsgd_pessoa.csv'); l2['eps_pessoa'] = l2.eps_pessoa.astype(str)
E = [1, 2, 4, 8]; S = [f'{e}.0' for e in E]


def media_dp(df):
    return (np.array([df[df.eps_pessoa == s].auc_pr.mean() for s in S]),
            np.array([df[df.eps_pessoa == s].auc_pr.std() for s in S]))


USUARIO, UM_MES = 'DP-SGD por usuário (12 meses)', 'DP-SGD, um mês por usuário'
series = [('Perturbação da função objetivo, λ = 1, 12 meses', l1[(l1.C == 1) & (l1.k == 12)], 'o', ':'),
          ('Perturbação da função objetivo, λ = 1, um mês', l1[(l1.C == 1) & (l1.k == 1)], 's', ':'),
          ('Perturbação da função objetivo, λ ≈ 33, um mês', l1[(l1.C == 0.03) & (l1.k == 1)], '^', '--'),
          ('DP-SGD, um mês por usuário (RL)', l2[(l2.modelo == 'RL-SGD') & (l2.estrategia == UM_MES)], 'v', '-.'),
          ('DP-SGD por usuário, 12 meses (RL)', l2[(l2.modelo == 'RL-SGD') & (l2.estrategia == USUARIO)], 'D', '-'),
          ('DP-SGD por usuário, 12 meses (MLP)', l2[(l2.modelo == 'MLP') & (l2.estrategia == USUARIO)], 'P', '-')]
fig, ax = plt.subplots(figsize=(6.3, 4.3))
cores = ['#9e9e9e', '#6d6d6d', '#3d3d3d', '#7a5c3a', '#1f4e79', '#2e7d32']
for (rot, df, mk, ls), c in zip(series, cores):
    m, s = media_dp(df); ax.errorbar(E, m, yerr=s, marker=mk, ls=ls, color=c, capsize=2, lw=1.3, ms=4, label=rot)
sem_pd = l1[(l1.C == 1) & (l1.eps_pessoa == 'inf')].auc_pr.mean()
ax.axhline(sem_pd, color='black', lw=0.9, ls='--')
ax.text(1.03, sem_pd + 0.004, f'RL sem PD ({sem_pd:.3f})'.replace('.', ','), fontsize=7.5)
ax.axhline(0.044, color='#b00020', lw=0.8, ls=':'); ax.text(1.03, 0.047, 'Acaso (prevalência 0,044)', fontsize=7.5, color='#b00020')
ax.set_xscale('log', base=2); ax.set_xticks(E); ax.set_xticklabels([str(e) for e in E])
ax.set_xlabel('Orçamento de privacidade por pessoa εₚ (escala log)'); ax.set_ylabel('AUC-PR (teste agrupado por usuário)')
ax.set_ylim(0.02, 0.27); ax.legend(fontsize=7, loc='upper center', bbox_to_anchor=(0.5, -0.17), ncol=2, frameon=False); ax.grid(alpha=0.25)
fig.tight_layout(); fig.savefig(O + 'fig2.png', dpi=220); plt.close()

# ---- Figura 1: arquitetura (pipeline)
fig, ax = plt.subplots(figsize=(6.3, 2.7)); ax.set_xlim(0, 100); ax.set_ylim(0, 44); ax.axis('off')


def caixa(x, y, w, h, t, fc='#eef2f7', ec='#1f4e79', fs=7.3):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.4,rounding_size=1.2', fc=fc, ec=ec, lw=1))
    ax.text(x + w / 2, y + h / 2, t, ha='center', va='center', fontsize=fs, wrap=True)


def seta(x1, y1, x2, y2, ls='-'):
    ax.annotate('', xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle='->', lw=1, ls=ls, color='#333333'))


caixa(1, 36, 98, 6.5, 'Camada de governança: minimização · unidade de privacidade (registro ou pessoa) · orçamento aprovado\n'
      'e sua contabilização ao longo dos retreinamentos · auditoria de vazamento · registrados no RIPD', fc='#fdf3e1', ec='#b26a00')
for i, t in enumerate(['Telemetria\ntécnica', 'Sinais\npsicológicos', 'Sinais\norganizacionais', 'Sinais de\ndesign']):
    caixa(1, 26 - i * 7.2, 15, 5.4, t, fs=6.8)
caixa(22, 10, 15, 16, 'Normalização\ncom limites\npúblicos\n+ limite de\ncontribuição\npor pessoa')
caixa(43, 10, 16, 16, 'Treinamento\ncom PD\n(perturbação\nda função\nobjetivo ou\nDP-SGD por\nusuário)')
caixa(65, 10, 14, 16, 'Escore de\nrisco\nindividual')
caixa(84, 10, 15, 16, 'Alerta com\nexplicação\ne revisão\nhumana')
for x1, x2 in [(37.8, 42.2), (59.8, 64.2), (79.8, 83.2)]: seta(x1, 18, x2, 18)
for i in range(4): seta(16.8, 28.7 - i * 7.2, 21.2, 18)
caixa(36, 0.5, 52, 5.5, 'Auditoria de pertencimento por pessoa (perda média e calibrado)', fc='#f3eefa', ec='#5b3c88', fs=6.8)
seta(72, 9.5, 72, 6.6); seta(35.5, 3.2, 30, 9.3, ls='--')
for x in (29, 51, 91): seta(x, 35.4, x, 26.8, ls='--')
fig.tight_layout(); fig.savefig(O + 'fig1.png', dpi=220); plt.close()
print('ok')
