# Small U.S. monthly-change experiment B

**Hindsight/oracle; reused validation and exploratory history. No independent confirmation.**

## Answers

**XGB**: best primary = Both 12 (MAE $4.371); best compact for charts = Both 12 ($4.371).

1. Shrinking fundamentals: primary versus existing B MAE difference $+0.120; best compact difference $+0.120. Existing B includes price history, so the primary comparison also removes those predictors; the secondary comparisons isolate shrinking more closely.
2. Seasonal adjustment: adjusted minus raw MAE $-0.260 primary; $-0.373 with history.
3. Combining: both minus better single variant $-0.169 primary; $-0.023 with history.
4. Adding price history: Raw 6 MAE difference $+0.047, Adjusted 6 MAE difference $-0.066, Both 12 MAE difference $+0.079.
5. Best compact MAE versus matched price-only $-0.098; versus existing B $+0.120. Configurations beating both on MAE: none. Configurations beating both on RMSE: Both + history ($5.676 versus existing B $5.698).
6. Best compact large-move MAE $7.916, versus existing B $7.355, price-only $8.078, persistence $8.780; predicted-change SD / actual-change SD 0.330, versus existing B 0.369.

**RIDGE**: best primary = Adjusted 6 (MAE $4.570); best compact for charts = Adjusted + history ($4.385).

1. Shrinking fundamentals: primary versus existing B MAE difference $+0.639; best compact difference $+0.454. Existing B includes price history, so the primary comparison also removes those predictors; the secondary comparisons isolate shrinking more closely.
2. Seasonal adjustment: adjusted minus raw MAE $-0.147 primary; $-0.177 with history.
3. Combining: both minus better single variant $+0.112 primary; $+0.096 with history.
4. Adding price history: Raw 6 MAE difference $-0.155, Adjusted 6 MAE difference $-0.185, Both 12 MAE difference $-0.200.
5. Best compact MAE versus matched price-only $-0.095; versus existing B $+0.454. Configurations beating both on MAE: none. Configurations beating both on RMSE: none.
6. Best compact large-move MAE $7.172, versus existing B $6.033, price-only $7.955, persistence $8.780; predicted-change SD / actual-change SD 0.381, versus existing B 0.530.

Negative error differences indicate improvement. All answers above use validation; exploratory results below never selected settings or revised inputs. **No compact configuration improves original B on validation MAE, and none beats either matched trained control on exploratory pooled MAE.** The small validation RMSE improvement for XGBoost Both + history coexists with worse MAE and worse large-move MAE; it does not establish a general improvement. Seasonal adjustment improves validation MAE relative to raw changes in both families; combining helps XGBoost but hurts Ridge. Price history helps all Ridge variants and only adjusted XGBoost. Selected compact models retain compressed change variability (33% and 38% of actual variability) and remain worse than original B on large moves, though better than price-only and persistence on validation large-move MAE.

## Complete comparison

Primary: Raw 6, Adjusted 6, Both 12 contain only fundamentals. Secondary: the same features plus exactly three B price-history predictors. Controls: price only, original B core, persistence. MAE/RMSE are $/barrel. Direction is exact up/down/neutral agreement, with |change| ≤ $0.01 neutral; a zero-change persistence prediction receives no artificial 50% credit.

### Validation (2016–2022)

| family | variant | n | mae | rmse | delta_persistence | delta_price_only | delta_B | directional_accuracy | large_mae | change_sd_ratio |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| xgb | raw | 84 | 4.799 | 6.254 | 0.108 | 0.331 | 0.548 | 0.536 | 8.698 | 0.284 |
| xgb | adjusted | 84 | 4.539 | 5.781 | -0.152 | 0.071 | 0.288 | 0.583 | 7.853 | 0.380 |
| xgb | both | 84 | 4.371 | 5.750 | -0.320 | -0.098 | 0.120 | 0.619 | 7.916 | 0.330 |
| xgb | raw_history | 84 | 4.846 | 6.188 | 0.155 | 0.378 | 0.595 | 0.548 | 8.264 | 0.354 |
| xgb | adjusted_history | 84 | 4.473 | 5.711 | -0.218 | 0.004 | 0.222 | 0.571 | 7.411 | 0.424 |
| xgb | both_history | 84 | 4.450 | 5.676 | -0.241 | -0.018 | 0.199 | 0.548 | 7.528 | 0.371 |
| xgb | price_only | 84 | 4.469 | 6.090 | -0.223 | 0.000 | 0.218 | 0.619 | 8.078 | 0.325 |
| xgb | original_core | 84 | 4.251 | 5.698 | -0.440 | -0.218 | 0.000 | 0.643 | 7.355 | 0.369 |
| ridge | raw | 84 | 4.717 | 6.117 | 0.026 | 0.237 | 0.786 | 0.548 | 8.492 | 0.241 |
| ridge | adjusted | 84 | 4.570 | 5.770 | -0.121 | 0.090 | 0.639 | 0.595 | 7.816 | 0.333 |
| ridge | both | 84 | 4.682 | 5.871 | -0.009 | 0.202 | 0.751 | 0.583 | 7.809 | 0.371 |
| ridge | raw_history | 84 | 4.563 | 5.927 | -0.129 | 0.083 | 0.631 | 0.560 | 7.822 | 0.318 |
| ridge | adjusted_history | 84 | 4.385 | 5.572 | -0.306 | -0.095 | 0.454 | 0.571 | 7.172 | 0.381 |
| ridge | both_history | 84 | 4.482 | 5.668 | -0.209 | 0.002 | 0.551 | 0.571 | 7.225 | 0.401 |
| ridge | price_only | 84 | 4.480 | 5.896 | -0.211 | 0.000 | 0.549 | 0.560 | 7.955 | 0.274 |
| ridge | original_core | 84 | 3.931 | 5.155 | -0.760 | -0.549 | 0.000 | 0.595 | 6.033 | 0.530 |
| baseline | persistence | 84 | 4.691 | 6.095 | 0.000 | nan | nan | 0.000 | 8.780 | 0.000 |

### Exploratory (2023–June 2026; previously inspected)

| family | variant | n | mae | rmse | delta_persistence | delta_price_only | delta_B | directional_accuracy | large_mae | change_sd_ratio |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| xgb | raw | 42 | 5.206 | 7.041 | 0.623 | 0.547 | 0.670 | 0.405 | 9.023 | 0.260 |
| xgb | adjusted | 42 | 4.883 | 7.400 | 0.300 | 0.224 | 0.347 | 0.548 | 7.890 | 0.402 |
| xgb | both | 42 | 4.878 | 7.120 | 0.295 | 0.219 | 0.341 | 0.548 | 7.795 | 0.368 |
| xgb | raw_history | 42 | 4.842 | 6.610 | 0.259 | 0.183 | 0.305 | 0.476 | 7.955 | 0.307 |
| xgb | adjusted_history | 42 | 4.690 | 6.845 | 0.107 | 0.031 | 0.153 | 0.548 | 7.370 | 0.372 |
| xgb | both_history | 42 | 4.917 | 6.930 | 0.334 | 0.258 | 0.380 | 0.548 | 7.704 | 0.378 |
| xgb | price_only | 42 | 4.659 | 6.581 | 0.076 | 0.000 | 0.122 | 0.571 | 8.220 | 0.197 |
| xgb | original_core | 42 | 4.537 | 6.682 | -0.046 | -0.122 | 0.000 | 0.643 | 7.678 | 0.365 |
| ridge | raw | 42 | 4.759 | 6.798 | 0.176 | 0.377 | 0.413 | 0.429 | 8.422 | 0.195 |
| ridge | adjusted | 42 | 4.640 | 7.041 | 0.057 | 0.258 | 0.294 | 0.548 | 8.220 | 0.272 |
| ridge | both | 42 | 4.747 | 7.085 | 0.164 | 0.365 | 0.401 | 0.500 | 8.140 | 0.306 |
| ridge | raw_history | 42 | 4.512 | 6.521 | -0.071 | 0.130 | 0.166 | 0.548 | 7.754 | 0.292 |
| ridge | adjusted_history | 42 | 4.528 | 6.728 | -0.056 | 0.146 | 0.182 | 0.667 | 7.617 | 0.331 |
| ridge | both_history | 42 | 4.563 | 6.799 | -0.020 | 0.181 | 0.217 | 0.643 | 7.566 | 0.359 |
| ridge | price_only | 42 | 4.382 | 6.251 | -0.201 | 0.000 | 0.036 | 0.595 | 7.832 | 0.227 |
| ridge | original_core | 42 | 4.346 | 6.253 | -0.237 | -0.036 | 0.000 | 0.667 | 6.881 | 0.386 |
| baseline | persistence | 42 | 4.583 | 6.527 | 0.000 | nan | nan | 0.000 | 8.573 | 0.000 |

## Year-by-year error

| phase | family | variant | subset | n | mae | rmse |
| --- | --- | --- | --- | --- | --- | --- |
| validation | xgb | raw | 2016 | 12 | 3.095 | 3.724 |
| validation | xgb | raw | 2017 | 12 | 2.690 | 3.445 |
| validation | xgb | raw | 2018 | 12 | 4.050 | 5.601 |
| validation | xgb | raw | 2019 | 12 | 3.458 | 4.117 |
| validation | xgb | raw | 2020 | 12 | 6.915 | 9.132 |
| validation | xgb | raw | 2021 | 12 | 5.048 | 5.779 |
| validation | xgb | raw | 2022 | 12 | 8.337 | 9.104 |
| validation | xgb | adjusted | 2016 | 12 | 3.443 | 3.951 |
| validation | xgb | adjusted | 2017 | 12 | 2.875 | 3.573 |
| validation | xgb | adjusted | 2018 | 12 | 4.213 | 5.034 |
| validation | xgb | adjusted | 2019 | 12 | 2.160 | 3.637 |
| validation | xgb | adjusted | 2020 | 12 | 6.380 | 7.908 |
| validation | xgb | adjusted | 2021 | 12 | 4.851 | 5.858 |
| validation | xgb | adjusted | 2022 | 12 | 7.852 | 8.376 |
| validation | xgb | both | 2016 | 12 | 3.072 | 3.340 |
| validation | xgb | both | 2017 | 12 | 2.770 | 3.687 |
| validation | xgb | both | 2018 | 12 | 3.240 | 4.329 |
| validation | xgb | both | 2019 | 12 | 2.315 | 3.163 |
| validation | xgb | both | 2020 | 12 | 7.130 | 8.918 |
| validation | xgb | both | 2021 | 12 | 4.187 | 5.047 |
| validation | xgb | both | 2022 | 12 | 7.881 | 8.539 |
| validation | xgb | raw_history | 2016 | 12 | 3.285 | 3.882 |
| validation | xgb | raw_history | 2017 | 12 | 2.488 | 3.209 |
| validation | xgb | raw_history | 2018 | 12 | 3.933 | 5.340 |
| validation | xgb | raw_history | 2019 | 12 | 3.979 | 4.496 |
| validation | xgb | raw_history | 2020 | 12 | 6.610 | 8.574 |
| validation | xgb | raw_history | 2021 | 12 | 4.897 | 5.512 |
| validation | xgb | raw_history | 2022 | 12 | 8.733 | 9.488 |
| validation | xgb | adjusted_history | 2016 | 12 | 3.391 | 3.903 |
| validation | xgb | adjusted_history | 2017 | 12 | 3.034 | 3.713 |
| validation | xgb | adjusted_history | 2018 | 12 | 4.175 | 5.022 |
| validation | xgb | adjusted_history | 2019 | 12 | 2.660 | 3.981 |
| validation | xgb | adjusted_history | 2020 | 12 | 6.046 | 7.616 |
| validation | xgb | adjusted_history | 2021 | 12 | 4.412 | 5.572 |
| validation | xgb | adjusted_history | 2022 | 12 | 7.592 | 8.316 |
| validation | xgb | both_history | 2016 | 12 | 3.093 | 3.500 |
| validation | xgb | both_history | 2017 | 12 | 3.125 | 3.807 |
| validation | xgb | both_history | 2018 | 12 | 3.729 | 4.689 |
| validation | xgb | both_history | 2019 | 12 | 2.909 | 3.737 |
| validation | xgb | both_history | 2020 | 12 | 6.438 | 8.044 |
| validation | xgb | both_history | 2021 | 12 | 4.110 | 5.078 |
| validation | xgb | both_history | 2022 | 12 | 7.747 | 8.506 |
| validation | xgb | price_only | 2016 | 12 | 3.544 | 4.182 |
| validation | xgb | price_only | 2017 | 12 | 1.856 | 2.600 |
| validation | xgb | price_only | 2018 | 12 | 3.352 | 4.919 |
| validation | xgb | price_only | 2019 | 12 | 3.235 | 3.537 |
| validation | xgb | price_only | 2020 | 12 | 6.334 | 9.228 |
| validation | xgb | price_only | 2021 | 12 | 4.597 | 5.181 |
| validation | xgb | price_only | 2022 | 12 | 8.361 | 9.309 |
| validation | xgb | original_core | 2016 | 12 | 3.221 | 3.876 |
| validation | xgb | original_core | 2017 | 12 | 2.529 | 3.346 |
| validation | xgb | original_core | 2018 | 12 | 3.513 | 4.515 |
| validation | xgb | original_core | 2019 | 12 | 3.166 | 3.410 |
| validation | xgb | original_core | 2020 | 12 | 6.070 | 8.424 |
| validation | xgb | original_core | 2021 | 12 | 3.545 | 4.643 |
| validation | xgb | original_core | 2022 | 12 | 7.713 | 8.746 |
| validation | ridge | raw | 2016 | 12 | 3.335 | 4.062 |
| validation | ridge | raw | 2017 | 12 | 2.507 | 3.263 |
| validation | ridge | raw | 2018 | 12 | 3.668 | 4.918 |
| validation | ridge | raw | 2019 | 12 | 3.337 | 3.889 |
| validation | ridge | raw | 2020 | 12 | 7.145 | 9.063 |
| validation | ridge | raw | 2021 | 12 | 4.656 | 5.562 |
| validation | ridge | raw | 2022 | 12 | 8.373 | 9.076 |
| validation | ridge | adjusted | 2016 | 12 | 3.545 | 4.077 |
| validation | ridge | adjusted | 2017 | 12 | 2.887 | 3.277 |
| validation | ridge | adjusted | 2018 | 12 | 3.846 | 4.784 |
| validation | ridge | adjusted | 2019 | 12 | 2.315 | 3.215 |
| validation | ridge | adjusted | 2020 | 12 | 6.898 | 8.590 |
| validation | ridge | adjusted | 2021 | 12 | 4.461 | 5.156 |
| validation | ridge | adjusted | 2022 | 12 | 8.038 | 8.492 |
| validation | ridge | both | 2016 | 12 | 3.352 | 3.998 |
| validation | ridge | both | 2017 | 12 | 3.367 | 3.762 |
| validation | ridge | both | 2018 | 12 | 3.771 | 4.555 |
| validation | ridge | both | 2019 | 12 | 2.639 | 3.536 |
| validation | ridge | both | 2020 | 12 | 7.351 | 8.962 |
| validation | ridge | both | 2021 | 12 | 4.370 | 5.134 |
| validation | ridge | both | 2022 | 12 | 7.925 | 8.437 |
| validation | ridge | raw_history | 2016 | 12 | 3.194 | 4.008 |
| validation | ridge | raw_history | 2017 | 12 | 2.066 | 2.854 |
| validation | ridge | raw_history | 2018 | 12 | 3.594 | 4.778 |
| validation | ridge | raw_history | 2019 | 12 | 3.627 | 4.013 |
| validation | ridge | raw_history | 2020 | 12 | 6.681 | 8.522 |
| validation | ridge | raw_history | 2021 | 12 | 4.509 | 5.210 |
| validation | ridge | raw_history | 2022 | 12 | 8.267 | 9.110 |
| validation | ridge | adjusted_history | 2016 | 12 | 3.280 | 3.996 |
| validation | ridge | adjusted_history | 2017 | 12 | 2.463 | 3.051 |
| validation | ridge | adjusted_history | 2018 | 12 | 3.793 | 4.734 |
| validation | ridge | adjusted_history | 2019 | 12 | 2.710 | 3.209 |
| validation | ridge | adjusted_history | 2020 | 12 | 6.232 | 7.779 |
| validation | ridge | adjusted_history | 2021 | 12 | 4.233 | 4.910 |
| validation | ridge | adjusted_history | 2022 | 12 | 7.987 | 8.645 |
| validation | ridge | both_history | 2016 | 12 | 3.156 | 3.922 |
| validation | ridge | both_history | 2017 | 12 | 2.748 | 3.329 |
| validation | ridge | both_history | 2018 | 12 | 3.696 | 4.556 |
| validation | ridge | both_history | 2019 | 12 | 2.939 | 3.516 |
| validation | ridge | both_history | 2020 | 12 | 6.728 | 8.200 |
| validation | ridge | both_history | 2021 | 12 | 4.196 | 4.881 |
| validation | ridge | both_history | 2022 | 12 | 7.908 | 8.618 |
| validation | ridge | price_only | 2016 | 12 | 3.312 | 4.211 |
| validation | ridge | price_only | 2017 | 12 | 1.949 | 2.438 |
| validation | ridge | price_only | 2018 | 12 | 3.813 | 5.072 |
| validation | ridge | price_only | 2019 | 12 | 3.647 | 3.830 |
| validation | ridge | price_only | 2020 | 12 | 6.075 | 8.420 |
| validation | ridge | price_only | 2021 | 12 | 4.276 | 4.888 |
| validation | ridge | price_only | 2022 | 12 | 8.289 | 9.189 |
| validation | ridge | original_core | 2016 | 12 | 3.217 | 3.873 |
| validation | ridge | original_core | 2017 | 12 | 2.516 | 3.207 |
| validation | ridge | original_core | 2018 | 12 | 3.546 | 4.233 |
| validation | ridge | original_core | 2019 | 12 | 3.324 | 3.593 |
| validation | ridge | original_core | 2020 | 12 | 4.091 | 6.186 |
| validation | ridge | original_core | 2021 | 12 | 3.601 | 4.591 |
| validation | ridge | original_core | 2022 | 12 | 7.223 | 8.399 |
| validation | baseline | persistence | 2016 | 12 | 3.748 | 4.373 |
| validation | baseline | persistence | 2017 | 12 | 2.163 | 2.523 |
| validation | baseline | persistence | 2018 | 12 | 3.925 | 5.289 |
| validation | baseline | persistence | 2019 | 12 | 3.318 | 3.548 |
| validation | baseline | persistence | 2020 | 12 | 6.640 | 8.963 |
| validation | baseline | persistence | 2021 | 12 | 4.581 | 5.265 |
| validation | baseline | persistence | 2022 | 12 | 8.463 | 9.271 |
| exploratory | xgb | raw | 2023 | 12 | 5.079 | 5.849 |
| exploratory | xgb | raw | 2024 | 12 | 3.818 | 4.431 |
| exploratory | xgb | raw | 2025 | 12 | 4.175 | 4.539 |
| exploratory | xgb | raw | 2026 | 6 | 10.301 | 14.076 |
| exploratory | xgb | adjusted | 2023 | 12 | 4.267 | 4.822 |
| exploratory | xgb | adjusted | 2024 | 12 | 4.143 | 4.793 |
| exploratory | xgb | adjusted | 2025 | 12 | 2.908 | 3.313 |
| exploratory | xgb | adjusted | 2026 | 6 | 11.548 | 16.400 |
| exploratory | xgb | both | 2023 | 12 | 4.374 | 5.108 |
| exploratory | xgb | both | 2024 | 12 | 3.708 | 4.346 |
| exploratory | xgb | both | 2025 | 12 | 3.666 | 4.134 |
| exploratory | xgb | both | 2026 | 6 | 10.652 | 15.188 |
| exploratory | xgb | raw_history | 2023 | 12 | 4.955 | 5.847 |
| exploratory | xgb | raw_history | 2024 | 12 | 3.682 | 4.402 |
| exploratory | xgb | raw_history | 2025 | 12 | 3.790 | 4.160 |
| exploratory | xgb | raw_history | 2026 | 6 | 9.043 | 12.812 |
| exploratory | xgb | adjusted_history | 2023 | 12 | 4.605 | 5.204 |
| exploratory | xgb | adjusted_history | 2024 | 12 | 3.864 | 4.427 |
| exploratory | xgb | adjusted_history | 2025 | 12 | 2.835 | 3.348 |
| exploratory | xgb | adjusted_history | 2026 | 6 | 10.221 | 14.566 |
| exploratory | xgb | both_history | 2023 | 12 | 4.899 | 5.546 |
| exploratory | xgb | both_history | 2024 | 12 | 3.908 | 4.433 |
| exploratory | xgb | both_history | 2025 | 12 | 3.432 | 3.980 |
| exploratory | xgb | both_history | 2026 | 6 | 9.942 | 14.272 |
| exploratory | xgb | price_only | 2023 | 12 | 5.251 | 5.769 |
| exploratory | xgb | price_only | 2024 | 12 | 2.962 | 3.711 |
| exploratory | xgb | price_only | 2025 | 12 | 3.287 | 3.623 |
| exploratory | xgb | price_only | 2026 | 6 | 9.614 | 13.521 |
| exploratory | xgb | original_core | 2023 | 12 | 4.715 | 5.286 |
| exploratory | xgb | original_core | 2024 | 12 | 3.587 | 4.228 |
| exploratory | xgb | original_core | 2025 | 12 | 2.608 | 3.227 |
| exploratory | xgb | original_core | 2026 | 6 | 9.936 | 14.145 |
| exploratory | ridge | raw | 2023 | 12 | 5.151 | 5.674 |
| exploratory | ridge | raw | 2024 | 12 | 3.340 | 4.066 |
| exploratory | ridge | raw | 2025 | 12 | 3.040 | 3.573 |
| exploratory | ridge | raw | 2026 | 6 | 10.252 | 14.161 |
| exploratory | ridge | adjusted | 2023 | 12 | 5.083 | 5.625 |
| exploratory | ridge | adjusted | 2024 | 12 | 2.966 | 3.896 |
| exploratory | ridge | adjusted | 2025 | 12 | 2.929 | 3.399 |
| exploratory | ridge | adjusted | 2026 | 6 | 10.523 | 15.174 |
| exploratory | ridge | both | 2023 | 12 | 5.112 | 5.781 |
| exploratory | ridge | both | 2024 | 12 | 3.072 | 3.957 |
| exploratory | ridge | both | 2025 | 12 | 3.196 | 3.679 |
| exploratory | ridge | both | 2026 | 6 | 10.469 | 15.038 |
| exploratory | ridge | raw_history | 2023 | 12 | 4.935 | 5.679 |
| exploratory | ridge | raw_history | 2024 | 12 | 3.457 | 3.965 |
| exploratory | ridge | raw_history | 2025 | 12 | 2.825 | 3.412 |
| exploratory | ridge | raw_history | 2026 | 6 | 9.147 | 13.358 |
| exploratory | ridge | adjusted_history | 2023 | 12 | 5.112 | 5.631 |
| exploratory | ridge | adjusted_history | 2024 | 12 | 3.175 | 3.784 |
| exploratory | ridge | adjusted_history | 2025 | 12 | 2.837 | 3.336 |
| exploratory | ridge | adjusted_history | 2026 | 6 | 9.445 | 14.233 |
| exploratory | ridge | both_history | 2023 | 12 | 5.045 | 5.744 |
| exploratory | ridge | both_history | 2024 | 12 | 3.175 | 3.815 |
| exploratory | ridge | both_history | 2025 | 12 | 3.037 | 3.543 |
| exploratory | ridge | both_history | 2026 | 6 | 9.428 | 14.261 |
| exploratory | ridge | price_only | 2023 | 12 | 4.849 | 5.439 |
| exploratory | ridge | price_only | 2024 | 12 | 3.365 | 3.686 |
| exploratory | ridge | price_only | 2025 | 12 | 2.811 | 3.518 |
| exploratory | ridge | price_only | 2026 | 6 | 8.624 | 12.745 |
| exploratory | ridge | original_core | 2023 | 12 | 4.519 | 5.263 |
| exploratory | ridge | original_core | 2024 | 12 | 3.433 | 4.003 |
| exploratory | ridge | original_core | 2025 | 12 | 2.619 | 3.183 |
| exploratory | ridge | original_core | 2026 | 6 | 9.278 | 12.883 |
| exploratory | baseline | persistence | 2023 | 12 | 4.883 | 5.453 |
| exploratory | baseline | persistence | 2024 | 12 | 3.048 | 3.594 |
| exploratory | baseline | persistence | 2025 | 12 | 2.986 | 3.511 |
| exploratory | baseline | persistence | 2026 | 6 | 10.247 | 13.720 |

## Consecutive errors and lag-one dependence

Signed error = actual price minus reconstructed price: positive means underprediction. Runs reset at a missing calendar month, January annual refit, or neutral error within ±$0.01. Primary lag-one correlations use exact adjacent calendar pairs within the same annual refit; sensitivity includes refit boundaries. No significance or independence claims. Full run dates/signs are in signed_error_runs.csv.

| phase | family | variant | lag1_error_correlation | lag1_pairs | lag1_cross_refit_correlation | lag1_cross_refit_pairs | longest_underprediction_run | longest_overprediction_run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| validation | xgb | raw | 0.320 | 77.000 | 0.259 | 83.000 | 5.000 | 4.000 |
| validation | xgb | adjusted | 0.209 | 77.000 | 0.166 | 83.000 | 5.000 | 4.000 |
| validation | xgb | both | 0.270 | 77.000 | 0.224 | 83.000 | 7.000 | 4.000 |
| validation | xgb | raw_history | 0.204 | 77.000 | 0.137 | 83.000 | 5.000 | 6.000 |
| validation | xgb | adjusted_history | 0.057 | 77.000 | 0.018 | 83.000 | 5.000 | 4.000 |
| validation | xgb | both_history | 0.108 | 77.000 | 0.066 | 83.000 | 5.000 | 4.000 |
| validation | xgb | price_only | 0.117 | 77.000 | 0.071 | 83.000 | 4.000 | 4.000 |
| validation | xgb | original_core | 0.148 | 77.000 | 0.104 | 83.000 | 5.000 | 6.000 |
| validation | ridge | raw | 0.263 | 77.000 | 0.221 | 83.000 | 4.000 | 4.000 |
| validation | ridge | adjusted | 0.231 | 77.000 | 0.196 | 83.000 | 5.000 | 6.000 |
| validation | ridge | both | 0.225 | 77.000 | 0.193 | 83.000 | 4.000 | 6.000 |
| validation | ridge | raw_history | 0.081 | 77.000 | 0.040 | 83.000 | 4.000 | 4.000 |
| validation | ridge | adjusted_history | 0.059 | 77.000 | 0.019 | 83.000 | 4.000 | 4.000 |
| validation | ridge | both_history | 0.063 | 77.000 | 0.029 | 83.000 | 4.000 | 5.000 |
| validation | ridge | price_only | 0.073 | 77.000 | 0.026 | 83.000 | 5.000 | 4.000 |
| validation | ridge | original_core | -0.018 | 77.000 | -0.058 | 83.000 | 5.000 | 6.000 |
| validation | baseline | persistence | 0.282 | 77.000 | 0.239 | 83.000 | 6.000 | 4.000 |
| exploratory | xgb | raw | 0.297 | 38.000 | 0.248 | 41.000 | 5.000 | 5.000 |
| exploratory | xgb | adjusted | 0.301 | 38.000 | 0.285 | 41.000 | 3.000 | 8.000 |
| exploratory | xgb | both | 0.297 | 38.000 | 0.270 | 41.000 | 5.000 | 8.000 |
| exploratory | xgb | raw_history | 0.222 | 38.000 | 0.197 | 41.000 | 4.000 | 5.000 |
| exploratory | xgb | adjusted_history | 0.254 | 38.000 | 0.235 | 41.000 | 4.000 | 8.000 |
| exploratory | xgb | both_history | 0.267 | 38.000 | 0.248 | 41.000 | 4.000 | 8.000 |
| exploratory | xgb | price_only | 0.214 | 38.000 | 0.201 | 41.000 | 4.000 | 6.000 |
| exploratory | xgb | original_core | 0.184 | 38.000 | 0.173 | 41.000 | 5.000 | 5.000 |
| exploratory | ridge | raw | 0.257 | 38.000 | 0.243 | 41.000 | 4.000 | 4.000 |
| exploratory | ridge | adjusted | 0.268 | 38.000 | 0.256 | 41.000 | 5.000 | 5.000 |
| exploratory | ridge | both | 0.246 | 38.000 | 0.236 | 41.000 | 4.000 | 5.000 |
| exploratory | ridge | raw_history | 0.103 | 38.000 | 0.093 | 41.000 | 4.000 | 4.000 |
| exploratory | ridge | adjusted_history | 0.129 | 38.000 | 0.118 | 41.000 | 4.000 | 3.000 |
| exploratory | ridge | both_history | 0.113 | 38.000 | 0.105 | 41.000 | 4.000 | 3.000 |
| exploratory | ridge | price_only | 0.106 | 38.000 | 0.087 | 41.000 | 4.000 | 6.000 |
| exploratory | ridge | original_core | 0.103 | 38.000 | 0.103 | 41.000 | 4.000 | 4.000 |
| exploratory | baseline | persistence | 0.285 | 38.000 | 0.262 | 41.000 | 5.000 | 5.000 |

## Sources, formulas and missingness

Target: existing verified official EIA monthly Cushing WTI spot matrix, January 2000–June 2026 (318 months). Dollar-change target = price(t) − price(t−1); prediction = previous actual monthly price + predicted change. No logarithms, clipping, or removal of negative prices. B history predictors: price_lag1 = price(t−1), price_change_lag1 = price(t−1)−price(t−2), price_change_lag2 = price(t−2)−price(t−3). The anchor is never a primary model input.

| Input | Cached source | Units and convention |
| --- | --- | --- |
| U.S. crude + lease condensate production | supply.csv, INTL.57-1-USA-TBPD.M, USA country row | million barrels/day; excludes aggregate duplication |
| Total petroleum products supplied | demand_us.csv, MTTUPUS2 | million barrels/day; consumption proxy |
| Refinery/refiner-blender crude intake | refinery.csv, PET.MCRRIUS2.M | million barrels/day; distinct from gross inputs |
| Commercial crude excluding SPR | canonical_crude_stock_raw; MCESTUS1 monthly from 2005, WCESTUS1 earlier | million barrels; earlier latest weekly observation within month |
| Total gasoline stocks | gasoline_stock_raw, MGTSTUS1 | million barrels; native monthly stock |
| Distillate stocks | distillate_stock_raw, MDISTUS1 | million barrels; native monthly stock |

Raw = level(t)−level(t−1), requiring adjacent calendar observations. Seasonal adjustment = raw(t)−mean(raw(t−12k), k=1,…,5), requiring at least three numeric references from the current compatible regime. Current and later observations are excluded. No interpolation or bridging gaps. Native stock sources are converted from thousand barrels to million barrels in the preserved verified feature-engineering context.

The January 2005 crude-stock change is missing across the lease-stock/basis transition; post-transition seasonal references exclude all pre-2005 changes. January 2021 demand change is missing across the definition break; post-break seasonal references exclude pre-2021 changes. Thus adjusted demand is unavailable during 2021–2023 and January 2024; it is imputed within Ridge training folds and left native-missing in XGBoost. Production lacks cached pre-2000 context, so January 2000 raw change and insufficient-history seasonal values remain missing. Other compatible historical context is reused before 2000. Weekly crude measurement dates, age and approximation flags are saved outside predictors in inventory_quality_flags.csv.

| feature | source_context_start | initial_train_numeric | validation_numeric | exploratory_numeric |
| --- | --- | --- | --- | --- |
| us_crude_production_change_mbd | 2000-01 | 191 | 84 | 42 |
| us_crude_production_change_mbd_seasonal_adjusted | 2000-01 | 155 | 84 | 42 |
| us_products_supplied_change_mbd | 1963-01 | 192 | 83 | 42 |
| us_products_supplied_change_mbd_seasonal_adjusted | 1963-01 | 192 | 60 | 29 |
| us_refinery_crude_change_mbd | 1961-01 | 192 | 84 | 42 |
| us_refinery_crude_change_mbd_seasonal_adjusted | 1961-01 | 192 | 84 | 42 |
| us_commercial_crude_stock_change_mb | 1945-01 | 191 | 84 | 42 |
| us_commercial_crude_stock_change_mb_seasonal_adjusted | 1945-01 | 155 | 84 | 42 |
| us_gasoline_stock_change_mb | 1945-01 | 192 | 84 | 42 |
| us_gasoline_stock_change_mb_seasonal_adjusted | 1945-01 | 192 | 84 | 42 |
| us_distillate_stock_change_mb | 1945-01 | 192 | 84 | 42 |
| us_distillate_stock_change_mb_seasonal_adjusted | 1945-01 | 192 | 84 | 42 |

Every model shares the same target eligibility and initial 192-month training calendar, 84 validation months and 42 exploratory months. Individual missing predictors never remove rows. Original training coverage rule (≥65% and ≥96 numeric months) is retained; fold_audit.json records candidate/retained/dropped/entirely-unavailable columns, numeric counts, evaluation missingness, and fitted Ridge medians/scales. See verification.json for retained feature-count ranges and empty-training flags.

## Frozen protocol and verification

Annual expanding refits use all preceding months, initially 2000–2015. XGBoost compact and original-core models use the frozen B core settings; the price-only control uses its own frozen settings. Ridge uses the original frozen alpha and training-only median imputation/standard scaling. No hyperparameter search, feature changes after outcomes, early stopping, forced variability, or difficult-month exclusions. The original-core columns are read directly from the saved original manifest. validation_predictions_before_exploratory.csv and validation_selection.json are written before exploratory evaluation. All sixteen trained configurations are then evaluated, with no exploratory selection.

Verification completed: {"controls_reproduced_max_prediction_differences": {"B_canonical_full_original_ridge": 1.4210854715202004e-14, "B_canonical_full_original_xgb": 1.4210854715202004e-14, "B_canonical_full_persistence": 0.0, "B_canonical_full_price_only_ridge": 1.4210854715202004e-14, "B_canonical_full_price_only_xgb": 1.4210854715202004e-14}, "deterministic_csv_rerun_verified": true, "entirely_unavailable_training_features": [], "exploratory_months": 42, "focused_tests": {"errors": 0, "failures": 0, "passed": true, "tests_run": 11}, "initial_train_months": 192, "matching_deterministic_csv_count": 9, "no_predictor_complete_case_deletions": true, "paired_calendars_identical": true, "reconstruction_verified": true, "reload_max_absolute_difference": 0.0, "reloaded_models": 176, "retained_feature_count_ranges": {"adjusted": [6, 6], "adjusted_history": [9, 9], "both": [12, 12], "both_history": [15, 15], "original_core": [30, 30], "price_only": [3, 3], "raw": [6, 6], "raw_history": [9, 9]}, "training_preprocessing_verified": true, "unchanged_preexisting_project_files": 1197, "valid_target_months": 318, "validation_months": 84, "validation_record_unchanged_by_exploratory": true}.

## Charts

![validation_mae](charts/validation_mae.png)

![monthly_changes](charts/monthly_changes.png)

![prices](charts/prices.png)

![errors_and_large_moves](charts/errors_and_large_moves.png)

## Limits and rerun

These are revised-vintage realized fundamentals and reused historical outcomes, not a deployable forecast or causal result. Only 84 validation and 42 exploratory monthly targets exist; some regimes and definition-break periods are sparse. A lower pooled error can coexist with compressed changes and worse large-move estimates. The compact chart selections reuse validation outcomes and cannot constitute independent confirmation. Paired differences are descriptive, not significance tests.

From C:\Users\admin\Desktop\WTIModelResearch:

```powershell
.\.venv\Scripts\python.exe -B experiments/us_changes_small/run.py --offline
.\.venv\Scripts\python.exe -B -m unittest discover -s experiments/us_changes_small -p "test_*.py" -v
.\.venv\Scripts\python.exe -B experiments/us_changes_small/run.py --offline --verify
```

The last command reruns the entire experiment offline, compares all deterministic CSV hashes, and reloads every saved model to check its predictions. It overwrites only this experiment directory. The protected project hash inventory is compared on every run; all pre-existing files must remain unchanged.