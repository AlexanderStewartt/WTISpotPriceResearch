# WTIGlobalInventory handoff

## Current location: Desktop relocation

Relocated on 2026-10-10 to `C:\Users\admin\Desktop\WTIGlobalInventory`. Open this folder in VS Code and use `.venv/Scripts/python.exe`. The OneDrive location described below is historical. The complete original 186 files (1,585,370,165 bytes), including hidden/ignored files, raw data, manifests and logs, matched relative paths, sizes and SHA-256 checksums. No `.env` or virtual environment existed in the source. The Desktop folder and files are independent, with no shortcuts, links or reparse points.

A new Desktop `.venv` uses Python 3.11.7 and the original 22 runtime package versions, recorded in `logs/relocation_runtime_versions.txt`; `pip check` passed. Both offline rebuilds ran through the full 21-test suite with HTTP requests blocked: zero failures/errors in 122.790 seconds. All original file bytes still matched afterward; the regenerated gzip snapshot had identical decompressed content and its original compressed bytes were restored. Verification evidence is in `logs/relocation_offline_tests.txt`, `logs/relocation_test_summary.json`, `logs/relocation_verification.json` and `logs/relocation_original_file_manifest.json`. No new petroleum data was downloaded. Windows blocked the authorized Recycle Bin removal because another process held the original folder open. The original remains intact (all 186 source files rechecked by SHA-256); neither copy was force-deleted. Details are in `logs/relocation_removal.json`. Close sessions/terminals holding the OneDrive folder before retrying its authorized removal, and reconfirm both resolved paths and source stability first. Continue work only in Desktop to avoid divergent copies.

For future exact environment reproduction, install `requirements.txt` with `-c logs/relocation_runtime_versions.txt`. Old absolute OneDrive paths in other documents are historical prose, not executable configuration. Run all further work from the Desktop copy.

Status verified from local code, documentation and outputs on 2026-10-10. This handoff request changed only this file: no downloads, dataset rebuilds, tests or new implementation were performed. Test outcomes below are from the completed collection work.

## Purpose and boundaries

Standalone official petroleum-inventory research library for later WTIFuturesPricing use. Completed EIA weekly U.S. core and separate JODI monthly country/economy collection. No price model, forecasting, supply/demand collection, predictor selection or integration with WTIGlobalSupply. Do not modify other projects. Read `AGENTS.md` first: its authorized JODI continuation supersedes the earlier prohibition on international collection.

Keep products, commercial/strategic categories, frequencies and sources separate. Cushing is a component of U.S. commercial crude, not additional inventory. JODI U.S. monthly rows are comparison data, never additive to EIA weekly stocks. Do not sum stocks across time, fill missing countries with zero, label a partial panel global inventories, or assume country definitions are identical. Positive inventory change means build; negative means draw. Changes are not expectation-based surprises.

## Workspace and relocation

Confirmed current workspace: `C:\Users\admin\OneDrive\WTIGlobalInventory`. Intended copy: `C:\Users\admin\Desktop\WTIGlobalInventory`. The previously proposed `C:\Users\admin\Projects\WTIGlobalInventory` did not exist at collection time. Confirm the active path again before writing; after copying, work only on the Desktop copy.

```text
AGENTS.md, README.md, requirements.txt, .gitignore, .env.example
config/                 EIA and JODI source configuration
src/collectors/         official download transports
src/cleaning/           parsing, definitions, conversions and changes
src/analysis/           validation and JODI reporting/charts
src/pipeline.py         EIA entry point
src/jodi_pipeline.py    separate JODI entry point
data/raw/               immutable EIA downloads and manifest.jsonl
data/raw/jodi/          immutable JODI downloads, manifest.jsonl, runs/
data/processed/         U.S. weekly outputs
data/processed/international/   country-month outputs and snapshots/
charts/                 two U.S. charts; international/ contains six charts
notes/                  source evidence, dictionaries, decisions and validation
tests/                  eight EIA and thirteen JODI tests
logs/                   local working records, not authoritative outputs
```

No hard-coded old workspace path was found in `src/`, `tests/` or `config/`. Both collectors derive ROOT from their own file location; raw references, preservation-baseline keys and run membership are project-relative. Windows backslashes in some generated run references are compatible with the planned Windows relocation. Old absolute paths remain as historical text in `README.md`, `notes/decisions.md`, `notes/jodi_source_inventory.md`, `notes/jodi_validation_tests.md` and this handoff. They do not control execution; update current-location prose later if useful without erasing historical evidence.

Copy the entire project, especially all of `data/raw/` including manifests and JODI `runs/`: raw data is git-ignored, so a code-only copy/checkout is insufficient for offline rebuilds or live-file tests. Ensure OneDrive files are fully available locally before copying. Do not reuse a moved virtual environment; create one at the destination. Python observed here: 3.11.7. Dependencies are in `requirements.txt`; `config/sources.yaml` is JSON-compatible YAML parsed with json, requiring no YAML package. No runtime pypdf dependency is needed (it was used only for one-time PDF evidence inspection).

## Implemented collection and actual data

EIA: `src/collectors/eia.py`, `src/cleaning/inventory.py`, `src/analysis/validation.py`, `src/pipeline.py`, configured by `config/sources.yaml`. Credential-free official XLS histories plus archived WPSR pages/CSV/PDF. Downloads use checksummed immutable files, caching, bounded retries/timeouts and dated snapshots. Official history URL pattern: `https://www.eia.gov/dnav/pet/hist_xls/{series_id}w.xls`; exact evidence/URLs are in `notes/source_inventory.md` and local manifests. API endpoints were assessed, but API transport/pagination were not implemented or live-tested.

All five series are weekly week-ending observations (Friday convention checked), source thousand barrels divided by 1,000 into million barrels. Full earlier history is retained:

| Series | Geography/definition | First–last observation | Rows | Rows since 2000 |
|---|---|---|---:|---:|
| WCESTUS1 | U.S. commercial crude excluding SPR; lease stocks excluded from Jan 2005 | 1982-08-20–2026-10-02 | 2,297 | 1,396 |
| WCSSTUS1 | U.S. SPR crude, separate from commercial | 1982-08-20–2026-10-02 | 2,297 | 1,396 |
| WDISTUS1 | U.S. distillate, all sulfur grades; excludes regional federal/state product reserves | 1982-08-20–2026-10-02 | 2,297 | 1,396 |
| WGTSTUS1 | U.S. motor gasoline including blending components; separate ethanol excluded | 1990-01-05–2026-10-02 | 1,918 | 1,396 |
| W_EPC0_SAX_YCUOK_MBBL | Cushing commercial crude excluding SPR; national/PADD 2 component | 2004-04-16–2026-10-02 | 1,090 | 1,090 |

Total 9,899 latest observations; 31 raw files retained. Canonical `data/processed/inventory_weekly.csv`; companion `snapshots_weekly.csv`, `archive_vintages_weekly.csv` (15 rows), `archive_comparison.csv`, `changes_weekly.csv`, `coverage.csv`, `missing_observations.csv`, `validation_flags.csv`, `validation_summary.json`. Changes include consecutive reported and spacing-supported four-week changes. U.S. charts: `charts/stock_levels.png`, `charts/inventory_changes.png`.

JODI: `src/collectors/jodi.py`, `src/cleaning/jodi.py`, `src/analysis/jodi_reporting.py`, `src/jodi_pipeline.py`, configured by `config/jodi_sources.json`. Official index `https://www.jodidata.org/oil/database/data-downloads.aspx`; annual CSV files under `https://www.jodidata.org/_resources/files/downloads/oil-data/annual-csv/primary/` and `secondary/`. Historical filenames are YYYY.csv; 2026 filenames are primaryyear2026.csv/secondaryyear2026.csv. Download URLs are discovered from the official index, not fabricated. Manual, code guide, country notes, availability and participation evidence are preserved; exact links in `notes/jodi_source_inventory.md`.

All 50 linked annual primary/secondary files from 2002–2026 collected after six-economy 2025 crude pilot passed (72 rows, 60 numeric, 12 China missing). Bounded three-worker downloads; immutable complete-run manifests pin index, metadata and file membership. Rebuild scans 22,526,400 original rows; preserves 1,039,680 selected source-unit/flow rows separately. Canonical 103,968 country-month-product closing-stock rows span Jan 2002–Jul 2026 across 118 economies; 68,335 numeric, 35,633 explicitly missing. 101 economies have any numeric stocks, 92 any positive stocks. Numeric counts include zeros and flagged negatives, so they are not all usable physical observations.

| Product code | Definition | Economies with numeric stocks | Numeric observations |
|---|---|---:|---:|
| CRUDEOIL | Crude including lease condensate, generally excluding NGL | 95 | 21,976 |
| GASOLINE | Motor and aviation gasoline | 100 | 23,125 |
| GASDIES | Automotive and other gas/diesel oil | 101 | 23,234 |

Flow CLOSTLV is end-month closing stocks; source STOCKCH remains separate from level-derived changes. Canonical KBBL/1,000 gives million barrels. Original values, units and alternative KTONS/KL/CONVBBL representations remain in `source_inventory_units.csv`; do not count them as additional inventories or invent mass-density conversions. Country identifiers follow JODI ISO alpha-2 convention. Country stocks stay separate, with no regional aggregate. Government holdings may be included; commercial-only/strategic-excluding scope is not generally established. Preserve national-territory versus ownership/obligation caveats.

Priority coverage for all three products: Japan, South Korea, Germany, France, Italy, Spain, Netherlands, UK, Canada and U.S. have 295 numeric months each, Jan 2002–Jul 2026, no interior gaps. China has zero numeric closing stocks (295 missing months per product). India has 181 numeric months per product, Mar 2011–Mar 2026, no interior gaps, 114 source-missing rows and four trailing unavailable months. No 2000–2001 files were linked.

Key international outputs under `data/processed/international/`: `inventory_monthly.csv`, `changes_monthly.csv`, `source_inventory_units.csv`, `coverage.csv`, `priority_coverage.csv`, `long_history_candidates.csv` (positive-history inspection candidates, not WTI predictors), `jodi_us_monthly_comparison.csv`, `quality_flags.csv`, `unit_comparison_flags.csv`, `absent_source_months.csv`, `methodology_events.csv`, `annual_file_audit.csv`, `country_notes.csv` (579 records), `economy_identifiers.csv` (118), `source_submission_availability.csv`, pilot files and `validation_summary.json`. `unclassified_geographies.csv` is header-only after resolving Serbia. Gzip canonical snapshots are under `snapshots/`. Latest full cohort ID: `JODI:9541471d88d390aa333683be`; full-run file `data/raw/jodi/runs/2026-10-10T190557.665238_0000_full.json`.

## Availability, decisions and unresolved issues

EIA recovered 15 archived stock values across explicit publication dates 2025-01-02, 2025-01-08, 2025-01-15 (measurement dates 2024-12-27, 2025-01-03, 2025-01-10). All matched latest values in this retrieval. Date precision only: no exact public times/timezones. Accessible archives can have corrections; these are retained-report evidence, not guaranteed unchanged first-release bytes. Latest revised series have unknown historical release availability. EIA monthly candidates were assessed only; monthly Cushing is unverified.

JODI recovered zero original observation release dates, exact public times, embedded dataset versions or first-release vintages. HTTP Last-Modified/ETag are file transport evidence, not observation publication dates. The local snapshot is a cohort of separately retrieved files, not an atomic JODI release. Future refreshes preserve retrieval vintages only. Broad source submission availability is not product-specific stock coverage.

Material definitions/fixes: India expands from refinery-only to refinery plus PSU marketing stocks in May 2020, still lacking complete private stocks; Austria crude includes NGL from Jan 2016; Hungary excludes pipelines/service-station stocks from Jan 2004. Selective country/product methodology events suppress change bridges, including conservative potential breaks where scope is unspecified. Russia has an undated note about excluding unexplained reserves; no effective date invented. The older name workbook omitted Serbia RS; explicit config supplement uses JODI's documented coding convention and official UN country-name/status evidence.

EIA: no hard errors or explicit numeric missing tokens; 101 absent expected Friday rows (six each commercial crude/SPR/distillate, 83 Cushing), gasoline none. Cushing is sparse through 2007; changes do not bridge gaps. 49 review flags (48 interval, one large build). Commercial crude +21.563 million barrels on 2021-02-26 was corroborated against official archived 2021-03-03 Table 4; retained without causal claims.

JODI: no hard errors; 462 absent country-product months distinct from explicit missing values. 31,929 non-1 assessment flags; 11,931 zero-stock review flags; 96 large-change flags; 50 methodology-break flags; eight negative levels retained in Belize/Ecuador/Malta/Venezuela with changes touching them suppressed. 1,223 derived/reported STOCKCH differences exceed 1 million barrels. Largest reviewed anomalies include Russia crude Dec 2005 and unassessed South African products; no arbitrary repairs. Priority India/Italy large changes match reported STOCKCH. Zero material KL/KBBL comparison flags. Assessment codes 1–4 retained; null tokens and meanings documented in the dictionary. Country-note coverage is selective, not exhaustive. No data imputation or cross-source splicing.

## Verification already run

Eight EIA tests passed, and final dedicated thirteen-test JODI suite passed. Live-file checks include source parsing/metadata, unit conversion, uniqueness, date/frequency checks, checksummed raw integrity, annual-file completeness against preserved official index, and network-blocked full offline rebuilds. JODI rebuild verified 63 manifest files. Existing U.S. outputs/charts matched `notes/us_preservation_baseline.json` throughout international work. Do not reset that baseline merely to make a test pass.

Separate synthetic fixtures exercise gaps/missing values, sign/calendar adjacency, methodology bridges, negative-level handling, rejected duplicates/units/tokens, wrong metadata keys and corrupted checksums. Cached JODI assess/pilot and `python -m compileall -q src tests` passed. Both U.S. and all six international charts were visually inspected. No live API test or comprehensive historical-vintage recovery is claimed. Evidence: `notes/validation.md`, `notes/jodi_validation.md`, `notes/jodi_validation_tests.md`.

## Commands and credentials

PowerShell setup after copying (run from destination; a new .venv is optional but recommended):

```powershell
Set-Location 'C:\Users\admin\Desktop\WTIGlobalInventory'
Get-Location
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Commands below use `python`; activate that environment or substitute `.\.venv\Scripts\python.exe`. No activation is required with the explicit interpreter path.

```powershell
# EIA assessment, pilot, collection; cached by default
python -m src.pipeline assess
python -m src.pipeline collect --first
python -m src.pipeline collect
# JODI assessment, pilot, full collection; cached by default
python -m src.jodi_pipeline assess
python -m src.jodi_pipeline pilot
python -m src.jodi_pipeline collect
# New dated retrievals: only when a refresh is intended
python -m src.pipeline collect --refresh
python -m src.jodi_pipeline collect --refresh
# Offline rebuilds: write processed outputs/charts; no network
python -m src.pipeline rebuild
python -m src.jodi_pipeline rebuild
# Validation: includes live-file tests and rebuilds that write outputs
python -m unittest discover -s tests -p test_inventory.py -v
python -m unittest discover -s tests -p test_jodi.py -v
python -m unittest discover -s tests -v
python -m compileall -q src tests
```

Tests require complete local raw downloads. Full JODI rebuild reads large files; allow minutes and sufficient RAM/disk. A future EIA refresh legitimately changes the old preservation-baseline comparison: review/version intentional changes explicitly before updating its test contract.

Only credential variable is `EIA_API_KEY`. Optional project-root `.env` is read by EIA collect via `load_env()`, recognizing EIA_API_KEY= lines; existing process environment wins through setdefault. `.env.example` contains a placeholder; `.env` and raw/log files are ignored. Implemented downloads do not require or transmit this key; JODI needs no credentials/account. Do not print keys, inspect/export credential-bearing raw responses into handoffs, or copy secrets into documentation. Local environment variables/installed dependencies will not relocate automatically.

## Recommended next task

After confirming the Desktop copy and complete raw tree, the highest-value next research task is a dedicated EIA archived-report availability/vintage expansion, still without modeling. Read `notes/source_inventory.md`, `config/sources.yaml`, `src/cleaning/inventory.py` and the current three-report archive pilot. Select a bounded historical release range, confirm explicit publication/measurement dates and stock table layout, then extend only the five inventory rows. Preserve CSV/PDF/page evidence and distinct vintages, retain date-only precision where necessary, compare against current histories without overwriting them, and document corrected-archive limitations. Validate a small layout-diverse pilot before expansion. Obtain authorization for that new work; this handoff does not authorize downloads or implementation. JODI country scope/anomaly review is a separate follow-up, guided by `priority_coverage.csv`, `country_notes.csv`, `methodology_events.csv` and quality flags; collection does not establish predictive relevance.

Documentation index: `README.md`; `notes/source_inventory.md`, `notes/data_dictionary.md`, `notes/decisions.md`, `notes/monthly_assessment.csv`, `notes/international_next_stage.md` (historical initial assessment plus continuation status); `notes/jodi_source_inventory.md`, `notes/jodi_data_dictionary.md`, `notes/jodi_validation.md`, `notes/jodi_validation_tests.md`.
