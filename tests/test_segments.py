"""Tests for segmented uplift analysis (exploratory, Holm-corrected)."""

import pandas as pd
import pytest
from statsmodels.stats.multitest import multipletests

from src.segments import segmented_uplift


def _df_with_segments():
    """Toy frame where treatment wins on weekdays but loses on weekends."""
    rows = []
    # Weekday: control 5/50, treatment 15/50 → treatment +10pp
    for i in range(5):
        rows.append({"user_id": f"cw{i}", "group": "control", "converted": 1, "is_weekend": 0})
    for i in range(45):
        rows.append({"user_id": f"cw{i+100}", "group": "control", "converted": 0, "is_weekend": 0})
    for i in range(15):
        rows.append({"user_id": f"tw{i}", "group": "treatment", "converted": 1, "is_weekend": 0})
    for i in range(35):
        rows.append(
            {"user_id": f"tw{i+100}", "group": "treatment", "converted": 0, "is_weekend": 0}
        )
    # Weekend: control 5/50, treatment 2/50 → treatment -3pp
    for i in range(5):
        rows.append({"user_id": f"ce{i}", "group": "control", "converted": 1, "is_weekend": 1})
    for i in range(45):
        rows.append({"user_id": f"ce{i+100}", "group": "control", "converted": 0, "is_weekend": 1})
    for i in range(2):
        rows.append({"user_id": f"te{i}", "group": "treatment", "converted": 1, "is_weekend": 1})
    for i in range(48):
        rows.append(
            {"user_id": f"te{i+100}", "group": "treatment", "converted": 0, "is_weekend": 1}
        )
    return pd.DataFrame(rows)


def test_segmented_uplift_returns_per_segment_rows():
    df = _df_with_segments()
    seg = segmented_uplift(df, segment_col="is_weekend")
    assert len(seg) == 2  # one row per segment value
    assert set(seg["segment"]) == {0, 1}


def test_segmented_uplift_computes_lift_per_segment():
    df = _df_with_segments()
    seg = segmented_uplift(df, segment_col="is_weekend").set_index("segment")
    # Weekday (segment=0): 0.30 − 0.10 = +0.20
    assert seg.loc[0, "absolute_lift"] == pytest.approx(0.20, abs=1e-9)
    # Weekend (segment=1): 0.04 − 0.10 = -0.06
    assert seg.loc[1, "absolute_lift"] == pytest.approx(-0.06, abs=1e-9)


def test_segmented_uplift_includes_ci_columns():
    df = _df_with_segments()
    seg = segmented_uplift(df, segment_col="is_weekend")
    assert "ci_lower" in seg.columns
    assert "ci_upper" in seg.columns
    assert "p_value" in seg.columns


def test_segmented_uplift_exposes_raw_and_holm_adjusted_p():
    """Both the raw and Holm-adjusted p must be present, and the adjustment
    must match statsmodels' Holm step-down over the segment family."""
    df = _df_with_segments()
    seg = segmented_uplift(df, segment_col="is_weekend")
    assert "p_value_holm" in seg.columns
    expected = multipletests(seg["p_value"].to_numpy(), method="holm")[1]
    assert seg["p_value_holm"].to_numpy() == pytest.approx(expected, abs=1e-12)
    # Holm never lowers a p-value and never exceeds 1.
    assert (seg["p_value_holm"] >= seg["p_value"] - 1e-12).all()
    assert (seg["p_value_holm"] <= 1.0 + 1e-12).all()
    # With m=2 tests the smallest raw p is doubled (capped at 1).
    smallest = seg["p_value"].idxmin()
    assert seg.loc[smallest, "p_value_holm"] == pytest.approx(
        min(1.0, 2 * seg.loc[smallest, "p_value"]), abs=1e-12
    )


def test_segmented_uplift_holm_skips_nan_p_values():
    """A segment whose z-test degenerates (zero conversions in both arms →
    NaN p) must stay NaN and not poison the Holm family."""
    rows = []
    # Segment 0: normal — control 5/50 vs treatment 10/50.
    for i in range(5):
        rows.append({"user_id": f"c{i}", "group": "control", "converted": 1, "seg": 0})
    for i in range(45):
        rows.append({"user_id": f"c{i+100}", "group": "control", "converted": 0, "seg": 0})
    for i in range(10):
        rows.append({"user_id": f"t{i}", "group": "treatment", "converted": 1, "seg": 0})
    for i in range(40):
        rows.append({"user_id": f"t{i+100}", "group": "treatment", "converted": 0, "seg": 0})
    # Segment 1: degenerate — zero conversions in BOTH arms.
    for i in range(20):
        rows.append({"user_id": f"cz{i}", "group": "control", "converted": 0, "seg": 1})
        rows.append({"user_id": f"tz{i}", "group": "treatment", "converted": 0, "seg": 1})
    seg = segmented_uplift(pd.DataFrame(rows), segment_col="seg").set_index("segment")
    assert pd.isna(seg.loc[1, "p_value_holm"])
    # Family shrinks to the 1 valid test → adjusted == raw for segment 0.
    assert seg.loc[0, "p_value_holm"] == pytest.approx(seg.loc[0, "p_value"], abs=1e-12)


def test_segmented_uplift_empty_segment_handled():
    """If a segment value is absent for one arm, the function should skip it
    rather than crash."""
    df = pd.DataFrame(
        {
            "user_id": ["a", "b"],
            "group": ["control", "treatment"],
            "converted": [0, 1],
            "is_weekend": [0, 1],  # control only weekday, treatment only weekend
        }
    )
    seg = segmented_uplift(df, segment_col="is_weekend")
    # Both segments are missing one arm → no comparable rows
    assert len(seg) == 0
