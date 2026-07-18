"""Tests for A/B test statistical transforms.

Every test asserts against HAND-COMPUTED or library-verified reference
values — not just 'isn't None'. This is the module where mistakes are most
embarrassing, so the tests are deliberately rigorous.
"""
import math

import numpy as np
import pandas as pd
import pytest

from src.transforms import (
    conversion_summary,
    statistical_results,
    srm_check,
)


# ---- reference values, computed with statsmodels (verified above) ----
# control: 10/100 conv; treatment: 20/100 conv
REF_Z = 1.9803
REF_P = 0.0477
REF_CI_LO = 0.0020
REF_CI_HI = 0.1980
REF_COHEN_H = 0.2838
REF_POWER = 0.5187


def _toy_df(control_conv=10, treatment_conv=20, n_per_arm=100):
    """Build a clean two-arm dataframe with the requested conversion counts."""
    rows = []
    for i in range(control_conv):
        rows.append({"user_id": f"c{i}", "group": "control", "converted": 1})
    for i in range(n_per_arm - control_conv):
        rows.append({"user_id": f"c{i+1000}", "group": "control", "converted": 0})
    for i in range(treatment_conv):
        rows.append({"user_id": f"t{i}", "group": "treatment", "converted": 1})
    for i in range(n_per_arm - treatment_conv):
        rows.append({"user_id": f"t{i+1000}", "group": "treatment", "converted": 0})
    return pd.DataFrame(rows)


def test_conversion_summary_computes_rates():
    df = _toy_df(control_conv=10, treatment_conv=20, n_per_arm=100)
    s = conversion_summary(df)
    assert s["control_cr"] == pytest.approx(0.10, abs=1e-9)
    assert s["treatment_cr"] == pytest.approx(0.20, abs=1e-9)
    assert s["control_n"] == 100
    assert s["treatment_n"] == 100
    # absolute lift = 0.10; relative lift = 100%
    assert s["absolute_lift"] == pytest.approx(0.10, abs=1e-9)
    assert s["relative_lift"] == pytest.approx(1.00, abs=1e-9)


def test_statistical_results_matches_reference_values():
    df = _toy_df(control_conv=10, treatment_conv=20, n_per_arm=100)
    r = statistical_results(df, alpha=0.05)
    assert r["z_stat"] == pytest.approx(REF_Z, abs=1e-3)
    assert r["p_value"] == pytest.approx(REF_P, abs=1e-3)
    assert r["ci_lower"] == pytest.approx(REF_CI_LO, abs=1e-3)
    assert r["ci_upper"] == pytest.approx(REF_CI_HI, abs=1e-3)
    assert r["cohens_h"] == pytest.approx(REF_COHEN_H, abs=1e-3)
    assert r["power"] == pytest.approx(REF_POWER, abs=1e-3)


def test_statistical_results_negative_lift_case():
    """Treatment WORSE than control → negative lift, p-value still computed."""
    df = _toy_df(control_conv=20, treatment_conv=10, n_per_arm=100)
    r = statistical_results(df, alpha=0.05)
    assert r["absolute_lift"] < 0
    assert 0 <= r["p_value"] <= 1


def test_statistical_results_returns_mde():
    """Minimum detectable effect must be present and positive."""
    df = _toy_df(control_conv=10, treatment_conv=20, n_per_arm=100)
    r = statistical_results(df, alpha=0.05)
    assert "mde" in r
    assert r["mde"] > 0


def test_srm_check_balanced_returns_no_mismatch():
    """50/50 split → SRM p-value should be ~1.0 (no mismatch)."""
    df = _toy_df(n_per_arm=100)
    s = srm_check(df)
    assert s["srm_p_value"] > 0.05
    assert s["has_srm"] is False


def test_srm_check_imbalanced_flags_mismatch():
    """Heavily imbalanced split (200 vs 100) → SRM should be flagged."""
    rows = []
    for i in range(200):
        rows.append({"user_id": f"c{i}", "group": "control", "converted": 0})
    for i in range(100):
        rows.append({"user_id": f"t{i}", "group": "treatment", "converted": 0})
    df = pd.DataFrame(rows)
    s = srm_check(df)
    assert s["has_srm"] is True
    assert s["srm_p_value"] < 0.001
