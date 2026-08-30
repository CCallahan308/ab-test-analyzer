"""Pure statistical transforms for A/B test analysis.

No Streamlit, no I/O. Every function is a pure transformation of an
analyzed DataFrame → a dict of results. Fully unit-tested against
hand-computed / library-verified reference values.

Key methodology:
- Two-proportion z-test (standard for binary conversion A/B tests).
- Wald CI on the difference in proportions.
- Cohen's h as effect size (standard for proportions).
- power_vs_mde: power to detect the PRE-SPECIFIED minimum worthwhile effect
  (config.MIN_WORTHWHILE_EFFECT, 1pp absolute) at the achieved sample size.
  This is the power number decisions rest on.
- post_hoc_power: power at the observed effect size — a monotone transform
  of the p-value, reported for transparency only, never used for decisions.
- MDE: the smallest effect size this experiment could have detected at
  the chosen alpha + 80% power.
- SRM: chi-square goodness-of-fit against the expected 50/50 split.
"""

import math

import numpy as np
import pandas as pd
from scipy import stats as scipy_stats
from statsmodels.stats.power import NormalIndPower
from statsmodels.stats.proportion import (
    confint_proportions_2indep,
    proportion_effectsize,
    proportions_ztest,
)

from src.config import MIN_WORTHWHILE_EFFECT

CONTROL = "control"
TREATMENT = "treatment"
DEFAULT_POWER_TARGET = 0.80


def conversion_summary(df: pd.DataFrame) -> dict:
    """Headline conversion metrics: CR per arm + absolute/relative lift.

    Lift is treatment − control (positive = treatment is better).
    """
    control = df[df["group"] == CONTROL]
    treatment = df[df["group"] == TREATMENT]
    c_n, t_n = len(control), len(treatment)
    c_cr = control["converted"].mean() if c_n else 0.0
    t_cr = treatment["converted"].mean() if t_n else 0.0
    absolute_lift = t_cr - c_cr
    relative_lift = (absolute_lift / c_cr) if c_cr > 0 else float("nan")
    return {
        "control_cr": float(c_cr),
        "treatment_cr": float(t_cr),
        "control_n": int(c_n),
        "treatment_n": int(t_n),
        "control_conversions": int(control["converted"].sum()),
        "treatment_conversions": int(treatment["converted"].sum()),
        "absolute_lift": float(absolute_lift),
        "relative_lift": float(relative_lift),
    }


def statistical_results(df: pd.DataFrame, alpha: float = 0.05) -> dict:
    """The full statistical panel: z-test, CI, effect size, both powers, MDE.

    Two-sided throughout (more conservative; honest). All values returned
    are plain floats so they render cleanly in a dashboard. `power_vs_mde`
    is the decision-grade power (vs the pre-specified 1pp minimum worthwhile
    effect); `post_hoc_power` is observed-effect power, transparency only.
    """
    s = conversion_summary(df)
    count = np.array([s["treatment_conversions"], s["control_conversions"]])
    nobs = np.array([s["treatment_n"], s["control_n"]])

    # Two-proportion z-test (two-sided).
    z_stat, p_value = proportions_ztest(count, nobs)

    # Wald CI on the difference (treatment − control).
    try:
        ci_lo, ci_hi = confint_proportions_2indep(
            s["treatment_conversions"],
            s["treatment_n"],
            s["control_conversions"],
            s["control_n"],
            compare="diff",
            method="wald",
            alpha=alpha,
        )
    except Exception:
        # Fall back to manual Wald if the statsmodels version differs.
        # (Wald uses the UNpooled SE — each arm's variance at its own rate —
        # unlike the pooled SE used inside the z-test statistic.)
        unpooled_se = math.sqrt(
            s["treatment_cr"] * (1 - s["treatment_cr"]) / s["treatment_n"]
            + s["control_cr"] * (1 - s["control_cr"]) / s["control_n"]
        )
        z_crit = scipy_stats.norm.ppf(1 - alpha / 2)
        ci_lo = s["absolute_lift"] - z_crit * unpooled_se
        ci_hi = s["absolute_lift"] + z_crit * unpooled_se

    # Cohen's h (effect size for proportions).
    cohens_h = proportion_effectsize(s["treatment_cr"], s["control_cr"])

    # Post-hoc ("observed") power: probability of detecting the OBSERVED effect
    # at this n. A monotone transform of the p-value — kept for transparency,
    # but decisions must use power_vs_mde below.
    post_hoc_power = NormalIndPower().power(
        abs(cohens_h), nobs1=s["treatment_n"], alpha=alpha, ratio=s["control_n"] / s["treatment_n"]
    )

    # Power vs the pre-specified minimum worthwhile effect: could this
    # experiment, at its achieved n, detect a MIN_WORTHWHILE_EFFECT (1pp
    # absolute) lift over the observed control rate? High power here + a
    # non-significant p ⇒ a genuine, well-powered null.
    h_mwe = proportion_effectsize(
        min(1.0, s["control_cr"] + MIN_WORTHWHILE_EFFECT), s["control_cr"]
    )
    power_vs_mde = NormalIndPower().power(
        abs(h_mwe), nobs1=s["treatment_n"], alpha=alpha, ratio=s["control_n"] / s["treatment_n"]
    )

    # MDE: smallest Cohen's h detectable at 80% power with this n.
    mde_h = NormalIndPower().solve_power(
        effect_size=None,
        nobs1=s["treatment_n"],
        alpha=alpha,
        power=DEFAULT_POWER_TARGET,
        ratio=s["control_n"] / s["treatment_n"],
    )

    return {
        "control_cr": s["control_cr"],
        "treatment_cr": s["treatment_cr"],
        "control_n": s["control_n"],
        "treatment_n": s["treatment_n"],
        "absolute_lift": s["absolute_lift"],
        "relative_lift": s["relative_lift"],
        "z_stat": float(z_stat),
        "p_value": float(p_value),
        "ci_lower": float(ci_lo),
        "ci_upper": float(ci_hi),
        "cohens_h": float(cohens_h),
        "post_hoc_power": float(post_hoc_power),
        "power_vs_mde": float(power_vs_mde),
        "min_worthwhile_effect": float(MIN_WORTHWHILE_EFFECT),
        "mde": float(mde_h),
        "alpha": alpha,
    }


def srm_check(df: pd.DataFrame, expected_ratio: float = 0.5) -> dict:
    """Sample Ratio Mismatch check via chi-square goodness-of-fit.

    Tests whether the observed control/treatment split is consistent with
    the expected 50/50 allocation. If p < 0.001, the experiment likely had
    a logging / bot / redirect issue and results should NOT be trusted.

    (The 0.001 threshold is the industry-standard SRM cutoff — stricter
    than the usual 0.05 because SRM tests have huge power at scale.)
    """
    counts = df["group"].value_counts()
    control_n = int(counts.get(CONTROL, 0))
    treatment_n = int(counts.get(TREATMENT, 0))
    total = control_n + treatment_n
    if total == 0:
        return {"srm_p_value": 1.0, "has_srm": False, "control_n": 0, "treatment_n": 0}

    expected = np.array([expected_ratio, 1 - expected_ratio]) * total
    observed = np.array([control_n, treatment_n])
    chi2, p_value = scipy_stats.chisquare(observed, expected)

    return {
        "srm_p_value": float(p_value),
        "has_srm": bool(p_value < 0.001),
        "control_n": control_n,
        "treatment_n": treatment_n,
    }
