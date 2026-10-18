# WTI model diagnostic audit

**Hindsight / oracle throughout.** Confirmed workspace: `C:/Users/admin/Desktop/WTIModelResearch`. This audit uses **2016–2022 validation (84 months)** for all development, new fits and next-experiment recommendations. Saved final-test results are described in their own section; no new diagnostic candidate is fitted or evaluated on final months. Original configurations, results, models, snapshots and report remain intact.

Error is **actual minus predicted**: positive means underprediction, negative means overprediction. This reverses the original prediction file’s `error` column; original bytes are preserved. B predicts dollar change and adds previous actual price; its reconstructed-price error equals its change error. MAE/RMSE are dollars/barrel. Baseline comparison is **model absolute error minus baseline absolute error**: positive means the model lost. Group removal is **removed-model error minus full-model error**: positive means removing the group worsened performance.

## Main findings from validation

| experiment | feature_set | family | n | mae | rmse | bias |
| --- | --- | --- | --- | --- | --- | --- |
| A | baseline | persistence | 84 | 4.690 | 6.095 | 0.467 |
| A | baseline | training_mean | 84 | 16.238 | 20.191 | -4.180 |
| A | core | ridge | 84 | 11.587 | 16.963 | 2.033 |
| A | core | xgb | 84 | 12.984 | 16.510 | -2.832 |
| A | international | ridge | 84 | 13.353 | 20.919 | -1.628 |
| A | international | xgb | 84 | 12.331 | 16.416 | 0.350 |
| B | baseline | persistence | 84 | 4.690 | 6.095 | 0.467 |
| B | core | ridge | 84 | 4.005 | 5.216 | 0.391 |
| B | core | xgb | 84 | 4.248 | 5.642 | 0.521 |
| B | international | ridge | 84 | 4.078 | 5.241 | 0.278 |
| B | international | xgb | 84 | 4.121 | 5.497 | 0.485 |
| B | price_only | ridge | 84 | 4.501 | 5.927 | 0.111 |
| B | price_only | xgb | 84 | 4.467 | 6.150 | 0.096 |

A / xgb: validation MAE $12.984, RMSE $16.510, signed bias $-2.832; persistence MAE $4.690. Monthly wins/losses/ties are **14/70/0**, using $0.01 absolute-error tolerance. Model beats persistence in **0/7 validation years**. The ten deduplicated worst months account for **29.8%** of this model’s absolute error, so both the concentration and remaining-month behavior matter.

A / ridge: validation MAE $11.587, RMSE $16.963, signed bias $+2.033; persistence MAE $4.690. Monthly wins/losses/ties are **23/61/0**, using $0.01 absolute-error tolerance. Model beats persistence in **0/7 validation years**. The ten deduplicated worst months account for **34.6%** of this model’s absolute error, so both the concentration and remaining-month behavior matter.

B / xgb: validation MAE $4.248, RMSE $5.642, signed bias $+0.521; persistence MAE $4.690. Monthly wins/losses/ties are **49/35/0**, using $0.01 absolute-error tolerance. Model beats persistence in **6/7 validation years**. The ten deduplicated worst months account for **33.2%** of this model’s absolute error, so both the concentration and remaining-month behavior matter.

B / ridge: validation MAE $4.005, RMSE $5.216, signed bias $+0.391; persistence MAE $4.690. Monthly wins/losses/ties are **47/37/0**, using $0.01 absolute-error tolerance. Model beats persistence in **5/7 validation years**. The ten deduplicated worst months account for **30.0%** of this model’s absolute error, so both the concentration and remaining-month behavior matter.

[Aligned A/B price paths](../results/diagnostics/charts/validation_price_paths.png) ([SVG](../results/diagnostics/charts/validation_price_paths.svg))

[Actual versus estimated price scatter](../results/diagnostics/charts/validation_price_scatter.png) ([SVG](../results/diagnostics/charts/validation_price_scatter.svg))

## Price-level failures (A) and dollar-change failures (B)

A shows broad failure, not only shock-month failure: neither core model beats persistence in any validation year, and both lose in all three fixed price bins. XGBoost predicts only 50.8% of actual price standard deviation and 37.6% of its range; Ridge predicts 78.9% and 72.6%. In the nine months at <=$40, XGBoost/Ridge overpredict by $24.68/$26.43 on average; in the 21 months above $70 they underpredict by $17.21/$15.19. Thus systematic compression is supported by ranges, slopes and conditional errors, rather than the appearance of a smooth chart alone.

| experiment | family | response | n | actual_min | actual_max | predicted_min | predicted_max | actual_std | predicted_std | std_ratio | range_ratio | predicted_on_actual_slope |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A | ridge | price | 84 | 16.548 | 114.837 | 24.312 | 95.647 | 19.085 | 15.061 | 0.789 | 0.726 | 0.417 |
| A | xgb | price | 84 | 16.548 | 114.837 | 44.401 | 81.356 | 19.085 | 9.696 | 0.508 | 0.376 | 0.261 |
| B | ridge | price | 84 | 16.548 | 114.837 | 20.789 | 112.507 | 19.085 | 18.382 | 0.963 | 0.933 | 0.926 |
| B | ridge | change | 84 | -21.335 | 16.862 | -8.419 | 10.463 | 6.113 | 3.228 | 0.528 | 0.494 | 0.273 |
| B | xgb | price | 84 | 16.548 | 114.837 | 14.783 | 110.823 | 19.085 | 18.493 | 0.969 | 0.977 | 0.926 |
| B | xgb | change | 84 | -21.335 | 16.862 | -6.285 | 4.207 | 6.113 | 2.406 | 0.394 | 0.275 | 0.150 |

The slope above regresses **predicted on actual**, with intercept, using validation observations; it is a descriptive compression statistic, not a fitted recalibration. Range and SD ratios below one suggest compression but can be obscured by extreme estimates; values above one can reflect unstable overshoots. Equality-line plots and signed errors by fixed bins provide complementary evidence. Correlation alone cannot establish accuracy.

[Prediction spread ratios](../results/diagnostics/charts/prediction_spread.png) ([SVG](../results/diagnostics/charts/prediction_spread.svg))

[B change paths and change scatter](../results/diagnostics/charts/validation_change_paths_scatter.png) ([SVG](../results/diagnostics/charts/validation_change_paths_scatter.svg))

B reconstructed prices have almost the actual level spread, largely because previous actual price is supplied. This does not mean monthly changes are captured: XGBoost/Ridge predicted-change SD is only 39.4%/52.8% of actual and predicted-on-actual change slope is 0.150/0.273. Among 30 fixed large-move months, actual mean absolute change is $8.78 while predicted mean absolute change is $2.37/$3.47. Of 38 actual turning months, direction is correct in 17 (44.7%) / 13 (34.2%). B improves pooled error and most yearly results over zero-change persistence, especially on large moves, but remains far from estimating their full magnitude; small rises/falls can be worse than persistence.

Fixed condition bins were recorded before new fits: price <=$40, $40–70 (upper endpoint included), >$70; change <=−$5, small negative, ±$0.01 tie, small positive, >=$5. These are fixed thresholds, not cutoffs chosen from model errors. Price-bin outcomes are shown for A, change-bin outcomes for B; every subgroup includes its sample count.

| experiment | family | condition | n | mae | rmse | bias | actual_average | predicted_average |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A | ridge | high >70 | 21 | 16.451 | 18.495 | 15.192 | 85.583 | 70.391 |
| A | ridge | low <=40 | 9 | 26.559 | 36.645 | -26.431 | 32.356 | 58.788 |
| A | ridge | middle 40–70 | 54 | 7.200 | 9.528 | 1.659 | 54.203 | 52.544 |
| A | xgb | high >70 | 21 | 18.935 | 22.385 | 17.208 | 85.583 | 68.375 |
| A | xgb | low <=40 | 9 | 24.685 | 26.455 | -24.685 | 32.356 | 57.041 |
| A | xgb | middle 40–70 | 54 | 8.720 | 10.607 | -6.983 | 54.203 | 61.186 |
| B | ridge | large fall <=-5 | 13 | 6.305 | 7.769 | -6.305 | -9.734 | -3.430 |
| B | ridge | large rise >=5 | 17 | 5.874 | 7.117 | 5.840 | 8.050 | 2.210 |
| B | ridge | small fall | 19 | 3.109 | 3.585 | -3.109 | -2.674 | 0.435 |
| B | ridge | small rise | 35 | 2.731 | 3.360 | 2.131 | 2.278 | 0.147 |
| B | xgb | large fall <=-5 | 13 | 6.933 | 8.173 | -6.933 | -9.734 | -2.801 |
| B | xgb | large rise >=5 | 17 | 7.259 | 8.422 | 7.259 | 8.050 | 0.791 |
| B | xgb | small fall | 19 | 3.153 | 3.684 | -3.153 | -2.674 | 0.479 |
| B | xgb | small rise | 35 | 2.383 | 3.125 | 2.010 | 2.278 | 0.268 |

[Bias by fixed price/change conditions](../results/diagnostics/charts/regime_bias.png) ([SVG](../results/diagnostics/charts/regime_bias.svg))

B turning months are sign reversals in actual monthly change relative to the immediately preceding calendar month. This is a descriptive retrospective label, not an observable ex-ante regime. A large move is fixed |change| >=$5. Near-zero predicted moves here use a fixed ±$1 diagnostic band, separate from the ±$0.01 direction tie rule.

| model_id | condition | n | direction_accuracy | actual_mean_absolute_change | predicted_mean_absolute_change | near_zero_predictions |
| --- | --- | --- | --- | --- | --- | --- |
| B_core_ridge | turning_month | 38 | 0.342 | 4.092 | 2.102 | 12 |
| B_core_ridge | large_absolute_change | 30 | 0.767 | 8.780 | 3.467 | 6 |
| B_core_ridge | all | 84 | 0.583 | 4.690 | 2.393 | 27 |
| B_core_xgb | turning_month | 38 | 0.447 | 4.092 | 1.933 | 9 |
| B_core_xgb | large_absolute_change | 30 | 0.733 | 8.780 | 2.366 | 6 |
| B_core_xgb | all | 84 | 0.607 | 4.690 | 1.986 | 20 |
| B_price_only_ridge | turning_month | 38 | 0.079 | 4.092 | 1.164 | 21 |
| B_price_only_ridge | large_absolute_change | 30 | 0.667 | 8.780 | 1.787 | 10 |
| B_price_only_ridge | all | 84 | 0.524 | 4.690 | 1.360 | 36 |
| B_price_only_xgb | turning_month | 38 | 0.316 | 4.092 | 1.482 | 21 |
| B_price_only_xgb | large_absolute_change | 30 | 0.700 | 8.780 | 2.215 | 12 |
| B_price_only_xgb | all | 84 | 0.619 | 4.690 | 1.582 | 38 |

## Temporal error structure and apparent lag

[Signed errors over validation](../results/diagnostics/charts/signed_errors.png) ([SVG](../results/diagnostics/charts/signed_errors.svg))

[Six-calendar-month trailing bias and MAE](../results/diagnostics/charts/trailing_errors.png) ([SVG](../results/diagnostics/charts/trailing_errors.svg))

[Year-by-month signed errors](../results/diagnostics/charts/signed_error_heatmaps.png) ([SVG](../results/diagnostics/charts/signed_error_heatmaps.svg))

[Error dependence with refit-boundary sensitivity](../results/diagnostics/charts/error_autocorrelation.png) ([SVG](../results/diagnostics/charts/error_autocorrelation.svg))

Trailing summaries require all six calendar months and may cross annual model refits, marked by dotted lines. They are descriptions of past validation errors, not a proposed bias correction. Runs reset at missing dates, annual January refits and neutral errors within ±$0.01. Autocorrelation uses exact calendar lag pairs for lags 1–6, with primary estimates restricted to the same annual model fit; an all-boundary version is shown as sensitivity. There are 77 within-year pairs at lag 1 and 42 at lag 6. Small samples, overlap, autocorrelation, nonlinear errors and refit changes invalidate a simple independent-error interpretation. **No formal p-values or significance bands are claimed.**

| model_id | direction | runs | months | longest_run | longest_start | longest_end |
| --- | --- | --- | --- | --- | --- | --- |
| A_core_xgb | overprediction | 9 | 55 | 12 | 2016-01 | 2016-12 |
| A_core_xgb | underprediction | 6 | 29 | 12 | 2022-01 | 2022-12 |
| A_core_ridge | overprediction | 10 | 38 | 9 | 2018-01 | 2018-09 |
| A_core_ridge | underprediction | 12 | 46 | 12 | 2021-01 | 2021-12 |
| B_core_xgb | overprediction | 21 | 40 | 5 | 2017-02 | 2017-06 |
| B_core_xgb | underprediction | 23 | 44 | 4 | 2019-01 | 2019-04 |
| B_core_ridge | overprediction | 22 | 42 | 5 | 2017-02 | 2017-06 |
| B_core_ridge | underprediction | 21 | 41 | 5 | 2017-07 | 2017-11 |

| experiment | model_id | lag | n_pairs | error_correlation |
| --- | --- | --- | --- | --- |
| A | A_core_ridge | 1 | 77 | 0.791 |
| A | A_core_xgb | 1 | 77 | 0.889 |
| B | B_core_ridge | 1 | 77 | 0.015 |
| B | B_core_xgb | 1 | 77 | 0.144 |

A within-year lag-one error correlations are 0.889 for XGBoost and 0.791 for Ridge (77 pairs), consistent with long stretches of level bias. B values are much smaller, 0.144 and 0.015, so a blanket lagged-error correction is not strongly supported for the change model. Boundary-sensitive versions tell the same broad story. These correlations do not isolate a physical reporting lag or a market mechanism.

Lead/lag associations are saved in `lead_lag_associations.csv` for offsets −2…+2: predicted(t) versus actual(t+offset), exact pairs within a refit year. These may reveal smoothness or persistence, but **no prediction is shifted, no future actual is used to improve a forecast, and no shifted MAE is reported**. Strong price-level lag associations can be mechanical consequences of persistent prices; B change behavior is the more informative missed-move diagnostic.

## Performance against baselines on identical months

| experiment | family | baseline_id | n | model_mae | baseline_mae | mean_absolute_error_difference | wins | losses | ties |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A | ridge | A_baseline_persistence | 84 | 11.587 | 4.690 | 6.897 | 23 | 61 | 0 |
| A | ridge | A_baseline_training_mean | 84 | 11.587 | 16.238 | -4.650 | 54 | 30 | 0 |
| A | xgb | A_baseline_persistence | 84 | 12.984 | 4.690 | 8.295 | 14 | 70 | 0 |
| A | xgb | A_baseline_training_mean | 84 | 12.984 | 16.238 | -3.253 | 55 | 29 | 0 |
| B | ridge | B_baseline_persistence | 84 | 4.005 | 4.690 | -0.684 | 47 | 37 | 0 |
| B | ridge | B_price_only_ridge | 84 | 4.005 | 4.501 | -0.495 | 46 | 38 | 0 |
| B | xgb | B_baseline_persistence | 84 | 4.248 | 4.690 | -0.442 | 49 | 35 | 0 |
| B | xgb | B_price_only_xgb | 84 | 4.248 | 4.467 | -0.219 | 43 | 41 | 0 |

[Monthly and cumulative error differences](../results/diagnostics/charts/baseline_error_differences.png) ([SVG](../results/diagnostics/charts/baseline_error_differences.svg))

[Yearly persistence comparison](../results/diagnostics/charts/yearly_baseline_comparison.png) ([SVG](../results/diagnostics/charts/yearly_baseline_comparison.svg))

A is compared with both preceding-training mean and previous-price persistence; B with zero-change persistence and the matching family’s trained price-history-only model. Price-only models were separately validation-selected in the original experiment, so this is a practical trained comparator, not a controlled single-feature coefficient effect. All pairings enforce identical months/actual targets. Cumulative differences sum monthly absolute-error differences; they are not returns or an independent statistical test. Yearly and fixed-bin win/loss/MAE differences are in `baseline_comparisons.csv`.

## Worst-month data and alignment audit

Ten unique validation months per experiment are selected by the larger absolute error of core XGBoost/Ridge. The union of overlapping A/B months is inspected once at source level. This targeted sample investigates failures; it is not a new evaluation subset or cherry-picked performance claim. All 84 eligible validation months remain in headline metrics.

| experiment | rank | month | actual_price | actual_change | core_xgb_error_actual_minus_predicted | core_ridge_error_actual_minus_predicted | baseline_persistence_absolute_error | xgb_missing_inputs | ridge_missing_inputs | xgb_out_of_training_range_features | ridge_novelty_percentile | stocks_us_commercial_days_from_month_end | stocks_cushing_days_from_month_end |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A | 1 | 2020-04 | 16.548 | -12.660 | -31.336 | -79.099 | 12.660 | 0 | 0 | 11 | 100.000 | 6.000 | 6.000 |
| A | 2 | 2020-05 | 28.562 | 12.015 | -38.064 | -56.875 | 12.015 | 0 | 0 | 8 | 100.000 | 2.000 | 2.000 |
| A | 3 | 2022-06 | 114.837 | 5.285 | 45.763 | 28.159 | 5.285 | 0 | 0 | 1 | 93.750 | 6.000 | 6.000 |
| A | 4 | 2020-03 | 29.208 | -21.335 | -41.374 | -41.922 | 21.335 | 0 | 0 | 2 | 99.074 | 4.000 | 4.000 |
| A | 5 | 2022-03 | 108.503 | 16.862 | 35.376 | 21.651 | 16.862 | 0 | 0 | 1 | 87.917 | 6.000 | 6.000 |
| A | 6 | 2022-05 | 109.552 | 7.775 | 34.039 | 27.296 | 7.775 | 0 | 0 | 0 | 92.500 | 4.000 | 4.000 |
| A | 7 | 2022-07 | 101.619 | -13.218 | 30.940 | 25.448 | 13.218 | 0 | 0 | 0 | 95.417 | 2.000 | 2.000 |
| A | 8 | 2022-04 | 101.778 | -6.725 | 29.028 | 11.945 | 6.725 | 0 | 0 | 0 | 98.750 | 1.000 | 1.000 |
| A | 9 | 2021-12 | 71.712 | -7.436 | 12.385 | 28.539 | 7.436 | 1 | 1 | 0 | 93.860 | 0.000 | 0.000 |
| A | 10 | 2022-08 | 93.665 | -7.954 | 27.243 | 15.365 | 7.954 | 0 | 0 | 0 | 85.417 | 5.000 | 5.000 |
| B | 1 | 2020-03 | 29.208 | -21.335 | -18.640 | -18.301 | 21.335 | 0 | 0 | 2 | 98.571 | 4.000 | 4.000 |
| B | 2 | 2022-03 | 108.503 | 16.862 | 17.333 | 14.847 | 16.862 | 0 | 0 | 1 | 88.889 | 6.000 | 6.000 |
| B | 3 | 2020-05 | 28.562 | 12.015 | 13.780 | 1.552 | 12.015 | 0 | 0 | 9 | 100.000 | 2.000 | 2.000 |
| B | 4 | 2022-01 | 83.222 | 11.510 | 13.552 | 11.653 | 11.510 | 0 | 0 | 0 | 93.162 | 3.000 | 3.000 |
| B | 5 | 2021-10 | 81.477 | 9.830 | 10.144 | 10.967 | 9.830 | 1 | 1 | 0 | 94.595 | 2.000 | 2.000 |
| B | 6 | 2022-04 | 101.778 | -6.725 | -5.049 | -10.730 | 6.725 | 0 | 0 | 1 | 99.145 | 1.000 | 1.000 |
| B | 7 | 2022-05 | 109.552 | 7.775 | 10.618 | 9.490 | 7.775 | 0 | 0 | 1 | 95.726 | 4.000 | 4.000 |
| B | 8 | 2018-11 | 56.964 | -13.785 | -10.391 | -9.353 | 13.785 | 0 | 0 | 6 | 96.237 | 0.000 | 0.000 |
| B | 9 | 2022-10 | 87.555 | 3.297 | 9.582 | 9.693 | 3.297 | 0 | 0 | 1 | 95.299 | 3.000 | 3.000 |
| B | 10 | 2020-04 | 16.548 | -12.660 | -9.224 | -4.241 | 12.660 | 0 | 0 | 11 | 100.000 | 6.000 | 6.000 |

[Annotated worst-month signed errors](../results/diagnostics/charts/worst_months_annotated.png) ([SVG](../results/diagnostics/charts/worst_months_annotated.svg))

Worst-input audit found **4 model/month/feature missing-input entries** and **110 out-of-training-range entries** across the paired core models. Missing values, if present, are explained by actual saved gaps/break suppression; Ridge’s exact training-fitted median and XGBoost’s native missing handling are recorded in `worst_input_details.csv`. No value is filled from the evaluation year. Stock observations remain in the target calendar month, with maximum month-end distance **6 days** across these inspected months. Daily targets pass the original completeness rule; maximum monthly published-EIA discrepancy in this worst-month set is **$0.0048**.

All modeled feature values were checked against the corresponding fold’s observed training range, not a later/global range. Range violations identify extrapolation risk, not automatically data errors. Training neighbors use training-only median/scaling and RMS standardized Euclidean distance, with three prior-month examples recorded in `worst_nearest_training_neighbors.csv`. The novelty percentile compares each query’s nearest distance with training leave-one-out nearest distances. A high percentile indicates an unusual joint feature vector under this metric, not a probability, cause, or proof that no economically similar episode existed.

Selected source rows, original quality codes, methodology flags and latest-week measurement dates were inspected only from saved snapshots. `worst_source_flags.csv` preserves those flags: ordinary observed/unassessed/caution labels are not newly discovered corruption. The documented January 2021 total-petroleum methodology break suppresses YOY bridges through 2021; any corresponding missing predictor is imputed within its training fold. Revised-vintage and country-definition uncertainties remain. The previously documented 24 incomplete daily-target training months and 89 monthly/daily-mean discrepancies affect the training target and its precision; no source data are repaired or replaced in this audit. There is no new evidence of a stock aggregation, calendar-lag, duplicate-representation or prediction/artifact mismatch. Known source problems may matter but do not numerically account for the much larger validation model errors by themselves.

The report’s existing shock windows are the only event labels used: COVID March–June 2020 and the configured 2022 energy-shock period. Those labels do not establish why a price moved. **External event attribution, including geopolitics, remains untested.**

## Training gaps and predefined complexity diagnostic

[Original XGBoost/Ridge training versus annual validation errors](../results/diagnostics/charts/original_training_validation.png) ([SVG](../results/diagnostics/charts/original_training_validation.svg))

Existing settings are copied from the frozen specification, not retuned here. The common learning rate is 0.03, full row/column sampling, deterministic seed 1729 and histogram trees. A existing: depth 2, 300 trees, minimum child weight 24, L2 30/L1 2. B existing: depth 3, 180 trees, same minimum child weight and penalties. Minimum child weight is a Hessian-sum support requirement; with squared-error constant Hessians it approximates minimum leaf sample support but does not guarantee balanced leaves.

Exactly three XGBoost settings per experiment/feature set were predefined in `diagnostic_config.json`: existing; modestly less restrictive (depth one greater, 300 trees, min-child 12, L2 15/L1 1); simpler (depth 1, 180 trees, min-child 36, L2 50/L1 4). Same chronological 2016–2022 folds, train-only feature screening, no early stopping, no final evaluation. These are diagnostic candidates, **not new selected production models**. Matched training/validation MAE/RMSE and exact feature sets are saved for each annual fold. Aggregated training errors repeat early observations across expanding fits and are descriptive, not independent out-of-sample estimates.

| experiment | feature_set | variant | n | mae | rmse | bias | mean_train_mae | mean_train_rmse |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A | core | existing | 84 | 12.984 | 16.510 | -2.832 | 4.728 | 6.785 |
| A | core | less_restrictive | 84 | 16.775 | 20.609 | -4.326 | 2.870 | 4.123 |
| A | core | simpler | 84 | 17.973 | 20.998 | -11.194 | 10.389 | 13.709 |
| A | international | existing | 84 | 12.331 | 16.416 | 0.350 | 4.489 | 6.391 |
| A | international | less_restrictive | 84 | 15.328 | 19.049 | -1.623 | 2.536 | 3.662 |
| A | international | simpler | 84 | 14.722 | 18.698 | -3.729 | 9.286 | 12.601 |
| B | core | existing | 84 | 4.248 | 5.642 | 0.521 | 2.898 | 3.943 |
| B | core | less_restrictive | 84 | 4.221 | 5.881 | 0.425 | 1.527 | 2.100 |
| B | core | simpler | 84 | 4.437 | 5.742 | 0.130 | 3.622 | 5.048 |
| B | international | existing | 84 | 4.121 | 5.497 | 0.485 | 2.837 | 3.871 |
| B | international | less_restrictive | 84 | 4.069 | 5.710 | 0.627 | 1.401 | 1.956 |
| B | international | simpler | 84 | 4.484 | 5.775 | 0.153 | 3.615 | 5.040 |

[Training versus validation complexity diagnostic](../results/diagnostics/charts/complexity_training_validation.png) ([SVG](../results/diagnostics/charts/complexity_training_validation.svg))

Chronological training-window diagnostic uses existing core XGBoost and Ridge settings with the last 120, last 180 calendar months or all preceding months. Every comparison uses the same 60 validation months in 2018–2022, with train-only coverage/imputation/scaling refitted. Missing eligible targets reduce the numeric training count inside a nominal window; actual counts and boundaries are saved. Shorter-window changes can reflect market regime relevance, sample size, missingness or feature eligibility simultaneously, so this is not a controlled identification of regime change.

| experiment | family | window | n | mae | rmse | mean_train_n | mean_train_mae |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A | xgb | 120 | 60 | 15.591 | 19.316 | 115.800 | 4.303 |
| A | xgb | 180 | 60 | 14.628 | 19.035 | 170.200 | 5.316 |
| A | xgb | expanding | 60 | 14.734 | 18.250 | 216.000 | 4.729 |
| A | ridge | 120 | 60 | 15.455 | 20.180 | 115.800 | 6.008 |
| A | ridge | 180 | 60 | 11.692 | 16.579 | 170.200 | 8.097 |
| A | ridge | expanding | 60 | 13.578 | 19.281 | 216.000 | 7.889 |
| B | xgb | 120 | 60 | 4.495 | 6.077 | 114.000 | 2.885 |
| B | xgb | 180 | 60 | 4.683 | 6.217 | 167.000 | 3.163 |
| B | xgb | expanding | 60 | 4.798 | 6.296 | 210.000 | 2.899 |
| B | ridge | 120 | 60 | 4.560 | 6.068 | 114.000 | 3.511 |
| B | ridge | 180 | 60 | 4.451 | 5.795 | 167.000 | 3.928 |
| B | ridge | expanding | 60 | 4.455 | 5.734 | 210.000 | 3.544 |

[Chronological training-window learning curves](../results/diagnostics/charts/chronological_learning_curves.png) ([SVG](../results/diagnostics/charts/chronological_learning_curves.svg))

The window evidence is mixed, not a universal benefit from discarding old history. On identical 2018–2022 months, A Ridge improves from $13.578 MAE with expanding training to $11.692 with a 180-calendar-month window, but deteriorates to $15.455 with 120 months. A XGBoost changes little with 180 months ($14.628 versus $14.734), and its RMSE worsens; 120 months is worse. B XGBoost benefits modestly from 120 months ($4.495 versus $4.798), whereas B Ridge’s 180-month and expanding MAEs are almost identical ($4.451/$4.455). This motivates narrow, nested window tests, not declaring rolling training best.

A core: loosening complexity changes validation MAE by **$+3.790**; simplifying changes it by **$+4.989** (negative is better). Low training error with little outer-validation gain is consistent with overfitting or insufficient stable signal; improvement from loosening would be consistent with some underfit restriction. Persistent range violations, correlated inputs and across-year error patterns also allow misspecification/regime-shift explanations. This small diagnostic cannot definitively separate them.

B core: loosening complexity changes validation MAE by **$-0.027**; simplifying changes it by **$+0.189** (negative is better). Low training error with little outer-validation gain is consistent with overfitting or insufficient stable signal; improvement from loosening would be consistent with some underfit restriction. Persistent range violations, correlated inputs and across-year error patterns also allow misspecification/regime-shift explanations. This small diagnostic cannot definitively separate them.

## Feature-group value and redundancy

U.S. inventories carry the largest conditional validation value for the expanded XGBoost model: removal raises MAE by $3.610 in A and $0.715 in B. International demand contributes smaller gains ($0.566/$0.225); removing international stocks slightly improves both ($0.003/$0.072). The effect is uneven by year. Core B improves over separately trained price-only models by $0.219 (XGBoost) / $0.495 (Ridge) MAE on validation. These findings support testing a small correction block; they do not establish independent or causal inventory influence.

The original 14 fixed-setting expanded-XGBoost group-removal pooled MAEs are valid and reused. Missing reduced-model predictions, RMSE and yearly detail were reconstructed with the exact original protocol and verified against those saved MAEs; no original output is replaced. One additional combined removal of all nine international features is evaluated per experiment. It holds the expanded-model settings fixed and therefore differs from separately tuned core-versus-expanded scores.

| experiment | removed_group | n | full_mae | removed_mae | mae_increase_after_removal | full_rmse | removed_rmse | rmse_increase_after_removal |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A | calendar | 84 | 12.331 | 12.297 | -0.034 | 16.416 | 16.384 | -0.032 |
| A | international_demand | 84 | 12.331 | 12.897 | 0.566 | 16.416 | 16.460 | 0.044 |
| A | international_inventory | 84 | 12.331 | 12.328 | -0.003 | 16.416 | 16.384 | -0.032 |
| A | refinery | 84 | 12.331 | 12.414 | 0.083 | 16.416 | 16.357 | -0.059 |
| A | supply | 84 | 12.331 | 12.245 | -0.086 | 16.416 | 16.142 | -0.275 |
| A | us_demand | 84 | 12.331 | 12.173 | -0.158 | 16.416 | 16.052 | -0.364 |
| A | us_inventory | 84 | 12.331 | 15.941 | 3.610 | 16.416 | 20.409 | 3.993 |
| A | international_all | 84 | 12.331 | 12.984 | 0.653 | 16.416 | 16.510 | 0.094 |
| B | calendar | 84 | 4.121 | 4.153 | 0.032 | 5.497 | 5.464 | -0.033 |
| B | international_demand | 84 | 4.121 | 4.347 | 0.225 | 5.497 | 5.741 | 0.244 |
| B | international_inventory | 84 | 4.121 | 4.050 | -0.072 | 5.497 | 5.419 | -0.078 |
| B | refinery | 84 | 4.121 | 4.196 | 0.074 | 5.497 | 5.542 | 0.046 |
| B | supply | 84 | 4.121 | 4.152 | 0.030 | 5.497 | 5.522 | 0.025 |
| B | us_demand | 84 | 4.121 | 4.165 | 0.043 | 5.497 | 5.538 | 0.041 |
| B | us_inventory | 84 | 4.121 | 4.837 | 0.715 | 5.497 | 6.275 | 0.778 |
| B | international_all | 84 | 4.121 | 4.248 | 0.126 | 5.497 | 5.642 | 0.145 |

[Group-removal MAE/RMSE](../results/diagnostics/charts/group_removal_performance.png) ([SVG](../results/diagnostics/charts/group_removal_performance.svg))

[Group-by-year removal effects](../results/diagnostics/charts/group_by_year.png) ([SVG](../results/diagnostics/charts/group_by_year.svg))

Positive removal differences mean the group helped conditionally; negative differences mean its removal improved error under fixed settings. Correlated substitutes, interactions, regularization and fixed settings limit interpretation. Supply/demand/inventories overlap in accounting; crude/gross inputs/capacity/utilization are related; Cushing is contained in U.S. stocks. No causal importance or independent economic quantity is inferred from these conditional errors.

[Initial-training feature correlations](../results/diagnostics/charts/initial_training_correlations.png) ([SVG](../results/diagnostics/charts/initial_training_correlations.svg))

Correlation heatmap uses **A’s first training fold only**, 2000–2015 and 168 eligible price targets, with raw pairwise-complete observations and minimum 24 pairs; pair counts are saved. B initial-training correlations (162 eligible change targets, including price-history predictors) are separate CSVs. Full-calendar 2000–June 2026 **predictor-only** correlations are explicitly labeled `full_sample_predictors_only_descriptive_NOT_selection`, are not the training heatmap, and never guide model/feature/next-experiment choices. Trend correlations, missingness and identities can inflate apparent redundancy; no outcome correlation feature ranking is used.

## Two highest-value next experiments — proposed, not executed

1. **A: a compact Ridge model with a nested 180-month-versus-expanding window test and explicit extrapolation checks.** Predefine a small set of nonredundant fundamentals (e.g. retain one throughput/denominator representation and separate stock levels from builds), compare strongly regularized linear formulations with the existing shallow-tree benchmark, and use inner chronological folds for any window/penalty choice. A Ridge’s matched 180-month diagnostic improves validation MAE by $1.886 over expanding training, whereas adding XGBoost capacity worsens A by $3.791. The unusually large range violations in April/May 2020, signed-bin bias and correlated refinery/accounting inputs motivate testing stability before adding flexibility. Do not promote the 180-month candidate directly; the window was evaluated on reused validation. Retain A’s prohibition on price-derived predictors and the original target as the baseline; include a clearly separate target-quality sensitivity using the already-saved official monthly series, not invented daily observations.

2. **B: isolate a small fundamentals correction to a trained price-history model.** Predefine inventory level/build and the small international-demand block as candidate corrections, compare against persistence and the same trained price-only model, and require added value across held-out validation years and the fixed large-rise/large-fall bins. Use a nested chronology for selection and preserve a later untouched period for eventual confirmation; the already-described original final test is not a fresh selection set. Validation group removal and price-only comparisons provide the evidence for this narrow test, while compressed large changes and uneven yearly gains argue against adding many countries or broadly loosening trees. Neither recommendation assumes an external geopolitical explanation.

These proposals follow validation diagnostics only. They are experiments to falsify explanations and assess stable added value, not claims that the proposed specifications will win. The current audit does not run them, create a realistic historical forecasting information set, add news/geopolitics, or deploy anything.

## Original final-test behavior — descriptive only

| experiment | feature_set | family | n | mae | rmse | bias |
| --- | --- | --- | --- | --- | --- | --- |
| A | baseline | persistence | 42 | 4.583 | 6.527 | 0.199 |
| A | baseline | training_mean | 42 | 11.365 | 14.252 | 9.984 |
| A | core | ridge | 42 | 13.813 | 18.892 | 0.087 |
| A | core | xgb | 42 | 12.979 | 15.476 | 2.859 |
| A | international | ridge | 42 | 10.881 | 14.694 | -0.887 |
| A | international | xgb | 42 | 11.593 | 13.943 | 0.726 |
| B | baseline | persistence | 42 | 4.583 | 6.527 | 0.199 |
| B | core | ridge | 42 | 4.400 | 6.267 | 0.936 |
| B | core | xgb | 42 | 4.536 | 6.743 | 0.188 |
| B | international | ridge | 42 | 4.182 | 6.036 | 0.400 |
| B | international | xgb | 42 | 4.628 | 6.742 | 0.215 |
| B | price_only | ridge | 42 | 4.401 | 6.263 | 0.201 |
| B | price_only | xgb | 42 | 4.616 | 6.476 | -0.476 |

[Saved original final-test paths](../results/diagnostics/charts/original_final_descriptive.png) ([SVG](../results/diagnostics/charts/original_final_descriptive.svg))

Final test is 2023–June 2026 with the original annual expanding refits. These scores are copied/recomputed from original saved predictions only. They are deliberately separated from the new complexity/window/group comparisons and from next-experiment selection. Reproducing original model artifact predictions verifies identity; it is not evaluation of a new candidate on final data.

## Checks, limitations and offline reproduction

The audit verifies saved target/lag alignment, metrics, opposite error-sign conventions, chronology and original frozen settings; loads all 40 original final model artifacts and matches their saved predictions; reconstructs all ten learned original validation specifications; enforces identical group/baseline calendars; refits preprocessing on preceding training months; verifies the 14 reused group MAEs; saves all new fold boundaries/features/parameters; and compares SHA-256 hashes of protected original files before/after. Network is blocked during the complete command. Focused diagnostic tests and an actual deterministic offline rerun are recorded in `results/diagnostics/tests.txt` and `reproduction_check.json`; integrity/count evidence is in `verification.json`.

```powershell
Set-Location C:\Users\admin\Desktop\WTIModelResearch
.\.venv\Scripts\python.exe -m src.diagnostics.run --offline
.\.venv\Scripts\python.exe -m unittest tests.test_diagnostics -v
```

Diagnostic configuration is `results/diagnostics/diagnostic_config.json`, software versions `software_versions.json`, exact fold/feature/parameter records `diagnostic_fold_audit.json`. All new tables/PNG/SVGs are below `results/diagnostics/`; the only new note is this report. Original configurations and artifacts are not overwritten. SVGs preserve editable text; PNGs are shareable. All saved figures are visually inspected, with evidence recorded separately in `visual_qa.json`.

This remains a small, revised-vintage, contemporaneous hindsight experiment. Validation originally selected hyperparameters, and is now reused for diagnostics; it is not a new untouched holdout. The small complexity check is not formal identification of overfitting/underfitting, and year/bin subgroups are small and dependent. Extreme-month rankings are descriptive. Correlations and group removals are conditional model behavior, not causation. Missing geopolitical information is a possible omitted input, but no attribution or evidence of its explanatory contribution is established. Training-target reporting holes remain an unresolved limitation. No shuffled learning curve, formal independent-error significance claim, future-shifted improvement, broad search, new dataset or diagnostic-candidate final score is used.
