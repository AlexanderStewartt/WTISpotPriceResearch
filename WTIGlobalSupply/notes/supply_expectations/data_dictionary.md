# Supply expectations output specification

This module contains EIA agency forecasts and estimates **reported in archived vintages**, retrieved in October 2026. It is not a guaranteed original first-posting archive. It never replaces the canonical historical production panel.

## Files and keys

| File | Contents / key |
|---|---|
| releases.csv | One row per release_id; explicit archive date, correction evidence, completion date and parse status |
| source_artifacts.csv | One row per release/artifact; exact official URL, retrieval timestamp, immutable raw path and SHA-256 |
| reported_estimates.csv | Past monthly targets reported in each issue; key release_id + source_series_id + target_period |
| published_forecasts.csv | Current/future monthly targets explicitly published in that issue; same key |
| unavailable_or_unclassified.csv | Withheld individual OPEC-country forecasts and ambiguous release-month/typographic classifications; no invented values |
| forecast_revision_pairs.csv | Both contributing vintages; includes excluded pairs with blank revision |
| forecast_revisions.csv | Comparable consecutive monthly issues, same target/series/definition and verified availability order |
| coverage_by_release_series.csv / coverage_by_series.csv | Per-vintage / overall coverage, numeric and missing counts |
| series_inventory.csv | Stable geographic identifiers, native workbook IDs and definitions |
| missing_releases.csv / download_failures.csv / parse_failures.csv | Explicit collection and compatibility gaps |
| validation_summary.json / automated_checks.json | Actual build counts and automated checks |
| availability_demo_2024_02_06.csv | Latest eligible U.S. crude and world-liquids June 2024 forecasts, excluding same-day February release |

CSV blanks represent unavailable values, not zero. Monthly periods are YYYY-MM; dates YYYY-MM-DD. UTC retrieval timestamps retain timezone offsets. Source publication timestamps are not manufactured.

## Observation columns

`release_id`, `issue_period`, `source`: EIA_STEO_YYYY-MM, issue identifier and agency. Issue month is not the release date. `source_series_id` is a module namespace STEO:<lowercase native workbook code>:M, not a claim that an EIA API vintage series exists. `native_series_id` preserves source capitalization. `entity_id` uses ISO alpha-3 for countries, WORLD for world and STEO:<code> for groups. `entity_kind` distinguishes country, world, aggregate and unresolved geography; country and group totals must never be summed together.

`target_period`, `frequency`: native monthly observation/forecast period; no final research forecast horizon chosen. `reported_value`, `original_value`, `original_unit`: source numeric value, its workbook representation and explicitly documented units. `value_mbd`, `unit`: identity conversion to million_barrels_per_day. No quarterly/annual values are disaggregated and no monthly gaps interpolated.

`product_definition`: crude_plus_lease_condensate (U.S. COPRPUS), crude_only (OPEC crude tables), petroleum_and_other_liquids (broad production/supply). Broad liquids include gas-plant liquids, biofuels/other liquids and refinery gains, and cannot substitute for international crude/lease-condensate production. `definition_regime` additionally preserves printed OPEC/OECD membership and selected scope boundaries; unknown aggregate membership blocks revision comparisons. Geographic and methodology continuity beyond these explicit checks is not guaranteed.

`observation_type`: reported_historical_estimate, agency_supply_forecast, unpublished_forecast_slot or classification_unresolved. Past targets are reported estimates, not certified final actuals. Native bold/italic status is retained in `native_value_status`: italic covers both estimates and forecasts, so period and report context also matter. Ambiguous unmarked legacy release-month values and future cells marked historical are quarantined. Future individual OPEC-country dashes are unpublished slots, not forecasts of zero.

`native_history_flag` retains the explicitly labeled Dates/Historical column flag when supplied. Newer workbooks bold total rows independently of historical status: current/future target plus explicit Historical=0 identifies a published forecast; the contradictory total-row typography is retained and methodology-flagged. This rule was checked against nine printed world annual numbers across May/June 2024 and October 2026. Older table workbooks without Dates use explicit year/month headers, not inferred dates.

`release_date`, `release_time`, `release_timezone`, `timing_precision`, `timing_evidence_url`: explicit original issue date from the official archive; precision date; times/timezones blank because archived issue-specific intraday timing was not established. `availability_date`, `availability_status`: conservative date of archived artifact availability, superseded by known whole-file corrections; missing/unresolved notice or suspicious date excludes automatic eligibility. This date is not proof that unannounced archive changes never occurred. Detailed correction text/date/hash appears in releases.csv.

`forecast_completion_date`: explicit modeling/analysis completion statement only, separate from release. `retrieved_at`, `raw_path`, `raw_sha256`, `download_url`, `source_sheet`, `source_cell`: original-file provenance. `missingness_flag`: source blank/dash or individual_OPEC_forecast_not_published. `methodology_flag`, `classification_evidence`: format and classification evidence; retained uncertainties.

## Revisions and safe joins

Revision = later agency forecast minus previous agency forecast for the same series, entity, target, frequency, product and comparable regime. Retain both release IDs, original issue dates, conservative availability dates and raw hashes. Missing issues, unknown membership, definition changes or nonincreasing availability dates exclude pairs. Forecast revisions are not market surprises or consensus changes.

For a historical prediction date D with unknown intraday release time, first filter availability_date < D (strictly prior calendar date), exclude unresolved availability, then select latest eligible issue per series/target. Corrections may reorder availability; selection must not simply rank an unavailable issue. Do not join current production-panel values into historical predictors using observation month alone. Current production can serve as a labeled retrospective evaluation vintage; a later reported estimate also requires its own chosen vintage and definition. No evaluation feature is built here.

Future shared modules should use the same separation of target periods, source/native IDs, geographic kinds, original and standardized units, definitions/regimes, observation types, explicit publication timing/precision/evidence, retrieval timestamps, missingness/methodology flags and immutable artifact hashes. Preserve original values and distinguish archive vintage availability from verified first publication.
