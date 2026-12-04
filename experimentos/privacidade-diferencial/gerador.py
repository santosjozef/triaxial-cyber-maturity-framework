"""Gerador de dados sinteticos de telemetria de seguranca centrada no individuo.

Cada registro representa um usuario-mes. As variaveis sao agrupadas nos quatro
prismas do modelo triaxial estendido (Tecnico/telemetria, Psicologico,
Organizacional, Design) e o rotulo indica comprometimento de conta no periodo.

IMPORTANTE: os coeficientes abaixo sao premissas de simulacao, nao estimativas
empiricas. Servem para exercitar o pipeline de analise; os efeitos observados
nos modelos refletem estas premissas.
"""
import numpy as np
import pandas as pd

# limites publicos (a priori) de cada variavel, usados na normalizacao sem
# consultar os dados -- requisito para nao vazar privacidade no pre-processamento
LIMITES = {
    # prisma tecnico (telemetria)
    "T1_falhas_login": (0, 30),
    "T2_frac_login_fora_horario": (0, 1),
    "T3_novos_dispositivos": (0, 10),
    "T4_viagem_impossivel": (0, 1),
    "T5_mfa_ativo": (0, 1),
    "T6_nivel_privilegio": (0, 2),
    # prisma psicologico
    "P1_taxa_falha_simulacao_phishing": (0, 1),
    "P2_tempo_clique_urgente_min": (0, 240),
    "P3_autoeficacia": (1, 5),
    # prisma organizacional
    "O1_dias_desde_treinamento": (0, 730),
    "O2_credencial_exposta_cti": (0, 1),
    "O3_politica_assinada": (0, 1),
    # prisma de design
    "D1_chamados_reset_senha": (0, 12),
    "D2_sso_adotado": (0, 1),
    "D3_byod_nao_gerenciado": (0, 1),
    "D4_shadow_it": (0, 1),
}
RELEVANTES = list(LIMITES)
PRISMA = {c: {"T": "Tecnico", "P": "Psicologico", "O": "Organizacional", "D": "Design"}[c[0]] for c in RELEVANTES}


def gerar(n, n_irrelevantes=0, seed=0):
    rng = np.random.default_rng(seed)
    df = pd.DataFrame(index=range(n))
    # --- prisma psicologico e organizacional (correlacionados) ---
    df["P3_autoeficacia"] = np.clip(rng.normal(3.2, 0.9, n), 1, 5)
    df["O1_dias_desde_treinamento"] = np.clip(rng.exponential(200, n), 0, 730)
    base_phish = 0.32 - 0.05 * (df["P3_autoeficacia"] - 3.2) + 0.00015 * (df["O1_dias_desde_treinamento"] - 200)
    df["P1_taxa_falha_simulacao_phishing"] = np.clip(rng.beta(2, 6, n) + base_phish - 0.25, 0, 1)
    df["P2_tempo_clique_urgente_min"] = np.clip(rng.lognormal(3.2, 0.9, n), 0, 240)
    df["O2_credencial_exposta_cti"] = rng.binomial(1, 0.07, n)
    df["O3_politica_assinada"] = rng.binomial(1, 0.92, n)
    # --- prisma de design ---
    df["D2_sso_adotado"] = rng.binomial(1, 0.6, n)
    df["D1_chamados_reset_senha"] = np.clip(rng.poisson(np.where(df["D2_sso_adotado"] == 1, 0.6, 1.8)), 0, 12)
    df["D3_byod_nao_gerenciado"] = rng.binomial(1, 0.25, n)
    df["D4_shadow_it"] = rng.binomial(1, 0.18, n)
    # --- prisma tecnico ---
    df["T5_mfa_ativo"] = rng.binomial(1, 0.7, n)
    df["T6_nivel_privilegio"] = rng.choice([0, 1, 2], n, p=[0.75, 0.2, 0.05])
    df["T1_falhas_login"] = np.clip(rng.poisson(1.5 + 0.8 * df["D1_chamados_reset_senha"]), 0, 30)
    df["T2_frac_login_fora_horario"] = rng.beta(1.5, 10, n)
    df["T3_novos_dispositivos"] = np.clip(rng.poisson(0.4 + 0.8 * df["D3_byod_nao_gerenciado"]), 0, 10)
    df["T4_viagem_impossivel"] = rng.binomial(1, 0.03, n)

    # --- modelo latente do rotulo (premissas de simulacao) ---
    z = (
        -4.35
        + 2.2 * df["P1_taxa_falha_simulacao_phishing"]
        - 0.006 * df["P2_tempo_clique_urgente_min"]
        - 0.15 * (df["P3_autoeficacia"] - 3)
        + 0.0012 * df["O1_dias_desde_treinamento"]
        + 1.3 * df["O2_credencial_exposta_cti"]
        - 0.2 * df["O3_politica_assinada"]
        + 0.12 * df["D1_chamados_reset_senha"]
        - 0.3 * df["D2_sso_adotado"]
        + 0.45 * df["D3_byod_nao_gerenciado"]
        + 0.35 * df["D4_shadow_it"]
        + 0.06 * df["T1_falhas_login"]
        + 2.0 * df["T2_frac_login_fora_horario"]
        + 0.25 * df["T3_novos_dispositivos"]
        + 1.0 * df["T4_viagem_impossivel"]
        - 0.9 * df["T5_mfa_ativo"]
        + 0.35 * df["T6_nivel_privilegio"]
        # interacoes
        + 1.2 * df["O2_credencial_exposta_cti"] * (1 - df["T5_mfa_ativo"])
        + 1.5 * df["T4_viagem_impossivel"] * (1 - df["T5_mfa_ativo"])
    )
    p = 1 / (1 + np.exp(-z))
    y = rng.binomial(1, p)

    # --- variaveis irrelevantes (telemetria coletada "por precaucao") ---
    for k in range(n_irrelevantes):
        df[f"X{k + 1:02d}_irrelevante"] = rng.uniform(0, 1, n)
    return df, y


def normalizar(df):
    """Escala min-max com limites publicos; variaveis irrelevantes ja estao em [0,1]."""
    out = df.copy().astype(float)
    for c in out.columns:
        lo, hi = LIMITES.get(c, (0, 1))
        out[c] = np.clip((out[c] - lo) / (hi - lo), 0, 1)
    return out.to_numpy()
