# EIA global historical production collection status

Completed: 2026-10-10T18:12:50.315517+00:00
Countries with source observations: 216
Countries with positive production: 102
Source country observations: 62135
Panel rows including explicit gaps: 68688
Target start: 2000-01; latest returned month: 2026-06
Definition: crude oil including lease condensate; production estimates, million barrels/day.

Review global_country_coverage.csv, global_world_reconciliation.csv,
global_production_changes_flagged.csv and global_us_canada_comparison.csv.
Country sums remain labeled collected-country sums; published EIA world is separate.
Unclassified source rows: 0
Missing panel values: 6553
Flagged large monthly changes: 533

Quality review: [global_quality_review.md](global_quality_review.md).
Missingness categories: {'leading_missing_month': 5946, 'outside_entity_lifetime': 570, 'internal_missing_month': 37}
Material world residuals: 96 months; largest at 2007-08.
215 current ISO geographic entities plus one historical predecessor; 101 current positive producers plus the predecessor.
Largest residual localized to North America; underlying aggregate/country source inconsistency remains unexplained.
Exploratory country research is supported with caveats. Retrieved vintages are not historical as-of information.

Rerun: `python -m src.pipeline global --refresh`.
Replay saved run without a key: `python -m src.pipeline global --offline`.
