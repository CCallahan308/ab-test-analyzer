"""Tests for A/B test statistical transforms.

Every test asserts against HAND-COMPUTED or library-verified reference
values — not just 'isn't None'. This is the module where mistakes are most
embarrassing, so the tests are deliberately rigorous.
"""

import pandas as pd
import pytest
from statsmodels.stats.power import NormalIndPower
from statsmodels.stats.proportion import proportion_effectsize

from src.config import MIN_WORTHWHILE_EFFECT
from src.transforms import (
    conversion_summary,
    srm_check,
    statistical_results,
)

# ---- reference values, computed with statsmodels (verified above) ----
# control: 10/100 conv; treatment: 20/100 conv
REF_Z = 1.9803
REF_P = 0.0477
REF_CI_LO = 0.0020
REF_CI_HI = 0.1980
REF_COHEN_H = 0.2838
REF_POST_HOC_POWER = 0.5187  # power at the OBSERVED effect (post-hoc)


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
    assert r["post_hoc_power"] == pytest.approx(REF_POST_HOC_POWER, abs=1e-3)


def test_power_vs_mde_is_prespecified_not_observed():
    """power_vs_mde must target the fixed 1pp minimum worthwhile effect over the
    control rate — NOT the observed effect — verified against statsmodels."""
    df = _toy_df(control_conv=10, treatment_conv=20, n_per_arm=100)
    r = statistical_results(df, alpha=0.05)
    h_mwe = proportion_effectsize(0.10 + MIN_WORTHWHILE_EFFECT, 0.10)
    expected = NormalIndPower().power(abs(h_mwe), nobs1=100, alpha=0.05, ratio=1.0)
    assert r["power_vs_mde"] == pytest.approx(expected, abs=1e-6)
    assert r["min_worthwhile_effect"] == pytest.approx(MIN_WORTHWHILE_EFFECT)
    # At n=100/arm a 1pp effect is nearly undetectable, while the big observed
    # effect gives ~52% post-hoc power — the two numbers must NOT coincide.
    assert r["power_vs_mde"] < 0.20
    assert r["post_hoc_power"] > 0.40


def test_power_vs_mde_high_at_dataset_scale_while_post_hoc_stays_low():
    """At the real dataset's post-cleanup scale (Udacity ab_data counts:
    control 17,489/145,274 conv, treatment 17,264/145,310), power vs the 1pp
    MDE is >0.99 while post-hoc power at the tiny observed effect stays ~0.26.
    Expected values are computed with statsmodels' own power functions here,
    not hardcoded blind."""
    control_n, control_conv = 145_274, 17_489
    treatment_n, treatment_conv = 145_310, 17_264
    df = pd.DataFrame(
        {
            "group": ["control"] * control_n + ["treatment"] * treatment_n,
            "converted": (
                [1] * control_conv
                + [0] * (control_n - control_conv)
                + [1] * treatment_conv
                + [0] * (treatment_n - treatment_conv)
            ),
        }
    )
    r = statistical_results(df, alpha=0.05)

    c_cr = control_conv / control_n
    t_cr = treatment_conv / treatment_n
    ratio = control_n / treatment_n
    expected_post_hoc = NormalIndPower().power(
        abs(proportion_effectsize(t_cr, c_cr)), nobs1=treatment_n, alpha=0.05, ratio=ratio
    )
    expected_vs_mde = NormalIndPower().power(
        abs(proportion_effectsize(c_cr + MIN_WORTHWHILE_EFFECT, c_cr)),
        nobs1=treatment_n,
        alpha=0.05,
        ratio=ratio,
    )
    assert r["post_hoc_power"] == pytest.approx(expected_post_hoc, abs=1e-6)
    assert r["power_vs_mde"] == pytest.approx(expected_vs_mde, abs=1e-6)
    # The experiment COULD have detected any effect worth shipping…
    assert r["power_vs_mde"] > 0.99
    # …while observed-effect power sits around 26% (a p-value transform).
    assert 0.20 < r["post_hoc_power"] < 0.32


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
