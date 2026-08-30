"""Regenerate every figure quoted in the README from source data.

Reconciliation script: loads the same raw CSV the app uses (local cache or
pinned download), runs the same pipeline (src.data_loader → src.transforms →
src.segments), and prints each README-quoted number next to its value so a
reviewer can verify the README in one command:

    python scripts/compute_findings.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.data_loader import _read_raw, clean_ab_data, derive_segments
from src.segments import segmented_uplift
from src.transforms import conversion_summary, srm_check, statistical_results


def main() -> None:
    raw = _read_raw()
    df, drops = clean_ab_data(raw)
    df = derive_segments(df)

    print("== Cleanup accounting (README: 294,478 → 3,893 mismatches → 1 dup → 290,584) ==")
    for key, value in drops.items():
        print(f"  {key:20s} {value:>10,}")

    print("\n== Headline conversion (README: 12.04% vs 11.88%, −1.3% relative) ==")
    s = conversion_summary(df)
    print(f"  control CR      {s['control_cr']:.4%}  (n={s['control_n']:,})")
    print(f"  treatment CR    {s['treatment_cr']:.4%}  (n={s['treatment_n']:,})")
    print(f"  absolute lift   {s['absolute_lift']:+.4%}")
    print(f"  relative lift   {s['relative_lift']:+.1%}")

    print("\n== Statistical panel (README: p=0.19, power vs MDE >99%, post-hoc ~26%) ==")
    r = statistical_results(df)
    print(f"  p-value            {r['p_value']:.4f}")
    print(f"  95% CI on diff     [{r['ci_lower']:+.4%}, {r['ci_upper']:+.4%}]")
    print(f"  Cohen's h          {r['cohens_h']:+.4f}")
    print(f"  power vs MDE       {r['power_vs_mde']:.1%}  (MDE = {r['min_worthwhile_effect']:.0%})")
    print(f"  post-hoc power     {r['post_hoc_power']:.1%}  (transparency only)")
    print(f"  MDE (Cohen's h)    {r['mde']:.4f} at 80% power")

    print("\n== SRM (README: no mismatch flagged) ==")
    srm = srm_check(df)
    print(f"  SRM chi-square p   {srm['srm_p_value']:.4f}   has_srm={srm['has_srm']}")

    print("\n== Segments, exploratory (README: weekend raw p=0.037, Holm p=0.075) ==")
    for col in ("is_weekend", "is_business_hours"):
        seg = segmented_uplift(df, col)
        print(f"  -- {col} --")
        for _, row in seg.iterrows():
            if col == "is_weekend":
                label = "weekend" if row["segment"] == 1 else "weekday"
            else:
                label = "business hrs" if row["segment"] == 1 else "off hours"
            print(
                f"    {label:13s} raw p={row['p_value']:.4f}  "
                f"Holm p={row['p_value_holm']:.4f}  lift={row['absolute_lift']:+.4%}"
            )


if __name__ == "__main__":
    main()
