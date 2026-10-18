# Output contract, version 1

International monthly extension is documented separately in [JODI output contract](jodi_data_dictionary.md). The EIA weekly interface below is preserved.

CSV UTF-8, one header row, ISO dates/timestamps. Empty fields mean unknown or unavailable, never zero. Stocks are levels, not barrels/day. Standardized levels and derived changes use **million barrels**.

| Field | Meaning |
|---|---|
| source / series_id | EIA and exact workbook source identifier |
| geography_id / geography_name | Stable integration key `US` or `US-OK-CUSHING`, plus readable name |
| product_definition / inventory_category | Explicit stock definition; commercial or strategic |
| parent_series_id | Cushing points to WCESTUS1; blank otherwise; never add parent and component |
| observation_period / frequency | Source week ending ISO date; weekly; no release date inferred |
| original_value / original_units | Source numeric value/token and magnitude; XLS numeric lexical formatting may normalize, exact bytes remain raw |
| inventory_million_barrels | Thousand barrels divided by 1,000; archived million-barrel values unchanged |
| retrieved_at | UTC ISO retrieval timestamp; not publication time |
| release_date | Explicit report publication date from archived page only |
| release_datetime / release_timezone | Blank: exact time/timezone not recovered |
| release_precision | `date` for recovered archived reports; `unknown` for histories |
| vintage_id | `snapshot:<retrieved_at>` for histories; `WPSR:<release_date>` for archived reports |
| raw_file / raw_sha256 | Relative local source file and SHA-256 of exact bytes |
| release_evidence_file / release_evidence_sha256 | Archived page proving publication date; archive rows only |
| missingness_flag | `source_missing` for recognized unavailable/withheld tokens, blank for numeric values |
| methodology_change_flag | Commercial crude January 2005 lease-stock exclusion boundary; blank does not prove no methodology changes |

Tables: `inventory_weekly.csv` uses the most recent complete retrieval per series. `snapshots_weekly.csv` retains every retrieved history. `archive_vintages_weekly.csv` keeps reported values separate, keyed by source, series, observation and report vintage; repeated retrievals of one report remain in raw files and the processed table selects the latest retrieval. `archive_comparison.csv` links periods and series and computes latest minus archived value, without backdating the latest value.

`changes_weekly.csv` preserves history provenance and adds previous observation period, interval days, consecutive change and four-week change. Positive = build, negative = draw. Consecutive changes require adjacent numeric observations seven days apart; four-week changes require four consecutive seven-day steps and five nonmissing stock levels. Source irregular intervals are flagged, not deleted. No seasonal baselines or surprises are calculated.

`missing_observations.csv` lists absent Friday dates within actual source coverage; they are not fabricated stock rows. `coverage.csv`, `validation_flags.csv` and `validation_summary.json` describe checks and coverage. No observations are expected before a series' actual start. Validation thresholds (20-million-barrel changes, 1,000-million-barrel levels) are review heuristics, not automatic deletions.

Integration with WTIGlobalSupply should join explicitly on geography_id, observation_period and frequency, retaining definitions, units and vintage provenance. For timing-sensitive research use recovered report vintages with date precision limitations, or dated snapshots available after retrieval. Never treat revised history with unknown release availability as a historical information set. No integration or supply workspace edits are performed here.
