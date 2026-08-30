# 🧪 A/B Test & Experimentation Analyzer

> **Stack:** Python · Streamlit · Plotly · statsmodels · scipy · pandas
> **Data:** the canonical Udacity experimentation teaching dataset (real
> user-level event structure; 290,584 users after cleanup) — [provenance](DATA_PROVENANCE.md)

[![CI](https://github.com/CCallahan308/ab-test-analyzer/actions/workflows/ci.yml/badge.svg)](https://github.com/CCallahan308/ab-test-analyzer/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-informational.svg)](LICENSE)

![Results](docs/images/p3_section2_results.jpeg)

A self-serve A/B test analyzer that doesn't just compute a lift — it tells
you whether to **trust** the lift, ship the variant, or kill it. Every result
ships with p-value, confidence interval, effect size, statistical power,
and a sample-ratio mismatch check.

---

## The business problem

A/B tests are how product teams decide what to ship — and they're
consistently misread. The three most common mistakes:

1. **Treating p>0.05 as "no effect"** when the experiment was underpowered.
2. **Ignoring sample-ratio mismatch** (a logging bug that invalidates the
   whole result).
3. **Reporting lift without a CI** — so stakeholders can't see whether the
   true effect might be zero.

This dashboard makes all three mistakes *visible* and gives a plain-English
recommendation: **ship / hold / iterate / kill**.

## What it delivers

**Three things a product manager can act on this afternoon:**

1. **A decision, not a number.** The recommendation engine maps (p-value,
   CI vs zero, lift vs a pre-specified 1pp practical threshold, power vs the
   MDE, SRM) to one of 7 archetypes, each with the statistical reasoning.
   No more "p=0.07, what do we do?"
2. **Statistical rigor visible.** Every result has a CI plot (does it cross
   zero?), power vs the pre-specified minimum worthwhile effect (could this
   experiment detect a win worth shipping?), and MDE (what could we have
   detected?).
3. **Segmented uplift.** Did the treatment work for *everyone*, or just one
   segment? Exploratory post-hoc subgroups with Holm-corrected p-values —
   heterogeneity here is a hypothesis for a follow-up test, not a verdict.

## Results on the canonical Udacity experimentation teaching dataset

- **290,584 users** analyzed, with the full cleanup cost reported: 294,478
  raw rows → 3,893 group/landing_page mismatches removed → 1 duplicate user
  exposure removed → 290,584 final.
- **Treatment slightly underperformed**: control CR 12.04% vs treatment
  11.88% (−1.3% relative).
- **Decision: null — no detectable difference.** p=0.19 with **>99% power to
  detect the pre-specified 1pp minimum worthwhile effect** — the experiment
  was easily big enough to find a win worth shipping, and didn't. (Post-hoc
  power at the observed effect is ~26%, reported for transparency only — it
  is a monotone transform of the p-value and never drives decisions.)
- Weekend sessions showed a nominally negative uplift (raw p=0.037) that
  does not survive multiplicity correction (Holm-adjusted p=0.075);
  exploratory only — the segments are post-hoc and no interaction test was
  run.

This is the famous "the new page didn't help" Udacity result. **A null result
reported honestly, with the power analysis that makes it definitive, is the
whole point of this project.**

## Methodology

- **Two-proportion z-test (two-sided)** — standard for binary conversion; two-sided is more conservative.
- **Wald CI on the difference** — crosses zero ⇒ can't rule out no effect.
- **Cohen's h effect size** — sample-size-independent, comparable across experiments.
- **Power vs a pre-specified MDE (1pp absolute)** — the decision-grade power number: could this experiment detect the smallest effect worth shipping? Post-hoc power at the observed effect is shown for transparency but never used to decide (it's a monotone transform of the p-value).
- **No auto-ship below the practical threshold** — a statistically significant win smaller than 1pp maps to its own "below practical threshold" archetype instead of "ship."
- **MDE shown** — the smallest effect this experiment *could have* detected.
- **SRM check at p<0.001** — stricter than 0.05 because SRM tests have huge power at scale.
- **Holm correction across segment families** — subgroup p-values are multiplicity-adjusted; the segment section is exploratory/post-hoc and no interaction test was run.
- **First-exposure dedup + mismatch drop** — standard A/B test cleanup, with every dropped row counted and reported (294,478 → 290,584).
- **Derived segments** — source data lacked them; we built weekday/weekend and business/off-hours from the exposure timestamp. Surfaced in the data-quality callout, not hidden.

## Run it locally

```bash
git clone https://github.com/CCallahan308/ab-test-analyzer.git
cd ab-test-analyzer
python -m venv .venv
source .venv/Scripts/activate     # Git Bash on Windows
pip install -r requirements.txt
streamlit run app.py   # data auto-downloads from GitHub on first run
```

### Dev: running the tests

```bash
pytest                # default run — network-marked tests are skipped (-m "not network")
pytest -m network     # opt in to the live-download smoke test against the GitHub CSV
```

## Project structure

```
src/data_loader.py    # SHA256-verified auto-fetch + cleanup with full drop accounting
src/transforms.py     # Two-prop z-test, Wald CI, Cohen's h, power-vs-MDE + post-hoc power, MDE, SRM
src/segments.py       # Per-segment uplift with CI + raw & Holm-adjusted p (exploratory)
src/decision.py       # 7-archetype decision engine (adds below_practical for sub-threshold wins)
src/components.py     # Reusable UI (shared across portfolio)
app.py                # Streamlit wiring
tests/                # Unit tests — stats verified against hand-computed / statsmodels references
```

## Data source
Udacity A/B test dataset — the canonical experimentation teaching dataset
(real user-level event structure).
Hosted at [github.com/30lm32/ml-ab-testing](https://github.com/30lm32/ml-ab-testing);
auto-fetched on first run. The loader verifies the raw bytes against a pinned
SHA256 (`EXPECTED_SHA256` in `src/data_loader.py`); a mismatch raises instead
of silently analyzing a changed file. Full details, including the digest and
licensing stance, in [DATA_PROVENANCE.md](DATA_PROVENANCE.md). Every figure
quoted above regenerates from source via `python scripts/compute_findings.py`;
the analytical choices behind them are documented in
[ASSUMPTIONS.md](ASSUMPTIONS.md).

---

By [Christian Callahan](https://github.com/CCallahan308) — part of a
[data-science portfolio](https://github.com/CCallahan308) covering
experimentation, forecasting, churn/LTV modeling, and healthcare analytics.
