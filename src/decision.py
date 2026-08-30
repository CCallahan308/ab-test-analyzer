"""Decision recommendation engine — the signature feature.

Maps (p_value, lift, CI, power_vs_mde, SRM) → one of 7 archetypes, each with
a plain-English recommendation + the statistical reasoning. Forces an answer
instead of leaving the recruiter to interpret p=0.07.

Power semantics: `power_vs_mde` is power against the PRE-SPECIFIED minimum
worthwhile effect (config.MIN_WORTHWHILE_EFFECT) at the achieved sample size.
Post-hoc "observed power" is a monotone transform of the p-value and must not
be passed here — it would make the well-powered-null archetype unreachable.

This is the module that separates analysts from calculators.
"""

from src.config import MIN_WORTHWHILE_EFFECT

POWER_FLOOR = 0.80  # below this (vs the pre-specified MDE), an experiment is "underpowered"


def recommend_decision(
    p_value: float,
    absolute_lift: float,
    power_vs_mde: float,
    ci_lower: float,
    alpha: float = 0.05,
    has_srm: bool = False,
    min_worthwhile_effect: float = MIN_WORTHWHILE_EFFECT,
) -> dict:
    """Return {archetype, recommendation, reasoning}.

    The decision tree (in order — first match wins):
      1. SRM detected → srm (can't trust the numbers)
      2. p<α & lift<0 → dont_ship
      3. p<α & lift>0 & CI lower>0 & lift<MWE → below_practical
         (statistically positive but below the practical threshold —
         a real-but-tiny win is NOT auto-shipped)
      4. p<α & lift>0 & CI lower>0 & lift≥MWE & power_vs_mde≥0.8 → ship
      5. p<α & lift>0 otherwise → promising (CI touches zero, or
         underpowered vs the MDE so the estimate may be inflated)
      6. p≥α & power_vs_mde≥0.8 → null (well-powered null)
      7. p≥α & power_vs_mde<0.8 → inconclusive (rerun with more traffic)
    """
    # 1. SRM overrides everything — a broken experiment can't be trusted.
    if has_srm:
        return {
            "archetype": "srm",
            "recommendation": "Investigate before trusting any result.",
            "reasoning": (
                "A sample-ratio mismatch was detected — the control/treatment split "
                "isn't 50/50 as designed. This usually means a logging bug, a redirect "
                "issue, or bot traffic contaminating one arm. Statistical results from "
                "a mismatched experiment are NOT trustworthy until the cause is found."
            ),
        }

    significant = p_value < alpha
    well_powered = power_vs_mde >= POWER_FLOOR

    # 2. Statistically significant NEGATIVE effect — kill it.
    if significant and absolute_lift < 0:
        return {
            "archetype": "dont_ship",
            "recommendation": "Don't ship — the variant is measurably worse.",
            "reasoning": (
                f"p={p_value:.4f} < α={alpha} with a negative lift of {absolute_lift:+.4f}. "
                "This is strong evidence the variant performs worse than control. "
                "Kill it; don't iterate on a losing direction."
            ),
        }

    if significant and absolute_lift > 0:
        # 3. Real but sub-threshold win — statistically positive, practically not.
        if ci_lower > 0 and absolute_lift < min_worthwhile_effect:
            return {
                "archetype": "below_practical",
                "recommendation": (
                    "Statistically positive, but below the practical threshold — hold."
                ),
                "reasoning": (
                    f"p={p_value:.4f} < α={alpha} and the CI lower bound "
                    f"({ci_lower:+.4f}) clears zero, so the lift is likely real — but "
                    f"the point estimate ({absolute_lift:+.4f}) is smaller than the "
                    f"pre-specified minimum worthwhile effect "
                    f"({min_worthwhile_effect:+.4f}, i.e. "
                    f"{min_worthwhile_effect * 100:.0f}pp). A win this small doesn't "
                    "cover the cost of shipping and maintaining the change. Ship only "
                    "if the change is free to keep; otherwise iterate for a bigger "
                    "effect."
                ),
            }

        # 4. Significant positive, CI clear of zero, ≥ MWE, powered vs MDE → ship.
        if ci_lower > 0 and absolute_lift >= min_worthwhile_effect and well_powered:
            return {
                "archetype": "ship",
                "recommendation": "Ship it — strong evidence of a real positive effect.",
                "reasoning": (
                    f"p={p_value:.4f} < α={alpha}, lift={absolute_lift:+.4f} ≥ the "
                    f"{min_worthwhile_effect * 100:.0f}pp practical threshold, the CI "
                    f"lower bound ({ci_lower:+.4f}) clears zero, and power vs the "
                    f"pre-specified MDE is {power_vs_mde:.0%}. The effect is real, big "
                    "enough to matter, and the experiment could be trusted to find it. "
                    "Ship."
                ),
            }

        # 5. Significant positive but CI touches zero or underpowered vs MDE.
        return {
            "archetype": "promising",
            "recommendation": "Promising — but collect more data before shipping.",
            "reasoning": (
                f"p={p_value:.4f} < α={alpha} and lift={absolute_lift:+.4f}, but "
                f"either the CI lower bound ({ci_lower:+.4f}) doesn't clear zero or "
                f"power vs the {min_worthwhile_effect * 100:.0f}pp minimum worthwhile "
                f"effect is only {power_vs_mde:.0%} (<{POWER_FLOOR:.0%}) — at this n "
                "the estimate may be inflated (winner's curse). Suggestive, not "
                "bankable. Let the experiment run longer."
            ),
        }

    # 6. Not significant + well powered vs the MDE → genuine null result.
    if not significant and well_powered:
        return {
            "archetype": "null",
            "recommendation": "No detectable difference — iterate on the hypothesis.",
            "reasoning": (
                f"p={p_value:.4f} ≥ α={alpha} with {power_vs_mde:.0%} power to detect "
                f"the pre-specified {min_worthwhile_effect * 100:.0f}pp minimum "
                "worthwhile effect. If a win worth shipping existed, this experiment "
                "would almost certainly have found it. This is a real null — the "
                "hypothesis was wrong, not underpowered."
            ),
        }

    # 7. Not significant + underpowered vs the MDE → inconclusive.
    return {
        "archetype": "inconclusive",
        "recommendation": "Inconclusive — rerun with more traffic.",
        "reasoning": (
            f"p={p_value:.4f} ≥ α={alpha} and power vs the "
            f"{min_worthwhile_effect * 100:.0f}pp minimum worthwhile effect is only "
            f"{power_vs_mde:.0%} (<{POWER_FLOOR:.0%}). The experiment couldn't have "
            "detected an effect worth shipping even if one existed. It needs more "
            "traffic before we can conclude anything."
        ),
    }
