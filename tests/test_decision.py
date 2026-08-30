"""Tests for the decision recommendation engine.

Each test crafts a synthetic stats dict matching one of the 5 outcome
archetypes and verifies the engine returns the right recommendation.
"""

from src.decision import recommend_decision


def test_ship_it_when_significant_positive_and_well_powered():
    """p<α, lift>0, power≥0.8 → SHIP."""
    out = recommend_decision(p_value=0.01, absolute_lift=0.05, power=0.92, alpha=0.05)
    assert out["archetype"] == "ship"
    assert "ship" in out["recommendation"].lower()


def test_promising_but_underpowered_when_significant_positive_but_low_power():
    """p<α, lift>0, power<0.8 → PROMISING (collect more data)."""
    out = recommend_decision(p_value=0.04, absolute_lift=0.02, power=0.45, alpha=0.05)
    assert out["archetype"] == "promising"
    assert (
        "more data" in out["recommendation"].lower() or "collect" in out["recommendation"].lower()
    )


def test_null_result_when_not_significant_and_well_powered():
    """p≥α, power≥0.8 → NULL (no detectable difference)."""
    out = recommend_decision(p_value=0.40, absolute_lift=0.001, power=0.85, alpha=0.05)
    assert out["archetype"] == "null"
    assert (
        "no detectable" in out["recommendation"].lower()
        or "iterate" in out["recommendation"].lower()
        or "no difference" in out["recommendation"].lower()
    )


def test_inconclusive_when_not_significant_and_low_power():
    """p≥α, power<0.8 → INCONCLUSIVE (couldn't tell either way)."""
    out = recommend_decision(p_value=0.30, absolute_lift=0.005, power=0.35, alpha=0.05)
    assert out["archetype"] == "inconclusive"
    assert (
        "rerun" in out["recommendation"].lower()
        or "more traffic" in out["recommendation"].lower()
        or "inconclusive" in out["recommendation"].lower()
    )


def test_dont_ship_when_significant_negative():
    """p<α, lift<0 → DON'T SHIP (variant is worse)."""
    out = recommend_decision(p_value=0.005, absolute_lift=-0.04, power=0.88, alpha=0.05)
    assert out["archetype"] == "dont_ship"
    assert (
        "kill" in out["recommendation"].lower()
        or "don't ship" in out["recommendation"].lower()
        or "worse" in out["recommendation"].lower()
    )


def test_recommendation_includes_archetype_and_reasoning():
    out = recommend_decision(p_value=0.01, absolute_lift=0.05, power=0.92, alpha=0.05)
    assert "archetype" in out
    assert "recommendation" in out
    assert "reasoning" in out
    assert isinstance(out["reasoning"], str) and len(out["reasoning"]) > 10


def test_srm_flag_overrides_to_inconclusive():
    """If SRM is detected, the decision is always 'investigate' regardless
    of the stats — you can't trust numbers from a broken experiment."""
    out = recommend_decision(p_value=0.01, absolute_lift=0.05, power=0.92, alpha=0.05, has_srm=True)
    assert out["archetype"] == "srm"
    assert (
        "trust" in out["recommendation"].lower()
        or "investigate" in out["recommendation"].lower()
        or "broken" in out["recommendation"].lower()
    )
