"""Load + clean the Udacity A/B test dataset. I/O + caching only —
statistical analysis lives in transforms.py.

Data source: raw GitHub CSV (no auth required), auto-fetched on first run
and disk-cached, so the deployed Streamlit app works without committing data.
Provenance: the raw bytes are SHA256-verified against EXPECTED_SHA256 when
that constant is set (see below), and every cleanup drop is counted and
returned alongside the frame so the app/README can report the full cost.
"""

import hashlib
import io
import urllib.request
from pathlib import Path

import pandas as pd
import streamlit as st

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"
LOCAL_CSV = DATA_DIR / "ab_data.csv"
UCI_URL = "https://raw.githubusercontent.com/30lm32/ml-ab-testing/master/ab_data.csv"
PROCESSED_PATH = Path(__file__).resolve().parent.parent / "data" / "processed" / "clean_ab.parquet"

# SHA256 of the canonical ab_data.csv raw bytes (computed over the verified
# download). Every read — fresh download or local cache — is verified against
# this digest and a mismatch raises, so a silently changed upstream file can
# never be analyzed.
EXPECTED_SHA256: str | None = "2be2d4441ccc51c329b305958d9fc0f9a8725a76b8affc269da29fae7eece3f5"


def _verify_sha256(blob: bytes) -> None:
    """Raise ValueError if EXPECTED_SHA256 is set and `blob` doesn't match."""
    if EXPECTED_SHA256 is None:
        return
    actual = hashlib.sha256(blob).hexdigest()
    if actual != EXPECTED_SHA256:
        raise ValueError(
            f"ab_data.csv SHA256 mismatch: expected {EXPECTED_SHA256}, got {actual}. "
            "The upstream file changed or the download was corrupted — do not analyze it."
        )


def clean_ab_data(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Normalize raw Udacity A/B rows and account for every dropped row.

    Cleanup steps (all defensible A/B test best-practice):
    - Parse timestamp as datetime; drop rows with unparseable/missing fields.
    - Drop group/landing_page mismatches (data pipeline bug — a user in
      'control' should see 'old_page', 'treatment' should see 'new_page').
    - Deduplicate user_id by keeping the FIRST exposure (a user can only
      be in one arm of an experiment). Stable sort so ties keep input order.

    Returns (clean_df, drops) where drops fully accounts for the cleanup:
    {start_rows, invalid_removed, mismatch_removed, duplicate_removed,
    final_rows}. On the canonical dataset: 294,478 start → 3,893 mismatches
    → 1 duplicate user → 290,584 final.
    """
    df = df.copy()
    start_rows = len(df)
    df.columns = [c.strip() for c in df.columns]
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    df = df.dropna(subset=["timestamp", "group", "converted"])
    invalid_removed = start_rows - len(df)

    # Drop mismatches: control must see old_page, treatment must see new_page.
    valid_assignment = ((df["group"] == "control") & (df["landing_page"] == "old_page")) | (
        (df["group"] == "treatment") & (df["landing_page"] == "new_page")
    )
    before_mismatch = len(df)
    df = df[valid_assignment]
    mismatch_removed = before_mismatch - len(df)

    # Deduplicate: keep first exposure per user_id (stable sort → deterministic
    # winner when two exposures share a timestamp).
    before_dedup = len(df)
    df = df.sort_values("timestamp", kind="stable").drop_duplicates("user_id", keep="first")
    duplicate_removed = before_dedup - len(df)

    df["converted"] = pd.to_numeric(df["converted"], errors="coerce").astype(int)
    df = df.reset_index(drop=True)
    drops = {
        "start_rows": start_rows,
        "invalid_removed": invalid_removed,
        "mismatch_removed": mismatch_removed,
        "duplicate_removed": duplicate_removed,
        "final_rows": len(df),
    }
    return df, drops


def derive_segments(df: pd.DataFrame) -> pd.DataFrame:
    """Derive two defensible segments from the exposure timestamp.

    The Udacity dataset doesn't ship with device/country/returning-status
    segments. Rather than fake those, we derive two real behavioral segments
    from when the user was exposed — both are actionable for marketing:

    - is_weekend: Saturday/Sunday vs weekday. Captures browsing-mode differences.
    - is_business_hours: 09:00–17:00 local vs off-hours. Captures at-work vs
      leisure browsing.

    This derivation is surfaced in the dashboard's data-quality callout, not
    hidden — an honest analyst move.
    """
    df = df.copy()
    dow = df["timestamp"].dt.dayofweek  # Mon=0 .. Sun=6
    df["is_weekend"] = (dow >= 5).astype(int)
    hour = df["timestamp"].dt.hour
    df["is_business_hours"] = ((hour >= 9) & (hour < 17)).astype(int)
    return df


def _read_raw() -> pd.DataFrame:
    """Read raw data: local CSV if present, else fetch from GitHub and disk-cache.

    Both paths hash the raw bytes through _verify_sha256; the download is
    cached byte-for-byte (write_bytes) so the local file keeps the same hash.
    """
    if LOCAL_CSV.exists():
        blob = LOCAL_CSV.read_bytes()
        _verify_sha256(blob)
        return pd.read_csv(io.BytesIO(blob))
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(UCI_URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=120) as r:
        blob = r.read()
    _verify_sha256(blob)
    df = pd.read_csv(io.BytesIO(blob))
    LOCAL_CSV.write_bytes(blob)
    return df


@st.cache_data(show_spinner="Loading A/B test data…")
def load_clean_data() -> tuple[pd.DataFrame, dict]:
    """Cached loader used by app.py.

    Returns (cleaned data WITH derived segments, drop-accounting dict from
    clean_ab_data).
    """
    df, drops = clean_ab_data(_read_raw())
    return derive_segments(df), drops


def persist_clean(df: pd.DataFrame) -> None:
    PROCESSED_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(PROCESSED_PATH, index=False)
