"""Wilcoxon pareado por semilla + correccion de Holm para las 19 comparaciones del articulo (CAMoS 2027)."""
import os
import numpy as np, pandas as pd
from scipy.stats import wilcoxon

AQUI = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(AQUI, 'resultados') + '/'
PADRE = os.path.join(AQUI, '..', 'resultados') + '/'      # resultados del experimento anterior (e1, e7)
L = []


def par(a, b, nombre):
    a, b = np.asarray(a, float), np.asarray(b, float)
    L.append(dict(comparacion=nombre, media_a=a.mean(), media_b=b.mean(), de_a=a.std(ddof=1),
                  de_b=b.std(ddof=1) if b.std() > 0 else 0, n=len(a), p=wilcoxon(a, b, zero_method='zsplit').pvalue))


sp = pd.read_csv(R + 'r30_division.csv')
for m in ['RF', 'RFc', 'RL']:
    g = lambda d: sp[(sp.modelo == m) & (sp.division == d)].sort_values('seed').auc_pr
    par(g('aleatoria'), g('agrupada'), f'división {m}: aleatoria vs agrupada')
p = pd.read_csv(R + 'r30_persona.csv'); p['eps_persona'] = p.eps_persona.astype(str)
q = lambda e, k: p[(p.eps_persona == e) & (p.k == k)].sort_values('seed').auc_pr
par(q('8.0', 1), q('8.0', 12), 'PFO C=1 eps_p=8: k=1 vs k=12')
l1 = pd.read_csv(R + 'l1_lambda.csv'); l1['eps_persona'] = l1.eps_persona.astype(str)
w = lambda C, e, k: l1[(l1.C == C) & (l1.eps_persona == e) & (l1.k == k)].sort_values('seed').auc_pr
par(w(0.03, '4.0', 1), w(1.0, '4.0', 1), 'PFO eps_p=4 k=1: C=0.03 vs C=1')
par(w(0.03, '8.0', 3), w(1.0, '8.0', 1), 'PFO eps_p=8: mejor C=0.03 k=3 vs C=1 k=1')
l2 = pd.read_csv(R + 'l2_dpsgd_persona.csv'); l2['eps_persona'] = l2.eps_persona.astype(str)
USUARIO, UN_MES = 'DP-SGD por usuario (12 meses)', 'DP-SGD, un mes por usuario'
v = lambda m, s, e: l2[(l2.modelo == m) & (l2.estrategia == s) & (l2.eps_persona == e)].sort_values('seed').auc_pr
for e, kop in [('1.0', 1), ('4.0', 1), ('8.0', 3)]:
    par(v('RL-SGD', USUARIO, e), w(0.03, e, kop), f'eps_p={e}: DP-SGD por usuario RL vs mejor PFO (C=0.03)')
par(v('RL-SGD', USUARIO, '8.0'), v('RL-SGD', UN_MES, '8.0'), 'eps_p=8 RL: DP-SGD por usuario vs un mes')
par(v('RL-SGD', USUARIO, '1.0'), v('MLP', USUARIO, '1.0'), 'eps_p=1 por usuario: RL vs MLP')
par(v('MLP', USUARIO, '8.0'), v('RL-SGD', USUARIO, '8.0'), 'eps_p=8 por usuario: MLP vs RL')
mem = pd.read_csv(R + 'r30_pertenencia.csv')
par(mem[mem.objetivo == 'RF, sin PD'].sort_values('seed').auc, np.full(30, 0.5), 'pertenencia por persona RF sin PD vs azar (pérdida media)')
a = pd.read_csv(R + 'a_calibrado.csv')
for t in a.objetivo.unique():
    par(a[(a.objetivo == t) & (a.ataque == 'calibrado')].sort_values('seed').auc, np.full(30, 0.5), f'pertenencia calibrada {t} vs azar')
c = pd.read_csv(R + 'c1_rl_dpsgd_transversal.csv'); c['epsilon'] = c.epsilon.astype(str)
e7 = pd.read_csv(PADRE + 'e7_dpsgd.csv'); e7['epsilon'] = e7.epsilon.astype(str)
e1 = pd.read_csv(PADRE + 'e1_utilidad.csv'); e1['epsilon'] = e1.epsilon.astype(str)
par(c[(c.escenario == 'logistico') & (c.epsilon == '1.0')].sort_values('seed').auc_pr,
    e1[(e1.modelo == 'RL') & (e1.epsilon == '1.0')].sort_values('seed').auc_pr,
    'transversal eps=1: RL DP-SGD vs RL perturbación de la función objetivo')
par(e7[(e7.escenario == 'logistico') & (e7.epsilon == '1.0')].sort_values('seed').auc_pr,
    c[(c.escenario == 'logistico') & (c.epsilon == '1.0')].sort_values('seed').auc_pr,
    'transversal eps=1: MLP DP-SGD vs RL DP-SGD')

df = pd.DataFrame(L)
# correccion de Holm (descendente)
o = np.argsort(df.p.values); m = len(df); ajust = np.empty(m); acum = 0
for r, i in enumerate(o):
    acum = max(acum, min(1, (m - r) * df.p.values[i])); ajust[i] = acum
df['p_holm'] = ajust
df.round(4).to_csv(R + 'pruebas_camos.csv', index=False)
pd.set_option('display.width', 250); print(df.round(4).to_string())
