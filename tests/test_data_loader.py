"""Tests for the A/B test data loader — cleanup accounting, SHA256
verification, and derived segments."""

import hashlib

import pandas as pd
import pytest

from src import data_loader
from src.data_loader import clean_ab_data, derive_segments, load_clean_data


def test_clean_parses_timestamp(sample_ab_data):
    df, _ = clean_ab_data(sample_ab_data)
    assert pd.api.types.is_datetime64_any_dtype(df["timestamp"])


def test_clean_drops_mismatches(sample_ab_data):
    """Rows where group and landing_page disagree are data bugs — drop them."""
    df, _ = clean_ab_data(sample_ab_data)
    # Users 6 (treatment/old_page) and 7 (control/new_page) are mismatches → dropped
    remaining_users = set(df["user_id"])
    assert 6 not in remaining_users
    assert 7 not in remaining_users


def test_clean_dedupes_to_first_exposure(sample_ab_data):
    """Users exposed twice → keep first exposure only."""
    df, _ = clean_ab_data(sample_ab_data)
    # user_id 3 appears twice in fixture → deduped
    assert (df["user_id"] == 3).sum() == 1


def test_clean_returns_correct_row_count(sample_ab_data):
    """10 input rows: 2 mismatches dropped, 1 duplicate deduped → 7 unique valid."""
    df, _ = clean_ab_data(sample_ab_data)
    assert len(df) == 7


def test_clean_reports_full_drop_accounting(sample_ab_data):
    """Every dropped row must be accounted for in the drops dict."""
    df, drops = clean_ab_data(sample_ab_data)
    assert drops == {
        "start_rows": 10,
        "invalid_removed": 0,
        "mismatch_removed": 2,
        "duplicate_removed": 1,
        "final_rows": 7,
    }
    assert drops["final_rows"] == len(df)
    assert (
        drops["start_rows"]
        - drops["invalid_removed"]
        - drops["mismatch_removed"]
        - drops["duplicate_removed"]
        == drops["final_rows"]
    )


def test_clean_preserves_group_column_values(sample_ab_data):
    df, _ = clean_ab_data(sample_ab_data)
    assert set(df["group"]) <= {"control", "treatment"}
    assert df["converted"].isin([0, 1]).all()


def test_derive_segments_creates_two_new_columns(sample_ab_data):
    df, _ = clean_ab_data(sample_ab_data)
    seg = derive_segments(df)
    assert "is_weekend" in seg.columns
    assert "is_business_hours" in seg.columns


def test_derive_segments_weekend_correct(sample_ab_data):
    """User 2 exposed 2017-01-22 (Sunday) → weekend=True."""
    df, _ = clean_ab_data(sample_ab_data)
    seg = derive_segments(df)
    user2 = seg[seg["user_id"] == 2].iloc[0]
    assert user2["is_weekend"] is True or user2["is_weekend"] == 1


def test_derive_segments_business_hours_correct(sample_ab_data):
    """User 5 exposed 22:00 → off-hours; user 1 exposed 10:00 → business hours."""
    df, _ = clean_ab_data(sample_ab_data)
    seg = derive_segments(df)
    user1 = seg[seg["user_id"] == 1].iloc[0]
    user5 = seg[seg["user_id"] == 5].iloc[0]
    assert bool(user1["is_business_hours"]) is True
    assert bool(user5["is_business_hours"]) is False


def test_sha256_verification_noop_when_hash_unset(monkeypatch):
    """EXPECTED_SHA256=None (the shipped default) → verification is a no-op."""
    monkeypatch.setattr(data_loader, "EXPECTED_SHA256", None)
    data_loader._verify_sha256(b"any bytes at all")  # must not raise


def test_sha256_verification_raises_on_mismatch(monkeypatch):
    """Once the constant is filled in, a changed upstream file must raise."""
    monkeypatch.setattr(data_loader, "EXPECTED_SHA256", "0" * 64)
    with pytest.raises(ValueError, match="SHA256 mismatch"):
        data_loader._verify_sha256(b"not the canonical csv")


def test_sha256_verification_passes_on_match(monkeypatch):
    blob = b"user_id,timestamp,group,landing_page,converted\n"
    monkeypatch.setattr(data_loader, "EXPECTED_SHA256", hashlib.sha256(blob).hexdigest())
    data_loader._verify_sha256(blob)  # must not raise


@pytest.mark.network
def test_load_clean_data_runs_against_real_url():
    """Smoke test against the actual Udacity URL — verifies auto-fetch works
    and the canonical cleanup accounting (294,478 → 290,584) holds."""
    df, drops = load_clean_data.__wrapped__()  # bypass st.cache_data in test
    assert len(df) > 100_000, f"expected ~290k rows, got {len(df)}"
    assert set(df["group"]) <= {"control", "treatment"}
    assert {"is_weekend", "is_business_hours"} <= set(df.columns)
    assert drops["start_rows"] == 294_478
    assert drops["final_rows"] == 290_584 == len(df)
    removed = drops["invalid_removed"] + drops["mismatch_removed"] + drops["duplicate_removed"]
    assert removed == 294_478 - 290_584
