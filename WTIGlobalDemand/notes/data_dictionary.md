# Long-format interface

CSV UTF-8 tables in `data/processed`. Unknown numeric values are empty fields, never zero. Weekly and monthly are different series. `*_latest.csv` is the most recently selected cached source history; `--refresh` retrieves a new version. Raw versions remain available. Separate FHWA archive table is not merged into latest.

| Field | Meaning |
|---|---|
| source / series_id | Provider and stable provider series or product.flow.unit identifier |
| geography_id / geography_name | Source stable geographic code; US_CARRIERS is reporting scope, not US territory |
| measurement / definition | Product/activity and source definition; country notes govern exceptions |
| measurement_type | products_supplied_proxy, reported_demand, apparent_consumption, activity_indicator |
| period / frequency | YYYY-MM calendar month (M) or YYYY-MM-DD Friday week ending (W); not release date |
| original_value / original_unit | Numeric source value and its unit; JODI KTONS retained without volume conversion |
| original_token | JODI source token including missing/status entries |
| standardized_value / standardized_unit | Justified rate in million barrels/day or VMT in billion vehicle miles; unsupported mass blank |
| seasonal_adjustment | not_seasonally_adjusted or source-published seasonally_adjusted |
| quality_code / status_code | Source assessment/preliminary and availability codes; neither is an imputation instruction |
| missingness_flag | Source missing/status token meaning; absent calendar periods separately listed in validation |
| methodology_change_flag | Conservative known break marker; false means no recorded break, not proof of unchanged methodology |
| retrieved_at | Actual UTC transport timestamp with offset; never an observation release |
| release_date / release_precision | Verified date if available; unknown otherwise |
| release_time / release_timezone | Empty unless exact timing verified (none currently) |
| release_information_scope | FHWA report-vintage date or EIA current-dataset release; not historic first release of each contained observation |
| database_update / database_update_precision | Explicit source as-of date when available (BTS); distinct from release |
| vintage_id / dataset_vintage_type | File SHA prefix for revised histories, report name for FHWA archived report; not original-information guarantee |
| raw_file / sha256 / source_url | Project-relative untouched source bytes, full SHA-256, exact official endpoint |
| country_notes_ref / country_notes_available | Link by geographic ID to preserved JODI organization/country exceptions |

Additional HTTP headers are transport metadata. `request_fields` contains only public report-selection fields. Raw download manifests are not designed for credential-bearing requests; any future authenticated collector must redact URL and request fields before writing manifests.

Coverage CSV rows are per geography/series/unit. Rows, valid counts, expected periods, missing counts, numeric completeness, source start/end, first/last valid periods, and candidate flags support selection. `full_history_candidate` uses the full source span; `initial_candidate` uses the first-to-last numeric span (at least 120 observations and 95% completeness). This allows useful histories beginning after leading missing years, while retaining those missing entries. Candidate means completeness and minimum length only; inspect status, country definition, revisions, and breaks first. Quality codes remain in observations and source review reports rather than being folded into the candidate boolean.

Derived tables contain adjacent absolute change, year-over-year absolute change and fractional growth, trailing four-week average, period, source series/geography, unit, source provenance. Weekly YOY uses 52 weeks (364 days), not an inferred same date in prior calendar year. Changes require spacing and recorded break compatibility. No growth against zero; no interpolation; no surprises. Source published seasonal adjustment remains a separate series.

Integration must join on geography, period, frequency, series definition, units, seasonal adjustment, release availability and vintage; preserve provider provenance. Do not add overlapping EIA/JODI US, total/components, kerosene/jet, or activity/fuel quantities. Unknown historical availability prevents a defensible point-in-time backtest. No dependency on adjacent project workspaces.
