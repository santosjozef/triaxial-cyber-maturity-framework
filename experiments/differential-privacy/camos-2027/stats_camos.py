"""Paired Wilcoxon by seed + Holm correction for the paper's 19 comparisons (CAMoS 2027)."""
import os
import numpy as np, pandas as pd
from scipy.stats import wilcoxon

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, 'results') + '/'
PARENT = os.path.join(HERE, '..', 'results') + '/'      # results of the earlier experiment (e1, e7)
L = []


def par(a, b, name):
    a, b = np.asarray(a, float), np.asarray(b, float)
    L.append(dict(comparison=name, mean_a=a.mean(), mean_b=b.mean(), sd_a=a.std(ddof=1),
                  sd_b=b.std(ddof=1) if b.std() > 0 else 0, n=len(a), p=wilcoxon(a, b, zero_method='zsplit').pvalue))


sp = pd.read_csv(R + 'r30_split.csv')
for m in ['RF', 'RFc', 'LR']:
    g = lambda d: sp[(sp.model == m) & (sp.split == d)].sort_values('seed').auc_pr
    par(g('random'), g('grouped'), f'split {m}: random vs grouped')
p = pd.read_csv(R + 'r30_person.csv'); p['eps_p'] = p.eps_p.astype(str)
q = lambda e, k: p[(p.eps_p == e) & (p.k == k)].sort_values('seed').auc_pr
par(q('8.0', 1), q('8.0', 12), 'OP C=1 eps_p=8: k=1 vs k=12')
l1 = pd.read_csv(R + 'l1_lambda.csv'); l1['eps_p'] = l1.eps_p.astype(str)
w = lambda C, e, k: l1[(l1.C == C) & (l1.eps_p == e) & (l1.k == k)].sort_values('seed').auc_pr
par(w(0.03, '4.0', 1), w(1.0, '4.0', 1), 'OP eps_p=4 k=1: C=0.03 vs C=1')
par(w(0.03, '8.0', 3), w(1.0, '8.0', 1), 'OP eps_p=8: best C=0.03 k=3 vs C=1 k=1')
l2 = pd.read_csv(R + 'l2_dpsgd_person.csv'); l2['eps_p'] = l2.eps_p.astype(str)
USER, ONE_MONTH = 'user-level DP-SGD (12 months)', 'DP-SGD, one month per user'
v = lambda m, s, e: l2[(l2.model == m) & (l2.strategy == s) & (l2.eps_p == e)].sort_values('seed').auc_pr
for e, kop in [('1.0', 1), ('4.0', 1), ('8.0', 3)]:
    par(v('LR-SGD', USER, e), w(0.03, e, kop), f'eps_p={e}: user-level DP-SGD LR vs best OP (C=0.03)')
par(v('LR-SGD', USER, '8.0'), v('LR-SGD', ONE_MONTH, '8.0'), 'eps_p=8 LR: user-level vs one month DP-SGD')
par(v('LR-SGD', USER, '1.0'), v('MLP', USER, '1.0'), 'eps_p=1 user-level: LR vs MLP')
par(v('MLP', USER, '8.0'), v('LR-SGD', USER, '8.0'), 'eps_p=8 user-level: MLP vs LR')
mem = pd.read_csv(R + 'r30_membership.csv')
par(mem[mem.target == 'RF, no DP'].sort_values('seed').auc, np.full(30, 0.5), 'person MI RF no DP vs chance (mean loss)')
a = pd.read_csv(R + 'a_calibrated.csv')
for t in a.target.unique():
    par(a[(a.target == t) & (a.attack == 'calibrated')].sort_values('seed').auc, np.full(30, 0.5), f'calibrated MI {t} vs chance')
c = pd.read_csv(R + 'c1_lr_dpsgd_cross.csv'); c['epsilon'] = c.epsilon.astype(str)
e7 = pd.read_csv(PARENT + 'e7_dpsgd.csv'); e7['epsilon'] = e7.epsilon.astype(str)
e1 = pd.read_csv(PARENT + 'e1_utility.csv'); e1['epsilon'] = e1.epsilon.astype(str)
par(c[(c.scenario == 'logistic') & (c.epsilon == '1.0')].sort_values('seed').auc_pr,
    e1[(e1.model == 'LR') & (e1.epsilon == '1.0')].sort_values('seed').auc_pr,
    'cross eps=1: LR DP-SGD vs LR objective perturbation')
par(e7[(e7.scenario == 'logistic') & (e7.epsilon == '1.0')].sort_values('seed').auc_pr,
    c[(c.scenario == 'logistic') & (c.epsilon == '1.0')].sort_values('seed').auc_pr,
    'cross eps=1: MLP DP-SGD vs LR DP-SGD')

df = pd.DataFrame(L)
# Holm correction (step-down)
o = np.argsort(df.p.values); m = len(df); adj = np.empty(m); run = 0
for r, i in enumerate(o):
    run = max(run, min(1, (m - r) * df.p.values[i])); adj[i] = run
df['p_holm'] = adj
df.round(4).to_csv(R + 'tests_camos.csv', index=False)
pd.set_option('display.width', 250); print(df.round(4).to_string())
