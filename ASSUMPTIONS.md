# Assumptions

Every analytical choice the results depend on, stated so a reviewer can
attack them. Violating any of these changes the interpretation; several
change the numbers.

## Experiment-level

1. **Unit of analysis is the user, not the session or the pageview.**
   After dedup, each `user_id` appears exactly once (first exposure wins,
   ties broken by stable-sorted timestamp). Within-user exposures are
   therefore not clustered — the z-test's independence assumption rests on
   this. If a user could be re-randomized across sessions, the effective
   sample size would be smaller than the nominal n.
2. **Randomization is assumed valid unless the SRM check fires.** The
   chi-square 50/50 allocation check flags at p < 0.001 (stricter than 0.05
   because SRM tests have enormous power at n ≈ 290k). A passing SRM does
   not prove valid randomization — it fails to detect one specific class of
   breakage.
3. **Fixed-horizon inference.** The test is analyzed once, at the end.
   No sequential-testing correction is applied; if the team peeked and
   stopped early, the true false-positive rate is higher than the nominal
   5%. The "peeking impact calculator" in the roadmap exists because of
   this assumption.
4. **No covariate adjustment (no CUPED / regression adjustment).** The
   dataset ships no pre-experiment covariates, so the plain difference in
   proportions is the estimate. This costs variance; it does not bias.

## Statistical choices

5. **Two-sided two-proportion z-test at α = 0.05**, pooled standard error
   inside the test statistic — the standard, slightly conservative choice
   for binary conversion.
6. **Wald CI on the difference uses the unpooled standard error.** This is
   the statsmodels default and matches textbook practice; the z-test (pooled
   SE) and the CI (unpooled SE) can therefore disagree marginally at the
   boundary. Newcombe intervals would be more robust at low rates; at
   ~12% CR and n ≈ 145k per arm, the difference is negligible.
7. **Cohen's h as the effect size** because it is sample-size-independent
   and comparable across experiments, unlike raw lift.
8. **The practical-significance threshold is 1 percentage point absolute,
   pre-specified.** Justification: a sub-1pp conversion change would not
   cover the engineering, QA, and maintenance cost of the new page. This is
   the single most arguable number in the analysis — a team with a
   different cost structure should re-run the decision engine with their
   own threshold (one constant: `src.config.MIN_WORTHWHILE_EFFECT`).
9. **Decision power is power vs the MDE, never observed-effect power.**
   Post-hoc power is a monotone transform of the p-value and adds no
   information; it is displayed for transparency only. The decision-grade
   question is "could this experiment have detected a 1pp win?" — at
   >99%, yes.
10. **MDE is reported at the conventional 80% power target.**

## Cleanup rules

11. **Rows with unparseable timestamps, missing group, or missing converted
    flag are dropped** (0 rows on the canonical dataset) before any
    assignment check.
12. **Group/landing_page mismatches are treated as a logging bug, not
    random noise** — a `control` user seeing `new_page` breaks the
    experiment's integrity, so the row is dropped (3,893 rows) rather than
    re-assigned. Re-assignment would import the assumption that the
    pageview, not the group assignment, defines the arm.
13. **Duplicate users keep their first exposure.** Alternative choices
    (last exposure, random) change the analysis set by exactly 1 user here.

## Segments

14. **All segment analysis is exploratory and post-hoc.** Segments were
    defined after the experiment; no treatment-by-segment interaction test
    was run. Segment results generate hypotheses for follow-up experiments;
    they are not verdicts.
15. **Per-family Holm correction** — raw p-values are adjusted across the
    values of one segment column (weekday/weekend is a family of 2;
    business/off-hours is a separate family). Cross-family correction is
    deliberately not pooled.
16. **The dataset ships no user attributes**, so weekend/business-hours
    segments are derived from the exposure timestamp — behavioral proxies,
    not demographics. This derivation is surfaced in the dashboard's
    data-quality callout rather than presented as native segmentation.
