"""Load + clean the Udacity A/B test dataset. I/O + caching only —
statistical analysis lives in transforms.py.

Data source: raw GitHub CSV (no auth required), auto-fetched on first run
and disk-cached, so the deployed Streamlit app works without committing data.
"""
import io
import urllib.request
from pathlib import Path

import pandas as pd
import streamlit as st

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"
LOCAL_CSV = DATA_DIR / "ab_data.csv"
UCI_URL = "https://raw.githubusercontent.com/30lm32/ml-ab-testing/master/ab_data.csv"
PROCESSED_PATH = Path(__file__).resolve().parent.parent / "data" / "processed" / "clean_ab.parquet"


def clean_ab_data(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize raw Udacity A/B rows.

    Cleanup steps (all defensible A/B test best-practice):
    - Parse timestamp as datetime.
    - Drop group/landing_page mismatches (data pipeline bug — a user in
      'control' should see 'old_page', 'treatment' should see 'new_page').
    - Deduplicate user_id by keeping the FIRST exposure (a user can only
      be in one arm of an experiment).
    """
    df = df.copy()
    df.columns = [c.strip() for c in df.columns]
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    df = df.dropna(subset=["timestamp", "group", "converted"])

    # Drop mismatches: control must see old_page, treatment must see new_page.
    valid_assignment = (
        ((df["group"] == "control") & (df["landing_page"] == "old_page"))
        | ((df["group"] == "treatment") & (df["landing_page"] == "new_page"))
    )
    df = df[valid_assignment]

    # Deduplicate: keep first exposure per user_id.
    df = df.sort_values("timestamp").drop_duplicates("user_id", keep="first")

    df["converted"] = pd.to_numeric(df["converted"], errors="coerce").astype(int)
    return df.reset_index(drop=True)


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
    """Read raw data: local CSV if present, else fetch from GitHub and disk-cache."""
    if LOCAL_CSV.exists():
        return pd.read_csv(LOCAL_CSV)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(UCI_URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=120) as r:
        blob = r.read()
    df = pd.read_csv(io.BytesIO(blob))
    df.to_csv(LOCAL_CSV, index=False)
    return df


@st.cache_data(show_spinner="Loading A/B test data…")
def load_clean_data() -> pd.DataFrame:
    """Cached loader used by app.py — returns cleaned data WITH derived segments."""
    df = clean_ab_data(_read_raw())
    return derive_segments(df)


def persist_clean(df: pd.DataFrame) -> None:
    PROCESSED_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(PROCESSED_PATH, index=False)
