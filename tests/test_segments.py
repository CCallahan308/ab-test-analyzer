"""Tests for segmented uplift analysis."""

import pandas as pd
import pytest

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
