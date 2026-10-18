# First WTI spot-price machine-learning experiment

**HINDSIGHT / ORACLE — realized contemporaneous fundamentals; later-revised source histories.**

The question is how well these realized fundamentals explain a month’s average spot price on chronologically later months excluded from that year’s training. Results do not establish deployable forecasting, historical information availability or causation.

## Main findings

Experiment A: validation selected **ridge / core** (validation MAE $11.587). Frozen model final MAE **$13.813**, RMSE $18.892, versus persistence MAE $4.583: deterioration $9.229 per barrel. This selection was made before final evaluation.

Experiment B: validation selected **ridge / core** (validation MAE $4.005). Frozen model final MAE **$4.400**, RMSE $6.267, versus persistence MAE $4.583: improvement $0.184 per barrel. This selection was made before final evaluation.

Fundamentals-only models improve on the training-mean baseline during validation, but every A model is substantially worse than persistence in the final period. The validation-selected B core Ridge gains only about $0.18/barrel over persistence on final months and essentially matches trained price-only Ridge; its added-fundamentals benefit does not remain clear. International gains change by family and period. These results are unstable across specifications and do not justify declaring XGBoost the best approach.

B core xgb versus trained price-only xgb: validation improvement $0.219, final test improvement $0.079.

B core ridge versus trained price-only ridge: validation improvement $0.495, final test improvement $0.001.

## Source paths and selected datasets

| key | source_path | source_rows | selected_rows |
| --- | --- | --- | --- |
| supply | C:/Users/admin/Desktop/WTIGlobalSupply/data/processed/global_country_month.csv | 68688 | 2544 |
| inventory_us | C:/Users/admin/Desktop/WTIGlobalInventory/data/processed/inventory_weekly.csv | 9899 | 3387 |
| inventory_intl | C:/Users/admin/Desktop/WTIGlobalInventory/data/processed/international/inventory_monthly.csv | 103968 | 885 |
| refinery | C:/Users/admin/Desktop/WTIRefineryOperations/data/processed/latest_history.csv | 49458 | 2284 |
| demand_us | C:/Users/admin/Desktop/WTIGlobalDemand/data/processed/us/eia_monthly_latest.csv | 3460 | 3460 |
| demand_intl | C:/Users/admin/Desktop/WTIGlobalDemand/data/processed/international/jodi_rates_latest.csv | 173280 | 1770 |

All four actual Desktop modules were inspected. Only selected processed rows were copied; no source collectors/rebuilds ran, and no raw source archives or credentials were copied. Original file and snapshot SHA-256 checksums plus retrieval/vintage fields are in `data/snapshots/manifest.json`. Source histories are revised retrieved vintages; release/update/retrieval dates do not establish original availability.

## Target and sample

Calendar: **2000-01–2026-06**, 318 rows. A has **294** eligible monthly targets; B has **288** targets with valid adjacent previous price. There are 27 core candidates and nine international additions. All 84 validation months (2016–2022) and all 42 final months (2023–June 2026) are evaluated by every competing specification. Country rows do not increase the number of independent monthly WTI targets.

The official EIA **RWTC Cushing, OK WTI Spot Price FOB (Dollars per Barrel)** daily XLS confirms spot, not futures. Untouched download and credential-free exact URL, checksum, HTTP metadata and timestamp are retained in `data/raw/price_manifest.json`. Calendar-month target is an unweighted mean of available reported daily observations. Daily count, first/last measurement dates, weekday gaps, completeness flags, extrema and nonpositive counts are retained in `data/processed/target_monthly_audit.csv`.

**Target-quality issue:** daily XLS (9517 observations) and official daily HTML (9517) agree exactly. Both have historical holes, and 89 completed months since 2000 differ from EIA’s published monthly series by more than $0.011; maximum absolute discrepancy $1.672. Twenty-four materially incomplete training months are excluded using the pre-fit 70%-of-weekdays / seven-day-end-gap rule. Monthly published values are corroboration, never substituted for missing daily prices. The unexplained source holes leave residual target uncertainty even in retained months. All validation/test targets pass completeness checks. April 20, 2020 **−$36.98** is preserved in the April mean; no log/percentage transformation is used. July–September 2026 fall after the common fundamentals endpoint; October is unfinished. `results/tables/excluded_months.csv` lists exclusions. Weekday counts are diagnostics and include reporting-holiday gaps, not a claim about an exchange trading calendar.

## Integration and feature definitions

Core uses USA/CAN/SAU/RUS/IRQ/ARE/BRA/NOR production levels; USA/CAN/SAU/RUS adjacent changes; four U.S. products-supplied levels and absolute total YOY; U.S. refiner-and-blender crude inputs, gross atmospheric inputs, utilization and matched monthly operable calendar-day capacity; commercial crude and Cushing latest-week-in-month stock levels and changes; calendar sine/cosine. B additionally uses previous price and the last two completed monthly dollar changes; `price_history_manifest.csv` documents their exact lags/provenance/coverage. No producer sum, capacity backfill, weekly flow average, stock sum or component-total addition is used. Stocks retain measurement date and distance from month end. The consistent longer refinery-and-blender crude population is disclosed rather than spliced to refiner-only data beginning in 2005.

International expansion: six separate JODI national total oil demand series (JP/KR/DE/CN/IN/GB), and three crude monthly closing-stock series (JP/KR/DE). These are country-specific definitions, not harmonized global totals. Government stocks may enter JODI closing stocks; commercial-only coverage is not established. CN apparent demand, Jan/Feb disaggregation, IN unassessed quality and trailing gaps, and GB definition/collection breaks are caveats. The snapshots preserve original quality/methodology flags and country-note references. Break-sensitive core changes are suppressed; international levels remain recorded levels without invented harmonization. Full definitions, transformations, rationale, units, provenance and coverage are in `results/tables/feature_manifest.csv`; source quality counts are in `source_quality_summary.csv`.

## Frozen evaluation protocol

Calendar training begins January 2000. First models train through December 2015 on eligible targets. Seven annual expanding validation folds evaluate 2016–2022, training only on preceding months. Three shallow regularized XGBoost settings and Ridge alphas 10/100/1000 are bounded candidates, chosen by pooled validation MAE. No early stopping and no final-test relationships guide selection. Numeric coverage >=65% and >=96 training months is applied separately within each training fold. XGBoost retains missing inputs; Ridge median imputer and scaler fit only on training data. `fold_audit.json` records actual boundaries, sample counts, included/dropped features and parameters.

All selected settings and validation-preferred models are persisted in `results/frozen_specification.json` before final scoring. Annual 2023/2024/2025/2026 refits expand into prior observed final months without retuning. Thus the final block is a **prequential annual-refit evaluation**, not one static model held from 2022. Within each year, parameters/trees/linear coefficients are fixed; B and persistence can use the preceding actual month once observed. Current target price never enters predictors. A excludes all price-derived predictors; B estimates dollar change using the three price-history predictors plus fundamentals. B price-only XGBoost and Ridge use the same price features to isolate added fundamentals value.

## Pooled validation scores

| experiment | feature_set | model | n | mae | rmse | mae_improvement_vs_persistence | mae_improvement_vs_training_mean | direction_accuracy |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A | baseline | persistence | 84 | 4.690 | 6.095 | 0.000 | 11.548 | — |
| A | baseline | training_mean | 84 | 16.238 | 20.191 | -11.548 | 0.000 | — |
| A | core | ridge | 84 | 11.587 | 16.963 | -6.897 | 4.650 | — |
| A | core | xgb | 84 | 12.984 | 16.510 | -8.295 | 3.253 | — |
| A | international | ridge | 84 | 13.353 | 20.919 | -8.663 | 2.885 | — |
| A | international | xgb | 84 | 12.331 | 16.416 | -7.641 | 3.907 | — |
| B | baseline | persistence | 84 | 4.690 | 6.095 | 0.000 | — | 0.000 |
| B | core | ridge | 84 | 4.005 | 5.216 | 0.684 | — | 0.583 |
| B | core | xgb | 84 | 4.248 | 5.642 | 0.442 | — | 0.607 |
| B | international | ridge | 84 | 4.078 | 5.241 | 0.612 | — | 0.631 |
| B | international | xgb | 84 | 4.121 | 5.497 | 0.568 | — | 0.595 |
| B | price_only | ridge | 84 | 4.501 | 5.927 | 0.189 | — | 0.524 |
| B | price_only | xgb | 84 | 4.467 | 6.150 | 0.223 | — | 0.619 |

## Final-test scores

| experiment | feature_set | model | n | mae | rmse | mae_improvement_vs_persistence | mae_improvement_vs_training_mean | direction_accuracy |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A | baseline | persistence | 42 | 4.583 | 6.527 | 0.000 | 6.782 | — |
| A | baseline | training_mean | 42 | 11.365 | 14.252 | -6.782 | 0.000 | — |
| A | core | ridge | 42 | 13.813 | 18.892 | -9.229 | -2.448 | — |
| A | core | xgb | 42 | 12.979 | 15.476 | -8.396 | -1.614 | — |
| A | international | ridge | 42 | 10.881 | 14.694 | -6.298 | 0.484 | — |
| A | international | xgb | 42 | 11.593 | 13.943 | -7.009 | -0.227 | — |
| B | baseline | persistence | 42 | 4.583 | 6.527 | 0.000 | — | 0.000 |
| B | core | ridge | 42 | 4.400 | 6.267 | 0.184 | — | 0.667 |
| B | core | xgb | 42 | 4.536 | 6.743 | 0.047 | — | 0.643 |
| B | international | ridge | 42 | 4.182 | 6.036 | 0.402 | — | 0.643 |
| B | international | xgb | 42 | 4.628 | 6.742 | -0.045 | — | 0.595 |
| B | price_only | ridge | 42 | 4.401 | 6.263 | 0.183 | — | 0.595 |
| B | price_only | xgb | 42 | 4.616 | 6.476 | -0.032 | — | 0.524 |

MAE/RMSE are dollars per barrel. Improvement is baseline MAE minus model MAE (positive means better). B change errors equal reconstructed price errors. Direction accuracy treats |change| <=$0.01 as a tie; up/down/tie must match exactly. Persistence always predicts a tie, so its tie-class accuracy can be zero rather than an artificial 50%. No percentage error or correlation-based success criterion is used.

## Validation by year

| experiment | feature_set | model | period | n | mae | rmse |
| --- | --- | --- | --- | --- | --- | --- |
| A | baseline | persistence | 2016 | 12 | 3.746 | 4.370 |
| A | baseline | persistence | 2017 | 12 | 2.163 | 2.524 |
| A | baseline | persistence | 2018 | 12 | 3.924 | 5.288 |
| A | baseline | persistence | 2019 | 12 | 3.315 | 3.545 |
| A | baseline | persistence | 2020 | 12 | 6.636 | 8.963 |
| A | baseline | persistence | 2021 | 12 | 4.580 | 5.264 |
| A | baseline | persistence | 2022 | 12 | 8.464 | 9.272 |
| A | baseline | training_mean | 2016 | 12 | 23.137 | 24.045 |
| A | baseline | training_mean | 2017 | 12 | 13.856 | 14.329 |
| A | baseline | training_mean | 2018 | 12 | 5.103 | 6.274 |
| A | baseline | training_mean | 2019 | 12 | 6.956 | 7.676 |
| A | baseline | training_mean | 2020 | 12 | 24.323 | 26.405 |
| A | baseline | training_mean | 2021 | 12 | 8.057 | 9.884 |
| A | baseline | training_mean | 2022 | 12 | 32.231 | 34.306 |
| A | core | ridge | 2016 | 12 | 5.650 | 7.123 |
| A | core | ridge | 2017 | 12 | 7.571 | 10.231 |
| A | core | ridge | 2018 | 12 | 5.901 | 6.962 |
| A | core | ridge | 2019 | 12 | 5.602 | 6.626 |
| A | core | ridge | 2020 | 12 | 20.387 | 31.615 |
| A | core | ridge | 2021 | 12 | 20.348 | 21.170 |
| A | core | ridge | 2022 | 12 | 15.651 | 17.855 |
| A | core | xgb | 2016 | 12 | 12.646 | 14.537 |
| A | core | xgb | 2017 | 12 | 4.573 | 5.605 |
| A | core | xgb | 2018 | 12 | 10.706 | 12.136 |
| A | core | xgb | 2019 | 12 | 5.879 | 6.680 |
| A | core | xgb | 2020 | 12 | 20.255 | 22.949 |
| A | core | xgb | 2021 | 12 | 11.212 | 13.462 |
| A | core | xgb | 2022 | 12 | 25.619 | 27.668 |
| A | international | ridge | 2016 | 12 | 6.162 | 8.007 |
| A | international | ridge | 2017 | 12 | 7.768 | 9.914 |
| A | international | ridge | 2018 | 12 | 5.909 | 6.601 |
| A | international | ridge | 2019 | 12 | 6.018 | 6.734 |
| A | international | ridge | 2020 | 12 | 37.865 | 47.413 |
| A | international | ridge | 2021 | 12 | 15.701 | 17.004 |
| A | international | ridge | 2022 | 12 | 14.046 | 16.576 |
| A | international | xgb | 2016 | 12 | 10.533 | 13.506 |
| A | international | xgb | 2017 | 12 | 5.088 | 6.268 |
| A | international | xgb | 2018 | 12 | 4.286 | 5.744 |
| A | international | xgb | 2019 | 12 | 7.034 | 7.879 |
| A | international | xgb | 2020 | 12 | 20.115 | 22.559 |
| A | international | xgb | 2021 | 12 | 12.582 | 15.699 |
| A | international | xgb | 2022 | 12 | 26.678 | 28.536 |
| B | baseline | persistence | 2016 | 12 | 3.746 | 4.370 |
| B | baseline | persistence | 2017 | 12 | 2.163 | 2.524 |
| B | baseline | persistence | 2018 | 12 | 3.924 | 5.288 |
| B | baseline | persistence | 2019 | 12 | 3.315 | 3.545 |
| B | baseline | persistence | 2020 | 12 | 6.636 | 8.963 |
| B | baseline | persistence | 2021 | 12 | 4.580 | 5.264 |
| B | baseline | persistence | 2022 | 12 | 8.464 | 9.272 |
| B | core | ridge | 2016 | 12 | 3.099 | 3.907 |
| B | core | ridge | 2017 | 12 | 2.666 | 3.282 |
| B | core | ridge | 2018 | 12 | 3.457 | 4.212 |
| B | core | ridge | 2019 | 12 | 3.546 | 3.807 |
| B | core | ridge | 2020 | 12 | 4.436 | 6.379 |
| B | core | ridge | 2021 | 12 | 3.702 | 4.694 |
| B | core | ridge | 2022 | 12 | 7.133 | 8.331 |
| B | core | xgb | 2016 | 12 | 3.082 | 3.546 |
| B | core | xgb | 2017 | 12 | 2.664 | 3.472 |
| B | core | xgb | 2018 | 12 | 3.550 | 4.323 |
| B | core | xgb | 2019 | 12 | 3.194 | 3.527 |
| B | core | xgb | 2020 | 12 | 6.045 | 8.242 |
| B | core | xgb | 2021 | 12 | 3.509 | 4.634 |
| B | core | xgb | 2022 | 12 | 7.692 | 8.813 |
| B | international | ridge | 2016 | 12 | 3.064 | 3.845 |
| B | international | ridge | 2017 | 12 | 2.622 | 3.082 |
| B | international | ridge | 2018 | 12 | 3.644 | 4.485 |
| B | international | ridge | 2019 | 12 | 3.507 | 3.851 |
| B | international | ridge | 2020 | 12 | 4.444 | 6.215 |
| B | international | ridge | 2021 | 12 | 3.945 | 4.888 |
| B | international | ridge | 2022 | 12 | 7.321 | 8.397 |
| B | international | xgb | 2016 | 12 | 2.983 | 3.560 |
| B | international | xgb | 2017 | 12 | 2.429 | 3.047 |
| B | international | xgb | 2018 | 12 | 3.628 | 4.695 |
| B | international | xgb | 2019 | 12 | 2.912 | 3.394 |
| B | international | xgb | 2020 | 12 | 6.081 | 8.314 |
| B | international | xgb | 2021 | 12 | 3.495 | 4.463 |
| B | international | xgb | 2022 | 12 | 7.322 | 8.182 |
| B | price_only | ridge | 2016 | 12 | 3.291 | 4.201 |
| B | price_only | ridge | 2017 | 12 | 1.963 | 2.437 |
| B | price_only | ridge | 2018 | 12 | 3.776 | 5.087 |
| B | price_only | ridge | 2019 | 12 | 3.672 | 3.895 |
| B | price_only | ridge | 2020 | 12 | 6.225 | 8.532 |
| B | price_only | ridge | 2021 | 12 | 4.292 | 4.906 |
| B | price_only | ridge | 2022 | 12 | 8.286 | 9.186 |
| B | price_only | xgb | 2016 | 12 | 3.422 | 4.018 |
| B | price_only | xgb | 2017 | 12 | 1.910 | 2.650 |
| B | price_only | xgb | 2018 | 12 | 3.330 | 4.892 |
| B | price_only | xgb | 2019 | 12 | 3.275 | 3.606 |
| B | price_only | xgb | 2020 | 12 | 6.319 | 9.319 |
| B | price_only | xgb | 2021 | 12 | 4.413 | 4.970 |
| B | price_only | xgb | 2022 | 12 | 8.596 | 9.649 |

All yearly final scores, including partial 2026, are also in `results/tables/metrics.csv`. The validation scores selected hyperparameters and therefore are not an independent untouched performance estimate. The final scores are untouched for selection; all models are reported, without retroactive model choice.

## International added value

- A / xgb: validation MAE improvement $0.653, final test MAE improvement $1.387.

- A / ridge: validation MAE improvement $-1.766, final test MAE improvement $2.931.

- B / xgb: validation MAE improvement $0.126, final test MAE improvement $-0.092.

- B / ridge: validation MAE improvement $-0.073, final test MAE improvement $0.218.

These core/expanded comparisons use exactly the same months and protocol, with each specification tuned by the same bounded validation procedure. They measure the value of this small expansion only. Validation group-removal comparisons (`validation_group_removal.csv`) hold expanded-model hyperparameters fixed, refit on training data and remove one predefined group. Positive MAE increase after removal suggests useful conditional model information; negative values suggest the group hurt under that specification. Correlation, substitutes, interactions and lack of retuning limit interpretation; none is causal influence.

## Predefined shock diagnostics and charts

Shock windows were configured before model errors: financial crisis Sep 2008–Jun 2009, downturn Jul 2014–Feb 2016, COVID Mar–Jun 2020, 2022 energy shock Feb–Dec 2022. Only out-of-sample overlapping months are scored (financial crisis has none; downturn has Jan/Feb 2016). `shock_diagnostics.csv` contains all model/baseline scores. These windows are descriptive and are not selected based on large errors. `results/charts/` contains seven PNGs with major/minor gridlines: A/B actual versus estimated, A/B signed errors, A/B model/baseline MAE, and B monthly dollar changes. The plotted preferred model is chosen from validation, not final outcomes.

## Checks and reproduction

The pipeline enforces raw/snapshot checksums, canonical representation uniqueness, native units, measurement-specific stock selection, calendar lag alignment, chronological folds, training-only feature screening/preprocessing, a pre-test freeze, identical evaluation calendars and finite predictions. Eleven focused substantive unittests passed, covering these risks and deliberately poisoned future data. Clean execution output is in `results/checks.txt`. The complete offline pipeline passed with network and sibling CSV access prohibited, reproducing byte-identical predictions, metrics and integrated features; evidence is in `results/reproduction_check.json`. `pip check` also passed. Dependency versions are in `results/runtime_versions.json` and the full pip freeze in `requirements-lock.txt`.

```powershell
Set-Location C:\Users\admin\Desktop\WTIModelResearch
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe -m src.run
# Saved selected snapshots and price downloads only; no network or sibling sources needed:
.\.venv\Scripts\python.exe -m src.run --offline
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Limitations

Realized current-month fundamentals and revised histories supply future information relative to realistic forecasting. Missing daily target reports affect the training sample and some retained target means. A strong hindsight association may disappear with historically available releases or actual forecasts. Limited independent monthly targets, correlated accounting measurements, missing Cushing/JODI early coverage, country-specific definitions and revisions, changing price/market regimes, and omitted geopolitical information constrain inference. Annual walk-forward refits differ from a frozen multi-year model. Validation tuning can overfit seven years even with a small search; no uncertainty interval or statistical-significance claim is made. Feature effects and group-removal results describe conditional model behavior, never causal effects. No historical-information reconstruction, news/geopolitics collection, trading strategy or deployment was implemented.
