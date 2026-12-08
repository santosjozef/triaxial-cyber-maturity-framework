# Experimentos: privacidad diferencial en el análisis de riesgo cibernético individual

🌐 **Idiomas:** [English](../../experiments/differential-privacy/README.md) · [Português](../privacidade-diferencial/README.md) · **Español**

Código y resultados brutos del artículo *Privacidad diferencial en el análisis de riesgo cibernético individual:
utilidad, filtración y protección por persona* ([K. J. O. Santos](https://orcid.org/0009-0008-6594-376X), PPEE/UnB, 2026).
Todos los datos son **sintéticos**; no se utilizaron datos de personas reales. Los coeficientes del generador son supuestos de simulación.

> Esta carpeta es la traducción al español de [`experimentos/privacidade-diferencial/`](../privacidade-diferencial/)
> (el original, en portugués). Se tradujeron los nombres de archivo, identificadores, comentarios, nombres de columna y
> etiquetas; la lógica numérica, las semillas y el consumo de números aleatorios no cambiaron, por lo que cada script
> produce los mismos números que el original. Los CSV de `resultados/` son los resultados originales con encabezados y
> etiquetas traducidos.

## Relación con el Framework Triaxial

El generador (`generador.py`) produce telemetría sintética usuario-mes organizada por los prismas del modelo triaxial
de este repositorio — **Psicológico** (`P*`), **Organizacional** (`O*`) y **Diseño** (`D*`) — más un
prisma **Técnico/telemetría** (`T*`). Los experimentos evalúan cómo entrenar modelos de riesgo individual sobre
estas variables con garantías de privacidad diferencial, en línea con los principios de minimización y
protección de datos de la LGPD que fundamentan el prisma de Gobernanza del framework.

## Entorno
Python 3.11+:

```bash
pip install -r requirements.txt
```

Ejecute todos los comandos **dentro de esta carpeta** (`experimentos/privacidad-diferencial/`).

## Cómo reproducir (semillas fijas)
| Comando | Experimento | Salida en `resultados/` |
|---|---|---|
| `python experimento.py e1 e2 e3` | Utilidad × ε; pertenencia (N = 1.000); minimización | `e1_utilidad.csv`, `e2_pertenencia.csv`, `e3_minimizacion.csv` |
| `python experimento2.py e4 e6 e5` | Generador no lineal; umbral privado; pertenencia con modelos sombra (N hasta 20.000) | `e4_no_lineal.csv`, `e6_umbral_privado.csv`, `e5_pertenencia_escala.csv` |
| `python experimento3.py e1b p1 p2 p3` | Control de capacidad del bosque; panel de 4.000 usuarios × 12 meses: división agrupada, privacidad por persona, pertenencia por persona | `e1b_rf_control.csv`, `p1_division.csv`, `p2_persona.csv`, `p3_pertenencia_persona.csv` |
| `python experimento4.py e3b e7` | Variables irrelevantes correlacionadas/dispersas; red neuronal con DP-SGD (contador RDP, δ = 1e-5) | `e3b_minimizacion_var.csv`, `e7_dpsgd.csv` |
| `python estadistica.py` | Wilcoxon pareado por semilla + corrección de Holm | `pruebas_wilcoxon.csv` |
| `python figuras_final.py` / `figura_diapositiva.py` | Figuras del artículo (IEEE) y de la presentación | `figuras/ieee/`, `figuras/` |

`figuras.py` genera las figuras de las versiones anteriores del artículo, en `figuras/iniciales/`.
La carpeta `figuras/` se genera y no se versiona.

## Correspondencia de nombres (portugués → español)

| Original | Esta carpeta |
|---|---|
| `gerador.py`, `experimento*.py`, `estatistica.py` | `generador.py`, `experimento*.py`, `estadistica.py` |
| `figuras.py` / `figuras_en.py`, `figuras_final.py`, `figura_slide.py` | `figuras.py`, `figuras_final.py`, `figura_diapositiva.py` |
| `testes_wilcoxon.csv` | `pruebas_wilcoxon.csv` |
| `sem PD` | `sin PD` |
## Experimentos del CAMoS 2027

La subcarpeta [`camos-2027/`](camos-2027/) contiene los experimentos añadidos en la versión del artículo enviada al
CAMoS 2027 (30 semillas, DP-SGD a nivel de usuario, ataque de pertenencia calibrado). Reutiliza el generador y las
funciones de esta carpeta; consulte el [README de la subcarpeta](camos-2027/README.md).

