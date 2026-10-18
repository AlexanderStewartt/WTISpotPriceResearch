# WTI refinery operations

Standalone historical operations module for WTIFuturesPricing. Workspace: `C:\Users\admin\Projects\WTIRefineryOperations` (outside OneDrive). The originally opened OneDrive folder was empty. No supply/inventory workspace was edited. Requirements are preserved in AGENTS.md.

## Run

Python 3.11+. From this folder in PowerShell:

```powershell
python -m pip install -r requirements.txt
python -m src.pipeline assess
python -m src.pipeline pilot
python -m src.pipeline collect
python -m src.pipeline archive-pilot
python -m unittest discover -s tests -v
```

Default requests reuse the checksum-verified local cache. To retrieve new immutable source versions:

```powershell
python -m src.pipeline assess --refresh
python -m src.pipeline pilot --refresh
python -m src.pipeline collect --refresh
python -m src.pipeline archive-pilot --refresh
```

Offline core rebuild, validation, derived tables and charts:

```powershell
python -m src.pipeline rebuild
```

The rebuild reads collection_index.json and local raw files; it makes no network calls. Existing archived-vintage tables remain separate. The index selects the current collected snapshots; prior source versions remain in the local manifest. Back up the entire folder including ignored raw files for reproducibility. Do not distribute raw API responses: they may echo credentials.

## Credentials

Public EIA XLS histories require no key. Optional API pilot:

1. Copy `.env.example` to `.env` locally and replace the placeholder locally.
2. Or set EIA_API_KEY securely in the process environment.
3. Run `python -m src.pipeline api-pilot`.

python-dotenv loads only the project-root `.env`, with existing environment values taking precedence. Never paste keys into chat, commit `.env`, or print raw API responses. No key was available during this run; authenticated API operation is fixture-tested but not verified live. No account or paid service was created.

## Outputs

- `data/processed/latest_history.csv`: 66 distinct series, separate frequencies/definitions and retrieval-vintage provenance.
- `coverage.csv`: exact coverage and counts by source ID.
- `archived_weekly_vintages.csv`: 96 recovered WPSR report-vintage levels.
- `capacity_report_releases.csv`: verified 2025/2026 report release metadata, not archived annual values.
- `crude_input_changes.csv`, `utilization_changes.csv`, `capacity_changes.csv`: separate derived measures; no changes across missing intervals.
- `reconciliation.csv`, `utilization_consistency.csv`, `validation_issues.csv` and `notes/validation_summary.json`.
- Four PNG charts in `charts/`.

Raw source files and retrieval manifests are local and Git-ignored. Collection IDs/metadata and core snapshot index are portable and secret-free. See notes/data_dictionary.md, source_inventory.md, decisions.md, archive_pilot.md, and finishing_report.md.

## Research limits

Latest histories cannot establish historical prediction-time availability. Publication fields are null unless verified from an archived report. Date-only releases cannot be used earlier that day. Annual January 1 capacity may publish months later. Do not substitute annual values as weekly denominators or join reports to historical models using observation date alone.

Refiner-only monthly crude input starts January 2005. A separately identified refinery-and-blender series supplies longer coverage, without splicing populations. Regional weekly capacity/utilization starts June 2010 in the discovered public series. Missing periods and original values above 100% are preserved. Monthly/annual capacity and calendar-/stream-day basis remain separate. There is no price model, independent forecast, inventory/upstream collection or inferred outage series. A separate JODI assessment pilot now exists; it is not a full international rollout.

## Follow-up: review, archives and JODI pilot

The original 66-series latest history, collection index, derived tables and charts are preserved. See notes/targeted_utilization_review.md: the five post-2000 PADD4 monthly flags are compatible with independent rounding; August 1997's -0.915385 percentage-point residual remains unresolved. No reported values were changed.

New report observations, release metadata, coverage and recovery gaps are under `data/processed/vintages/`; raw sources are under `data/raw/eia_wpsr/` and `data/raw/eia_psm/`. Release time is unknown; dates are verified from explicit report text. Comparative values are tagged separately. See notes/archive_expansion.md and notes/vintage_interface.md. Differently hashed report snapshots are retained separately; run collection commands sequentially because their combined index is local to this project.

Separate JODI pilot outputs are under `data/processed/jodi_pilot/`, raw files under `data/raw/jodi_pilot/`. Only refinery intake is extracted, for sampled years 2002, 2025 and 2026. No mass conversion or global aggregate is produced. Historical release dates are unknown. See notes/jodi_assessment.md for definitions, coverage, China/India caveats and recommended rollout.

```powershell
# Cached collection; append --refresh only when new source snapshots are wanted
python -m src.analysis.utilization_review collect
python -m src.collectors.vintages collect --source WPSR --start 2000-01-01 --end 2026-10-10
python -m src.collectors.vintages collect --source PSM --start 2000-01-01 --end 2026-10-10
python -m src.collectors.jodi_pilot collect

# Offline rebuilds of the new outputs; original core rebuild remains above
python -m src.analysis.utilization_review rebuild
python -m src.collectors.vintages rebuild
python -m src.collectors.jodi_pilot rebuild

# Read-only live-output validation and availability demonstration
python -m src.collectors.vintages validate
python -m src.collectors.jodi_pilot validate
python -m src.collectors.vintages availability-demo --prediction-date 2025-02-01
python -B -m unittest discover -s tests -v
```

Source manifests and indexes are required for offline rebuilding. Back up ignored raw files. The WPSR collector uses up to four workers, two bounded attempts and 8/20-second connect/read timeouts; cached HTTP-200 error pages get one bounded refresh attempt. `--workers 1` selects sequential requests. Do not assign release dates to revised core/JODI snapshots. The highest-value next research task is earlier verified release recovery and archive-date conflict resolution, followed by the explicitly recommended JODI country series.
