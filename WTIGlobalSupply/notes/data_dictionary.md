# Data dictionary

One row is one source-series/geography/month in the current collected vintage. Key: `source, series_id, country_code, region_code, period`; a future multi-vintage table must also key by retrieval/vintage. CSV is UTF-8; empty cells are unknown/not supplied, not zero.

| Column | Meaning |
|---|---|
| country_code / country | ISO3 identifier and country name |
| region_code / region | CER native provincial code/name or Canada; empty means national geography for EIA/StatCan |
| period | Observation month, YYYY-MM; not a release date |
| frequency | monthly |
| value / unit | Per-source files use documented native or scaled units; combined long datasets use thousand_barrels_per_day |
| product_definition | Exact category below; matching units do not guarantee matching definitions |
| observation_type | production_estimate in this stage; future forecast/policy_target rows must remain separate |
| source | EIA, Statistics Canada, CER |
| series_id | EIA official legacy ID, StatCan table:vector, or documented CER region:type:bpd:M composite (CER has no published vector ID) |
| series_name | Native title/category retained; CER case/whitespace remains here |
| publication_date | Original observation publication date, empty because not supplied in selected payloads |
| publication_date_scope | not_supplied; never substitute observation period, HTTP date or retrieval time |
| source_release_date | Dataset landing-page release date where found; current source-vintage context, not every month's original release. EIA 2026-09-30, current StatCan 2026-09-29; other unknown cells remain empty |
| retrieved_at | UTC ISO8601 retrieval timestamp from preserved request manifest; cache reuse keeps original timestamp |
| raw_path / raw_sha256 | Workspace-relative untouched payload and integrity checksum; a StatCan row references the intact ZIP containing data/metadata |
| source_unit / source_value | Native source scale and value before conversion |
| status | Retained source revision/quality symbols (e.g. r); missing_period/missing_value flags where applicable; empty means no source flag supplied |
| definition_break | Known comparability limitations, not an automatic correction or interpolation |
| transformation | Explicit scale/unit arithmetic and identifier normalization |

## Products and comparability

- `crude_plus_lease_condensate`: EIA field production; includes lease condensate and crude-derived synthetic/oil-sands liquids per EIA definition; excludes liquids from gas processing plants. It is not total petroleum liquids.
- `crude_only`: StatCan crude aggregate, including synthetic/non-upgraded bitumen as defined by each table. Condensate/equivalent products are separate. Older and newer methodologies are not directly comparable even though both receive this broad category.
- `equivalent_products`: newer StatCan condensate (lease **and plant**) and pentanes plus. Not crude-only, not EIA lease condensate, and not all petroleum liquids.
- `crude_and_equivalent_CER`: CER native national total. Component reconciliation includes condensate; equivalence with EIA lease-only definition is unresolved. Do not splice or relabel.
- `component:<native category>`: source-specific crude or equivalent subcomponent. Names from different sources do not establish equivalence. CER mined and in-situ bitumen are nested subcomponents of non-upgraded production, not additional national supply.

## Conversion rules

One barrel = 42 U.S. gallons = 0.158987294928 cubic metres. StatCan historical `thousands` scale multiplies VALUE by 1000 before conversion. Monthly volume / actual calendar days in month / 1000 gives thousand barrels/day; cubic metres first divide by cubic metres/barrel. Leap years are handled by calendar month. CER barrels/day divide by 1000. EIA thousand barrels/day is unchanged. Source rounding can produce small discrepancies; no density conversion is involved. These conversions standardize units only.

No interpolation. The cleaner inserts explicit null-value rows for internal missing months. Leading/trailing availability gaps are shown by coverage, not filled to a universal end date. No selected series currently has internal missing periods/values. Raw StatCan ZIPs contain more geography/detail than selected processed outputs; those rows are preserved but not implicitly treated as production data. Future EIA international data must be verified before joining the combined table.

## Canonical global panel (global stage)

`global_country_month.csv` is a separate canonical dataset. Never append first-stage multi-source/components data to it. Key: country_id, period, product_definition. One official EIA country series per key; U.S./Canada appear once. Target calendar is January 2000 through latest returned monthly observation. Countries with no responsive monthly series receive coverage-table gap entries rather than fabricated observation rows. Source publication dates remain blank unless explicitly identified on the observation.

| Global column | Definition |
|---|---|
| country_id / iso3 | Stable ISO3 extraction-geography identifier where exact EIA ID matches; reviewed non-ISO codes use an explicit override ID. Includes ISO territories as distinct geographic entities |
| country_name / eia_entity_id | Official EIA facet name and native countryRegionId |
| entity_type | country in canonical panel; world/group and unresolved/historical/out-of-lifetime entities reside in separate outputs |
| period | YYYY-MM observation month |
| production_mbd / unit | Float in million_barrels_per_day: native TBPD value divided by 1000; missing stays null, zero stays zero |
| original_value / original_unit | Exact string representation of API value (blank for null), TBPD; grid-only gap rows have blank original value and series unit |
| product_definition | crude_plus_lease_condensate, confirmed against official live facet name before bulk download |
| observation_type / source | production_estimate / EIA International Energy Statistics; never forecast or policy target |
| source_series_id | INTL.57-1-{native EIA entity ID}-TBPD.M, constructed from verified source facets; no fabricated measurement ID for a missing month |
| retrieved_at | Preserved UTC source-response retrieval time for observed/source-null rows; blank for calendar-only gap rows because there was no corresponding source observation |
| publication_date / publication_date_scope | Explicit observation publicationDate/publication_date only; otherwise blank/not_supplied. This does not guarantee a historical first-release vintage |
| observation_release_date / observation_revision_date | Explicit row-level releaseDate/releaseTime or revisionDate when supplied; retained separately, not assumed original publication date |
| raw_path / raw_sha256 | Untouched API page and integrity hash; blank for inserted calendar gaps |
| status | observed, source_missing_value, internal_missing_month, leading_missing_month, trailing_missing_month, outside_entity_lifetime. No gaps are filled with estimates |
| classification_note | ISO match or documented override reasoning; retired and unrecognized codes are not silently treated as aggregates/countries |

Country coverage uses source_rows for statistically applicable selected source rows (including ordinary source nulls, but excluding rows explicitly outside reviewed source lifetimes), nonmissing_observations, start/end of supplied rows, first/last numeric months, panel_rows, internal/leading/trailing missing months, source_missing_values and has_positive_production. Entirely absent priority series are explicitly marked; no monthly values inferred. API zero-only countries are retained with has_positive_production=false. Names alone do not change canonical IDs.

`global_world_reconciliation.csv` keeps published EIA matching world total separate from collected-country sum. Residual = collected country sum minus EIA world, in million barrels/day. It includes counts of panel countries missing numeric values, metadata countries without a series, unclassified geographic rows and excluded-entity magnitude. A sum can match a rounded world total while unresolved coverage remains; therefore it is never silently labeled global production. Matching source definition/unit and periods are required. All country/group/world observations refer to the same selected production product/activity/unit.

`global_production_changes_flagged.csv` preserves absolute and relative month-to-month changes, using only consecutive panel months. Thresholds are screening rules (0.25 million barrels/day absolute or 25% relative with prior value at least 0.05), not outlier deletion rules. `global_us_canada_comparison.csv` reports overlaps/differences without adding those comparison quantities to the panel. StatCan crude-only and CER equivalents are flagged as different definitions. Country names and extraction locations, not company headquarters, determine geography.

The complete run manifest records API-reported totals, downloaded rows, page counts, page SHA256 references, metadata selection and entity-classification snapshot. No secret is in the manifest. The authenticated global run now covers the Jan 2000 target through Jun 2026. Non-ISO/historical/duplicate WP classifications are now reviewed; the North America country/world source inconsistency remains unresolved; synthetic tests never populate live artifacts.


## Quality-review amendments (2026-10-10; supersede earlier pending classifications)

- `source_geography_type`: official EIA Country/Region metadata from each row; official Region cannot enter the canonical country panel.
- `source_data_flag_id` / `source_data_flag_description`: preserve native EIA metadata. Flag 3 = country does not exist during statistical period; flag 5 = value rounds to zero in display (unrounded downloaded value retained); flag 11 = row initialized. Flags never authorize invented zeros. Synthetic absent-month rows have no native flag.
- `geography_kind`: country, territory/special ISO area, historical_country or explicit noncanonical subtype. Panel `entity_type=country` means canonical extraction/statistical geography, not necessarily current sovereign state. EIA:SCG is a separate historical predecessor; all aliases, overlapping umbrella territories and regional totals stay outside the panel.
- `valid_from`/`valid_to` in the geographic inventory/config delimit **EIA statistical applicability**. Separate `legal_boundary_month`/`legal_dissolution_month` give political context; these may differ. `outside_entity_lifetime` is an EIA statistical-entity applicability status. See `quality_missing_observations.csv` for legal/source boundary interpretation.
- Lifetime source nulls retain original raw-path/hash/retrieval and native flags on grid rows. Absent calendar months have blank source provenance. No publication/revision dates supplied in selected global raw rows; all remain blank.
- Coverage `outside_entity_lifetime_months` separates structurally inactive periods; `unresolved_source_missing_values` counts ordinary supplied nulls inside applicable series. `source_rows`, `start`/`end` and source-null counts now refer to applicable source rows; `quality_geography_audit.csv` counts **all** returned raw rows, including excluded lifetime nulls. Zero-only series are genuine supplied zeros, not inferred values.
- World reconciliation adds `entities_outside_statistical_lifetime` and `active_geographies_missing_values`, excluding inapplicable lifetime grid rows from the applicable-gap count. `countries_missing_values` remains the full null count for compatibility. `unclassified_entities`/`excluded_entity_sum_mbd` now refer only to unresolved entities, not known duplicates/retired placeholders. The legacy `eia_global_unclassified_observations.csv` filename now contains all explicitly excluded classes; it does not imply all those rows are unknown.
- Quality diagnostic CSVs: alias equality; raw-geography audit/native flags; contiguous missingness and row-level source presence/lifetime interpretations; change magnitude rankings/country/calendar/reversal summaries; comparison statistics; seven-region reconciliation, before/after world residuals and ranked material months. `global_quality_summary.json` records source run reference, reviewed config hashes and research limitations.
- Change `near_reversal_next_month` means the following value lies within 20% of the flagged change magnitude of the pre-change level. It is a review screen, not a parsing-error designation. Official contextual evidence does not independently establish exact quantities or certify every flag.
- `quality_us_api_comparison_source.csv` is a saved bounded domestic-source diagnostic (2000 onward); `eia_us_api.csv` is the corrected independent domestic collector output. Neither is spliced into the international panel.
- Original source run inventory/config snapshot is immutable. Offline replay applies current documented **geography overrides only** to its saved query selection; quality output config hashes identify this cleaning revision. Current processing is rerunnable from preserved bytes. These are retrieved vintages, **not a historical as-of information archive**.

Future shared schema proposal: [shared_data_output_spec.md](shared_data_output_spec.md). Current names are retained; the proposal is not a migration.
# Separate archived supply-expectations module

The [supply-expectations dictionary](supply_expectations/data_dictionary.md) specifies release/artifact metadata, reported-in-vintage production estimates, published agency forecasts and comparable successive revisions. This is a separate output family; it does not alter the production fields below. Definition-compatible retrospective joins must retain the selected later-estimate vintage. Historical predictors require verified/conservative availability and must not use current revised production values simply because their observation months precede the prediction date.

