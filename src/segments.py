"""Segmented uplift analysis — does the treatment effect vary by segment?

Pure function: takes the cleaned A/B frame + a segment column, returns a
DataFrame with per-segment conversion rates, lift, CI, and p-value. Used by
the 'did it work for whom?' dashboard section.
"""

import numpy as np
import pandas as pd
from statsmodels.stats.proportion import confint_proportions_2indep, proportions_ztest

from src.transforms import CONTROL, TREATMENT


def _segment_stats(sub: pd.DataFrame, alpha: float = 0.05) -> dict | None:
    """Compute lift + CI + p for one segment. Returns None if either arm
    is missing (can't compare)."""
    control = sub[sub["group"] == CONTROL]
    treatment = sub[sub["group"] == TREATMENT]
    if len(control) == 0 or len(treatment) == 0:
        return None

    c_cr = control["converted"].mean()
    t_cr = treatment["converted"].mean()
    c_conv = int(control["converted"].sum())
    t_conv = int(treatment["converted"].sum())

    count = np.array([t_conv, c_conv])
    nobs = np.array([len(treatment), len(control)])
    try:
        _, p_value = proportions_ztest(count, nobs)
        ci_lo, ci_hi = confint_proportions_2indep(
            t_conv,
            len(treatment),
            c_conv,
            len(control),
            compare="diff",
            method="wald",
            alpha=alpha,
        )
    except Exception:
        p_value = float("nan")
        ci_lo = ci_hi = float("nan")

    return {
        "control_cr": float(c_cr),
        "treatment_cr": float(t_cr),
        "absolute_lift": float(t_cr - c_cr),
        "relative_lift": float((t_cr - c_cr) / c_cr) if c_cr > 0 else float("nan"),
        "p_value": float(p_value),
        "ci_lower": float(ci_lo),
        "ci_upper": float(ci_hi),
        "control_n": len(control),
        "treatment_n": len(treatment),
    }


def segmented_uplift(df: pd.DataFrame, segment_col: str, alpha: float = 0.05) -> pd.DataFrame:
    """Compute per-segment uplift. Skips segments missing an arm.

    Returns DataFrame[segment, control_cr, treatment_cr, absolute_lift,
    relative_lift, p_value, ci_lower, ci_upper, control_n, treatment_n].
    """
    rows = []
    for seg_val, sub in df.groupby(segment_col):
        stats = _segment_stats(sub, alpha=alpha)
        if stats is None:
            continue
        stats["segment"] = seg_val
        rows.append(stats)
    if not rows:
        return pd.DataFrame(
            columns=[
                "segment",
                "control_cr",
                "treatment_cr",
                "absolute_lift",
                "relative_lift",
                "p_value",
                "ci_lower",
                "ci_upper",
                "control_n",
                "treatment_n",
            ]
        )
    return pd.DataFrame(rows)[
        [
            "segment",
            "control_cr",
            "treatment_cr",
            "absolute_lift",
            "relative_lift",
            "p_value",
            "ci_lower",
            "ci_upper",
            "control_n",
            "treatment_n",
        ]
    ]
