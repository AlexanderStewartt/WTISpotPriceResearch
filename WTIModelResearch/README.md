# WTIModelResearch

Completed first **hindsight/oracle** WTI spot-price experiment: integration of selected canonical processed fundamentals, official EIA daily spot target construction, chronological XGBoost/Ridge training, baselines, validation/final evaluation, charts and reporting. Realized contemporaneous fundamentals and revised histories are permitted deliberately; these are not deployable forecasting or causal results.

Read [the experiment report](notes/experiment_report.md), [pre-fit decisions](notes/decisions.md), and [the data dictionary](notes/data_dictionary.md). User requirements are preserved verbatim in AGENTS.md. JSON-compatible YAML in `config/` requires no YAML package. All four sibling modules are read-only, used only during initial selected-row snapshot creation. Existing snapshots are immutable and checked by SHA-256; subsequent source changes do not silently enter this experiment.

From `C:\Users\admin\Desktop\WTIModelResearch` in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe -m src.run
.\.venv\Scripts\python.exe -m src.run --offline
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

`requirements.txt` pins the five direct dependencies; `requirements-lock.txt` records the full actual environment. The default command reuses verified snapshots/downloads if present; it collects only when caches are absent. Offline reruns read neither sibling workspaces nor network. Preserve `data/snapshots/` and `data/raw/` when backing up; they are ignored by Git. No `.env` or credentials are used.

Results: `results/tables/{metrics,predictions,feature_manifest,excluded_months,validation_group_removal,shock_diagnostics}.csv`, `fold_audit.json`, `results/frozen_specification.json`, `results/models/`, and seven PNGs in `results/charts/`. Integrated data and target-quality audit are in `data/processed/`. Snapshots have original paths/checksums and source-vintage metadata in `data/snapshots/manifest.json`; untouched EIA XLS/HTML downloads have `data/raw/price_manifest.json`. `notes/source_audit.md` documents source inspection and known issues.

Target caveat: EIA daily XLS/HTML agree but have historical holes; target averages available reported daily values. Twenty-four materially incomplete training-era months are excluded, with no monthly-price substitution. Common monthly calendar is January 2000–June 2026; validation 2016–2022 and final 2023–June 2026 use all eligible months. Final hyperparameters/model preferences freeze before scoring; annual expanding refits can use preceding final outcomes without retuning. See the report for the actual scores and limitations.
