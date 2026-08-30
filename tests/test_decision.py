"""Tests for the decision recommendation engine.

Each test crafts a synthetic stats dict matching one of the 7 outcome
archetypes and verifies the engine returns the right recommendation.
`power_vs_mde` is power against the PRE-SPECIFIED minimum worthwhile effect
(1pp by default) — never post-hoc observed power.
"""

from src.decision import recommend_decision


def test_ship_it_when_significant_positive_powered_and_above_threshold():
    """p<α, CI lower>0, lift≥1pp threshold, power_vs_mde≥0.8 → SHIP."""
    out = recommend_decision(
        p_value=0.01, absolute_lift=0.05, power_vs_mde=0.92, ci_lower=0.02, alpha=0.05
    )
    assert out["archetype"] == "ship"
    assert "ship" in out["recommendation"].lower()


def test_below_practical_threshold_win_is_not_shipped():
    """A statistically solid win BELOW the 1pp practical threshold must NOT be
    auto-shipped — it maps to the below_practical archetype."""
    out = recommend_decision(
        p_value=0.001, absolute_lift=0.004, power_vs_mde=0.99, ci_lower=0.002, alpha=0.05
    )
    assert out["archetype"] == "below_practical"
    assert out["archetype"] != "ship"
    assert (
        "practical" in out["recommendation"].lower() or "threshold" in out["recommendation"].lower()
    )
    assert "worthwhile" in out["reasoning"].lower() or "threshold" in out["reasoning"].lower()


def test_below_practical_respects_custom_threshold():
    """Same inputs, lower threshold → the 0.4pp win becomes shippable."""
    out = recommend_decision(
        p_value=0.001,
        absolute_lift=0.004,
        power_vs_mde=0.99,
        ci_lower=0.002,
        alpha=0.05,
        min_worthwhile_effect=0.002,
    )
    assert out["archetype"] == "ship"


def test_promising_when_significant_positive_but_underpowered_vs_mde():
    """p<α, lift>0 above threshold, but power_vs_mde<0.8 → PROMISING."""
    out = recommend_decision(
        p_value=0.04, absolute_lift=0.02, power_vs_mde=0.45, ci_lower=0.001, alpha=0.05
    )
    assert out["archetype"] == "promising"
    assert (
        "more data" in out["recommendation"].lower() or "collect" in out["recommendation"].lower()
    )


def test_promising_when_significant_positive_but_ci_touches_zero():
    """Edge case: p<α with lift>0 but a CI lower bound at/below zero (pooled vs
    unpooled SE disagreement) → PROMISING, never ship."""
    out = recommend_decision(
        p_value=0.049, absolute_lift=0.02, power_vs_mde=0.95, ci_lower=-0.0001, alpha=0.05
    )
    assert out["archetype"] == "promising"


def test_null_result_when_not_significant_and_well_powered_vs_mde():
    """p≥α, power_vs_mde≥0.8 → NULL (no detectable difference)."""
    out = recommend_decision(
        p_value=0.40, absolute_lift=0.001, power_vs_mde=0.85, ci_lower=-0.003, alpha=0.05
    )
    assert out["archetype"] == "null"
    assert (
        "no detectable" in out["recommendation"].lower()
        or "iterate" in out["recommendation"].lower()
        or "no difference" in out["recommendation"].lower()
    )


def test_null_reachable_at_udacity_scale_readout():
    """The dataset's actual readout — p=0.19, tiny negative lift, >99% power vs
    the 1pp MDE — must land on the well-powered NULL archetype (with post-hoc
    power this archetype was unreachable)."""
    out = recommend_decision(
        p_value=0.19, absolute_lift=-0.0016, power_vs_mde=0.999, ci_lower=-0.0039, alpha=0.05
    )
    assert out["archetype"] == "null"


def test_inconclusive_when_not_significant_and_underpowered_vs_mde():
    """p≥α, power_vs_mde<0.8 → INCONCLUSIVE (couldn't tell either way)."""
    out = recommend_decision(
        p_value=0.30, absolute_lift=0.005, power_vs_mde=0.35, ci_lower=-0.004, alpha=0.05
    )
    assert out["archetype"] == "inconclusive"
    assert (
        "rerun" in out["recommendation"].lower()
        or "more traffic" in out["recommendation"].lower()
        or "inconclusive" in out["recommendation"].lower()
    )


def test_dont_ship_when_significant_negative():
    """p<α, lift<0 → DON'T SHIP (variant is worse)."""
    out = recommend_decision(
        p_value=0.005, absolute_lift=-0.04, power_vs_mde=0.88, ci_lower=-0.06, alpha=0.05
    )
    assert out["archetype"] == "dont_ship"
    assert (
        "kill" in out["recommendation"].lower()
        or "don't ship" in out["recommendation"].lower()
        or "worse" in out["recommendation"].lower()
    )


def test_recommendation_includes_archetype_and_reasoning():
    out = recommend_decision(
        p_value=0.01, absolute_lift=0.05, power_vs_mde=0.92, ci_lower=0.02, alpha=0.05
    )
    assert "archetype" in out
    assert "recommendation" in out
    assert "reasoning" in out
    assert isinstance(out["reasoning"], str) and len(out["reasoning"]) > 10


def test_srm_flag_overrides_everything():
    """If SRM is detected, the decision is always 'investigate' regardless
    of the stats — you can't trust numbers from a broken experiment."""
    out = recommend_decision(
        p_value=0.01,
        absolute_lift=0.05,
        power_vs_mde=0.92,
        ci_lower=0.02,
        alpha=0.05,
        has_srm=True,
    )
    assert out["archetype"] == "srm"
    assert (
        "trust" in out["recommendation"].lower()
        or "investigate" in out["recommendation"].lower()
        or "broken" in out["recommendation"].lower()
    )
