# 🛡️ Triaxial Cybersecurity Maturity Framework

<p align="left">
  <img alt="Status" src="https://img.shields.io/badge/status-ativo-2ea44f?style=flat">
  <img alt="Versão" src="https://img.shields.io/badge/versão-v1.0.8-blue?style=flat">
  <img alt="Licença" src="https://img.shields.io/badge/licença-uso%20acadêmico-lightgrey?style=flat">
  <img alt="Formato" src="https://img.shields.io/badge/formato-.xlsx-217346?style=flat&logo=microsoftexcel&logoColor=white">
  <a href="https://doi.org/10.5281/zenodo.24976372"><img alt="DOI" src="https://zenodo.org/badge/DOI/10.5281/zenodo.24976372.svg"></a>
</p>

<p align="left">
  <img alt="Critérios" src="https://img.shields.io/badge/critérios-16-orange?style=flat">
  <img alt="Prismas" src="https://img.shields.io/badge/prismas-4-purple?style=flat">
  <img alt="Escala" src="https://img.shields.io/badge/escala-1--5-yellow?style=flat">
  <img alt="Base científica" src="https://img.shields.io/badge/base-32%20refs%20científicas-blueviolet?style=flat">
</p>

**🌐 Leia em outro idioma:** [English](README.md) · **Português (BR)** · [Español](README.es.md)

> **Instrumento auditável e quantitativo** para medir a maturidade de cibersegurança sob a ótica do fator humano, derivado do artigo *"Human Factors in Cybersecurity: A Triaxial Analysis from the Psychological, Organizational, and Design Perspectives, with an Extended Governance-Oriented Maturity Assessment Instrument"* ([Santos](https://orcid.org/0009-0008-6594-376X), PPEE/UnB).

---

## 📖 Sobre o Framework

Estudos apontam que **mais de 95%** dos incidentes cibernéticos envolvem, em algum nível, erro ou manipulação humana. Apesar disso, a maioria das organizações mede sua postura de segurança de forma puramente técnica ou por *reach metrics* (quantas pessoas "assistiram ao treinamento"), sem nenhuma métrica objetiva de efetividade.

Este repositório disponibiliza a planilha **[`framework-triaxial-maturidade-ciberseguranca.xlsx`](framework-triaxial-maturidade-ciberseguranca.xlsx)** — a versão totalmente em português da planilha original `cybersecurity-maturity-framework.xlsx` (abas, cabeçalhos, critérios e mensagens de validação traduzidos) — que opera­cionaliza o **Modelo Triaxial** (Psicológico, Organizacional e Design) descrito no artigo, estendido com um **quarto prisma de Governança e Conformidade** (NIST SP 800-53 e LGPD), resultando em um instrumento de **16 critérios de avaliação, agrupados em 4 dimensões**, com pesos e fórmulas ponderadas que geram um **Índice Geral de Maturidade (Imat)** e uma classificação organizacional automática.

| Prisma | Foco | Referência-chave |
|---|---|---|
| 🧠 **Psicológico** | Amygdala hijacking, viés de automação, letramento digital, phishing | Hadlington (2017); Hagen et al. (2025); Anwar et al. (2017) |
| 🏢 **Organizacional** | Paradoxo conhecimento‑comportamento, efetividade de CSA via CTI, inteligência integrada, notificação de incidentes | Georgiadou et al. (2022); Silva et al. (2025) |
| 🎨 **Design** | Framework HC3, carga cognitiva, *security by design*, governança de BYOD/Shadow IT | Cristiano & Spadafora (2024); Gutzwiller & Van Bruggen (2021) |
| ⚖️ **Governança e Conformidade** | Controles NIST SP 800‑53, princípios da LGPD, notificação ao CTIR Gov, OSINT antifraude | NIST SP 800‑53 Rev. 5; LGPD (Lei nº 13.709/2018) |

---

## 🖼️ Prévia do Painel Executivo

<p align="center">
  <img src="docs/dashboard-preview.pt-BR.svg" alt="Prévia ilustrativa da aba Painel de Controle com dados de exemplo" width="100%">
</p>

<p align="center"><sub>Mockup ilustrativo com dados de exemplo, reproduzindo o layout real da aba <code>Painel de Controle</code> — Índice Geral de Maturidade, Categoria de Maturidade e o gráfico de desempenho por prisma. Não é uma captura de tela literal da planilha.</sub></p>

---

## 🗂️ Estrutura da Planilha

> As tabelas abaixo usam os nomes técnicos originais das abas/colunas (`Dashboard`, `Assessment`) para facilitar a referência cruzada com fórmulas e a versão em inglês. Na planilha traduzida `framework-triaxial-maturidade-ciberseguranca.xlsx`, essas abas se chamam **`Painel de Controle`** e **`Avaliação`**, com todos os cabeçalhos, critérios e mensagens de validação em português.

A planilha possui **4 abas**:

### 1. `Dashboard` (**"Painel de Controle"** na versão PT) — Painel Executivo

| Célula | Conteúdo | Fórmula |
|---|---|---|
| `A5:B6` | **Índice Geral de Maturidade** | `=Assessment!H21/Assessment!I21` |
| `C5:D6` | **Categoria de Maturidade** (veredito dinâmico) | `=IF(A5<0.4,"Vulnerable / Critical", IF(A5<0.6,"Reactive / Basic", IF(A5<0.8,"Proactive / Managed","Resilient / Optimized")))` |
| `F4:I8` | Tabela de referência com a descrição de cada faixa de maturidade | estático |
| `A9:C13` | **Desempenho por Prisma**, calculado via `SUMIF` sobre a aba `Assessment`, comparado à meta mínima recomendada por dimensão | `=SUMIF(Assessment!$B$5:$B$20, "<Prisma>", Assessment!$H$5:$H$20) / SUMIF(...!$I$5:$I$20)` |
| — | Gráfico de colunas nativo comparando **maturidade atual vs. meta mínima** por prisma | Excel Chart |

### 2. `Assessment` (**"Avaliação"** na versão PT) — Entrada de Dados (16 critérios)

| Coluna | Nome | Descrição |
|---|---|---|
| A | ID | Identificador do critério (`PS-01`…`GO-04`) |
| B | Analysis Prism | Dimensão à qual o critério pertence |
| C | Metric / Requirement | O que está sendo avaliado |
| D | Scientific Reference | Autor/ano que fundamenta o critério |
| E | Evidence & Evaluation Criteria | Descrição operacional do que observar/auditar |
| **F** | **Score (1–5)** | 🔵 **Única coluna editável** — nota atribuída pelo avaliador |
| G | Weight (1–3) | Peso do critério na dimensão |
| H | Weighted Score | `=F*G` |
| I | Max Score | `=G*5` |
| J | Progress | `=H/I` (% de maturidade do critério) |
| 21 | **TOTALS & AVERAGES** | `F21=AVERAGE(F5:F20)` · `G21=SUM(G5:G20)` · `H21=SUM(H5:H20)` · `I21=SUM(I5:I20)` · `J21=H21/I21` |

> 🔒 **Validação de dados:** o intervalo `F5:F20` aceita **somente números inteiros de 1 a 5**. Qualquer outro valor é rejeitado pela regra `dataValidation` embutida na planilha, com a mensagem *"A nota inserida deve ser um número inteiro de 1 a 5."*

### 3. `Independent_Assessment` (**"Avaliação_Independente"** na versão PT) — Avaliação Independente Multiavaliador *(novo na v1.0.1)*

Cada um dos 3 avaliadores (gestores de segurança cibernética das organizações avaliadas) atribui nota a cada critério **de forma independente e antes de comparar as respostas** — seja para **a mesma organização** (consenso) ou para **três organizações diferentes**, uma por avaliador (comparação; o modo é escolhido na aba `Painel_Dados_Reais`) — com base em evidências reais do processo descrito pela pergunta orientadora, registrando a evidência observada ao lado da nota. Critérios que não possam ser avaliados com evidências reais ficam em branco.

*Desde a v1.0.6, os avaliadores são anonimizados: suas colunas são rotuladas **Gestor de Segurança Cibernética A/B/C** (correspondendo às Org. A/B/C) em vez de seus nomes.*

| Coluna | Nome | Descrição |
|---|---|---|
| A–C | ID · Prisma · Critério | Os mesmos 16 critérios da aba `Avaliação` |
| D | Pergunta Orientadora (o que verificar) | Qual evidência o avaliador deve buscar |
| E | Peso (w_i) | Os mesmos pesos da aba `Avaliação` |
| **F, H, J** | **Nota – Avaliador 1/2/3** | 🔵 Editável — número inteiro de 1 a 5 ou em branco |
| **G, I, K** | **Evidência/Justificativa – Avaliador 1/2/3** | 🔵 Editável — o que foi efetivamente observado (sem dados pessoais de usuários finais) |
| L | Nota Média | `=IF(COUNT(F,H,J)=0,"",AVERAGE(F,H,J))` |
| M | Amplitude (Máx−Mín) | `=MAX(F,H,J)-MIN(F,H,J)` — como cada avaliador avaliou uma instituição diferente, uma amplitude grande reflete heterogeneidade real entre instituições (um achado em si), e não divergência entre avaliadores a ser resolvida |
| N | Nota Média Ponderada | `=L*E` |
| 21 | **TOTAIS** | `E21=SUM(E5:E20)` · `L21`/`M21` = médias das notas médias e das amplitudes |
| 22 | **Índice de Maturidade Multiavaliador (I_mat, %)** | `N22=SUM(N5:N20)/(5*E21)*100` |
| 25–30 | **Índice de Maturidade por Organização** *(novo na v1.0.2)* | `D27:D29` = índice ponderado de cada organização (Org. A/B/C), desconsiderando critérios em branco: `=SUMPRODUCT(F5:F20,$E$5:$E$20)/(5*SUMPRODUCT(--(F5:F20<>""),$E$5:$E$20))*100` · `E27:E29` = categoria de maturidade · `D30` = média entre organizações (apenas referência) |

### 4. `Control_Panel` (**"Painel_Dados_Reais"** na versão PT) — Painel de Controle com Dados Reais *(novo na v1.0.3)*

Um seletor de modo na célula **`B4`** (lista suspensa) define como os dados da aba `Avaliação_Independente` são lidos. Apenas o bloco correspondente ao modo selecionado exibe números; o outro mostra `—` e fica acinzentado por formatação condicional.

| Intervalo | Conteúdo |
|---|---|
| `B4` | **Modo de avaliação** — `Mesma Organização (Consenso)` ou `Organizações Diferentes (Comparação)` |
| `A6:C14` | **Bloco 1 — Consenso** (mesma organização, três avaliadores): índice geral `B7 = Avaliação_Independente!N22`, categoria e índice por prisma calculado a partir da coluna *Nota Média* (L), comparado à meta mínima desejada |
| `A16:D25` | **Bloco 2 — Comparação** (três organizações diferentes, um avaliador cada): índice geral e categoria das Org. A/B/C (`Avaliação_Independente!D27:D29`) e índice por prisma calculado a partir da coluna de nota de cada avaliador (F, H, J) |
| `H20:K25` | Dados do gráfico (automático — segue o modo em `B4`) |
| — | Gráfico de colunas nativo **Maturidade por Prisma (modo selecionado)** |

---

## 📐 Fórmula do Índice Geral de Maturidade

$$
I_{mat} = \frac{\sum_{i=1}^{16} s_i \cdot w_i}{\sum_{i=1}^{16} 5 \cdot w_i} \times 100\%
$$

onde `sᵢ ∈ {1,...,5}` é a nota atribuída ao critério *i* e `wᵢ` é o peso do critério, conforme a tabela de critérios abaixo.

### 🚦 Classificação de Maturidade

| Faixa | Categoria | Significado |
|---|---|---|
| 🔴 `< 40%` | **Vulnerável / Crítico** | Alta exposição à manipulação e falhas graves de processo/design |
| 🟠 `40% – < 60%` | **Reativo / Básico** | Cumprimento burocrático de política formal de TI, baixo engajamento real |
| 🟡 `60% – < 80%` | **Proativo / Gerenciado** | Monitoramento ativo via inteligência e interfaces centradas no usuário |
| 🟢 `≥ 80%` | **Resiliente / Otimizado** | Cultura de resiliência integrada, conformidade nativa, segurança *by design* |

---

## 📋 Os 16 Critérios de Avaliação

<details>
<summary><b>🧠 Prisma Psicológico</b> (clique para expandir)</summary>

| ID | Critério | Peso |
|---|---|:---:|
| `PS-01` | Controle de Amygdala Hijacking | 3 |
| `PS-02` | Atenuação de viés de automação/confirmação | 2 |
| `PS-03` | Autoeficácia e letramento digital | 2 |
| `PS-04` | Suscetibilidade a phishing | 3 |

</details>

<details>
<summary><b>🏢 Prisma Organizacional</b></summary>

| ID | Critério | Peso |
|---|---|:---:|
| `OR-01` | Paradoxo conhecimento–comportamento | 2 |
| `OR-02` | Efetividade/resiliência de CSA via CTI | 3 |
| `OR-03` | Processo de inteligência integrada | 2 |
| `OR-04` | Notificação ágil de incidentes | 2 |

</details>

<details>
<summary><b>🎨 Prisma de Design</b></summary>

| ID | Critério | Peso |
|---|---|:---:|
| `DS-01` | Uso do framework HC3 | 3 |
| `DS-02` | Carga cognitiva e fricção de autenticação | 2 |
| `DS-03` | *Security by Design* e controle humano | 2 |
| `DS-04` | Governança de BYOD e Shadow IT | 1 |

</details>

<details>
<summary><b>⚖️ Prisma de Governança e Conformidade</b></summary>

| ID | Critério | Peso |
|---|---|:---:|
| `GO-01` | Controles de governança NIST SP 800-53 (PM/AC/CA) | 3 |
| `GO-02` | Controles de detecção/resposta NIST SP 800-53 (AU/PT/IR/CP) | 3 |
| `GO-03` | Princípios de privacidade da LGPD | 2 |
| `GO-04` | Blindagem OSINT e mitigação de fraude | 1 |

</details>

---

## 🚀 Como Usar

Preencher a planilha é um processo simples, prático e totalmente automatizado. Toda a lógica de cálculo já está pronta em fórmulas — você só precisa inserir as notas da sua avaliação (as abas não são protegidas por senha; apenas não edite as células com fórmulas).

### Passo 1 — Acesse a aba de Avaliação

Abra `framework-triaxial-maturidade-ciberseguranca.xlsx` no Excel, LibreOffice Calc ou Google Sheets e navegue até a aba **`Avaliação`** (segunda aba). É nela que você realizará todo o preenchimento de dados.

> **Nota:** A primeira aba, **`Painel de Controle`**, é de **leitura exclusiva** e exibe os gráficos e resultados finais consolidados automaticamente.

### Passo 2 — Avalie os 16 Critérios (Coluna F)

Na aba `Avaliação` você verá 16 linhas de critérios técnicos divididas entre os quatro prismas (Psicológico, Organizacional, Design e Governança). Para cada critério, vá até a **Coluna F (Nota)** e insira uma nota inteira de **1 a 5**, de acordo com a maturidade atual da organização, sob os seguintes parâmetros:

| Nota | Nível | Descrição |
|:---:|---|---|
| **1** | Very Weak / Critical | O controle é inexistente ou há falhas graves de segurança. |
| **2** | Weak | O processo é reativo (ad hoc), feito apenas quando há incidentes e não é documentado. |
| **3** | Intermediate | O controle está parcialmente implementado, formalizado e monitorado de forma básica. |
| **4** | Good | O processo está totalmente implementado, integrado à rotina operacional e ativamente monitorado. |
| **5** | Leader / Resilient | O processo é otimizado continuamente com base em dados de ameaças (CTI), testado sob simulações e auditado de forma recorrente. |

> ⚠️ **Atenção:** A coluna F possui uma regra de Validação de Dados. A planilha rejeitará automaticamente qualquer valor que não seja um número inteiro entre 1 e 5, para evitar erros acidentais de preenchimento.

### Passo 3 — Não altere as Fórmulas (Colunas H, I e J)

À medida que você insere as notas na coluna F:

- A **Coluna H (Pontuação Ponderada)** calculará dinamicamente a multiplicação da sua nota pelo peso de criticidade do critério (Coluna G).
- A **Coluna J (Progresso)** mostrará o percentual de conformidade daquele critério individual.

Não edite estas colunas, para não romper os vínculos matemáticos.

### Passo 4 — Analise o Painel Executivo

Após preencher os 16 critérios da aba `Avaliação`, volte para a aba `Painel de Controle`. Ela calculará de forma imediata:

- O **Índice Geral de Maturidade ($I_{mat}$)** (células `A5:B6`).
- A **Categoria de Maturidade** (células `C5:D6`): classificação automática entre *Vulnerável / Crítico*, *Reativo / Básico*, *Proativo / Gerenciado* ou *Resiliente / Otimizado*.
- A **Tabela de Desempenho por Prisma**: exibe em qual dimensão a organização está mais distante da meta mínima recomendada (Psicológica, Organizacional, Design ou Governança).
- O **Gráfico de Barras**: atualizará as colunas de desempenho atual contra as metas mínimas estabelecidas, para facilitar a apresentação visual dos gargalos em relatórios ou reuniões.

Reaplique a avaliação periodicamente (ex.: semestral) para acompanhar a evolução do índice ao longo do tempo.

> ⚠️ Não edite as colunas `H`, `I` e `J` — elas contêm fórmulas calculadas automaticamente a partir da nota (`F`) e do peso (`G`).

### Passo 5 — (Opcional) Avaliação independente multiavaliador

Para reduzir o viés de um único avaliador, use a aba **`Avaliação_Independente`** (terceira aba). Cada um dos três avaliadores preenche **apenas as suas próprias colunas** — nota (`F`, `H` ou `J`, número inteiro de 1 a 5 ou em branco) e a evidência/justificativa correspondente (`G`, `I` ou `K`) — orientado pela pergunta da coluna `D`, **antes de comparar as respostas**. As colunas `L`–`N`, os totais (linhas 21–22) e a tabela por organização (linhas 25–30) são calculados automaticamente.

### Passo 6 — Analise o `Painel_Dados_Reais`

Na aba **`Painel_Dados_Reais`** (quarta aba), escolha o modo na célula **`B4`**:

- **`Mesma Organização (Consenso)`** — os três avaliadores avaliaram a mesma organização; o Bloco 1 mostra o índice de consenso (média das três notas) e o índice por prisma frente à meta mínima.
- **`Organizações Diferentes (Comparação)`** — cada avaliador avaliou uma organização diferente; o Bloco 2 mostra lado a lado o índice, a categoria e o índice por prisma das Org. A, B e C.

O gráfico **Maturidade por Prisma (modo selecionado)** acompanha automaticamente o modo escolhido.

---

## 🔬 Fundamentação Científica

O framework opera­cionaliza, entre outros, os seguintes modelos citados no artigo original:

- **Modelo de efetividade de CSA via CTI** (Silva et al., 2025) — base do critério `OR-02`, cruzando participação em treinamentos com dados reais de exposição de credenciais.
- **Framework HC3** (Cristiano & Spadafora, 2024) — base do critério `DS-01`, com as 8 etapas de design centrado no usuário para sistemas criptográficos.
- **17 fatores humanos em cibersegurança** (Rohan et al., 2021) — fundamentam os critérios do prisma Psicológico.
- **NIST SP 800-53 Rev. 5** e **LGPD (Lei nº 13.709/2018)** — fundamentam o quarto prisma de Governança.

## 🔬 Rigor Científico, Escopo e Trabalhos Futuros (v1.0.8)

Este framework foi projetado seguindo um processo metodológico rigoroso de síntese da literatura de fatores humanos em cibersegurança. Como um projeto científico de código aberto (Open Science) em sua versão inicial (v1.0.8), seu escopo de aplicação está delimitado pelos seguintes parâmetros acadêmicos, os quais já estão sendo endereçados em nosso roadmap de pesquisa:

1. **Validação e Calibração de Pesos**: A atribuição atual de pesos ($w_i$) reflete a síntese qualitativa e teórica do autor baseada na literatura revisada. Testes empíricos em larga escala e painéis de especialistas (Método Delphi) estão planejados para refinamento e calibração estatística desses coeficientes.
2. **Representatividade da Literatura**: A base conceitual do framework priorizou periódicos e conferências internacionais indexadas de alta relevância (predominantemente de escopo ocidental). Expansões futuras mapearão nuances culturais e comportamentais específicas de infraestruturas críticas do Sul Global.
3. **Análise de Causalidade**: O instrumento atual fornece um diagnóstico fotográfico (ponto no tempo) da maturidade. Estudos longitudinais futuros são necessários para estabelecer correlações causais de longo prazo entre a evolução do Índice Geral de Maturidade ($I_{mat}$) e a redução de incidentes reais.

## 🧪 Experimentos *(novo na v1.0.4; traduções para inglês e espanhol na v1.0.5)*

A pasta [`experimentos/privacidade-diferencial/`](experimentos/privacidade-diferencial/) reúne o código e os resultados brutos do artigo *"Privacidade diferencial na análise de risco cibernético individual: utilidade, vazamento e proteção por pessoa"* ([K. J. O. Santos](https://orcid.org/0009-0008-6594-376X), PPEE/UnB, 2026). Um gerador sintético de telemetria usuário-mês, organizado pelos prismas do framework (Psicológico, Organizacional, Design) e por um prisma Técnico/telemetria, é usado para avaliar modelos de risco treinados com privacidade diferencial (diffprivlib, DP-SGD), vazamento por inferência de pertencimento, minimização de dados e privacidade por pessoa. **Todos os dados são sintéticos**; todos os scripts usam sementes fixas. Veja o README da pasta para reproduzir.

Os experimentos estão disponíveis em três idiomas, com nomes de arquivos, identificadores, comentários, cabeçalhos dos CSVs e rótulos das figuras traduzidos; todas as versões produzem os mesmos números:

| Idioma | Pasta |
|---|---|
| Português (original) | [`experimentos/privacidade-diferencial/`](experimentos/privacidade-diferencial/) |
| English | [`experiments/differential-privacy/`](experiments/differential-privacy/) |
| Español | [`experimentos/privacidad-diferencial/`](experimentos/privacidad-diferencial/) |

### CAMoS 2027: privacidade por pessoa em dados longitudinais *(novo na v1.0.8)*

A subpasta `camos-2027/` reúne os experimentos acrescentados na versão do artigo submetida ao **CAMoS 2027**, *"Privado por Pessoa, não por Registro: DP-SGD no Nível do Usuário para Detecção de Risco de Ataques de Identidade"* ([K. J. O. Santos](https://orcid.org/0009-0008-6594-376X), D. A. da Silva e L. G. M. Florindo, PPEE/UnB, 2027). Eles reutilizam o gerador da pasta-pai em painéis sintéticos de 4.000 usuários × 12 meses, com 30 sementes, Wilcoxon pareado e correção de Holm, e mostram que um orçamento de privacidade declarado por registro pode esconder uma garantia muito mais fraca por pessoa: agregando os registros de cada pessoa, um ataque de pertencimento identifica 14,3% dos membros de uma floresta aleatória sem PD a 1% de falsos positivos; a perturbação da função objetivo retém 58% da AUC-PR sem PD com orçamento por pessoa ε_p = 8; e o DP-SGD no nível do usuário retém 78% com ε_p = 1 e 87% com ε_p = 8. A unidade de privacidade, o mecanismo e a contabilização do orçamento ao longo dos retreinamentos são, portanto, decisões de projeto a registrar no RIPD — insumo direto para o prisma de Governança do framework.

| Idioma | Pasta |
|---|---|
| Português | [`experimentos/privacidade-diferencial/camos-2027/`](experimentos/privacidade-diferencial/camos-2027/) |
| English | [`experiments/differential-privacy/camos-2027/`](experiments/differential-privacy/camos-2027/) |
| Español | [`experimentos/privacidad-diferencial/camos-2027/`](experimentos/privacidad-diferencial/camos-2027/) |

Árvore dos experimentos:

```text
experimentos/privacidade-diferencial/    # artigo anterior (2026): gerador, e1–e7, p1–p3
└── camos-2027/                          # artigo CAMoS 2027: R30, L1, L2, C1, S, A + estatística e figuras
experiments/differential-privacy/        # versão em inglês (mesma estrutura)
└── camos-2027/
experimentos/privacidad-diferencial/     # versão em espanhol (mesma estrutura)
└── camos-2027/
```

## 📌 Citação e Preservação de Longo Prazo

Este repositório é versionado e arquivado permanentemente no **[Zenodo](https://zenodo.org)** (gratuito, mantido pelo CERN), que gera um **DOI** estável para cada release — diferente de um link comum do GitHub, um DOI não pode ser movido, renomeado ou apagado, tornando-o a referência adequada para a seção de metodologia de um artigo.

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24976372.svg)](https://doi.org/10.5281/zenodo.24976372)

> **DOI:** [10.5281/zenodo.24976372](https://doi.org/10.5281/zenodo.24976372)

**BibTeX:**

```bibtex
@software{santos_triaxial_framework,
  author    = {Santos, Karol Jozef Oliveira},
  orcid     = {0009-0008-6594-376X},
  title     = {{Triaxial Cybersecurity Maturity Framework}},
  doi       = {10.5281/zenodo.24976372},
  url       = {https://doi.org/10.5281/zenodo.24976372}
}
```

---

<p align="center">
  <sub>Baseado em <a href="https://orcid.org/0009-0008-6594-376X">Santos, K. J. O.</a> — Programa de Pós-Graduação Profissional em Engenharia Elétrica (PPEE), Universidade de Brasília (UnB).</sub>
</p>
