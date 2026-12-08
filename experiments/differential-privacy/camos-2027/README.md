# CAMoS 2027 experiments: per-person privacy for longitudinal human-risk data

🌐 **Languages:** **English** · [Português](../../../experimentos/privacidade-diferencial/camos-2027/README.md) · [Español](../../../experimentos/privacidad-diferencial/camos-2027/README.md)

Code and raw results of the experiments added in the version of the paper submitted to **CAMoS 2027**:
*Protecting the Person, not the Record: Differential Privacy for Longitudinal Human-Risk Analytics*,
by [K. J. O. Santos](https://orcid.org/0009-0008-6594-376X), D. A. da Silva and L. G. M. Florindo (PPEE/UnB, 2027).
All data are **synthetic**; no data from real people were used.

This folder extends the [earlier experiment](../README.md) and reuses the generator and functions of its parent folder
(`generator.py`, `experiment.py`, `experiment2.py`, `experiment3.py`), which is why it lives **inside** it.

> The Portuguese version is in [`experimentos/privacidade-diferencial/camos-2027/`](../../../experimentos/privacidade-diferencial/camos-2027/).
> File names, identifiers, comments, column names and labels were translated between versions; the numerical logic,
> seeds and random-number consumption are the same, so every version produces the same numbers. The CSVs in
> `results/` are the original results with the headers and labels of this version.

## What is measured

Each employee contributes one record per month, so a budget ε reported **per record** can hide a much weaker
guarantee **per person** (ε_p = k · ε_r for k months). On synthetic panels of 4,000 users × 12 months, with 30 seeds,
paired Wilcoxon tests and Holm correction:

- record-level evaluation splits inflate the performance of memorising random forests;
- pooling each person's records, a membership attack identifies 14.3% of a non-private forest's members at a 1%
  false-positive rate; a difficulty-calibrated attack finds small leakage in an LR with ε_r = 8 (ε_p = 96), but none at ε_p = 8;
- objective perturbation (default λ) retains 58% of non-private AUC-PR at ε_p = 8, and little at ε_p ≤ 4;
- **user-level** DP-SGD (samples and clips whole users) retains 78% at ε_p = 1 and 87% at ε_p = 8, outperforming every alternative.

## Relation to the Triaxial Framework

The panel uses the same variables, organized by the **Psychological**, **Organizational** and **Design** prisms plus the
**Technical/telemetry** prism. The conclusion — the unit of privacy, the mechanism and the budget accounting across
retraining cycles are design decisions to be recorded in the data protection impact assessment (DPIA) — feeds directly
into the framework's **Governance** prism (LGPD).

## Environment
Python 3.11+, with the parent folder's dependencies:

```bash
pip install -r ../requirements.txt
```

Run every command **inside this folder** (`experiments/differential-privacy/camos-2027/`).

## How to reproduce (fixed seeds)
| Command | Experiment | Output in `results/` |
|---|---|---|
| `python experiment_camos.py R30` | 30 seeds: split, per-person privacy, per-person membership | `r30_split.csv`, `r30_person.csv`, `r30_membership.csv` |
| `python experiment_camos.py L1` | Sensitivity of objective perturbation to regularisation (C = 0.03, 0.1, 0.3, 1) | `l1_lambda.csv` |
| `python experiment_camos.py L2` | Per-person DP-SGD (user-level and one month per user), LR and MLP | `l2_dpsgd_person.csv` |
| `python experiment_camos.py C1` | LR with DP-SGD in the cross-sectional scenario | `c1_lr_dpsgd_cross.csv` |
| `python experiment_camos.py S` | Generator sensitivity (ρ, random-effect SD, intercept) | `s_sensitivity.csv` |
| `python experiment_camos.py A` | Difficulty-calibrated membership attack (4 reference models) | `a_calibrated.csv` |
| `python stats_camos.py` | Paired Wilcoxon + Holm (19 comparisons; also reads `../results/e1_utility.csv` and `e7_dpsgd.csv`) | `tests_camos.csv` |
| `python figures_camos.py` | Paper figures 1 (architecture) and 2 (utility × ε_p) | `figures/` |

Several experiments can be passed at once (`python experiment_camos.py R30 L1 L2`).
The `figures/` folder is generated and not versioned.

## Abbreviations in the results
| Abbreviation | Meaning |
|---|---|
| `LR`, `LR-SGD` | logistic regression (scikit-learn without DP, diffprivlib with DP) / logistic regression trained by SGD |
| `RFc` | capacity-controlled random forest (50 trees, depth 6) |
| `OP` | objective perturbation |
| `eps_p` (ε_p), `eps_r` | per-person / per-record budget |
| `k` | months used per person (12, 3 or 1) |
| `no DP` | without differential privacy |

## Name mapping (Portuguese → English)

| Portuguese version | This folder |
|---|---|
| `experimento_camos.py`, `estatistica_camos.py`, `figuras_camos.py` | `experiment_camos.py`, `stats_camos.py`, `figures_camos.py` |
| `resultados/`, `figuras/` | `results/`, `figures/` |
| `r30_divisao.csv`, `r30_pessoa.csv`, `r30_pertencimento.csv` | `r30_split.csv`, `r30_person.csv`, `r30_membership.csv` |
| `l2_dpsgd_pessoa.csv`, `c1_rl_dpsgd_transversal.csv` | `l2_dpsgd_person.csv`, `c1_lr_dpsgd_cross.csv` |
| `s_sensibilidade.csv`, `a_calibrado.csv`, `testes_camos.csv` | `s_sensitivity.csv`, `a_calibrated.csv`, `tests_camos.csv` |
| model `RL` / `RL-SGD`, `PFO` | `LR` / `LR-SGD`, `OP` |
| `sem PD`, `um mês`, `DP-SGD por usuário` | `no DP`, `one month`, `user-level DP-SGD` |
