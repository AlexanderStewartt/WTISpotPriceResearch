# Isolated U.S. monthly changes experiment B

Run from `C:\Users\admin\Desktop\WTIModelResearch` using existing dependencies and cached datasets:

```powershell
.\.venv\Scripts\python.exe -B experiments/us_changes_small/run.py --offline
.\.venv\Scripts\python.exe -B -m unittest discover -s experiments/us_changes_small -p "test_*.py" -v
.\.venv\Scripts\python.exe -B experiments/us_changes_small/run.py --offline --verify
```

All writes stay in this directory. No collection or dependency installation. `--verify` performs another full offline run, checks deterministic CSV hashes, reloads all models, reproduces corrected-target validation controls and checks all pre-existing project hashes. Python `-B` prevents cache writes outside this directory.

Read [report.md](report.md) for the six answers and complete results. Primary models contain exactly six raw differences, six seasonal residuals, or both twelve; secondary models add exactly three frozen B price-history inputs. Settings and source paths/hashes are recorded in config.json, feature_manifest.json and provenance.json. Sources and original controls are read without modification.

inputs.csv is the single compact model input table; quality flags and historical-reference audit are separate. predictions.csv, metrics.csv, comparisons.csv, paired_monthly_differences.csv and signed_error_runs.csv retain every configuration, phase and month. fold_audit.json records identical calendars, missingness, selected features and training preprocessing. Model artifacts are in models/; four figures are in charts/.

validation_predictions_before_exploratory.csv and validation_selection.json record development results before exploratory evaluation. All six predefined compact configurations per family and both trained controls are evaluated in both periods; selections affect only charts. This hindsight/oracle experiment reuses previously inspected history and cannot provide independent confirmation.
