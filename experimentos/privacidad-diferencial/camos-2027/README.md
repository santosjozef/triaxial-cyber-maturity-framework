# Experimentos CAMoS 2027: privacidad por persona en datos longitudinales de riesgo humano

🌐 **Idiomas:** [English](../../../experiments/differential-privacy/camos-2027/README.md) · [Português](../../privacidade-diferencial/camos-2027/README.md) · **Español**

Código y resultados brutos de los experimentos añadidos en la versión del artículo enviada al **CAMoS 2027**:
*Protecting the Person, not the Record: Differential Privacy for Longitudinal Human-Risk Analytics*
(«Proteger a la persona, no al registro: privacidad diferencial para la analítica longitudinal del riesgo humano»),
de [K. J. O. Santos](https://orcid.org/0009-0008-6594-376X), D. A. da Silva y L. G. M. Florindo (PPEE/UnB, 2027).
Todos los datos son **sintéticos**; no se utilizaron datos de personas reales.

Esta carpeta extiende el [experimento anterior](../README.md) y reutiliza el generador y las funciones de la carpeta padre
(`generador.py`, `experimento.py`, `experimento2.py`, `experimento3.py`); por eso está **dentro** de ella.

> Esta carpeta es la traducción al español de [`experimentos/privacidade-diferencial/camos-2027/`](../../privacidade-diferencial/camos-2027/).
> Se tradujeron los nombres de archivo, identificadores, comentarios, nombres de columna y etiquetas; la lógica numérica,
> las semillas y el consumo de números aleatorios no cambiaron, por lo que cada versión produce los mismos números.
> Los CSV de `resultados/` son los resultados originales con encabezados y etiquetas traducidos.

## Qué se mide

Cada empleado aporta un registro por mes, de modo que un presupuesto ε declarado **por registro** puede ocultar una garantía
mucho más débil **por persona** (ε_p = k · ε_r para k meses). En paneles sintéticos de 4.000 usuarios × 12 meses, con
30 semillas, Wilcoxon pareado y corrección de Holm:

- las divisiones de evaluación por registro inflan el desempeño de los bosques aleatorios que memorizan;
- agregando los registros de cada persona, un ataque de pertenencia identifica el 14,3% de los miembros de un bosque sin PD
  con un 1% de falsos positivos; un ataque calibrado por la dificultad encuentra una filtración pequeña en una RL con
  ε_r = 8 (ε_p = 96), pero ninguna con ε_p = 8;
- la perturbación de la función objetivo (λ por defecto) retiene el 58% del AUC-PR sin PD con ε_p = 8, y poco con ε_p ≤ 4;
- el DP-SGD **a nivel de usuario** (sortea y recorta personas enteras) retiene el 78% con ε_p = 1 y el 87% con ε_p = 8,
  superando todas las alternativas.

## Relación con el Framework Triaxial

El panel usa las mismas variables organizadas por los prismas **Psicológico**, **Organizacional** y **Diseño**, más el
prisma **Técnico/telemetría**. La conclusión — la unidad de privacidad, el mecanismo y la contabilidad del presupuesto a lo
largo de los reentrenamientos son decisiones de diseño que deben registrarse en la evaluación de impacto relativa a la
protección de datos (EIPD) — alimenta directamente el prisma de **Gobernanza** (LGPD).

## Entorno
Python 3.11+, con las dependencias de la carpeta padre:

```bash
pip install -r ../requirements.txt
```

Ejecute todos los comandos **dentro de esta carpeta** (`experimentos/privacidad-diferencial/camos-2027/`).

## Cómo reproducir (semillas fijas)
| Comando | Experimento | Salida en `resultados/` |
|---|---|---|
| `python experimento_camos.py R30` | 30 semillas: división, privacidad por persona, pertenencia por persona | `r30_division.csv`, `r30_persona.csv`, `r30_pertenencia.csv` |
| `python experimento_camos.py L1` | Sensibilidad de la perturbación de la función objetivo a la regularización (C = 0,03; 0,1; 0,3; 1) | `l1_lambda.csv` |
| `python experimento_camos.py L2` | DP-SGD por persona (a nivel de usuario y un mes por usuario), RL y MLP | `l2_dpsgd_persona.csv` |
| `python experimento_camos.py C1` | RL con DP-SGD en el escenario transversal | `c1_rl_dpsgd_transversal.csv` |
| `python experimento_camos.py S` | Sensibilidad del generador (ρ, desviación estándar del efecto aleatorio, intercepto) | `s_sensibilidad.csv` |
| `python experimento_camos.py A` | Ataque de pertenencia calibrado por la dificultad (4 modelos de referencia) | `a_calibrado.csv` |
| `python estadistica_camos.py` | Wilcoxon pareado + Holm (19 comparaciones; usa también `../resultados/e1_utilidad.csv` y `e7_dpsgd.csv`) | `pruebas_camos.csv` |
| `python figuras_camos.py` | Figuras 1 (arquitectura) y 2 (utilidad × ε_p) del artículo | `figuras/` |

Se pueden pasar varios experimentos a la vez (`python experimento_camos.py R30 L1 L2`).
La carpeta `figuras/` se genera y no se versiona.

## Siglas en los resultados
| Sigla | Significado |
|---|---|
| `RL`, `RL-SGD` | regresión logística (scikit-learn sin PD, diffprivlib con PD) / regresión logística entrenada por SGD |
| `RFc` | bosque aleatorio con capacidad controlada (50 árboles, profundidad 6) |
| `PFO` | perturbación de la función objetivo |
| `eps_persona` (ε_p), `eps_r` | presupuesto por persona / por registro |
| `k` | meses usados por persona (12, 3 o 1) |
| `sin PD` | sin privacidad diferencial |

## Correspondencia de nombres (portugués → español)

| Versión en portugués | Esta carpeta |
|---|---|
| `estatistica_camos.py` | `estadistica_camos.py` |
| `r30_divisao.csv`, `r30_pessoa.csv`, `r30_pertencimento.csv` | `r30_division.csv`, `r30_persona.csv`, `r30_pertenencia.csv` |
| `l2_dpsgd_pessoa.csv`, `s_sensibilidade.csv`, `testes_camos.csv` | `l2_dpsgd_persona.csv`, `s_sensibilidad.csv`, `pruebas_camos.csv` |
| columnas `alvo`, `vantagem`, `dp_a` / `dp_b` | `objetivo`, `ventaja`, `de_a` / `de_b` |
| `sem PD`, `um mês`, `DP-SGD por usuário`, `perda média` | `sin PD`, `un mes`, `DP-SGD por usuario`, `pérdida media` |
