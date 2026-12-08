"""Wilcoxon pareado por semente + correcao de Holm para as 19 comparacoes do artigo (CAMoS 2027)."""
import os
import numpy as np, pandas as pd
from scipy.stats import wilcoxon

AQUI = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(AQUI, 'resultados') + '/'
PAI = os.path.join(AQUI, '..', 'resultados') + '/'      # resultados do experimento anterior (e1, e7)
L = []


def par(a, b, nome):
    a, b = np.asarray(a, float), np.asarray(b, float)
    L.append(dict(comparacao=nome, media_a=a.mean(), media_b=b.mean(), dp_a=a.std(ddof=1),
                  dp_b=b.std(ddof=1) if b.std() > 0 else 0, n=len(a), p=wilcoxon(a, b, zero_method='zsplit').pvalue))


sp = pd.read_csv(R + 'r30_divisao.csv')
for m in ['RF', 'RFc', 'RL']:
    g = lambda d: sp[(sp.modelo == m) & (sp.divisao == d)].sort_values('seed').auc_pr
    par(g('aleatoria'), g('agrupada'), f'divisão {m}: aleatória vs agrupada')
p = pd.read_csv(R + 'r30_pessoa.csv'); p['eps_pessoa'] = p.eps_pessoa.astype(str)
q = lambda e, k: p[(p.eps_pessoa == e) & (p.k == k)].sort_values('seed').auc_pr
par(q('8.0', 1), q('8.0', 12), 'PFO C=1 eps_p=8: k=1 vs k=12')
l1 = pd.read_csv(R + 'l1_lambda.csv'); l1['eps_pessoa'] = l1.eps_pessoa.astype(str)
w = lambda C, e, k: l1[(l1.C == C) & (l1.eps_pessoa == e) & (l1.k == k)].sort_values('seed').auc_pr
par(w(0.03, '4.0', 1), w(1.0, '4.0', 1), 'PFO eps_p=4 k=1: C=0.03 vs C=1')
par(w(0.03, '8.0', 3), w(1.0, '8.0', 1), 'PFO eps_p=8: melhor C=0.03 k=3 vs C=1 k=1')
l2 = pd.read_csv(R + 'l2_dpsgd_pessoa.csv'); l2['eps_pessoa'] = l2.eps_pessoa.astype(str)
USUARIO, UM_MES = 'DP-SGD por usuário (12 meses)', 'DP-SGD, um mês por usuário'
v = lambda m, s, e: l2[(l2.modelo == m) & (l2.estrategia == s) & (l2.eps_pessoa == e)].sort_values('seed').auc_pr
for e, kop in [('1.0', 1), ('4.0', 1), ('8.0', 3)]:
    par(v('RL-SGD', USUARIO, e), w(0.03, e, kop), f'eps_p={e}: DP-SGD por usuário RL vs melhor PFO (C=0.03)')
par(v('RL-SGD', USUARIO, '8.0'), v('RL-SGD', UM_MES, '8.0'), 'eps_p=8 RL: DP-SGD por usuário vs um mês')
par(v('RL-SGD', USUARIO, '1.0'), v('MLP', USUARIO, '1.0'), 'eps_p=1 por usuário: RL vs MLP')
par(v('MLP', USUARIO, '8.0'), v('RL-SGD', USUARIO, '8.0'), 'eps_p=8 por usuário: MLP vs RL')
mem = pd.read_csv(R + 'r30_pertencimento.csv')
par(mem[mem.alvo == 'RF, sem PD'].sort_values('seed').auc, np.full(30, 0.5), 'pertencimento por pessoa RF sem PD vs acaso (perda média)')
a = pd.read_csv(R + 'a_calibrado.csv')
for t in a.alvo.unique():
    par(a[(a.alvo == t) & (a.ataque == 'calibrado')].sort_values('seed').auc, np.full(30, 0.5), f'pertencimento calibrado {t} vs acaso')
c = pd.read_csv(R + 'c1_rl_dpsgd_transversal.csv'); c['epsilon'] = c.epsilon.astype(str)
e7 = pd.read_csv(PAI + 'e7_dpsgd.csv'); e7['epsilon'] = e7.epsilon.astype(str)
e1 = pd.read_csv(PAI + 'e1_utilidade.csv'); e1['epsilon'] = e1.epsilon.astype(str)
par(c[(c.cenario == 'logistico') & (c.epsilon == '1.0')].sort_values('seed').auc_pr,
    e1[(e1.modelo == 'RL') & (e1.epsilon == '1.0')].sort_values('seed').auc_pr,
    'transversal eps=1: RL DP-SGD vs RL perturbação da função objetivo')
par(e7[(e7.cenario == 'logistico') & (e7.epsilon == '1.0')].sort_values('seed').auc_pr,
    c[(c.cenario == 'logistico') & (c.epsilon == '1.0')].sort_values('seed').auc_pr,
    'transversal eps=1: MLP DP-SGD vs RL DP-SGD')

df = pd.DataFrame(L)
# correcao de Holm (passo descendente)
o = np.argsort(df.p.values); m = len(df); ajust = np.empty(m); acum = 0
for r, i in enumerate(o):
    acum = max(acum, min(1, (m - r) * df.p.values[i])); ajust[i] = acum
df['p_holm'] = ajust
df.round(4).to_csv(R + 'testes_camos.csv', index=False)
pd.set_option('display.width', 250); print(df.round(4).to_string())
