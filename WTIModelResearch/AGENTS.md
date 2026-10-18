Build and run the first machine-learning experiment for our WTI spot-price research project.

WORKSPACE AND OBJECTIVE

Work in C:\Users\admin\Desktop\WTIModelResearch. First confirm the actual workspace path and inspect existing files.

Our first question is:

“Given a month’s realized fundamentals, how accurately can a model estimate that month’s average WTI spot price on later months excluded from training?”

This is deliberately a hindsight/oracle explanatory experiment. Realized contemporaneous fundamentals and later-revised histories are permitted, but must be documented. Results do not establish deployable forecasting performance, historical information availability, or causation.

Use XGBoost as the primary nonlinear model. Complete integration, training, evaluation, and a readable report—not merely scaffolding.

REFERENCE MODULES

Inspect the actual Desktop folder names and paths before assuming them:
- WTIGlobalSupply
- WTIGlobalInventory
- WTIRefineryOperations
- WTIGlobalDemand

Read their AGENTS.md, notes/handoff.md where present, README, data dictionaries, coverage reports, and relevant implementation files.

Treat these source workspaces as read-only. Do not rerun their collectors, rebuild their outputs, edit their files, or expose credentials. Find and reuse their canonical processed datasets.

PROJECT STRUCTURE

Create where missing:

WTIModelResearch/
  AGENTS.md
  README.md
  requirements.txt
  .gitignore
  config/
    sources.yaml
    features.yaml
    experiment.yaml
  data/
    raw/
    snapshots/
    processed/
  src/
    integration/
    features/
    modeling/
    evaluation/
  tests/
  results/
    tables/
    charts/
    models/
  notes/
    data_dictionary.md
    decisions.md
    experiment_report.md

Save these requirements in AGENTS.md. Keep dependencies minimal: pandas, scikit-learn, XGBoost, plotting, and any necessary readers. Use a local Python environment.

DATA AUDIT AND SNAPSHOTS

Identify canonical source series, units, definitions, geography, frequency, missingness, and known issues.

Snapshot only the selected processed files needed for this experiment. Record source paths, source-file checksums, retrieval/vintage metadata where supplied, and snapshot timestamps in a manifest.

Do not copy entire source workspaces or raw archives unnecessarily. Never copy .env files or credentials.

Keep alternative sources, rate/mass representations, national totals/components, and product totals/components from being counted as additional quantities.

WTI SPOT TARGET

Collect official EIA Cushing WTI spot-price history, preferably through an official machine-readable download that needs no credentials.

Verify it is the spot series, not a futures contract. Preserve the untouched download and provenance.

Calculate calendar-month average spot prices using available reported daily observations. Retain daily observation counts and missing/incomplete-month flags. Exclude unfinished calendar months and investigate materially incomplete target months.

Do not invent prices or silently remove unusual or nonpositive source observations. Avoid log/percentage transformations that fail around zero or negative values.

Use the actual common usable period, targeting January 2000 onward. Do not force every candidate feature to exist since 2000 or reduce the entire sample to a tiny complete-case intersection.

MONTHLY INTEGRATION

Create one row per calendar month and a documented feature/target table.

Prefer native monthly data:
- Production and demand: monthly daily-average rates where available.
- Refineries: native monthly crude inputs, gross inputs, utilization, and matched capacity.
- International inventories: native monthly closing stocks.
- U.S. inventories: use a documented month-end approximation from the latest weekly observation dated within that month when native monthly stocks are unavailable.

For weekly stock approximations, retain the measurement date and days from month-end. Do not use an observation measured in the next month. Do not sum inventory levels.

Use explicit, measurement-specific rules for any weekly flow aggregation; do not casually average weeks spanning calendar boundaries. Prefer omitting redundant weekly flow inputs when native monthly equivalents exist.

Preserve operating/operable and calendar-day/stream-day capacity distinctions. Do not backfill later annual capacity measurements into earlier periods.

Keep unknown values missing. Do not silently interpolate. Document gaps and definition changes.

FEATURE DESIGN

Build a compact core set, approximately 20–30 features if coverage supports it. This is guidance, not a reason to force unsuitable measurements into the model.

Candidate groups:
- Selected major-producer monthly supply levels and changes.
- U.S. total petroleum, gasoline, distillate, and jet-fuel demand proxies.
- U.S. commercial crude and Cushing stocks and monthly changes.
- U.S. refinery crude inputs and utilization.
- A small set of well-covered international demand/inventory series or consistently defined regional summaries.
- Calendar seasonality.

Start with core features, then test an international expansion separately. Keep an explicit feature manifest explaining inclusion, definition, transformation, source, and coverage.

Do not include hundreds of country columns indiscriminately. Do not multiply features arbitrarily to impose economic importance.

Keep aggregates comparable and disclose membership/missing coverage. A changing-country sum must not masquerade as a consistent global total.

Apply a configurable training-period coverage rule for sparse features. Predefine candidate groups from source definitions and coverage; do not select them using final-test price relationships.

Create lagged changes and year-over-year measures only where definitions and spacing support them. Avoid an excessive number of lags.

Any data-learned imputation, scaling, feature selection, or transformations must be fitted within each training fold. XGBoost may retain missing inputs natively; linear models should use a documented training-fitted imputation/scaling pipeline.

EXPERIMENTS AND BASELINES

Run:

A. Fundamentals only -> contemporaneous monthly average WTI spot price.
- Exclude all price-derived predictors.
- Compare with a training-period-mean baseline and previous-month-price persistence.
- Compare restrained XGBoost with Elastic Net or Ridge regression.

B. Previous month’s price plus realized fundamentals -> month-to-month dollar change in monthly average WTI spot price.
- Convert predicted changes back into price estimates.
- Compare with zero-change/previous-price persistence.
- Include a price-history-only trained model to isolate added value from fundamentals.

Both experiments deliberately use realized information for the target month. Label them hindsight/oracle throughout.

Compare core features with core-plus-international features using the same evaluation months and protocol.

TIME-BASED EVALUATION

Use chronological walk-forward evaluation, never shuffled train/test splits.

Subject to actual usable data:
- Initially train on 2000–2015.
- Validate using expanding training windows for successive years during 2016–2022.
- Reserve 2023 through the latest usable complete month as the final test period.

If coverage requires another start date or split, explain and document the choice before model fitting.

In walk-forward evaluation, train only on preceding months. Previous actual prices may be used once those months have occurred. Never use the current target price as a predictor.

Keep final-test outcomes out of feature selection, hyperparameter tuning, early stopping, and model choice. Freeze the specification before final evaluation.

Use conservative XGBoost complexity: shallow trees, regularization, sensible minimum leaf support, and a small bounded tuning search. We have only a few hundred monthly examples.

Do not declare XGBoost best in advance. Report whichever approach performs better and where results are unstable.

EVALUATION AND INTERPRETATION

Report:
- MAE in dollars/barrel.
- RMSE.
- Improvement or deterioration against each baseline.
- Metrics by validation year and final-test period.
- Sample counts and excluded months.
- Price-change direction accuracy for Experiment B as a secondary diagnostic, with a documented tie rule.
- Core versus international expansion results.

Do not rely on percentage errors near zero prices or price-level correlation alone.

Evaluate all eligible months. Define shock-period diagnostics in configuration before examining model errors; do not cherry-pick only large moves to make performance look better.

Create readable charts with major/minor gridlines:
- Actual versus estimated monthly prices.
- Prediction errors over time.
- Model/baseline comparisons.
- Monthly changes for Experiment B.

Any feature-importance analysis must be presented as model behavior, not causal influence. Prefer validation-period group-removal comparisons for judging added value; note correlated-feature limitations.

REPRODUCIBILITY AND CHECKS

Provide a simple command that runs integration, feature creation, training, evaluation, and reporting, plus an offline rerun using saved snapshots and price data.

Save configurations, feature manifests, split dates, random seeds, dependency versions, model artifacts, and evaluation predictions.

Add focused tests for:
- Monthly target construction.
- Stock-versus-flow aggregation rules.
- Duplicate/overlapping source exclusions.
- Lag alignment and exclusion of current target prices from predictors.
- Chronological split boundaries.
- Training-only preprocessing and absence of final-test tuning.

Run meaningful checks and verify the full pipeline. Avoid tests that merely mirror trivial implementation details.

LIMITATIONS

Explicitly document:
- Contemporaneous realized fundamentals and revised vintages make this a hindsight experiment.
- Country-row counts do not increase the number of independent monthly WTI targets.
- Limited sample size, correlated features, changing market regimes, and omitted geopolitical information.
- Predictive association does not establish causation.
- Strong hindsight results may not survive replacement with historically available reports or forecasts.

Do not implement realistic historical forecasting, news/geopolitical collection, trading strategies, or deployment in this task.

FINISHING REPORT

Complete the experiment and summarize:
- Confirmed module paths and datasets used.
- Target period, monthly sample count, and features.
- Validation and final-test results against baselines.
- Whether international features added value.
- Checks actually run.
- Important limitations.
- Exact reproduction commands and key result/report paths.

If some sources are unavailable or incompatible, document the issue and run a useful reduced core experiment rather than abandoning the entire task. Use official free sources; never purchase access or create accounts.