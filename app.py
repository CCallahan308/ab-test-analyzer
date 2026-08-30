"""A/B Test & Experimentation Analyzer — Streamlit dashboard.

Business question: 'Did the variant actually move the metric — and for whom?'

Thin wiring: loads cleaned data, runs stats, segments, and decision engine.
All math lives in src/transforms.py, src/segments.py, src/decision.py.
"""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src import config
from src.components import (
    def_list,
    inject_theme,
    insight,
    kpi_band,
    masthead,
    section_header,
    style_fig,
)
from src.data_loader import load_clean_data
from src.decision import recommend_decision
from src.segments import segmented_uplift
from src.transforms import conversion_summary, srm_check, statistical_results

st.set_page_config(page_title="A/B Test Analyzer", page_icon="🧪", layout="wide")

SEGMENT_OPTIONS = {
    "Weekday vs weekend": "is_weekend",
    "Business hours vs off-hours": "is_business_hours",
}


@st.cache_data(show_spinner="Analyzing…")
def _analyze(df: pd.DataFrame, alpha: float):
    return {
        "summary": conversion_summary(df),
        "stats": statistical_results(df, alpha=alpha),
        "srm": srm_check(df),
    }


def main() -> None:
    inject_theme()

    df, drops = load_clean_data()
    alpha = st.sidebar.slider("Significance level (α)", 0.01, 0.10, 0.05, 0.01)
    st.sidebar.divider()

    results = _analyze(df, alpha=alpha)
    summary = results["summary"]
    stats = results["stats"]
    srm = results["srm"]
    decision = recommend_decision(
        p_value=stats["p_value"],
        absolute_lift=stats["absolute_lift"],
        power_vs_mde=stats["power_vs_mde"],
        ci_lower=stats["ci_lower"],
        alpha=alpha,
        has_srm=srm["has_srm"],
        min_worthwhile_effect=stats["min_worthwhile_effect"],
    )

    masthead(
        title="A/B Test Analyzer",
        subtitle="Did the variant actually move the metric — and for whom?",
        as_of=str(df["timestamp"].max().date()),
        rows=f"{len(df):,}",
    )

    # Data-quality callout — full cleanup accounting + segment derivation.
    insight(
        f"**Data:** {drops['start_rows']:,} raw rows → "
        f"{drops['invalid_removed']:,} unparseable rows, "
        f"{drops['mismatch_removed']:,} group/landing_page mismatches, and "
        f"{drops['duplicate_removed']:,} duplicate user exposures removed → "
        f"**{drops['final_rows']:,} users analyzed**. "
        f"Segments (weekday/weekend, business-hours/off) are **derived from exposure "
        f"timestamp** — the source dataset didn't capture them, so we built defensible "
        f"behavioral proxies (documented in the decision log).",
        tone="warn",
    )

    section = st.sidebar.radio(
        "Section",
        ["Experiment setup", "Results", "Segmented uplift", "Methodology"],
    )

    if section == "Experiment setup":
        render_setup(df, summary, srm)
    elif section == "Results":
        render_results(summary, stats, decision, alpha)
    elif section == "Segmented uplift":
        render_segments(df, alpha)
    elif section == "Methodology":
        render_methodology(stats)


def render_setup(df, summary, srm):
    section_header(
        "Experiment setup",
        eyebrow="Section 1",
        subtitle="What was tested, on whom, and was the allocation clean?",
    )
    kpi_band(
        [
            {"label": "Control users", "value": f"{summary['control_n']:,}"},
            {"label": "Treatment users", "value": f"{summary['treatment_n']:,}"},
            {
                "label": "Test duration",
                "value": f"{(df['timestamp'].max() - df['timestamp'].min()).days} days",
            },
            {"label": "Primary metric", "value": "Conversion rate"},
        ]
    )

    # SRM callout — tone depends on whether mismatch detected.
    tone = "bad" if srm["has_srm"] else "good"
    if srm["has_srm"]:
        msg = (
            f"**Sample-ratio mismatch detected** (p={srm['srm_p_value']:.2e}). "
            f"Control={srm['control_n']:,}, Treatment={srm['treatment_n']:,} — "
            "this split is not 50/50. Do not trust any result until the cause is found."
        )
    else:
        msg = (
            f"**No sample-ratio mismatch** (p={srm['srm_p_value']:.3f}). "
            f"Control={srm['control_n']:,}, Treatment={srm['treatment_n']:,} — "
            "the allocation is clean."
        )
    insight(msg, tone=tone)


def render_results(summary, stats, decision, alpha):
    section_header(
        "Results",
        eyebrow="Section 2",
        subtitle="The full statistical panel — and what to do about it.",
    )

    # Decision banner — the signature element.
    tone_map = {
        "ship": "good",
        "below_practical": "warn",
        "dont_ship": "bad",
        "promising": "warn",
        "null": "info",
        "inconclusive": "warn",
        "srm": "bad",
    }
    insight(
        f"**Decision: {decision['recommendation']}**  \n{decision['reasoning']}",
        tone=tone_map.get(decision["archetype"], "info"),
    )

    # Headline KPIs.
    kpi_band(
        [
            {"label": "Control CR", "value": f"{summary['control_cr']:.2%}"},
            {"label": "Treatment CR", "value": f"{summary['treatment_cr']:.2%}"},
            {
                "label": "Absolute lift",
                "value": f"{stats['absolute_lift']:+.4f}",
                "context": f"{stats['relative_lift']:+.1%} relative",
            },
            {
                "label": "p-value",
                "value": f"{stats['p_value']:.4f}",
                "context": "significant" if stats["p_value"] < alpha else "not significant",
            },
            {
                "label": f"Power vs {stats['min_worthwhile_effect'] * 100:.0f}pp MDE",
                "value": f"{stats['power_vs_mde']:.0%}",
                "context": f"post-hoc {stats['post_hoc_power']:.0%} (not used)",
            },
            {"label": "Cohen's h (effect)", "value": f"{stats['cohens_h']:.3f}"},
        ]
    )

    # CI visualization — does the lift interval cross zero?
    section_header("Confidence interval on the lift", eyebrow="Visualization")
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=[stats["ci_lower"], stats["ci_upper"]],
            y=[0, 0],
            mode="lines+markers",
            line=dict(color=config.PRIMARY, width=4),
            marker=dict(size=12),
            name="95% CI",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=[stats["absolute_lift"]],
            y=[0],
            mode="markers",
            marker=dict(
                size=16,
                color=config.NEGATIVE if stats["absolute_lift"] < 0 else config.POSITIVE,
                symbol="diamond",
            ),
            name="Observed lift",
        )
    )
    fig.add_vline(x=0, line_dash="dash", line_color=config.NEUTRAL)
    fig.update_layout(
        xaxis_title="Lift (treatment − control)",
        yaxis=dict(visible=False),
        margin=dict(l=10, r=10, t=10, b=10),
        height=200,
    )
    fig = style_fig(fig, height=200, show_legend=True)
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

    crosses_zero = stats["ci_lower"] <= 0 <= stats["ci_upper"]
    if crosses_zero:
        insight(
            f"The 95% CI **[{stats['ci_lower']:+.4f}, {stats['ci_upper']:+.4f}] crosses zero** — "
            "we can't rule out a true effect of zero. This is why the p-value isn't significant.",
            tone="warn",
        )
    else:
        sign = "positive" if stats["ci_lower"] > 0 else "negative"
        ci_range = f"[{stats['ci_lower']:+.4f}, {stats['ci_upper']:+.4f}]"
        insight(
            f"The 95% CI **{ci_range} is entirely {sign}** — "
            f"we can rule out a zero effect at α={alpha}.",
            tone="good" if sign == "positive" else "bad",
        )


def render_segments(df, alpha):
    section_header(
        "Segmented uplift",
        eyebrow="Section 3 · Exploratory — post-hoc subgroups",
        subtitle="Did the treatment effect vary by segment? Hypothesis-generating only.",
    )
    insight(
        "**Exploratory — post-hoc subgroups.** These segments were defined after the "
        "experiment ran. p-values are shown raw AND Holm-adjusted across the segment "
        "family, and **no treatment-by-segment interaction test was run** — treat any "
        "pattern here as a hypothesis for a follow-up experiment, not a shipping decision.",
        tone="warn",
    )
    seg_label = st.selectbox("Segment by", list(SEGMENT_OPTIONS.keys()))
    seg_col = SEGMENT_OPTIONS[seg_label]
    seg_df = segmented_uplift(df, segment_col=seg_col, alpha=alpha)

    if seg_df.empty:
        st.info("No comparable segments — one arm is missing in every segment.")
        return

    # Grouped bar: control CR vs treatment CR per segment.
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            name="Control CR",
            x=seg_df["segment"].astype(str),
            y=seg_df["control_cr"],
            marker_color=config.NEUTRAL,
        )
    )
    fig.add_trace(
        go.Bar(
            name="Treatment CR",
            x=seg_df["segment"].astype(str),
            y=seg_df["treatment_cr"],
            marker_color=config.PRIMARY,
        )
    )
    fig.update_layout(barmode="group", yaxis_title="Conversion rate", yaxis_tickformat=".1%")
    fig = style_fig(fig, height=360, pct_y=False, show_legend=True)
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

    # Per-segment table — raw AND Holm-adjusted p side by side.
    table = seg_df.copy()
    table["segment"] = table["segment"].astype(str)
    num_cols = [c for c in table.columns if c not in ("segment", "control_n", "treatment_n")]
    table[num_cols] = table[num_cols].round(4)
    table = table.rename(columns={"p_value": "p (raw)", "p_value_holm": "p (Holm-adjusted)"})
    st.dataframe(table, use_container_width=True, hide_index=True)

    # Lift-per-segment insight — exploratory framing, Holm-adjusted evidence.
    best = seg_df.loc[seg_df["absolute_lift"].idxmax()]
    worst = seg_df.loc[seg_df["absolute_lift"].idxmin()]
    if best["absolute_lift"] > 0 and worst["absolute_lift"] < 0:
        insight(
            f"**Heterogeneous direction (exploratory):** treatment is up in segment "
            f"**{best['segment']}** ({best['absolute_lift']:+.4f}, Holm-adjusted "
            f"p={best['p_value_holm']:.3f}) and down in **{worst['segment']}** "
            f"({worst['absolute_lift']:+.4f}, Holm-adjusted p={worst['p_value_holm']:.3f}).",
            action=(
                "Treat as a hypothesis for a targeted follow-up test — not a "
                "personalization decision. These are post-hoc subgroups and no "
                "interaction test was run."
            ),
            tone="info",
        )
    else:
        insight(
            f"The effect is **directionally consistent** across segments "
            f"(range {worst['absolute_lift']:+.4f} to {best['absolute_lift']:+.4f}). "
            f"No subgroup signal survives scrutiny — treat the overall result as the answer.",
            tone="info",
        )


def render_methodology(stats):
    section_header(
        "Methodology & decision framework",
        eyebrow="Section 4",
        subtitle="The choices behind every number, and how to read each outcome.",
    )
    section_header("Decision framework", eyebrow="The 7 outcome archetypes")
    def_list(
        [
            (
                "**Ship it**",
                "p<α, CI lower bound > 0, lift ≥ the 1pp practical threshold, and "
                "power vs the pre-specified MDE ≥ 80%. Real, big enough, trustworthy. Ship.",
            ),
            (
                "**Below practical threshold**",
                "p<α and the CI excludes zero, but the lift is smaller than the 1pp "
                "minimum worthwhile effect. Real, yet too small to pay for itself — hold.",
            ),
            (
                "**Promising (underpowered)**",
                "p<α, lift>0, but the CI touches zero or power vs the MDE < 80%. "
                "Suggestive and possibly inflated — collect more data.",
            ),
            (
                "**Null — no difference**",
                "p≥α with ≥80% power vs the pre-specified MDE. The experiment could have "
                "found a worthwhile win and didn't. A real null — iterate.",
            ),
            (
                "**Inconclusive**",
                "p≥α and power vs the MDE < 80%. Couldn't detect an effect either way. "
                "Rerun with more traffic.",
            ),
            ("**Don't ship**", "p<α, lift<0. Strong evidence the variant is worse. Kill it."),
            (
                "**SRM — investigate**",
                "Sample-ratio mismatch detected. The experiment is broken; trust nothing "
                "until the cause is found.",
            ),
        ]
    )

    section_header("Choices made for this analysis", eyebrow="Decision log")
    def_list(
        [
            (
                "Two-proportion z-test (two-sided)",
                "Standard for binary conversion A/B tests. Two-sided is conservative.",
            ),
            (
                "Wald CI on the difference",
                "CI on (treatment_CR − control_CR). Crosses zero ⇒ can't rule out no effect.",
            ),
            (
                "Cohen's h effect size",
                "Effect-size measure for proportions — sample-size-independent.",
            ),
            (
                "Power vs the pre-specified MDE (decision-grade)",
                f"Power to detect a {stats['min_worthwhile_effect'] * 100:.0f}pp absolute "
                f"lift at the achieved n: {stats['power_vs_mde']:.0%}. This is the power "
                "number decisions rest on.",
            ),
            (
                "Post-hoc power (transparency only)",
                f"Power at the observed effect: {stats['post_hoc_power']:.0%}. A monotone "
                "transform of the p-value — reported for transparency, never used to decide.",
            ),
            (
                "MDE (minimum detectable effect)",
                f"Smallest detectable effect at α=0.05/80% power: h={stats['mde']:.3f}.",
            ),
            (
                "SRM check (chi-square, p<0.001)",
                "Stricter than 0.05 — SRM tests have huge power at scale.",
            ),
            (
                "Holm correction for subgroups",
                "Segment p-values are Holm-adjusted across each segment family. The "
                "subgroup section is exploratory/post-hoc; no interaction test was run.",
            ),
            (
                "First-exposure dedup + mismatch drop",
                "A user can only be in one arm; mismatches are data bugs.",
            ),
            (
                "Derived segments",
                "Source lacked device/country. Derived weekday/weekend + "
                "business/off-hours from exposure time — surfaced in the data callout.",
            ),
        ]
    )

    section_header("Caveats", eyebrow="Read before acting")
    def_list(
        [
            (
                "Fixed-horizon readout — assumes no peeking",
                "The p-value and CI are valid for ONE look at a completed test. This "
                "analysis is a single readout of a finished 22-day experiment; monitored "
                "or repeatedly-peeked tests need sequential (alpha-spending) boundaries.",
            ),
            (
                "Novelty effects",
                "Early treatment behavior can be biased by newness of the variant. "
                "22 days covers 3 full weekly cycles, which mitigates — but does not "
                "eliminate — novelty and primacy effects.",
            ),
        ]
    )


if __name__ == "__main__":
    main()
