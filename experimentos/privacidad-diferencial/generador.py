"""Generador de datos sinteticos de telemetria de seguridad centrada en el individuo.

Cada registro representa un usuario-mes. Las variables se agrupan en los cuatro
prismas del modelo triaxial extendido (Tecnico/telemetria, Psicologico,
Organizacional, Diseno) y la etiqueta indica compromiso de cuenta en el periodo.

IMPORTANTE: los coeficientes siguientes son supuestos de simulacion, no estimaciones
empiricas. Sirven para ejercitar el pipeline de analisis; los efectos observados
en los modelos reflejan estos supuestos.
"""
import numpy as np
import pandas as pd

# limites publicos (a priori) de cada variable, usados en la normalizacion sin
# consultar los datos -- requisito para no filtrar privacidad en el preprocesamiento
LIMITES = {
    # prisma tecnico (telemetria)
    "T1_fallos_login": (0, 30),
    "T2_frac_login_fuera_horario": (0, 1),
    "T3_nuevos_dispositivos": (0, 10),
    "T4_viaje_imposible": (0, 1),
    "T5_mfa_activo": (0, 1),
    "T6_nivel_privilegio": (0, 2),
    # prisma psicologico
    "P1_tasa_fallo_simulacion_phishing": (0, 1),
    "P2_tiempo_clic_urgente_min": (0, 240),
    "P3_autoeficacia": (1, 5),
    # prisma organizacional
    "O1_dias_desde_capacitacion": (0, 730),
    "O2_credencial_expuesta_cti": (0, 1),
    "O3_politica_firmada": (0, 1),
    # prisma de diseno
    "D1_tickets_reset_contrasena": (0, 12),
    "D2_sso_adoptado": (0, 1),
    "D3_byod_no_gestionado": (0, 1),
    "D4_shadow_it": (0, 1),
}
RELEVANTES = list(LIMITES)
PRISMA = {c: {"T": "Tecnico", "P": "Psicologico", "O": "Organizacional", "D": "Diseno"}[c[0]] for c in RELEVANTES}


def generar(n, n_irrelevantes=0, seed=0):
    rng = np.random.default_rng(seed)
    df = pd.DataFrame(index=range(n))
    # --- prismas psicologico y organizacional (correlacionados) ---
    df["P3_autoeficacia"] = np.clip(rng.normal(3.2, 0.9, n), 1, 5)
    df["O1_dias_desde_capacitacion"] = np.clip(rng.exponential(200, n), 0, 730)
    base_phish = 0.32 - 0.05 * (df["P3_autoeficacia"] - 3.2) + 0.00015 * (df["O1_dias_desde_capacitacion"] - 200)
    df["P1_tasa_fallo_simulacion_phishing"] = np.clip(rng.beta(2, 6, n) + base_phish - 0.25, 0, 1)
    df["P2_tiempo_clic_urgente_min"] = np.clip(rng.lognormal(3.2, 0.9, n), 0, 240)
    df["O2_credencial_expuesta_cti"] = rng.binomial(1, 0.07, n)
    df["O3_politica_firmada"] = rng.binomial(1, 0.92, n)
    # --- prisma de diseno ---
    df["D2_sso_adoptado"] = rng.binomial(1, 0.6, n)
    df["D1_tickets_reset_contrasena"] = np.clip(rng.poisson(np.where(df["D2_sso_adoptado"] == 1, 0.6, 1.8)), 0, 12)
    df["D3_byod_no_gestionado"] = rng.binomial(1, 0.25, n)
    df["D4_shadow_it"] = rng.binomial(1, 0.18, n)
    # --- prisma tecnico ---
    df["T5_mfa_activo"] = rng.binomial(1, 0.7, n)
    df["T6_nivel_privilegio"] = rng.choice([0, 1, 2], n, p=[0.75, 0.2, 0.05])
    df["T1_fallos_login"] = np.clip(rng.poisson(1.5 + 0.8 * df["D1_tickets_reset_contrasena"]), 0, 30)
    df["T2_frac_login_fuera_horario"] = rng.beta(1.5, 10, n)
    df["T3_nuevos_dispositivos"] = np.clip(rng.poisson(0.4 + 0.8 * df["D3_byod_no_gestionado"]), 0, 10)
    df["T4_viaje_imposible"] = rng.binomial(1, 0.03, n)

    # --- modelo latente de la etiqueta (supuestos de simulacion) ---
    z = (
        -4.35
        + 2.2 * df["P1_tasa_fallo_simulacion_phishing"]
        - 0.006 * df["P2_tiempo_clic_urgente_min"]
        - 0.15 * (df["P3_autoeficacia"] - 3)
        + 0.0012 * df["O1_dias_desde_capacitacion"]
        + 1.3 * df["O2_credencial_expuesta_cti"]
        - 0.2 * df["O3_politica_firmada"]
        + 0.12 * df["D1_tickets_reset_contrasena"]
        - 0.3 * df["D2_sso_adoptado"]
        + 0.45 * df["D3_byod_no_gestionado"]
        + 0.35 * df["D4_shadow_it"]
        + 0.06 * df["T1_fallos_login"]
        + 2.0 * df["T2_frac_login_fuera_horario"]
        + 0.25 * df["T3_nuevos_dispositivos"]
        + 1.0 * df["T4_viaje_imposible"]
        - 0.9 * df["T5_mfa_activo"]
        + 0.35 * df["T6_nivel_privilegio"]
        # interacciones
        + 1.2 * df["O2_credencial_expuesta_cti"] * (1 - df["T5_mfa_activo"])
        + 1.5 * df["T4_viaje_imposible"] * (1 - df["T5_mfa_activo"])
    )
    p = 1 / (1 + np.exp(-z))
    y = rng.binomial(1, p)

    # --- variables irrelevantes (telemetria recolectada "por precaucion") ---
    for k in range(n_irrelevantes):
        df[f"X{k + 1:02d}_irrelevante"] = rng.uniform(0, 1, n)
    return df, y


def normalizar(df):
    """Escala min-max con limites publicos; las variables irrelevantes ya estan en [0,1]."""
    out = df.copy().astype(float)
    for c in out.columns:
        lo, hi = LIMITES.get(c, (0, 1))
        out[c] = np.clip((out[c] - lo) / (hi - lo), 0, 1)
    return out.to_numpy()
