"""Pytest fixtures — synthetic A/B test data mirroring Udacity schema."""

import pandas as pd
import pytest


@pytest.fixture
def sample_ab_data() -> pd.DataFrame:
    """Small synthetic frame with Udacity schema, including intentional
    data-quality issues (mismatches + duplicates) so cleanup is testable."""
    return pd.DataFrame(
        {
            "user_id": [1, 2, 3, 4, 5, 6, 7, 3, 8, 9],
            "timestamp": [
                "2017-01-21 10:00:00",  # user 1 — control, weekday, business hours
                "2017-01-22 14:00:00",  # user 2 — control, weekend
                "2017-01-23 09:00:00",  # user 3 — treatment (first exposure)
                "2017-01-24 11:00:00",  # user 4 — treatment
                "2017-01-25 22:00:00",  # user 5 — control, off-hours
                "2017-01-26 08:00:00",  # user 6 — treatment MISMATCH (group=treatment, old_page)
                "2017-01-27 13:00:00",  # user 7 — control MISMATCH (group=control, new_page)
                "2017-02-15 10:00:00",  # user 3 AGAIN — duplicate, should be deduped to first
                "2017-01-28 16:00:00",  # user 8 — control
                "2017-01-29 10:00:00",  # user 9 — treatment
            ],
            "group": [
                "control",
                "control",
                "treatment",
                "treatment",
                "control",
                "treatment",
                "control",
                "treatment",
                "control",
                "treatment",
            ],
            "landing_page": [
                "old_page",
                "old_page",
                "new_page",
                "new_page",
                "old_page",
                "old_page",
                "new_page",
                "new_page",
                "old_page",
                "new_page",
            ],
            "converted": [0, 1, 1, 0, 0, 1, 0, 0, 1, 1],
        }
    )
