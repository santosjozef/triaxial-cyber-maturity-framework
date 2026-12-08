# Experimentos CAMoS 2027: privacidade por pessoa em dados longitudinais de risco humano

🌐 **Idiomas:** [English](../../../experiments/differential-privacy/camos-2027/README.md) · **Português** · [Español](../../privacidad-diferencial/camos-2027/README.md)

Código e resultados brutos dos experimentos acrescentados na versão do artigo submetida ao **CAMoS 2027**:
*Privado por Pessoa, não por Registro: DP-SGD no Nível do Usuário para Detecção de Risco de Ataques de Identidade*
(em inglês: *Protecting the Person, not the Record: Differential Privacy for Longitudinal Human-Risk Analytics*),
de [K. J. O. Santos](https://orcid.org/0009-0008-6594-376X), D. A. da Silva e L. G. M. Florindo (PPEE/UnB, 2027).
Todos os dados são **sintéticos**; nenhum dado de pessoas reais foi usado.

Esta pasta estende o [experimento anterior](../README.md) e reutiliza o gerador e as funções da pasta-pai
(`gerador.py`, `experimento.py`, `experimento2.py`, `experimento3.py`) — por isso fica **dentro** dela.

## O que se mede

Cada funcionário contribui com um registro por mês; um orçamento ε declarado **por registro** pode esconder uma
garantia muito mais fraca **por pessoa** (ε_p = k · ε_r para k meses). Em painéis sintéticos de 4.000 usuários × 12 meses,
com 30 sementes, Wilcoxon pareado e correção de Holm:

- divisões de avaliação por registro inflam o desempenho de florestas aleatórias que memorizam;
- agregando os registros de cada pessoa, um ataque de pertencimento identifica 14,3% dos membros de uma floresta sem PD
  a 1% de falsos positivos; um ataque calibrado pela dificuldade acha vazamento pequeno numa RL com ε_r = 8 (ε_p = 96),
  mas nenhum com ε_p = 8;
- a perturbação da função objetivo (λ padrão) retém 58% da AUC-PR sem PD com ε_p = 8, e pouco com ε_p ≤ 4;
- o DP-SGD **no nível do usuário** (sorteia e recorta pessoas inteiras) retém 78% com ε_p = 1 e 87% com ε_p = 8,
  superando todas as alternativas.

## Relação com o Framework Triaxial

O painel usa as mesmas variáveis organizadas pelos prismas **Psicológico**, **Organizacional** e **Design**, mais o
prisma **Técnico/telemetria**. A conclusão — unidade de privacidade, mecanismo e contabilização do orçamento ao longo dos
retreinamentos são decisões de projeto a registrar no relatório de impacto à proteção de dados pessoais (RIPD) — alimenta
diretamente o prisma de **Governança** (LGPD).

## Ambiente
Python 3.11+, com as dependências da pasta-pai:

```bash
pip install -r ../requirements.txt
```

Execute todos os comandos **dentro desta pasta** (`experimentos/privacidade-diferencial/camos-2027/`).

## Como reproduzir (sementes fixas)
| Comando | Experimento | Saída em `resultados/` |
|---|---|---|
| `python experimento_camos.py R30` | 30 sementes: divisão, privacidade por pessoa, pertencimento por pessoa | `r30_divisao.csv`, `r30_pessoa.csv`, `r30_pertencimento.csv` |
| `python experimento_camos.py L1` | Sensibilidade à regularização da perturbação da função objetivo (C = 0,03; 0,1; 0,3; 1) | `l1_lambda.csv` |
| `python experimento_camos.py L2` | DP-SGD por pessoa (nível do usuário e um mês por usuário), RL e MLP | `l2_dpsgd_pessoa.csv` |
| `python experimento_camos.py C1` | RL com DP-SGD no cenário transversal | `c1_rl_dpsgd_transversal.csv` |
| `python experimento_camos.py S` | Sensibilidade do gerador (ρ, desvio-padrão do efeito aleatório, intercepto) | `s_sensibilidade.csv` |
| `python experimento_camos.py A` | Ataque de pertencimento calibrado pela dificuldade (4 modelos de referência) | `a_calibrado.csv` |
| `python estatistica_camos.py` | Wilcoxon pareado + Holm (19 comparações; usa também `../resultados/e1_utilidade.csv` e `e7_dpsgd.csv`) | `testes_camos.csv` |
| `python figuras_camos.py` | Figuras 1 (arquitetura) e 2 (utilidade × ε_p) do artigo | `figuras/` |

Vários experimentos podem ser passados de uma vez (`python experimento_camos.py R30 L1 L2`).
A pasta `figuras/` é gerada e não é versionada.

## Siglas nos resultados
| Sigla | Significado |
|---|---|
| `RL`, `RL-SGD` | regressão logística (scikit-learn sem PD, diffprivlib com PD) / regressão logística treinada por SGD |
| `RFc` | floresta aleatória com capacidade controlada (50 árvores, profundidade 6) |
| `PFO` | perturbação da função objetivo |
| `eps_pessoa` (ε_p), `eps_r` | orçamento por pessoa / por registro |
| `k` | meses usados por pessoa (12, 3 ou 1) |
| `sem PD` | sem privacidade diferencial |
