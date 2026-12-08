"""Figures 1 and 2 of the paper (CAMoS 2027). Output in figures/ (not versioned)."""
import pandas as pd, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import os
HERE=os.path.dirname(os.path.abspath(__file__))
R=os.path.join(HERE,'results')+'/'
O=os.path.join(HERE,'figures')+'/'; os.makedirs(O,exist_ok=True)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9})
# ---- Figure 2: utility vs per-person budget
l1=pd.read_csv(R+'l1_lambda.csv'); l1['eps_p']=l1.eps_p.astype(str)
l2=pd.read_csv(R+'l2_dpsgd_person.csv'); l2['eps_p']=l2.eps_p.astype(str)
E=[1,2,4,8]; S=[f'{e}.0' for e in E]
def ms(df): return np.array([df[df.eps_p==s].auc_pr.mean() for s in S]), np.array([df[df.eps_p==s].auc_pr.std() for s in S])
series=[('Objective perturbation, λ = 1, 12 months', l1[(l1.C==1)&(l1.k==12)], 'o', ':'),
        ('Objective perturbation, λ = 1, one month', l1[(l1.C==1)&(l1.k==1)], 's', ':'),
        ('Objective perturbation, λ ≈ 33, one month', l1[(l1.C==0.03)&(l1.k==1)], '^', '--'),
        ('DP-SGD, one month per user (LR)', l2[(l2.model=='LR-SGD')&(l2.strategy.str.startswith('DP-SGD, one'))], 'v', '-.'),
        ('User-level DP-SGD, 12 months (LR)', l2[(l2.model=='LR-SGD')&(l2.strategy.str.startswith('user'))], 'D', '-'),
        ('User-level DP-SGD, 12 months (MLP)', l2[(l2.model=='MLP')&(l2.strategy.str.startswith('user'))], 'P', '-')]
fig,ax=plt.subplots(figsize=(6.3,4.3))
grey=['#9e9e9e','#6d6d6d','#3d3d3d','#7a5c3a','#1f4e79','#2e7d32']
for (lab,df,mk,ls),c in zip(series,grey):
    m,s=ms(df); ax.errorbar(E,m,yerr=s,marker=mk,ls=ls,color=c,capsize=2,lw=1.3,ms=4,label=lab)
nodp=l1[(l1.C==1)&(l1.eps_p=='inf')].auc_pr.mean()
ax.axhline(nodp,color='black',lw=0.9,ls='--'); ax.text(1.03,nodp+0.004,f'Non-private LR ({nodp:.3f})',fontsize=7.5)
ax.axhline(0.044,color='#b00020',lw=0.8,ls=':'); ax.text(1.03,0.047,'Chance (prevalence 0.044)',fontsize=7.5,color='#b00020')
ax.set_xscale('log',base=2); ax.set_xticks(E); ax.set_xticklabels([str(e) for e in E])
ax.set_xlabel('Per-person privacy budget εₚ (log scale)'); ax.set_ylabel('AUC-PR (user-grouped test)')
ax.set_ylim(0.02,0.27); ax.legend(fontsize=7,loc='upper center',bbox_to_anchor=(0.5,-0.17),ncol=2,frameon=False); ax.grid(alpha=0.25)
fig.tight_layout(); fig.savefig(O+'fig2.png',dpi=220); plt.close()
# ---- Figure 1: pipeline
fig,ax=plt.subplots(figsize=(6.3,2.7)); ax.set_xlim(0,100); ax.set_ylim(0,44); ax.axis('off')
def box(x,y,w,h,t,fc='#eef2f7',ec='#1f4e79',fs=7.3):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.4,rounding_size=1.2',fc=fc,ec=ec,lw=1))
    ax.text(x+w/2,y+h/2,t,ha='center',va='center',fontsize=fs,wrap=True)
def arr(x1,y1,x2,y2,ls='-'):
    ax.annotate('',xy=(x2,y2),xytext=(x1,y1),arrowprops=dict(arrowstyle='->',lw=1,ls=ls,color='#333333'))
box(1,36,98,6.5,'Governance layer: minimisation · unit of privacy (record or person) · approved budget\nand its accounting over retraining · leakage audit · recorded in the DPIA',fc='#fdf3e1',ec='#b26a00')
for i,t in enumerate(['Technical\ntelemetry','Psychological\nsignals','Organisational\nsignals','Design\nsignals']):
    box(1,26-i*7.2,15,5.4,t,fs=6.8)
box(22,10,15,16,'Public-bound\nnormalisation\n+ per-person\ncontribution\nlimit')
box(43,10,16,16,'Training\nwith DP\n(objective\nperturbation\nor user-level\nDP-SGD)')
box(65,10,14,16,'Individual\nrisk score')
box(84,10,15,16,'Alert with\nexplanation\nand human\nreview')
for x1,x2 in [(37.8,42.2),(59.8,64.2),(79.8,83.2)]: arr(x1,18,x2,18)
for i in range(4): arr(16.8,28.7-i*7.2,21.2,18)
box(36,0.5,52,5.5,'Person-level membership audit (mean-loss and calibrated attacks)',fc='#f3eefa',ec='#5b3c88',fs=6.8)
arr(72,9.5,72,6.6); arr(35.5,3.2,30,9.3,ls='--')
for x in (29,51,91): arr(x,35.4,x,26.8,ls='--')
fig.tight_layout(); fig.savefig(O+'fig1.png',dpi=220); plt.close()
print('ok')
