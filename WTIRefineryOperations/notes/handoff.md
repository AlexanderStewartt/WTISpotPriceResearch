# WTIRefineryOperations handoff

Inspected 2026-10-10. Confirmed workspace: `C:\Users\admin\Projects\WTIRefineryOperations`. Intended copy: `C:\Users\admin\Desktop\WTIRefineryOperations`. Paths below are relative to the project root. This handoff was created by inspecting existing code, documentation, processed outputs, and recorded verification; no collection, rebuild, or new tests were run for this handoff.

## Purpose and boundaries

Standalone historical refinery-operations module for WTIFuturesPricing research: official EIA U.S./five-PADD crude inputs, gross atmospheric distillation inputs, published operable utilization, and operable capacity. Keep weekly, monthly, annual, latest revised histories, and archived report vintages separate. Do not modify supply/inventory workspaces, build price models or forecasts, infer outages/spare capacity from utilization, or implement product outputs, crack spreads, detailed maintenance, or individual-refinery collection without a new task.

The original first-stage EIA collection is substantially complete within available source coverage. Subsequent work expanded report vintages and added an explicitly authorized, separate JODI intake pilot. `notes/followup_report.md` and the follow-up verification supersede older first-stage statements that no PSM vintages/JODI pilot existed. Original requirements remain in `AGENTS.md`.

## Structure and implementation

Root: `AGENTS.md`, `README.md`, `requirements.txt`, `.gitignore`, `.env.example`; folders: `config/`, `src/{collectors,cleaning,analysis}/`, `data/{raw,processed}/`, `notes/`, `charts/`, `tests/`, `logs/`. This workspace was not a Git repository when inspected; ignore rules alone do not provide version control.

- `src/pipeline.py`: source assessment, national pilot, full core collection, offline rebuild, optional authenticated API pilot, original archive pilot.
- `src/collectors/eia.py`, `api.py`, `store.py`: official series discovery/public XLS downloads; optional EIA series-ID API pagination; timeouts, bounded retries, checksum-verified caching, immutable raw versions and safe manifests. Raw responses must never be printed because they may echo credentials.
- `src/cleaning/normalize.py`: verifies workbook series/measurement labels, parses numeric/missing values, normalizes periods and units while preserving originals. Monthly date markers become month periods; annual capacity dates become January 1 as-of dates.
- `src/analysis/reports.py`: coverage, structural/provenance/accounting checks, derived changes, and four charts. Weekly changes require exact one-/four-week spacing; utilization changes are percentage points; capacity changes retain compatible definitions.
- `src/analysis/utilization_review.py`: separate fresh-source PADD4 review and rounding-sensitivity analysis.
- `src/collectors/archives.py`: original WPSR/annual release pilot. `vintages.py`: expanded WPSR/PSM archive collection, offline parsing, validation and conservative availability example. Handles older headers, explicit period evidence, erroneous HTTP-200 pages, and rejects conflicting release evidence.
- `src/collectors/jodi_pilot.py`: separate sampled-year REFINOBS intake pilot, conversion checks and country metadata; no full international rollout.

Configuration: `config/sources.yaml` contains exact EIA IDs/download URLs; `config/geographies.csv` defines US and PADD1–5 boundaries. Full definitions/interface: `notes/source_inventory.md`, `data_dictionary.md`, `vintage_interface.md`; decisions: `notes/decisions.md`.

## Actual core datasets

`data/processed/latest_history.csv`: **66 official EIA public-XLS series, 49,458 rows, 49,434 numeric, 24 missing**, across US and PADD1 East Coast, PADD2 Midwest, PADD3 Gulf Coast, PADD4 Rocky Mountain, PADD5 West Coast. Counts below aggregate the six geographies; exact series coverage is in `data/processed/coverage.csv`.

| Frequency / measurement | Rows | Actual coverage |
|---|---:|---|
| Weekly crude inputs | 11,128 | US starts 1982-08-20; PADDs 1992-09-11; through 2026-10-02 |
| Weekly gross inputs | 11,424 | 1990-01-05–2026-10-02 |
| Weekly operable capacity | 6,182 | US starts 1990-01-05; PADDs 2010-06-04; through 2026-10-02 |
| Weekly utilization | 6,126 | US starts 1990-11-02; PADDs 2010-06-04; through 2026-10-02 |
| Monthly refiner-only crude inputs | 1,554 | 2005-01–2026-07 |
| Monthly refinery-and-blender crude inputs | 3,522 | US starts 1961-01; PADDs 1981-01; through 2026-07 |
| Monthly gross inputs | 2,994 | 1985-01–2026-07 |
| Monthly operable capacity | 2,994 | 1985-01–2026-07 |
| Monthly utilization | 2,994 | 1985-01–2026-07 |
| Annual operable calendar-day capacity | 270 | January 1, 1982–2026 |
| Annual operable stream-day capacity | 270 | January 1, 1982–2026 |

These are latest retrieved/revised histories, not historical availability records. Weekly observations are estimates; monthly observations are revised survey histories; annual capacity is a January 1 structural snapshot. Earlier histories are retained, with source gaps preserved.

**Definitions remain distinct:** crude net inputs are not gross atmospheric inputs (which include other liquid feedstocks). Published utilization uses gross inputs/applicable operable calendar-day capacity, not crude inputs/capacity. Operable includes operating plus qualifying idle capacity; it is not operating capacity. Calendar-day and stream-day capacities remain separate. Never sum utilization percentages or add national totals to PADD components.

Original thousand-barrel/day flows and compatible thousand-barrel/calendar-day capacity are divided by 1,000 to million barrels/day. Monthly refiner-only crude volumes are thousand barrels/month, divided by actual month days and 1,000; refinery-and-blender daily inputs remain a separate series. Annual barrels/calendar or stream day are divided by 1,000,000 with basis retained. Utilization stays percent. No interpolation or clipping; values above 100% remain flagged observations, not inferred negative spare capacity.

Other core outputs: `collection_index.json`, `reconciliation.csv`, `utilization_consistency.csv`, `validation_issues.csv`, `crude_input_changes.csv`, `utilization_changes.csv`, `capacity_changes.csv`. Charts: `charts/{national_inputs,utilization,regional_crude_inputs,capacity}.png`, including Midwest/Gulf visibility. Provenance includes relative raw references, hashes, retrieval timestamps, original/standardized values, definitions and missingness flags.

## Release dates and vintages actually recovered

Expanded outputs: `data/processed/vintages/{refinery_observations,releases,coverage,recovery_gaps,utilization_consistency}.csv`, `report_index.json`; explanations: `notes/archive_expansion.md`, `vintage_interface.md`.

- **790 WPSR reports**, releases 2011-08-03–2026-09-30; current weeks 2011-07-29–2026-09-25; **75,840 rows**, 75,390 numeric/450 missing. Four measurements × six geographies × current/prior-week/year-ago/two-years-ago dates. Comparative values extend to 2009-07-31 but become available only at the later report's release.
- **231 consecutive PSM reports**, releases 2006-04-26–2025-06-30; current months 2006-02–2025-04; **5,544 numeric rows**. Combined: **1,021 reports/81,384 rows**.
- All verified releases have **date-only precision**; no exact release times/time zones recovered. Availability example admits a report only when its release civil date is strictly before the prediction date (timezone-aware predictions converted to America/New_York). No same-day intraday eligibility is established.
- `data/processed/archived_weekly_vintages.csv` is the separate original 96-row 2025-01-08 pilot; do not double-count it with expanded vintages. `capacity_report_releases.csv` records January 1 capacity report releases: 2025-06-20 for 2025 and 2026-06-26 for 2026. These are release metadata, **not recovered annual value vintages**.
- Currently served archived files can have later corrections; recovery does not prove byte-for-byte original publication. Latest histories have no backfilled historical release dates. Annual capacity cannot enter a historical model on January 1 before verified publication.

## Separate JODI pilot

`data/processed/jodi_pilot/{refinery_intake_sample,coverage_by_sample_year,focus_country_metadata}.csv`, `collection_index.json`; `notes/jodi_assessment.md`, `jodi_pilot_validation.json`. Official free annual files sampled **2002, 2025, 2026 only**: 13,704 selected rows = 12,216 intake + 1,488 CONVBBL factors; 118 economy codes, including missing-only coverage; 6,372 missing/uninterpreted tokens. Latest observed month July 2026; continuity in 2003–2024 was not assessed.

REFINOBS products: CRUDEOIL includes lease condensate/excludes NGL; NGL and OTHERCRUDE remain separate; TOTCRUDE is primary-liquid intake, not EIA gross atmospheric throughput. KBD and monthly KBBL normalize to million barrels/day; KL/KTONS retain native units; CONVBBL is a factor, not throughput. Missing markers remain null, never zero. Published country assessment flags are retained.

Focus CN/IN/JP/KR/CA/DE/FR/GB/IT/ES/NL/BE have 12 numeric months in 2002 and 2025; 2026 has January–July except India January–March only. China is supply-balance-derived and distinct from its refinery survey; China/India carry unassessed quality flags. No historical release dates were verified: these are revised snapshots, unsuitable for point-in-time use without further evidence.

## Recorded checks, fixes and material limitations

Primary evidence: `notes/validation_summary.json`, `targeted_utilization_review.md`, `vintage_validation_summary.json`, `followup_verification.json`, `followup_report.md`; older stage: `finishing_report.md`, `pilot_summary.json`.

- Core: **0 errors**, 417 review entries; 6,299 regional comparisons/0 material mismatches; 9,117 utilization comparisons/107 flags (92 pre-2000 national weekly, 15 PADD4 monthly). 395 discontinuity entries, 13 missing-interval entries, 8 range entries and one aggregated utilization entry require interpretation, not forced agreement.
- Five post-2000 PADD4 monthly discrepancies were independently re-downloaded; source IDs/geography/units/values matched. All fit an independent rounding sensitivity envelope; this does not prove the unrounded inputs. Documentation was corrected: the full 15-month residual range is approximately -0.915385 to +0.175 percentage points. **PADD4 August 1997 remains unresolved** (509/520 thousand b/d versus 98.8%); rounding does not explain it.
- Archives: 0 structural errors; 10,128 regional comparisons/0 flags; 20,121 utilization comparisons/10 residuals above 0.25 pp. Nine fit coarse integer-percent rounding. **US February 2022, +0.545789 pp remains unresolved**, corroborated by report PDF. Seven smaller strict-rounding residuals below 0.08 pp were not exhaustively investigated.
- JODI: 972 KBD/KBBL comparisons, none above 0.000001 million b/d; maximum difference 1.129e-7. Country comparability, marker semantics and historical availability remain incompletely verified.
- Follow-up verification records **24 passing tests**, network-disabled rebuild with identical hashes for eight new outputs, unchanged original core outputs, and **2,322 raw manifest entries/0 checksum mismatches**. Earlier stage records core offline reproducibility and four-chart visual review. Tests mix synthetic API/parsing/availability/rounding fixtures with live processed accounting; **authenticated EIA API collection has not been live verified**. Fixtures reside in `tests/fixtures/`, not live datasets.
- Missing annual 1996/1998 data account for 24 nulls (EIA-820 not conducted). PADD weekly capacity/utilization before June 2010 and refiner-only monthly crude before 2005 were not found; do not splice incompatible replacements. Historical gaps remain explicit; methodology-change review is not exhaustive.
- Three WPSR release conflicts are excluded in `vintages/recovery_gaps.csv`: 2017-02-23, 2026-06-24, 2026-10-07. Archived header evidence contradicts expected release/current-period evidence. Do not assign dates from filenames or schedules. Seventy-five early PSM candidate pages lacked explicit release dates; WPSR main index starts August 2011, and PSM archive CSV coverage ends June 2025. **A complete January-2000 onward point-in-time dataset has not been achieved.**

## Setup, credentials and exact commands

Use Python 3.11+ from the project root. Recreate the environment after copying; do not reuse a moved `.venv`. PowerShell setup and portable interpreter binding:

```powershell
Set-Location 'C:\Users\admin\Desktop\WTIRefineryOperations'
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$py = '.\.venv\Scripts\python.exe'
& $py -c "from src.collectors.store import ROOT; print(ROOT)"
```

Dependencies are in `requirements.txt`. Windows may require `& $py -m pip install tzdata` if the America/New_York timezone database is unavailable. Direct interpreter invocation avoids PowerShell activation-policy changes.

Credential name: **EIA_API_KEY**. `store.py` loads root `.env` with python-dotenv `override=False`; existing process environment wins. Public XLS/archive/JODI collection needs no key. Optional API pilot needs one. If needed, create `.env` from placeholder-only `.env.example` only when no `.env` exists, then edit locally; never paste, print or commit its contents. Raw responses and logs are ignored and must stay local.

Collection commands (for a future authorized collection task; **not executed for this handoff**):

```powershell
& $py -m src.pipeline assess
& $py -m src.pipeline pilot
& $py -m src.pipeline collect
& $py -m src.pipeline archive-pilot
& $py -m src.pipeline api-pilot
& $py -m src.analysis.utilization_review collect --refresh
& $py -m src.collectors.vintages collect --source WPSR --start 2000-01-01 --end 2026-10-10
& $py -m src.collectors.vintages collect --source PSM --start 2000-01-01 --end 2026-10-10
& $py -m src.collectors.jodi_pilot collect
```

API pilot is optional/unverified live. Default collection uses verified cache; `--refresh` retrieves new immutable raw versions. Run WPSR/PSM collection sequentially because they share an index. `assess` rewrites source documentation/configuration; `pilot` writes national-only validation outputs; follow it with full collection/rebuild to restore full reports. Collection/rebuild replace corresponding processed outputs. Original `archive-pilot` is not necessary to resume expanded vintage work. The end date above reproduces the inspected scope; consciously change it for a new collection.

Offline rebuild (writes processed tables/reports/charts from retained raw data):

```powershell
& $py -m src.pipeline rebuild
& $py -m src.analysis.utilization_review rebuild
& $py -m src.collectors.vintages rebuild
& $py -m src.collectors.jodi_pilot rebuild
```

Validation without rebuilding project outputs:

```powershell
& $py -m src.collectors.vintages validate
& $py -m src.collectors.jodi_pilot validate
& $py -m src.collectors.vintages availability-demo --prediction-date 2025-02-01
& $py -B -m unittest discover -s tests -v
```

There is no standalone read-only core validation CLI; core validation is part of the writing rebuild pipeline. Consult its existing reports during inspection-only tasks.

## Relocation and recommended continuation

Runtime root derives from `src/collectors/store.py` location; inspected `src/`, `tests/`, `config/` have no hard-coded old workspace paths. Old Projects/OneDrive paths remain historical/preferred-location prose in `AGENTS.md`, `README.md`, `notes/decisions.md`, `finishing_report.md`, and `followup_report.md`; they are not runtime dependencies. Work in the copied Desktop root despite those historical references. Confirm the resolved Desktop location if it is redirected to OneDrive.

Copy the **entire folder**, especially ignored `data/raw/` with all namespace manifests, processed collection/report indexes, and any securely retained root `.env`. A tracked-files-only copy loses offline reproducibility. Recreate `.venv`, install dependencies, verify ROOT, then run the read-only commands above. Keep source responses private. No other files were changed for this handoff.

Ranked next research tasks after relocation checks:

1. **Recover trustworthy availability evidence** (highest value, moderate/high effort): start with the three excluded WPSR conflicts; inspect retained pages, official index and dated report PDFs for corroborated release evidence matching table periods. Save evidence/checksums with date-only precision when appropriate. Then pilot older WPSR routes and pre-April-2006 PSM releases before expanding. Do not guess dates or modify latest-history values to force agreement.
2. **Resolve material utilization inconsistencies** (high value, modest targeted effort): US February 2022 and PADD4 August 1997; compare report definitions, revisions and denominator evidence. Preserve published values and document any unresolved conclusion; do not force rounding or apply later capacity retrospectively.
3. **Extend comparable JODI histories** (medium value/effort, requires new collection scope): pilot CRUDEOIL/REFINOBS/KBD from 2002 onward for Japan, Korea, Canada and DE/FR/GB/IT/ES/NL/BE; verify continuity and retain KBBL/native-unit/quality metadata. Keep China separate and defer India's recent gaps. Do not claim historical availability or construct a global total from this pilot.

## Desktop copy verified (2026-10-10)
Use C:\Users\admin\Desktop\WTIRefineryOperations as the current workspace and open it in VS Code. The entire source was copied: 2,413 files / 266,982,582 bytes initially matched by relative path, size and SHA-256. The destination and Desktop are ordinary directories without links/junctions. A fresh .venv and dependencies (including tzdata) were installed. All four documented rebuilds passed with network connections blocked; processed dataset hashes remained identical; 2,322 raw manifest checksums and all 24 tests passed. Four charts were regenerated under the fresh environment. See notes/relocation_verification.json.
No .env existed in the source; environment credentials remain external. The original C:\Users\admin\Projects\WTIRefineryOperations is still intact: Windows blocked authorized Recycle Bin removal because another process is using the folder. No files were removed. Close sessions/editors/terminals using that old folder before retrying removal; verify source/destination again if either has changed. Earlier source-path references in this handoff are historical. The verified Desktop copy contains new relocation documentation and a fresh environment.

