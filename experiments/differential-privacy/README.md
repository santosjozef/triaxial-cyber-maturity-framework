# Experiments: differential privacy in individual cyber-risk analysis

🌐 **Languages:** **English** · [Português](../../experimentos/privacidade-diferencial/README.md) · [Español](../../experimentos/privacidad-diferencial/README.md)

Code and raw results of the paper *Differential privacy in individual cyber-risk analysis:
utility, leakage, and per-person protection* ([K. J. O. Santos](https://orcid.org/0009-0008-6594-376X), PPEE/UnB, 2026).
All data are **synthetic**; no data from real people were used. The generator's coefficients are simulation assumptions.

> This folder is the English translation of [`experimentos/privacidade-diferencial/`](../../experimentos/privacidade-diferencial/)
> (the original, in Portuguese). File names, identifiers, comments, column names and labels were translated;
> the numerical logic, seeds and random-number consumption are unchanged, so every script produces the same
> numbers as the original. The CSVs in `results/` are the original results with translated headers and labels.

## Relation to the Triaxial Framework

The generator (`generator.py`) produces synthetic user-month telemetry organized by the prisms of this
repository's triaxial model — **Psychological** (`P*`), **Organizational** (`O*`) and **Design** (`D*`) — plus a
**Technical/telemetry** prism (`T*`). The experiments evaluate how to train individual-risk models on these
variables with differential-privacy guarantees, in line with the data-minimization and data-protection
principles of the LGPD that underpin the framework's Governance prism.

## Environment
Python 3.11+:

```bash
pip install -r requirements.txt
```

Run every command **inside this folder** (`experiments/differential-privacy/`).

## How to reproduce (fixed seeds)
| Command | Experiment | Output in `results/` |
|---|---|---|
| `python experiment.py e1 e2 e3` | Utility × ε; membership (N = 1,000); minimization | `e1_utility.csv`, `e2_membership.csv`, `e3_minimization.csv` |
| `python experiment2.py e4 e6 e5` | Nonlinear generator; private threshold; membership with shadow models (N up to 20,000) | `e4_nonlinear.csv`, `e6_private_threshold.csv`, `e5_membership_scale.csv` |
| `python experiment3.py e1b p1 p2 p3` | Forest capacity control; panel of 4,000 users × 12 months: grouped split, per-person privacy, per-person membership | `e1b_rf_control.csv`, `p1_split.csv`, `p2_person.csv`, `p3_person_membership.csv` |
| `python experiment4.py e3b e7` | Correlated/sparse irrelevant variables; neural network with DP-SGD (RDP accountant, δ = 1e-5) | `e3b_minimization_var.csv`, `e7_dpsgd.csv` |
| `python stats_tests.py` | Paired Wilcoxon by seed + Holm correction | `wilcoxon_tests.csv` |
| `python figures_final.py` / `figure_slide.py` | Paper (IEEE) and presentation figures | `figures/ieee/`, `figures/` |

`figures.py` generates the figures of the earlier versions of the paper, in `figures/early/`.
The `figures/` folder is generated and not versioned.

## Name mapping (Portuguese → English)

| Original | This folder |
|---|---|
| `gerador.py`, `experimento*.py`, `estatistica.py` | `generator.py`, `experiment*.py`, `stats_tests.py` |
| `figuras.py` / `figuras_en.py`, `figuras_final.py`, `figura_slide.py` | `figures.py`, `figures_final.py`, `figure_slide.py` |
| `resultados/` | `results/` |
| model `RL` (regressão logística) | `LR` (logistic regression) |
| `sem PD` | `no DP` |
## CAMoS 2027 experiments

The [`camos-2027/`](camos-2027/) subfolder holds the experiments added in the version of the paper submitted to
CAMoS 2027 (30 seeds, user-level DP-SGD, calibrated membership attack). It reuses this folder's generator and
functions; see the [subfolder's README](camos-2027/README.md).

