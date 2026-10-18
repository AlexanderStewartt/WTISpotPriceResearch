# International output contract

UTF-8 CSV; ISO `YYYY-MM` observations; monthly closing-stock levels, not barrels/day. Empty standardized values mean unavailable. Zero remains zero and is flagged for source review where useful. No country gaps are imputed.

## Primary country-month table: inventory_monthly.csv

| Fields | Meaning |
|---|---|
| source, series_id | JODI-Oil; stable `JODI-OIL.{economy}.{product}.CLOSTLV.KBBL.M` |
| country_id, geography_id, country_name, geography_type | Source ISO alpha-2 economy code, stable integration ID, official name, country/economy classification; no US states or regional totals |
| observation_month, frequency | Calendar month of measurement, monthly |
| product_code, product_definition, inventory_definition | CRUDEOIL, GASOLINE or GASDIES; definitions from official JODI docs; month-end closing stocks; Austria crude explicitly includes NGL from January 2016 |
| stock_scope | Intended primary national-territory scope, with India-specific observed scope transition |
| government_stock_coverage, commercial_only | Actual government inclusion not individually verified; commercial-only scope not established; never assume SPR-excluding |
| original_value, original_units | Exact source CSV value token; KBBL = thousand barrels |
| inventory_million_barrels, conversion_method | Source KBBL divided by 1000; no generic mass density conversion |
| source_assessment_code, source_quality_status | 1 reasonable comparability; 2 consult metadata/caution; 3 unassessed; 4 under verification |
| missingness_flag | `not_reported` (-), `not_applicable` (N/A), `unit_not_applicable` (x), `conversion_factor_unavailable` (..), or explicit blank flag |
| methodology_change_flag, validation_flag, definition_caveat | Source-note stock/reporting breaks, with product-specific or potential-product-scope labels; negative-level flag and Russian/Austrian definition warnings; selective, not exhaustive |
| country_note_refs | Organization/sheet and original Excel row references into country_notes.csv |
| retrieved_at | UTC retrieval completion, distinct from public release |
| dataset_snapshot_id, vintage_id | Hash of complete ordered retrieval-run evidence (URLs, raw checksums, retrieval times); local snapshot, not a claimed original-release vintage |
| source_dataset_version, source_dataset_update_date | Empty unless explicitly supplied and verified; annual CSV contains no embedded version/update date |
| source_update_scope, source_file_http_last_modified | Unknown published update date; HTTP Last-Modified preserved at file scope only |
| release_date, release_datetime, release_timezone, release_precision | Empty/unknown; no original observation release evidence recovered |
| availability_limitation | Current revised history cannot reconstruct original historical information availability |
| raw_file, raw_sha256, raw_row_number, source_url | Exact raw source bytes and checksum; 1-based original CSV line number with header counted |

## Separate tables

- `source_inventory_units.csv`: selected CLOSTLV/STOCKCH records in all source units, preserving original dimensions, tokens, assessment, source row and raw provenance. Numeric CONVBBL is a conversion factor, KTONS mass, KL thousand kilolitres, KBD a rate; these are not additional inventories. Do not sum units. Canonical levels use only KBBL, including its source missingness. This table can support a later, separately audited fallback for countries with numeric mass stocks but missing volume conversion.
- `changes_monthly.csv`: source stocks plus previous month/level, consecutive change, previous assessment and change flag. Only adjacent calendar months with two numeric, nonnegative levels are used; documented methodology-break bridges are suppressed. Positive build, negative draw. Reported STOCKCH KBBL and its assessment/provenance remain separate from derived differences. Difference >1 million barrels is a review flag, not automatic deletion or replacement. No cumulative change reconstructs missing levels.
- `coverage.csv`: per economy/product numeric dates/counts, explicit missing source rows, absent calendar rows, full dataset-window missing share, missing within numeric span, longest contiguous numeric run, trailing missing months and calendar-month age relative to retrieval (not a publication lag), assessment counts and positive/zero/negative counts. Country participation scores are not these stock-specific counts.
- `priority_coverage.csv`: all available source rows for user-priority economies/products, including zero-numeric coverage. `long_history_candidates.csv`: non-US histories with at least 120 **positive** numeric months, excluding all-zero placeholders from this candidate screen; eligibility for inspection, not a predictor ranking or model-input decision. The raw numeric values and zeros remain collected.
- `quality_flags.csv`: missing source values, non-1 assessment, negative/zero or extreme levels, large changes and documented breaks. Source values remain untouched.
- `absent_source_months.csv`: source rows absent within the full dataset window, not stock observations. `unit_comparison_flags.csv`: direct volume discrepancy review between KBBL and KL (>1 million barrels and >5%); does not use assumed mass density.
- `jodi_us_monthly_comparison.csv`: JODI US subset, separate from EIA weekly and with JODI scope/availability limitations.
- `country_notes.csv`: official note text/type plus organization and row provenance; `economy_identifiers.csv`: official names and verified supplements. Serbia RS is absent from the older JODI name workbook; its name/country status is corroborated by official UN M49, with RS interpreted under JODI's documented ISO alpha-2 convention. Metadata source-date limitations remain explicit.
- `source_submission_availability.csv`: untouched values extracted from the official general monthly availability workbook, not a stock-specific completeness claim.
- `annual_file_audit.csv`: full rows scanned, selected rows, observation months, URL, bytes and checksum for every annual source file. Linked-year/annual-file completeness is checked against the preserved index. No pagination applies to full CSV files.
- `pilot_crude_monthly.csv`, `pilot_validation.json`: small live crude validation pilot, distinct from synthetic tests.
- `validation_summary.json`: actual machine-readable checks and counts. `snapshots/*.csv.gz`: complete local processed stock snapshots retained for later comparisons; raw retrieved versions and run manifests are never replaced.
- `methodology_events.csv`: annotated country-product-month boundaries with country-note and raw references. Potential product-scope flags conservatively suppress changes across the boundary without changing reported stock levels.

Future integration may join economy ID, observation month and monthly frequency while retaining product/stock definitions, quality, government scope and source/vintage provenance. Do not splice into EIA weekly rows or sum overlapping sources. No regional/global totals are produced.
