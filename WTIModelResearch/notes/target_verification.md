# Monthly WTI target verification

**Canonical for this new experiment: official EIA RWTC monthly spot price, dollars/barrel.** Original available-daily target, eligibility rules and all historical artifacts remain untouched. New target/sample effects are separately bridged before any feature comparison.

EIA documents weekly/monthly/annual spot prices as **unweighted averages of daily closing spot prices**, not volume-weighted prices or futures settlement. [Official EIA spot definitions](https://www.eia.gov/dnav/pet/pet_pri_spt_s1_d.htm). Cached monthly XLS `data/raw/WTI_spot_monthly.xls` is the authoritative published monthly estimate. Its dates use mid-month labels that identify the calendar month, not a daily observation on the 15th.

Reparsed both original daily XLS and HTML: **9517 matching observations**, no parser/date disagreement, and daily-average rebuild matches the saved target within 1e-10. Valid April 20,2020 daily **−$36.98** remains intact. No daily observation is fabricated, filled, inferred or deleted. Monthly means need not be negative when one constituent day is negative.

In Jan2000–Jun2026, **89 monthly differences exceed $0.011**, maximum **$1.6725**. Original daily and monthly source files share one retrieval day and contain inconsistent historical coverage, so a vintage explanation alone is not verified. Normal nontrading days/holidays reduce weekday counts, but the long missing intervals cannot be assumed to be holidays. The documented averaging convention is the same; the two daily downloads' holes prevent reproducing affected published monthly averages. This supports a data-availability limitation rather than a demonstrated averaging-code error. The exact upstream cause remains unresolved.

Official monthly values exist for every original calendar month, including **24 excluded training months**: 2000-07, 2000-10, 2003-02, 2003-03, 2003-04, 2003-05, 2003-06, 2003-07, 2003-08, 2003-09, 2003-10, 2003-11, 2003-12, 2004-01, 2004-02, 2004-03, 2004-04, 2004-05, 2005-12, 2011-04, 2011-05, 2011-06, 2011-07, 2015-01. They are direct published observations, not imputed targets. A initial training increases168→192 months, B162→192; all validation comparisons retain84 months. Price lags/changes are reconstructed from the complete official calendar, using pre2000 context where available; no percentage/log WTI transformations.

Month-by-month comparison: `results/feature_experiments/tables/target_comparison.csv`. Both full context target versions remain in the immutable original data plus this comparison. `old_target` exactly reproduces original XGBoost predictions. `monthly_old_eligibility` changes monthly price/lag values while preserving every old target/lag gap. `canonical` adds recovered training months with the same model settings. Therefore the first difference mixes target/lag measurement changes but not new training rows; the second captures restored sample/context effects. A numerical benefit from a target change is not a pure feature improvement.

| experiment | feature_set | scenario | n | mae | rmse |
| --- | --- | --- | --- | --- | --- |
| A | original_international | canonical | 84 | 12.370 | 16.618 |
| A | original | canonical | 84 | 12.727 | 16.733 |
| A | original_international | monthly_old_eligibility | 84 | 12.319 | 16.402 |
| A | original | monthly_old_eligibility | 84 | 12.993 | 16.509 |
| A | original_international | old_target | 84 | 12.331 | 16.416 |
| A | original | old_target | 84 | 12.984 | 16.510 |
| B | original_international | canonical | 84 | 4.211 | 5.652 |
| B | original | canonical | 84 | 4.251 | 5.698 |
| B | original_international | monthly_old_eligibility | 84 | 4.085 | 5.472 |
| B | original | monthly_old_eligibility | 84 | 4.229 | 5.631 |
| B | original_international | old_target | 84 | 4.121 | 5.497 |
| B | original | old_target | 84 | 4.248 | 5.642 |

Use the published monthly target because the research question is official monthly-average WTI; the monthly series provides a defensible direct target for the omitted months. This is a separate target/sample correction, not a claim to have recovered underlying daily prices. No target is ever imputed.
