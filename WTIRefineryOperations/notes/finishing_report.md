# First-stage finishing report

This is the first-stage snapshot. For completed follow-up review, archives and JODI pilot, see followup_report.md and followup_verification.json.

Completed 2026-10-10 in `C:\Users\admin\Projects\WTIRefineryOperations`. Opened workspace was `C:\Users\admin\OneDrive\WTIGlobalRefineryOperations`, empty. Requested directories, AGENTS.md, README, dependencies, ignore rules, placeholder credentials, collectors, cleaning, analysis, tests, notes and four charts were created. No separate supply/inventory project was modified.

## Verified live collection
49,458 observations from 66 official EIA public history downloads, covering US and all five PADDs. 49,434 numeric observations and 24 source missing records. Earlier histories were retained. Exact source IDs, endpoints and each geography?s count/start/end are in config/sources.yaml, notes/source_inventory.md and data/processed/coverage.csv.

|Frequency|Measurement|Records across six geographies|Earliest period|Latest period|
|---|---|---:|---|---|
|annual|operable_capacity|270|1982|2026|
|annual|operable_capacity_stream|270|1982|2026|
|monthly|crude_inputs|1,554|2005-01|2026-07|
|monthly|crude_inputs_refiner_blender|3,522|1961-01|2026-07|
|monthly|gross_inputs|2,994|1985-01|2026-07|
|monthly|operable_capacity|2,994|1985-01|2026-07|
|monthly|utilization|2,994|1985-01|2026-07|
|weekly|crude_inputs|11,128|1982-08-20|2026-10-02|
|weekly|gross_inputs|11,424|1990-01-05|2026-10-02|
|weekly|operable_capacity|6,182|1990-01-05|2026-10-02|
|weekly|utilization|6,126|1990-11-02|2026-10-02|

## Definitions, units and coverage limits
Crude inputs, refinery-and-blender crude inputs, and gross atmospheric distillation inputs remain separate measurements. Published operable utilization is percent; changes are percentage points. Flows/capacity standardize to million barrels/day. Original units and monthly volume-to-daily conversions remain documented. Calendar-day and stream-day capacity are separate; annual observations represent January 1. Weekly estimates and monthly reported/revised observations remain separate.

Regional weekly capacity/utilization begins 2010-06-04, so 2000?2010 is not filled. Refiner-only monthly crude starts 2005-01; earlier coverage is supplied only as separately defined refinery-and-blender data. Weekly crude has historical source gaps. Annual 1996/1998 capacity is missing due to omitted EIA-820 surveys. No interpolation or percent clipping.

## Actual release/vintage recovery
96 archived WPSR Table 2 observations recovered for six geographies, four measurements and four dates (2025-01-03, 2024-12-27, 2024-01-05, 2023-01-06), in the report explicitly released 2025-01-08. Precision is date-only; no exact time recovered. Comparative dates do not establish original-release vintages. Archived CSV values remain in a separate table.

Capacity report pages verify release 2025-06-20 for January 1, 2025 and release 2026-06-26 for January 1, 2026. Report release metadata only: no archived annual values recovered. No PSM archived vintage values recovered. Latest histories retain null publication dates rather than inheriting these dates. Snapshot retrieval times and checksums are preserved for future vintages.

## Verification actually run
National pilot completed before full regional histories. All core raw checksums passed. 6,299 complete five-PADD/national flow or capacity comparisons, zero material differences above rounding tolerance. 9,117 same-frequency matched utilization checks; 107 threshold flags (92 national weekly pre-2000, 15 PADD4 monthly residuals; five post-2000 flags are rounding-compatible, but August 1997 is -0.915385 pp and unresolved). Zero target-period weekly flags. No changes were forced to remove residuals.
Structural validation reports 0 errors and 417 review flags (includes gaps, retained out-of-range values and large changes, not all confirmed errors). See validation_issues.csv for details. No exhaustive definition-change audit is claimed.

12 tests passed: numeric/missing parsing, units, monthly leap-year rate conversion, sourcekey rejection, annual as-of parsing, one/four-week gap guards, explicit release parsing, unknown/date-only availability, API pagination/incomplete-page rejection, and live national/regional accounting. Synthetic fixtures are under tests/fixtures; API access is synthetic-tested only. Core offline rebuild ran successfully with network requests disabled and reproduced identical checksums for the core history and three derived tables. Archived-vintage uniqueness, regional sums and matched utilization checks also passed. All 107 raw-manifest checksums passed, including metadata and archive source files. Source and test modules compiled successfully. Four saved PNG charts were visually inspected: national inputs, national/PADD utilization, PADD crude inputs with Midwest/Gulf emphasis, and annual calendar-day capacity.

## Commands
Run in the project root with Python 3.11+:

```powershell
python -m pip install -r requirements.txt
python -m src.pipeline assess
python -m src.pipeline pilot
python -m src.pipeline collect
python -m src.pipeline archive-pilot
python -m unittest discover -s tests -v
```

Fresh immutable retrieval: append `--refresh` to assess, pilot, collect and archive-pilot. Offline core rebuild:

```powershell
python -m src.pipeline rebuild
```

Optional credential-enabled pilot: `python -m src.pipeline api-pilot`. Set EIA_API_KEY in the ignored project .env or local environment, never in chat. No key was available and no live authenticated API verification occurred. Public collection did complete.

## Next extension
Expand official WPSR and PSM archived report vintages and verified release timestamps. JODI monthly international intake is assessed in source_inventory.md but not implemented. Product output, event-backed outage/maintenance data and crack spreads remain later extensions. Stable geography, periods, definitions, units, availability, vintage and provenance fields provide the future supply/inventory integration interface; no projects were merged.