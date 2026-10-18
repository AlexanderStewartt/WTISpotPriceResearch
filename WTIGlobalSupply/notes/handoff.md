# WTIGlobalSupply handoff

Updated 2026-10-10 from existing code, documentation and saved output summaries. This handoff request performed read-only inspection and wrote only this file; no downloads, rebuilds or new implementation. No prior handoff existed. Paths below are project-relative unless explicitly identified as workspace locations.

## Purpose, scope and resume order

Standalone global oil-supply module for WTI pricing research. Completed stages are historical production collection/quality review and a **separate** archive of EIA agency supply forecasts and reported estimates. Do not build our own forecasts, choose a final WTI target/horizon, train price models, or collect inventories, demand, prices, company production, OPEC+ policy/capacity or disruptions under the current authorization. Full archived source reports contain unrelated tables, but these are not normalized into outputs.

Read `AGENTS.md`, this handoff, `notes/global_quality_review.md`, then `notes/supply_expectations/{status,data_dictionary,decisions}.md`. Earlier chronological entries contain superseded counts: use the reviewed summaries below. The no-forecast restriction applies to the canonical production panel; the subsequent authorization permits archived agency forecasts only in their separate module.

## Workspace, structure and relocation

Confirmed current workspace: `C:\Users\admin\OneDrive\WTIGlobalSupply`.
Planned destination: `C:\Users\admin\Desktop\WTIGlobalSupply`.

```text
AGENTS.md, README.md, requirements.txt, .gitignore, .env.example
config/       sources.yaml, countries.yaml, eia_international.yaml,
              eia_global.yaml, quality_regions.yaml
src/          pipeline.py; collectors/; cleaning/; analysis/
data/raw/     eia/, statcan/, cer/, eia_global/, eia_quality/, steo/
data/processed/  national/global tables; quality_* diagnostics;
                 supply_expectations/ (including pilot/)
charts/       national and global PNG/SVG figures
notes/        source_inventory.md, data_dictionary.md, decisions.md,
              global_quality_review.md, global_status.md,
              shared_data_output_spec.md, supply_expectations/, handoff.md
logs/         verification.json, quality_baseline/, steo_review/, fixture QA
.vscode/      preserved extensions.json
```

Runtime `ROOT` in `src/collectors/common.py` is derived from `__file__`, not the old workspace. Reviewed `src/`, `config/` and `.vscode/` contain no hard-coded OneDrive runtime root; raw references and baseline file keys are project-relative. Commands must run from the project root. **Old absolute paths remain in `AGENTS.md`'s quoted request, `README.md` examples/workspace text, and `notes/global_quality_review.md` / `notes/decisions.md`.** They are historical/documentation paths: substitute the Desktop root; do not follow the quoted OneDrive instruction after relocation. They were not edited by this handoff task.

Current interpreter is Python 3.11 at `C:\Users\admin\AppData\Local\Programs\Python\Python311\python.exe`; no project `.venv` currently exists. Dependencies were installed into that interpreter. Recreate an environment at the destination rather than relying on global packages or moving a virtual environment. Requirements use version ranges, not a lockfile; validate a newly installed environment.

Copy the **whole local project**, including ignored `data/raw/`, processed run pointers, `logs/quality_baseline/`, `logs/steo_review/`, and securely retained `.env` if desired. A Git-only copy omits raw data/logs/credentials and cannot reproduce the saved runs. Ensure OneDrive files are actually copied locally. Raw EIA responses can echo keys: keep them private and ignored; do not share them or paste their contents. `.vscode/extensions.json` contains only an extension recommendation, not an interpreter path.

## Actual datasets and completed work

All histories are monthly. They are estimates/retrieved vintages, not certified final measurements. Country production belongs to extraction geography. Never add group totals, country components, national comparison sources or duplicate aliases to the canonical country panel; never interpolate missing data.

| Dataset/source | Definition and geography | Coverage | Saved observations / units |
|---|---|---|---|
| EIA International canonical `global_country_month.csv` | Crude including lease condensate; 215 current ISO geographies (188 other ISO areas, 27 territories/special areas) plus historical `EIA:SCG` | 2000-01–2026-06 | 68,688 rows; 62,135 numeric; 6,553 null; million barrels/day |
| EIA U.S. `eia_us.csv` | U.S. crude including lease condensate, `PET.MCRFPUS2.M` | 1920-01–2026-07 | 1,279; thousand barrels/day |
| StatCan `statcan_25100014.csv` | Canada historical crude/components; seven separate series | 1985-01–2016-02 | 2,618; native cubic metres/month |
| StatCan `statcan_25100063.csv` | Canada newer crude/equivalent categories; two separate series | 2016-01–2026-07 | 254; native barrels/month after source scalar |
| CER `cer.csv` | Canadian crude/equivalent national and provincial/component quantities; 20 series | 2000-01–2024-12 | 6,000; normalized thousand barrels/day, native barrels/day retained |
| National `production_long.csv` | Above four files kept source/definition-distinct; **not** a global panel | Series-specific spans above | 10,151 rows, 30 series; thousand barrels/day |
| Corrected domestic `eia_us_api.csv` | Separately collected U.S. crude/lease-condensate API comparison | 1920-01–2026-07 | 1,279; thousand barrels/day; not added to national/global totals |

Global official endpoint is `https://api.eia.gov/v2/international/data/`, frequency monthly, product 57, activity 1, unit TBPD. Native `INTL.57-1-{countryRegionId}-TBPD.M` values divide by 1,000. Saved run reviewed 76,437 rows including groups/exclusions across 16 pages. There are 101 positive current producers plus the historical predecessor. Nineteen of 20 priority histories cover the full target; Guyana begins 2004-01. Metadata/source plans are preserved before bulk retrieval.

STEO official discovery is `https://www.eia.gov/outlooks/steo/outlook.php`; exact artifact URLs are saved in the collection plan/manifests. Archive collection saved **319 listed issues, 2000-01–2026-10**, and **601 artifacts**: 319 PDFs, 264 XLS/XLSX files, 18 correction notices. U.S. crude machine vintages begin August 2004; international table vintages begin October 2007. Native monthly targets span 2001-01–2027-12, with variable rolling windows. Overall there are 39 country identifiers, numerical forecasts for 31, plus separate groups/world/subsets—not a uniform country panel.

Under `data/processed/supply_expectations/`:

| Table | Rows / interpretation |
|---|---|
| `reported_estimates.csv` | 645,013 past-target vintage rows; 644,808 numeric, 205 missing |
| `published_forecasts.csv` | 176,265 numeric agency forecasts, current/future monthly targets |
| `unavailable_or_unclassified.csv` | 46,370 rows; 178 numeric ambiguous classifications, 46,192 null/withheld slots |
| `forecast_revisions.csv` | 95,038 comparable successive forecast pairs |
| `forecast_revision_pairs.csv` | Includes another 70,633 excluded candidate pairs |

STEO products remain **U.S. crude plus lease condensate** (`COPRPUS`), **OPEC crude-only** (`COPR_*`), and **petroleum/other liquids** (`PAPR_*`, `T3B_PAPR_*`), all million barrels/day by identity conversion. Native workbook codes and module-namespaced IDs are retained; these IDs do not imply an EIA API vintage endpoint. Broad liquids include NGLs, biofuels/other liquids and refinery gains and cannot replace international product 57. Membership/definition changes block revision comparability. Individual OPEC-country crude forecasts are withheld. The May 2024 redesign of table 3c around OPEC+ / broad liquids is excluded from this bounded stage; crude-country reported history stops April 2024, while other tables continue.

## Key code, outputs and provenance

- Transport: `src/collectors/common.py` (content-addressed untouched bytes, caching, 10/60-second timeouts, four bounded attempts; EIA pagination checks). STEO uses four concurrent requests; full-file downloads need no pagination.
- Collectors: `src/collectors/{eia,eia_global,statcan,cer,steo}.py`. Global executable selectors/overrides are `config/eia_global.yaml`; regional diagnostics use `config/quality_regions.yaml`. `sources.yaml` describes first-stage constants. CER current workbook ingestion remains unimplemented.
- Cleaning: `src/cleaning/{build,global_panel,steo}.py`; provenance/schema helpers in `schema.py`. Entry point: `src/pipeline.py` stages `global` and `supply-expectations`.
- Production diagnostics: `data/processed/global_{country_coverage,world_reconciliation,us_canada_comparison,production_changes_flagged}.csv`, `quality_*.csv`, `global_{validation_summary,quality_summary}.json`, `eia_global_entity_inventory.csv`, `eia_global_source_plan.json`.
- Global saved-run pointer: `data/processed/eia_global_run.json`; reviewed immutable run: `data/raw/eia_global/run_20261010T181250315517.json` (completed 18:12:50 UTC, 2026-10-10).
- STEO pointers: `data/processed/supply_expectations/{run,pilot_run}.json`; full immutable run: `data/raw/steo/run_20261010T192357515040.json` (completed 19:23:57 UTC). Also `releases.csv`, `source_artifacts.csv`, `coverage_by_{series,release_series}.csv`, `series_inventory.csv`, missing/download/parse diagnostics and validation/PDF-check JSON files.
- Charts: `charts/us_canada_production.{png,svg}` and `global_{major_producers,production_changes,world_coverage}.{png,svg}`; major/minor grids retained and visually reviewed.
- Definitions, sources and decisions: `notes/{source_inventory,data_dictionary,decisions,global_quality_review,shared_data_output_spec}.md`; dedicated archive source assessment/dictionary/decisions/status/production-archive assessment in `notes/supply_expectations/`.

## Important fixes, unresolved quality and vintage limits

- Credentials repair: collector now loads the real root `.env`; `.env.example` is not authentication. Domestic API selector corrected from `RUS` to official `NUS`; current API/XLS match exactly over 319 overlapping months. International versus domestic U.S. differences remain −0.200903 to +0.284774 million barrels/day; source/revision lineage is not proven. Canadian methodology/condensate/plant-condensate/pentanes distinctions prohibit splicing or adjustment factors.
- All 6,136 originally unresolved global rows have documented classifications. Eight WP country aliases exactly duplicate ISO series; PERG/WP11 are groups. Added 60 nonoverlapping SCG observations through December 2005; SRB/MNE start January 2006. Preserve EIA statistical applicability separately from legal borders. Ambiguous zero-only legacy territorial codes and offshore placeholders remain explicitly excluded, not silently assigned.
- Global nulls: 5,946 leading months, 37 internal gaps (Bangladesh/Morocco/SCG each all 2003; Greece November 2001), 570 outside EIA statistical lifetime. No trailing applicable gaps. Guyana's 48 early months remain unknown; bounded official monthly and annual queries returned no observations, not evidence of zero. FSM/MNP/TUV have metadata but no selected monthly series.
- World residual is unchanged before/after fixes: maximum **+0.910354 million barrels/day in August 2007**, 96 material months in 2000–2007 (threshold 0.02). Numerically localized to USA/CAN/MEX versus published North America; **causal explanation remains unresolved**. Other regions reconcile and from January 2008 the country sum matches world numerically; this does not prove missing production is zero. Use separately published EIA world as world reference; do not force country values to close.
- All 533 unusual-change flags retained, automatically ranked with targeted official context. Many physical causes/magnitudes remain unverified; flags are not established causal shock labels.
- Global observation publication dates are not supplied. Native flags, retrieval UTC and hashes are retained. National source release/update metadata is not automatically first publication. Current values cannot be backdated into historical predictors. No transactional guarantee for a multi-page live API snapshot.
- STEO explicit release dates are separate from modeling completion (71 supplied/established dates). Original release timing is **date precision only**; zero original intraday timestamps verified, time/timezone blank. Known correction dates supersede release dates conservatively for whole-file eligibility; original first postings are not guaranteed. October 2026 correction notice failed retrieval and November 2008's Saturday archive date needs confirmation; both have blank availability and are excluded from automatic selection.
- Archive index omits March/April/July 2019; this does not prove reports were never published. Fifty-five January 2000–July 2004 releases are PDF-only, with no artificial monthly disaggregation. North Sea, combined Sudan/South Sudan and UK offshore remain non-country/unclassified subset rows, excluded from comparable revisions.
- STEO fixes recover six older monthly table files without Dates tabs using explicit year/month headers. Complete workbook membership continuations avoid PDF page truncation; exact names prevent Equatorial Guinea falsely adding Guinea. Newer total rows are decorative bold: explicit Dates/Historical=0 plus current/future targets establishes forecasts, while native typography/conflicts remain flagged. Blank availability comparisons are safe. Revisions cannot bridge missing issue months or incompatible/unknown membership.
- Historical selection: filter `availability_date < prediction_calendar_date` (strict prior day), exclude unresolved timing, then select latest eligible vintage per series/target. Example `availability_demo_2024_02_06.csv` selects January's June-target forecasts and excludes same-day February release. Agency revisions are **not market surprises**. Forecast-versus-later-estimate evaluation must name its later vintage and match definitions; present-day production is not a historical predictor.

## Verification actually completed before this handoff

**Live-source evidence:** authenticated international metadata and U.S./Canada preflight, 16-page full run; corrected domestic U.S. API and exact 319-month XLS comparison; bounded Guyana gap queries; national official downloads; 601 archived official STEO artifacts (one notice failure). These are genuine source datasets, not fixture counts.

**Saved-source/offline evidence:** full global replay/quality diagnostics/charts; national verification of 10,151 rows/30 series and four source hashes, continuity/conversions/components; full STEO offline build with zero parse failures, output validation and hash/release-index provenance checks; final pilot offline replay. Thirty pilot monthly-to-printed-PDF annual comparisons (Jan–Mar 2024) and nine further world-total comparisons (May/June 2024, Oct 2026) passed printed rounding. PDF tables and production charts were visually reviewed. Preservation checks passed for 105 baseline production files during quality review and 165 pre-STEO raw/processed production files. Python compileall passed.

**Fixture regression evidence:** 22 tests passed across `test_steo`, `test_quality`, `test_global`, `test_credentials`; nine are STEO parsing/timing/provenance tests. National `verify` also previously passed three transport fixture tests. Fixtures test pagination, aliases/predecessors, flags, credentials, duplicate conflicts, typography/history flags, missingness, correction timing, strict daily cutoff, revision comparability and tampering; they do not authenticate live coverage. Evidence is in saved summary/check JSONs, `logs/verification.json`, and review notes. No tests were rerun for this handoff request.

## Exact commands (PowerShell, from destination project root)

Create a fresh environment first; omit any old `.venv` from the copy:

```powershell
Set-Location 'C:\Users\admin\Desktop\WTIGlobalSupply'
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

API credential name: **EIA_API_KEY**. A nonempty process environment value wins; otherwise `src/collectors/eia.py` parses project-root `.env` with python-dotenv (UTF-8 BOM supported, interpolation disabled). `.env` is ignored; `.env.example` is a shareable template only. Supply the key privately in `.env` or use README's secure `Read-Host -AsSecureString` shell method in the same process that launches Python. Do not print key values or request/response objects. Offline rebuilds and public STEO/national file downloads need no key.

Primary collection and reproduction:

```powershell
# Live refresh produces NEW vintages; omit --refresh to reuse cache.
.\.venv\Scripts\python.exe -m src.pipeline global --refresh
.\.venv\Scripts\python.exe -m src.pipeline supply-expectations
# Reproduce saved runs without network/key; STEO requires full AND pilot raw runs.
.\.venv\Scripts\python.exe -m src.pipeline global --offline
.\.venv\Scripts\python.exe -m src.pipeline supply-expectations --offline
.\.venv\Scripts\python.exe -m src.pipeline supply-expectations --offline --pilot
```

STEO live command validates the consecutive pilot before expansion; `--refresh` requests a new archive snapshot. Optional `--start YYYY-MM --end YYYY-MM` limits that stage. Do not use fresh collection to reproduce the reviewed vintage.

National collection and saved-file rebuild (only if deliberately needed):

```powershell
.\.venv\Scripts\python.exe -m src.collectors.eia us-xls
.\.venv\Scripts\python.exe -m src.collectors.eia us-api
.\.venv\Scripts\python.exe -m src.collectors.statcan 25100014
.\.venv\Scripts\python.exe -m src.collectors.statcan 25100063
.\.venv\Scripts\python.exe -m src.collectors.cer
.\.venv\Scripts\python.exe -m src.cleaning.build
.\.venv\Scripts\python.exe -m src.analysis.charts
```

Validation:

```powershell
.\.venv\Scripts\python.exe -m unittest src.analysis.test_steo src.analysis.test_quality src.analysis.test_global src.analysis.test_credentials
.\.venv\Scripts\python.exe -m src.analysis.verify
.\.venv\Scripts\python.exe -m compileall -q src
.\.venv\Scripts\python.exe -c "from src.analysis.steo_validation import validate_outputs; print(validate_outputs())"
```

`verify` and STEO validation write their diagnostic JSONs; pipelines regenerate outputs. Baseline hashes in `logs/steo_review/production_hashes.json` intentionally protect the pre-STEO production vintage. An intentional later production refresh can cause STEO's preservation guard to fail: investigate and document/review the new production vintage before deliberately updating that baseline; never suppress it to conceal changes. Global replay also depends on quality diagnostic files/baselines and current classification configs. Future status generators retain some run-specific narrative; recheck coverage/limitations after changed collection ranges or new vintages.

## Recommended next task

Prioritize **supply information-availability gaps**, not more model features: investigate the official October 2026 STEO correction notice and November 2008 release-date anomaly, then recover the three missing 2019 archive entries only with official artifact/date evidence. Start from `releases.csv`, `download_failures.csv`, `missing_releases.csv`, saved source URLs and `src/cleaning/steo.py::timing`; preserve original manifests/bytes, separate original release from corrected-artifact availability, and pilot any timing fix with focused tests. Do not infer dates from filenames or schedules. If evidence is insufficient, retain exclusions and move on.

Other research priorities, not implemented work: authoritative EIA vintage evidence for the North America January 2008 boundary; practical U.S. production vintages via MER/PSM archives. `notes/supply_expectations/production_archive_assessment.md` records MER's September 2026 archive/header date disagreement and unverified PSM archive access. No complete international/StatCan/CER historical-vintage archive was established; propose immutable dated snapshots going forward rather than backdating current downloads. Do not contact agencies/send messages without user authorization. Existing datasets are suitable for exploratory research with these caveats; formal as-of backtests, complete historical aggregate closure and causal shock labels require further evidence.
