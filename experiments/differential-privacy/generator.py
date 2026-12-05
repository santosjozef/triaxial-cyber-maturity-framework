"""Synthetic data generator for individual-centred security telemetry.

Each record represents one user-month. Variables are grouped into the four
prisms of the extended triaxial model (Technical/telemetry, Psychological,
Organizational, Design) and the label indicates account compromise in the period.

IMPORTANT: the coefficients below are simulation assumptions, not empirical
estimates. They serve to exercise the analysis pipeline; the effects observed
in the models reflect these assumptions.
"""
import numpy as np
import pandas as pd

# public (a priori) bounds of each variable, used for normalization without
# looking at the data -- required so that preprocessing does not leak privacy
BOUNDS = {
    # technical prism (telemetry)
    "T1_failed_logins": (0, 30),
    "T2_off_hours_login_frac": (0, 1),
    "T3_new_devices": (0, 10),
    "T4_impossible_travel": (0, 1),
    "T5_mfa_enabled": (0, 1),
    "T6_privilege_level": (0, 2),
    # psychological prism
    "P1_phishing_sim_failure_rate": (0, 1),
    "P2_urgent_click_time_min": (0, 240),
    "P3_self_efficacy": (1, 5),
    # organizational prism
    "O1_days_since_training": (0, 730),
    "O2_cti_exposed_credential": (0, 1),
    "O3_policy_signed": (0, 1),
    # design prism
    "D1_password_reset_tickets": (0, 12),
    "D2_sso_adopted": (0, 1),
    "D3_unmanaged_byod": (0, 1),
    "D4_shadow_it": (0, 1),
}
RELEVANT = list(BOUNDS)
PRISM = {c: {"T": "Technical", "P": "Psychological", "O": "Organizational", "D": "Design"}[c[0]] for c in RELEVANT}


def generate(n, n_irrelevant=0, seed=0):
    rng = np.random.default_rng(seed)
    df = pd.DataFrame(index=range(n))
    # --- psychological and organizational prisms (correlated) ---
    df["P3_self_efficacy"] = np.clip(rng.normal(3.2, 0.9, n), 1, 5)
    df["O1_days_since_training"] = np.clip(rng.exponential(200, n), 0, 730)
    base_phish = 0.32 - 0.05 * (df["P3_self_efficacy"] - 3.2) + 0.00015 * (df["O1_days_since_training"] - 200)
    df["P1_phishing_sim_failure_rate"] = np.clip(rng.beta(2, 6, n) + base_phish - 0.25, 0, 1)
    df["P2_urgent_click_time_min"] = np.clip(rng.lognormal(3.2, 0.9, n), 0, 240)
    df["O2_cti_exposed_credential"] = rng.binomial(1, 0.07, n)
    df["O3_policy_signed"] = rng.binomial(1, 0.92, n)
    # --- design prism ---
    df["D2_sso_adopted"] = rng.binomial(1, 0.6, n)
    df["D1_password_reset_tickets"] = np.clip(rng.poisson(np.where(df["D2_sso_adopted"] == 1, 0.6, 1.8)), 0, 12)
    df["D3_unmanaged_byod"] = rng.binomial(1, 0.25, n)
    df["D4_shadow_it"] = rng.binomial(1, 0.18, n)
    # --- technical prism ---
    df["T5_mfa_enabled"] = rng.binomial(1, 0.7, n)
    df["T6_privilege_level"] = rng.choice([0, 1, 2], n, p=[0.75, 0.2, 0.05])
    df["T1_failed_logins"] = np.clip(rng.poisson(1.5 + 0.8 * df["D1_password_reset_tickets"]), 0, 30)
    df["T2_off_hours_login_frac"] = rng.beta(1.5, 10, n)
    df["T3_new_devices"] = np.clip(rng.poisson(0.4 + 0.8 * df["D3_unmanaged_byod"]), 0, 10)
    df["T4_impossible_travel"] = rng.binomial(1, 0.03, n)

    # --- latent label model (simulation assumptions) ---
    z = (
        -4.35
        + 2.2 * df["P1_phishing_sim_failure_rate"]
        - 0.006 * df["P2_urgent_click_time_min"]
        - 0.15 * (df["P3_self_efficacy"] - 3)
        + 0.0012 * df["O1_days_since_training"]
        + 1.3 * df["O2_cti_exposed_credential"]
        - 0.2 * df["O3_policy_signed"]
        + 0.12 * df["D1_password_reset_tickets"]
        - 0.3 * df["D2_sso_adopted"]
        + 0.45 * df["D3_unmanaged_byod"]
        + 0.35 * df["D4_shadow_it"]
        + 0.06 * df["T1_failed_logins"]
        + 2.0 * df["T2_off_hours_login_frac"]
        + 0.25 * df["T3_new_devices"]
        + 1.0 * df["T4_impossible_travel"]
        - 0.9 * df["T5_mfa_enabled"]
        + 0.35 * df["T6_privilege_level"]
        # interactions
        + 1.2 * df["O2_cti_exposed_credential"] * (1 - df["T5_mfa_enabled"])
        + 1.5 * df["T4_impossible_travel"] * (1 - df["T5_mfa_enabled"])
    )
    p = 1 / (1 + np.exp(-z))
    y = rng.binomial(1, p)

    # --- irrelevant variables (telemetry collected "just in case") ---
    for k in range(n_irrelevant):
        df[f"X{k + 1:02d}_irrelevant"] = rng.uniform(0, 1, n)
    return df, y


def normalize(df):
    """Min-max scaling with public bounds; irrelevant variables are already in [0,1]."""
    out = df.copy().astype(float)
    for c in out.columns:
        lo, hi = BOUNDS.get(c, (0, 1))
        out[c] = np.clip((out[c] - lo) / (hi - lo), 0, 1)
    return out.to_numpy()
