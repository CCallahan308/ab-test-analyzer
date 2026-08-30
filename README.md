# 🧪 A/B Test & Experimentation Analyzer

> **Live demo:** _[add your Streamlit Cloud URL after deploy]_
> **Stack:** Python · Streamlit · Plotly · statsmodels · scipy · pandas
> **Data:** Udacity A/B test (290,584 users, real exposure + conversion data)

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
   lift, power, SRM) to one of 6 archetypes, each with the statistical
   reasoning. No more "p=0.07, what do we do?"
2. **Statistical rigor visible.** Every result has a CI plot (does it cross
   zero?), power (did we have enough traffic?), and MDE (what could we have
   detected?).
3. **Segmented uplift.** Did the treatment work for *everyone*, or just one
   segment? A heterogeneous effect is a personalization opportunity.

## Results on the real Udacity dataset

- **290,584 users** analyzed after cleanup (mismatches + duplicates removed).
- **Treatment slightly underperformed**: control CR 12.04% vs treatment
  11.88% (−1.3% relative).
- **Decision: inconclusive.** p=0.19 with only 26% power — we couldn't
  detect an effect either way at this sample size. Honest answer: rerun
  with more traffic.
- **Weekend segment is significantly negative** (p=0.037) while weekday is
  null → a heterogeneity signal worth investigating.

This is the famous "the new page didn't help" Udacity result. **A portfolio
that shows an honest null/inconclusive result is more credible than one that
cherry-picks wins**.


## Methodology

- **Two-proportion z-test (two-sided)** — standard for binary conversion; two-sided is more conservative.
- **Wald CI on the difference** — crosses zero ⇒ can't rule out no effect.
- **Cohen's h effect size** — sample-size-independent, comparable across experiments.
- **Power at the observed effect** — under 80% means a null result is inconclusive, not "no effect."
- **MDE shown** — the smallest effect this experiment *could have* detected.
- **SRM check at p<0.001** — stricter than 0.05 because SRM tests have huge power at scale.
- **First-exposure dedup + mismatch drop** — standard A/B test cleanup.
- **Derived segments** — source data lacked them; we built weekday/weekend and business/off-hours from the exposure timestamp. Surfaced in the data-quality callout, not hidden.

## Run it locally

```bash
git clone <your-repo-url>
cd ab-test-analyzer
python -m venv .venv
source .venv/Scripts/activate     # Git Bash on Windows
pip install -r requirements.txt
streamlit run app.py   # data auto-downloads from GitHub on first run
```

## Project structure

```
src/data_loader.py    # Auto-fetch + cleanup (mismatch drop, first-exposure dedup, derived segments)
src/transforms.py     # Two-prop z-test, Wald CI, Cohen's h, power, MDE, SRM (pure, tested vs refs)
src/segments.py       # Per-segment uplift with CI + p-value
src/decision.py       # 6-archetype decision engine (ship/promising/null/inconclusive/dont_ship/srm)
src/components.py     # Reusable UI (shared across portfolio)
app.py                # Streamlit wiring
tests/                # 26 unit tests — stats verified against hand-computed values
```

## Data source
Udacity A/B test dataset — the canonical experimentation teaching dataset.
Hosted at [github.com/30lm32/ml-ab-testing](https://github.com/30lm32/ml-ab-testing);
auto-fetched on first run.

---

