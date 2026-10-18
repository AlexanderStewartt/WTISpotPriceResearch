# WTI feature-engineering and controlled model comparison

**Completed in `C:/Users/admin/Desktop/WTIModelResearch`. All 21 requested definitions are implemented with real data; all 14 physical and 7 external fields assessed, constructed and audited.** Original source modules/configs/data/models/reports and the diagnostic audit are preserved. The original January 2000–June 2026 calendar remains; complete official monthly target is used in this separate experiment.

**Hindsight/oracle only.** Realized month-t fundamentals and later-revised histories/agency estimates are permitted. Local transforms never use an observation month after t. This does not establish deployable forecasting, information availability or causation. The inspected2023–June 2026 test period is explicitly exploratory; no configuration choice or tuning uses it. Full-context features may contain those months for reporting, but selection receives a physical slice endingDecember2022.

**Main result:** A improves: corrected-original XGBoost MAE $12.727 → compact fixed$10.515 → limited-tuned$10.408, an 18.2% reduction versus the corrected original. It still loses to persistence ($4.691) in every validation year. B receives no new-feature improvement: corrected core$4.251, compact$4.728–$4.821, original+14$4.356. Its selected existing international model scores$4.211 versus previous international$4.121, so it is not a new-feature success. No external addition beats original-feature XGBoost on the matched shorter period. All 21 fields are implemented; source coverage remains explicitly limited.

## Status, definitions and target

| number | feature | first_numeric | last_numeric | numeric_months | validation_numeric |
| --- | --- | --- | --- | --- | --- |
| 1 | crude_seasonal_pct | 2000-01 | 2026-06 | 282 | 84 |
| 2 | cushing_seasonal_pct | 2007-04 | 2026-06 | 229 | 84 |
| 3 | crude_stock_build_mbd | 2000-01 | 2026-06 | 317 | 84 |
| 4 | gasoline_stocks_seasonal_pct | 2000-01 | 2026-06 | 318 | 84 |
| 5 | distillate_stocks_seasonal_pct | 2000-01 | 2026-06 | 318 | 84 |
| 6 | demand_total_seasonal_pct | 2000-01 | 2026-06 | 282 | 60 |
| 7 | demand_total_yoy3_pct | 2000-01 | 2026-06 | 304 | 70 |
| 8 | demand_gasoline_yoy3_pct | 2000-01 | 2026-06 | 318 | 84 |
| 9 | demand_distillate_yoy3_pct | 2000-01 | 2026-06 | 318 | 84 |
| 10 | demand_jet_yoy3_pct | 2000-01 | 2026-06 | 318 | 84 |
| 11 | north_america_production_change_mbd | 2000-06 | 2026-06 | 313 | 84 |
| 12 | selected_exporter_production_change_mbd | 2000-06 | 2026-06 | 313 | 84 |
| 13 | refinery_crude_seasonal_pct | 2000-01 | 2026-06 | 318 | 84 |
| 14 | refinery_utilization_seasonal_pp | 2000-01 | 2026-06 | 318 | 84 |
| 15 | global_liquids_balance_mbd | 2000-01 | 2024-12 | 300 | 84 |
| 16 | global_liquids_balance_3m_mbd | 2000-01 | 2024-12 | 300 | 84 |
| 17 | opec_spare_capacity_mbd | 2000-01 | 2026-06 | 318 | 84 |
| 18 | world_ip_yoy3_pct | 2001-03 | 2026-06 | 304 | 84 |
| 19 | broad_dollar_month_change_pct | 2006-02 | 2026-06 | 245 | 84 |
| 20 | geopolitical_threats_log1p | 2000-01 | 2026-06 | 318 | 84 |
| 21 | geopolitical_acts_log1p | 2000-01 | 2026-06 | 318 | 84 |

[Target verification](target_verification.md), [feature formulas and missingness](feature_dictionary.md), [source assessment and exact endpoints](external_source_inventory.md). Official monthly target restores24 training observations (A168→192, B162→192); B lags are recalculated consistently. EIA daily XLS/HTML agree9517 rows including −$36.98 April 20,2020; monthly differences exceed$0.011 in 89 months, max$1.6725. No interpolated price or imputed target. Exact upstream daily holes remain unresolved; monthly values are direct published observations with the same documented unweighted daily averaging convention.

## Before/after XGBoost: target, sample, then features

Every row below uses the same84 validation months2016–22. `old_target` is exact reproduction, `monthly_old_eligibility` keeps all old target/lag missing masks while replacing values, `canonical` restores monthly target/context and training rows. Changes across target versions are measurement/sample effects, not pure feature gains. All primary feature comparisons first hold the original frozen XGBoost settings fixed.

| experiment | scenario | feature_set | n | mae | rmse | direction_accuracy | change_sd_ratio |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A | canonical | compact_small | 84 | 10.515 | 14.605 | 0.607 | 2.308 |
| A | canonical | compact | 84 | 10.908 | 15.225 | 0.607 | 2.406 |
| A | canonical | international_plus14 | 84 | 13.228 | 16.927 | 0.595 | 2.681 |
| A | canonical | original_international | 84 | 12.370 | 16.618 | 0.571 | 2.739 |
| A | canonical | original_plus14 | 84 | 13.926 | 17.269 | 0.595 | 2.638 |
| A | canonical | original | 84 | 12.727 | 16.733 | 0.595 | 2.746 |
| A | monthly_old_eligibility | original_international | 84 | 12.319 | 16.402 | 0.571 | 2.698 |
| A | monthly_old_eligibility | original | 84 | 12.993 | 16.509 | 0.583 | 2.696 |
| A | old_target | original_international | 84 | 12.331 | 16.416 | 0.571 | 2.702 |
| A | old_target | original | 84 | 12.984 | 16.510 | 0.595 | 2.698 |
| A | tuned_1 | compact_small | 84 | 10.408 | 14.406 | 0.571 | 2.246 |
| A | tuned_2 | compact_small | 84 | 10.870 | 15.067 | 0.631 | 2.424 |
| B | canonical | compact_small | 84 | 4.728 | 6.109 | 0.500 | 0.311 |
| B | canonical | compact | 84 | 4.821 | 6.105 | 0.500 | 0.292 |
| B | canonical | international_plus14 | 84 | 4.370 | 5.690 | 0.583 | 0.332 |
| B | canonical | original_international | 84 | 4.211 | 5.652 | 0.631 | 0.344 |
| B | canonical | original_plus14 | 84 | 4.356 | 5.691 | 0.595 | 0.366 |
| B | canonical | original | 84 | 4.251 | 5.698 | 0.643 | 0.369 |
| B | canonical | price_only | 84 | 4.469 | 6.090 | 0.619 | 0.325 |
| B | monthly_old_eligibility | original_international | 84 | 4.085 | 5.472 | 0.643 | 0.323 |
| B | monthly_old_eligibility | original | 84 | 4.229 | 5.631 | 0.619 | 0.394 |
| B | old_target | original_international | 84 | 4.121 | 5.497 | 0.595 | 0.325 |
| B | old_target | original | 84 | 4.248 | 5.642 | 0.607 | 0.394 |
| B | tuned_1 | original_international | 84 | 4.313 | 5.858 | 0.571 | 0.448 |
| B | tuned_2 | original_international | 84 | 4.293 | 5.718 | 0.607 | 0.350 |

A fixed settings: depth 2/300 trees/min-child24/L2=30/L1=2. B: depth 3/180 trees/same penalties. Both learning rate0.03, full row/column sampling, hist, seed1729,2 threads. Exact previous core and expanded specifications are reproduced under each target bridge. New full-sample candidates include both20/22-feature compact physical representations and core/international original+14. The two compact sets are predefined in config, not hand-edited after outcomes; all candidates, including harmful ones, are reported.

XGBoost uses native learned missing branches, without numeric imputation. Ridge uses each fold’s training-only median imputer, then training-only standardization, with frozen original alpha 10(A)/100(B). Coverage screen is the original >=65% numeric and>=96 numeric training months, recomputed each fold. Cushing seasonal deviation has103/192 initial numeric months and initially drops; it is still implemented and eventually enters as coverage permits. No target rows are removed because predictor values are missing. Exact feature sets, drop lists, parameters, dates, numeric counts and Ridge medians are in `fold_audit.json`.

Ridge, persistence and original trained price-history-only benchmarks:

| experiment | feature_set | family | n | mae | rmse |
| --- | --- | --- | --- | --- | --- |
| A | compact | ridge | 84 | 21.535 | 31.669 |
| A | compact_small | ridge | 84 | 20.127 | 30.865 |
| A | international_plus14 | ridge | 84 | 13.051 | 17.598 |
| A | original_international | ridge | 84 | 12.426 | 18.627 |
| A | original_plus14 | ridge | 84 | 15.183 | 18.200 |
| A | original | ridge | 84 | 12.238 | 16.844 |
| A | persistence | baseline | 84 | 4.691 | 6.095 |
| B | compact | ridge | 84 | 4.692 | 6.314 |
| B | compact_small | ridge | 84 | 4.635 | 6.253 |
| B | international_plus14 | ridge | 84 | 4.308 | 5.614 |
| B | original_international | ridge | 84 | 3.993 | 5.162 |
| B | original_plus14 | ridge | 84 | 4.230 | 5.584 |
| B | original | ridge | 84 | 3.931 | 5.155 |
| B | persistence | baseline | 84 | 4.691 | 6.095 |
| B | price_only | ridge | 84 | 4.480 | 5.896 |
| B | price_only | xgb | 84 | 4.469 | 6.090 |

[Actual, original and selected XGBoost prices](../results/feature_experiments/charts/price_paths.png) ([SVG](../results/feature_experiments/charts/price_paths.svg))

[Actual and estimated monthly changes](../results/feature_experiments/charts/change_paths.png) ([SVG](../results/feature_experiments/charts/change_paths.svg))

[Equality-line price scatter](../results/feature_experiments/charts/price_scatter.png) ([SVG](../results/feature_experiments/charts/price_scatter.svg))

**A:** previous core XGBoost MAE $12.984; official target/restored sample original core$12.727; selected fixed `compact_small`$10.515; after the limited tuning$10.408 (RMSE $14.406). Selected minus corrected-original MAE **$-2.318**; selected minus previous-core **$-2.576**, which combines multiple effects. Selection is by validation MAE; uncertainty from reused validation remains.

**B:** previous core XGBoost MAE $4.248; official target/restored sample original core$4.251; selected fixed `original_international`$4.211; after the limited tuning$4.211 (RMSE $5.652). Selected minus corrected-original MAE **$-0.040**; selected minus previous-core **$-0.037**, which combines multiple effects. Selection is by validation MAE; uncertainty from reused validation remains.

A’s compact transformations improve core XGBoost substantially, but adding all 14 fields to the larger original feature list worsens error. B’s best full-period XGBoost is the existing international representation: no new physical transformation configuration beats corrected original core. Its small core-relative gain is not a new-feature discovery; against previous international XGBoost it does not establish improvement. Larger input sets/derived fields are not automatically better.

## External groups: matched common-period controls

All 7 external fields exist overFebruary2006–December 2024. Restrict both training and evaluation to this shared observed external calendar; recompute original/compact/persistence/price-only controls on it. Validation still84 dates, but initial training is119 instead of192. Thus common-period scores must be compared to common-period controls, not full-training scores. Single groups and all-groups share the same dates/training start, so their differences do not come from different sample coverage.

| experiment | scenario | feature_set | family | n | mae | rmse |
| --- | --- | --- | --- | --- | --- | --- |
| A | canonical | compact_physical | xgb | 84 | 13.951 | 17.384 |
| A | canonical | external_activity_dollar | xgb | 84 | 14.736 | 18.159 |
| A | canonical | external_all | ridge | 84 | 14.768 | 20.144 |
| A | canonical | external_all | xgb | 84 | 15.152 | 18.437 |
| A | canonical | external_balance_capacity | xgb | 84 | 15.187 | 18.400 |
| A | canonical | external_geopolitics | xgb | 84 | 14.119 | 17.499 |
| A | canonical | original | xgb | 84 | 14.882 | 18.343 |
| A | canonical | persistence | baseline | 84 | 4.691 | 6.095 |
| A | tuned_1 | compact_physical | xgb | 84 | 12.684 | 15.883 |
| A | tuned_2 | compact_physical | xgb | 84 | 14.088 | 16.908 |
| B | canonical | compact_physical | xgb | 84 | 4.728 | 6.176 |
| B | canonical | external_activity_dollar | xgb | 84 | 4.618 | 6.071 |
| B | canonical | external_all | ridge | 84 | 4.392 | 5.933 |
| B | canonical | external_all | xgb | 84 | 4.512 | 5.978 |
| B | canonical | external_balance_capacity | xgb | 84 | 4.582 | 6.082 |
| B | canonical | external_geopolitics | xgb | 84 | 4.783 | 6.277 |
| B | canonical | original | xgb | 84 | 4.348 | 5.794 |
| B | canonical | persistence | baseline | 84 | 4.691 | 6.095 |
| B | canonical | price_only | ridge | 84 | 4.461 | 5.885 |
| B | canonical | price_only | xgb | 84 | 4.458 | 6.215 |

A external additions all worsen the matched compact physical baseline. For B, balance/capacity and activity/dollar improve the weaker compact model, and all groups together improve it most; geopolitics alone worsens it. **None of the external group additions beats the matched original-feature XGBoost baseline**, so they have not demonstrated added value over the strongest relevant control. This is conditional model performance, not a claim the variables have no economic effect.

## Limited chronological tuning and validation reuse

Exactly two alternative parameter vectors are predefined before fitting: depth 2/300 trees/min-child12/L2=15/L1=1; depth 2/300 trees/min-child36/L2=50/L1=4. At most one promising fixed configuration per experiment/pool is tuned; it must improve that pool’s original-core MAE. Existing parameters are retained as a candidate. B common-period baseline had no improving feature candidate, so it receives no exploratory tuning. Every candidate uses annual expanding2016–22 folds; no random splits, early stopping or final scores. This is a small reused-validation tuning comparison, not a nested independent estimate of the search’s benefit.

| experiment | pool | feature_set | candidate | promising | n | mae | rmse |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A | full | compact_small | existing | True | 84 | 10.515 | 14.605 |
| A | full | compact_small | alternative_1 | True | 84 | 10.408 | 14.406 |
| A | full | compact_small | alternative_2 | True | 84 | 10.870 | 15.067 |
| A | external_common | compact_physical | existing | True | 84 | 13.951 | 17.384 |
| A | external_common | compact_physical | alternative_1 | True | 84 | 12.684 | 15.883 |
| A | external_common | compact_physical | alternative_2 | True | 84 | 14.088 | 16.908 |
| B | full | original_international | existing | True | 84 | 4.211 | 5.652 |
| B | full | original_international | alternative_1 | True | 84 | 4.313 | 5.858 |
| B | full | original_international | alternative_2 | True | 84 | 4.293 | 5.718 |
| B | external_common | original | existing | False | 84 | 4.348 | 5.794 |

## Large moves, persistence and compression

| experiment | role | n | mae | rmse | direction_accuracy | change_sd_ratio |
| --- | --- | --- | --- | --- | --- | --- |
| A | original | 30 | 20.009 | 23.620 | 0.567 | 2.454 |
| A | selected | 30 | 15.876 | 21.015 | 0.533 | 2.003 |
| A | persistence | 30 | 8.780 | 9.530 | 0.000 | 0.000 |
| B | original | 30 | 7.355 | 8.496 | 0.733 | 0.270 |
| B | selected | 30 | 7.482 | 8.540 | 0.733 | 0.244 |
| B | persistence | 30 | 8.780 | 9.530 | 0.000 | 0.000 |

Large moves remain |monthly dollar change|>=5, low prices<=40, high prices>70 and neutral-direction tolerance$0.01, fixed to prior diagnostics. Thresholds are not selected to favor a model. Small daily/monthly target differences may shift bin membership, so current counts are printed. A implied change subtracts previous actual price **for evaluation only**, not an A feature. B modeled-change error equals reconstructed-price error.

| experiment | role | condition | n | mae | bias |
| --- | --- | --- | --- | --- | --- |
| A | original | low <=40 | 9 | 26.406 | -26.406 |
| A | original | high >70 | 21 | 19.016 | 18.989 |
| A | selected | low <=40 | 9 | 21.411 | -20.363 |
| A | selected | high >70 | 21 | 15.173 | 14.386 |
| A | persistence | low <=40 | 9 | 8.088 | -1.646 |
| A | persistence | high >70 | 21 | 6.580 | 1.040 |
| B | original | low <=40 | 9 | 7.252 | -0.841 |
| B | original | high >70 | 21 | 6.141 | 2.462 |
| B | selected | low <=40 | 9 | 7.340 | -0.792 |
| B | selected | high >70 | 21 | 5.930 | 2.089 |
| B | persistence | low <=40 | 9 | 8.088 | -1.646 |
| B | persistence | high >70 | 21 | 6.580 | 1.040 |

| experiment | role | response | std_ratio | range_ratio | predicted_on_actual_slope |
| --- | --- | --- | --- | --- | --- |
| A | original | price | 0.419 | 0.316 | 0.205 |
| A | original | change | 2.746 | 2.530 | 0.545 |
| A | selected | price | 0.648 | 0.597 | 0.422 |
| A | selected | change | 2.246 | 2.113 | 0.214 |
| B | original | price | 0.971 | 0.975 | 0.927 |
| B | original | change | 0.369 | 0.263 | 0.133 |
| B | selected | price | 0.984 | 0.979 | 0.940 |
| B | selected | change | 0.344 | 0.232 | 0.131 |

A reduces large-move price MAE from $20.009 to $15.876, but persistence remains much better at $8.780. Its low-price mean overprediction falls $26.406→$20.363 and high-price underprediction $18.989→$14.386; neither disappears. Price SD ratio rises0.419→0.648, and within-refit-year lag1 error correlation falls0.898→0.771. Thus compression/persistence improve partly, not disappear. B large-move MAE worsens slightly $7.355→$7.482, despite lower pooled error; modeled-change SD ratio falls0.369→0.344 and lag1 error correlation increases0.148→0.166. This provides no large-move/compression breakthrough.

The generic change columns above are prediction minus previous actual price; for A this is an evaluation-only anchored price difference whose error equals price error, not a modeled response or the month-to-month motion of its estimates. The A change-path figure instead uses prediction(t) minus prediction(t−1), with83 consecutive validation pairs and no invented preceding estimate; `consecutive_level_change_diagnostics.csv` reports its compression. B figures use its modeled dollar changes. Level tracking in B largely comes from supplied previous actual price. Wider predictions are not automatically more accurate; no rescaling/recalibration forces movement.

| experiment | role | lag | n_pairs | error_correlation |
| --- | --- | --- | --- | --- |
| A | original | 1 | 77 | 0.898 |
| A | selected | 1 | 77 | 0.771 |
| A | persistence | 1 | 77 | 0.282 |
| B | original | 1 | 77 | 0.148 |
| B | selected | 1 | 77 | 0.166 |
| B | persistence | 1 | 77 | 0.282 |

Error ACF uses exact calendar pairs at lags1–6; primary estimates stay within a refit year, with boundary sensitivity CSV retained. Signed runs reset at gaps, annual refits and near-zero errors. Full runs are in `signed_error_runs.csv`; trailing6-calendar-month MAE requires all6 values. These describe dependent residuals, without independent-error significance claims.

| experiment | role | start | end | n | direction | mean_signed_error |
| --- | --- | --- | --- | --- | --- | --- |
| A | original | 2020-01 | 2020-12 | 12 | overprediction | -21.484 |
| A | original | 2022-01 | 2022-12 | 12 | underprediction | 26.631 |
| A | selected | 2022-01 | 2022-11 | 11 | underprediction | 19.355 |
| A | selected | 2016-01 | 2016-09 | 9 | overprediction | -8.332 |
| B | original | 2017-02 | 2017-07 | 6 | overprediction | -2.892 |
| B | original | 2016-02 | 2016-06 | 5 | underprediction | 2.561 |
| B | selected | 2017-02 | 2017-06 | 5 | overprediction | -2.721 |
| B | selected | 2019-09 | 2019-12 | 4 | underprediction | 1.552 |

[Signed errors and rolling MAE](../results/feature_experiments/charts/signed_rolling_errors.png) ([SVG](../results/feature_experiments/charts/signed_rolling_errors.svg))

[Errors in fixed large-move months](../results/feature_experiments/charts/large_move_errors.png) ([SVG](../results/feature_experiments/charts/large_move_errors.svg))

[Yearly validation consistency](../results/feature_experiments/charts/yearly_errors.png) ([SVG](../results/feature_experiments/charts/yearly_errors.svg))

A’s selected model beats corrected-original XGBoost in 4/7 years, with its largest gain in 2022 ($8.201 MAE reduction);2017/2018/2019 worsen. B’s existing international choice beats corrected-core in 4/7 years and worsens2020, so its tiny pooled gain is uneven. A’s consecutive estimate-change MAE worsens$5.698→$7.138 over83 pairs, with an April 2020 estimate jump about−$50.29; better price-level error does not imply better month-to-month movement. Annual-refit jumps are included and clearly marked.

## Feature group removal

Selected full- and common-period configurations are refit with one registered group removed, fixing the selected parameters and fold preprocessing. Identical targets/months enforced; positive removed-minus-full error means removing the group harms performance. Group removals are conditional on correlated retained features and chosen settings; they are not causal importance. In B removal of lagged price history still reconstructs from previous actual price by the experiment definition; it removes modeled history predictors, not the reconstruction anchor.

For A full-period selection, removing demand/inventory raises MAE $4.724/$3.674; removing supply modestly lowers it$0.160. Refinery/calendar effects are small (~$0.12), and demand/inventory yearly effects vary substantially. B’s strongest conditional group is inventory (removal+$0.514); refinery/international demand give smaller gains, international inventory is effectively unchanged, and removing modeled price-history fields slightly improves MAE $0.039. Small conditional differences on reused validation are inconclusive evidence of stable general benefit.

| experiment | pool | removed_group | n | full_mae | removed_mae | mae_increase_after_removal | rmse_increase_after_removal |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A | full | calendar | 84 | 10.408 | 10.521 | 0.112 | 0.029 |
| A | full | demand | 84 | 10.408 | 15.132 | 4.724 | 3.903 |
| A | full | inventory | 84 | 10.408 | 14.082 | 3.674 | 3.982 |
| A | full | refinery | 84 | 10.408 | 10.531 | 0.122 | 0.089 |
| A | full | supply | 84 | 10.408 | 10.249 | -0.160 | -0.117 |
| A | external_common | calendar | 84 | 12.684 | 12.424 | -0.260 | -0.288 |
| A | external_common | demand | 84 | 12.684 | 12.303 | -0.381 | -0.651 |
| A | external_common | inventory | 84 | 12.684 | 15.688 | 3.004 | 4.241 |
| A | external_common | refinery | 84 | 12.684 | 12.642 | -0.042 | -0.010 |
| A | external_common | supply | 84 | 12.684 | 12.607 | -0.077 | 0.001 |
| B | full | calendar | 84 | 4.211 | 4.290 | 0.079 | -0.039 |
| B | full | demand | 84 | 4.211 | 4.242 | 0.031 | 0.019 |
| B | full | international_demand | 84 | 4.211 | 4.290 | 0.079 | 0.098 |
| B | full | international_inventory | 84 | 4.211 | 4.211 | -0.000 | 0.012 |
| B | full | inventory | 84 | 4.211 | 4.725 | 0.514 | 0.590 |
| B | full | price_history | 84 | 4.211 | 4.173 | -0.039 | -0.048 |
| B | full | refinery | 84 | 4.211 | 4.315 | 0.104 | 0.029 |
| B | full | supply | 84 | 4.211 | 4.228 | 0.017 | -0.072 |
| B | external_common | calendar | 84 | 4.348 | 4.337 | -0.010 | -0.084 |
| B | external_common | demand | 84 | 4.348 | 4.324 | -0.024 | -0.045 |
| B | external_common | inventory | 84 | 4.348 | 4.805 | 0.457 | 0.561 |
| B | external_common | price_history | 84 | 4.348 | 4.391 | 0.043 | 0.075 |
| B | external_common | refinery | 84 | 4.348 | 4.355 | 0.008 | -0.008 |
| B | external_common | supply | 84 | 4.348 | 4.312 | -0.035 | -0.071 |

[Fixed feature and external-group comparisons](../results/feature_experiments/charts/feature_comparisons.png) ([SVG](../results/feature_experiments/charts/feature_comparisons.svg))

[Selected model group removal](../results/feature_experiments/charts/group_removal.png) ([SVG](../results/feature_experiments/charts/group_removal.svg))

[Conditional group differences by year](../results/feature_experiments/charts/group_by_year.png) ([SVG](../results/feature_experiments/charts/group_by_year.svg))

[Representative features and actual coverage gaps](../results/feature_experiments/charts/feature_histories.png) ([SVG](../results/feature_experiments/charts/feature_histories.svg))

## Previously inspected test — exploratory only

Concrete selections are frozen before new test scoring, with all model choice based on validation endingDecember2022. Full-period selected/original XGBoost use2023–June 2026 (42 months); common-period selected/original use2023–24 (24 months) because forecast-classified balances are excluded. Annual expanding refits may use earlier realized test observations, exactly as the original procedure, without retuning. Test outcomes are not used to revise conclusions about which candidate to select.

| experiment | pool | feature_set | scenario | n | mae | rmse |
| --- | --- | --- | --- | --- | --- | --- |
| A | external_common | original | canonical | 24 | 8.416 | 9.662 |
| A | full | original | canonical | 42 | 12.669 | 15.528 |
| A | external_common | compact_physical | tuned_1 | 24 | 8.582 | 10.905 |
| A | full | compact_small | tuned_1 | 42 | 10.788 | 13.383 |
| B | external_common | original | canonical | 24 | 3.975 | 4.671 |
| B | full | original_international | canonical | 42 | 4.638 | 6.700 |
| B | full | original | canonical | 42 | 4.537 | 6.682 |

## Verification, limitations and exact commands

Focused tests cover seasonal/rolling future exclusion, calendar adjacency, units/signs, denominator behavior, methodology boundaries, fixed-member completeness, forecast exclusion, target-free feature registration, common samples and fold training-only preprocessing. Original frozen specifications are reproduced with max prediction discrepancy<1e-6; original-file SHA-256 preservation, raw response hashes, duplicate/date checks and source identities are verified. All figures have PNG/SVG versions and visual QA. An actual offline rebuild+model rerun is recorded in `reproduction_check.json`; tests in `tests.txt`, preservation/verification in `verification.json`. Model artifacts and their fold sidecars are saved separately under this experiment.

Actual completion checks: **27 tests pass; 17 numeric CSV files reproduce byte-for-byte offline; 253 original project files and all selected sibling-module source files remain unchanged; 414 new saved model artifacts reload and match recorded predictions** (maximum discrepancy5.7e-14 dollars). All10 PNG/SVG figures were visually inspected. Detailed evidence: `verification.json`, `reproduction_check.json`, `artifact_prediction_check.json`, `source_module_integrity.json`, `visual_qa.json`.

Current revised data, agency-estimated consumption/capacity and CPB source estimation/seasonal adjustment are oracle limitations. Monthly national stock measurement differs from preserved old weekly levels; Cushing remains weekly. Supply country/regional reconciliation, demand2021 break, capacity2025 definition revision and current OPEC membership remain source uncertainties. The dollar forces a shorter training history and balance limits exploratory-test coverage. Validation was already used to select old models and is reused here for feature selection/tuning; no model preference or apparent significance should be called confirmed on an untouched holdout. GPR effects are news-based, not inferred physical disruptions, and no geopolitical explanation is established.

```powershell
Set-Location C:\Users\admin\Desktop\WTIModelResearch
.\.venv\Scripts\python.exe -m pip install -r requirements-feature-experiments.txt
.\.venv\Scripts\python.exe -m src.feature_pipeline collect
.\.venv\Scripts\python.exe -m src.feature_pipeline build --offline
.\.venv\Scripts\python.exe -m src.feature_pipeline run --offline
.\.venv\Scripts\python.exe -m src.feature_pipeline verify --offline
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

`run --offline` rebuilds features, reruns models, diagnostics and all reports using only hashed local caches. `verify --offline` executes that complete run again and requires identical numeric CSV hashes. `collect` uses immutable cache; refreshing requires a separately versioned raw directory, not replacement of this research vintage. No source-module runtime imports or credentials are required.
