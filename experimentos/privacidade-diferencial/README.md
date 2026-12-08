# Experimentos: privacidade diferencial na análise de risco cibernético individual

🌐 **Idiomas:** [English](../../experiments/differential-privacy/README.md) · **Português** · [Español](../privacidad-diferencial/README.md)

Código e resultados brutos do artigo *Privacidade diferencial na análise de risco cibernético individual:
utilidade, vazamento e proteção por pessoa* ([K. J. O. Santos](https://orcid.org/0009-0008-6594-376X), PPEE/UnB, 2026).
Todos os dados são **sintéticos**; nenhum dado de pessoas reais foi usado. Os coeficientes do gerador são premissas de simulação.

## Relação com o Framework Triaxial

O gerador (`gerador.py`) produz telemetria sintética usuário-mês organizada pelos prismas do modelo triaxial
deste repositório — **Psicológico** (`P*`), **Organizacional** (`O*`) e **Design** (`D*`) — acrescidos de um
prisma **Técnico/telemetria** (`T*`). Os experimentos avaliam como treinar modelos de risco individual sobre
essas variáveis com garantias de privacidade diferencial, em linha com os princípios de minimização e
proteção de dados da LGPD que fundamentam o prisma de Governança do framework.

## Ambiente
Python 3.11+:

```bash
pip install -r requirements.txt
```

Execute todos os comandos **dentro desta pasta** (`experimentos/privacidade-diferencial/`).

## Como reproduzir (sementes fixas)
| Comando | Experimento | Saída em `resultados/` |
|---|---|---|
| `python experimento.py e1 e2 e3` | Utilidade × ε; pertencimento (N = 1.000); minimização | `e1_utilidade.csv`, `e2_pertencimento.csv`, `e3_minimizacao.csv` |
| `python experimento2.py e4 e6 e5` | Gerador não linear; limiar privado; pertencimento com modelos-sombra (N até 20.000) | `e4_nao_linear.csv`, `e6_limiar_privado.csv`, `e5_pertencimento_escala.csv` |
| `python experimento3.py e1b p1 p2 p3` | Controle de capacidade da floresta; painel 4.000 usuários × 12 meses: divisão agrupada, privacidade por pessoa, pertencimento por pessoa | `e1b_rf_controle.csv`, `p1_divisao.csv`, `p2_pessoa.csv`, `p3_pertencimento_pessoa.csv` |
| `python experimento4.py e3b e7` | Variáveis irrelevantes correlacionadas/esparsas; rede neural com DP-SGD (contador RDP, δ = 1e-5) | `e3b_minimizacao_var.csv`, `e7_dpsgd.csv` |
| `python estatistica.py` | Wilcoxon pareado por semente + correção de Holm | `testes_wilcoxon.csv` |
| `python figuras_final.py` / `figura_slide.py` | Figuras do artigo (IEEE) e da apresentação | `figuras/ieee/`, `figuras/` |

`figuras.py` e `figuras_en.py` geram as figuras das versões anteriores (rótulos em português e inglês), em
`figuras/pt/` e `figuras/en/`. A pasta `figuras/` é gerada e não é versionada.

## Experimentos do CAMoS 2027

A subpasta [`camos-2027/`](camos-2027/) reúne os experimentos acrescentados na versão do artigo submetida ao
CAMoS 2027 (30 sementes, DP-SGD no nível do usuário, ataque de pertencimento calibrado). Ela reutiliza o gerador e as
funções desta pasta; veja o [README da subpasta](camos-2027/README.md).
