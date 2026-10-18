# Data dictionary and integration contract

|Field|Meaning|
|---|---|
|source|Official publisher EIA.|
|source_series_id|Exact PET legacy series ID, or archive Table2 measurement/geography ID.|
|geographic_id|US or PADD1..PADD5, per config/geographies.csv.|
|geographic_name|Human-readable region.|
|geographic_level|national or PADD. Never aggregate both levels together.|
|measurement_id|Distinct crude_inputs, crude_inputs_refiner_blender, gross_inputs, utilization, operable_capacity, operable_capacity_stream.|
|measurement_definition|Source-specific measurement scope.|
|observation_period|Weekly YYYY-MM-DD week ending; monthly YYYY-MM; annual YYYY as of January 1.|
|observation_date|Normalized weekly end, monthly first-day period key, annual January 1; not publication date.|
|frequency|weekly, monthly, annual, never silently combined.|
|source_period_label|Original spreadsheet date label, preserved before normalization.|
|original_value|Original reported value/token as string, including missing markers.|
|original_units|Published unit; monthly refiner-only crude is thousand barrels/month.|
|standardized_value|Numeric percent unchanged; thousand daily rates /1000; annual b/d /1,000,000; monthly volumes / actual calendar days /1000.|
|standardized_units|million barrels/day or percent.|
|capacity_basis|calendar_day or stream_day for capacity; empty for other measurements.|
|observation_type|weekly_estimate, reported_latest_revised, or archived_weekly_estimate; estimates are not forecasts.|
|retrieved_at|Actual UTC retrieval timestamp from local source manifest.|
|report_release_at|Verified report release only, otherwise null.|
|release_timestamp_precision|unknown or date; clock time not assumed.|
|availability_date|Verified release date if known; null in latest histories. Date-only must be conservatively gated.|
|report_vintage_id|Latest-history snapshot SHA prefix or verified WPSR release ID.|
|vintage_class|latest_history versus archived_report.|
|raw_file|Project-relative untouched raw source reference.|
|raw_sha256|Full SHA256 of source file.|
|missingness_flag|True when source value is missing, never replaced with zero.|
|methodology_change_flag|unassessed; no exhaustive change-date mapping claimed.|
|methodology_review_status|not_exhaustively_reviewed; review anomalies with source notes.|
|source_label|Published workbook measurement/unit label.|
|missing_interval_before|True if predecessor is nonconsecutive within this source series.|

## Integration keys
Use measurement_id + geographic_id + frequency + observation_period + capacity_basis + vintage_class + report_vintage_id as the record key. Geography codes are stable; national totals and PADD components are alternative levels. Source-series IDs remain attached to distinguish reporting populations. Null availability forbids a claim of historical availability. Select a vintage before joining future supply/inventory modules; do not merge these projects in this task.

## Derived tables
Original provenance is retained alongside change_value, change_units, lag_observations, prior_observation_period, prior_raw_sha256 and change_missing_reason. Weekly crude changes use one/four exact consecutive weeks. Utilization changes are percentage points. Capacity changes use consecutive periods within frequency and basis. Missing source values propagate. No interpolation, outage labeling or surprise labeling.

## Provenance and validation
The safe raw manifest records URL, non-secret parameters, actual retrieval time, bytes and SHA256. Full histories are single-workbook downloads with no server-side pagination; API pagination is implemented separately. collection_index.json selects raw versions used in the latest build. Checks compare reported rounded ratios and complete five-PADD sums only; percentages are never summed. Range/discontinuity flags retain values.
## Archive and international pilot additions

The existing core schema and keys remain intact. Archive observations add report_id, source_url, period_role (current/comparative), release_date_evidence, release_evidence_raw_file/checksum, release_time and release_timezone (empty unless verified). report_vintage_id adds a source-table hash to report_id, preserving changed archived versions. Releases retain table URL/title/raw provenance and, where the CSV omits the month, explicit PDF heading evidence. See vintage_interface.md. Date-only eligibility requires a strictly earlier civil date in the Eastern release calendar.

The separate JODI sample preserves original CSV dimensions, product/flow/unit codes, assessment code/label, missing_token, country_definition_flag and pilot_status. CONVBBL rows have value_role=conversion_factor and must not be treated as intake levels. KBD/KBBL standardize to million barrels/day; KL/KTONS/factors retain native units. No universal density conversion. Geographic IDs use ISO2:xx; no US/PADD tables are merged. Unknown report availability remains null/empty. Sample years do not establish a continuous min-to-max history.
