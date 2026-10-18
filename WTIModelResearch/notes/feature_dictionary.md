# Feature dictionary

**All 21 definitions implemented and populated from official live responses or read-only canonical source snapshots.** Numeric model features are registered explicitly; quality, coverage, dates and provenance remain outside the matrix whitelist. Hindsight/oracle: realized contemporaneous levels and revised histories permitted, observation months later than t excluded from every local transform.

Seasonal reference = mean of observations at t−12,t−24,t−36,t−48,t−60, at least3 numeric compatible values. Current month is excluded. Percent deviation =100×(current/reference−1); undefined/zero denominator→missing. Utilization subtracts the reference in percentage points. References use raw historical observations across fold boundaries, permitted causal context; no learned global parameters. Prior-count audit is in `feature_quality_flags.csv`.

Three-month YOY =100×(mean(t,t−1,t−2)/mean(t−12,t−13,t−14)−1); all six source observations required. Three-month supply change =mean(group(t:t−2))−mean(group(t−3:t−5)); require all fixed members at every one of these six months. No partial aggregation or calendar-gap bridging.

Inventory national crude uses native EIA monthly MCESTUS1 from 2005, earlier last-in-month weekly WCESTUS1 with explicit date/age/approximation flags. The January 2005 lease-stock/method boundary is suppressed for build rate and seasonal cross-boundary references. Cushing uses the entire verified weekly approximation consistently; its assessed monthly endpoint supplies no data. Monthly gasoline/distillate use native closing stocks throughout. Never add Cushing to national stocks; SPR never enters these fields. Combined models retain original weekly stock levels unchanged, while derived national fields use documented monthly measurement; the bases are explicitly separate.

January 2021 total-petroleum methodology change: seasonal references exclude prior-regime months, so2021–2023 have insufficient compatible seasonal references; YOY windows spanning the boundary are suppressed January 2021–February 2022. Demand components retain their compatible monthly series. This conservative rule produces real missing features handled inside each fold, not discarded target rows.

North America here means the requested **USA+Canada**, not Mexico or a published regional total. Exporter group is **Saudi Arabia, Russia, Iraq, UAE, Kuwait, Iran**, fixed membership; never called global supply. All 8 country inputs are canonical EIA crude including lease condensate, TBPD converted once to million barrels/day. Known pre2008 country-versus-published-regional reconciliation issue remains; the new feature sums compatible countries as requested and does not claim world accounting closure.

| number | feature | group | unit | first_numeric | last_numeric | numeric_months | missing_months | validation_numeric |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | crude_seasonal_pct | inventory | percent | 2000-01 | 2026-06 | 282 | 36 | 84 |
| 2 | cushing_seasonal_pct | inventory | percent | 2007-04 | 2026-06 | 229 | 89 | 84 |
| 3 | crude_stock_build_mbd | inventory | million barrels/day | 2000-01 | 2026-06 | 317 | 1 | 84 |
| 4 | gasoline_stocks_seasonal_pct | inventory | percent | 2000-01 | 2026-06 | 318 | 0 | 84 |
| 5 | distillate_stocks_seasonal_pct | inventory | percent | 2000-01 | 2026-06 | 318 | 0 | 84 |
| 6 | demand_total_seasonal_pct | demand | percent | 2000-01 | 2026-06 | 282 | 36 | 60 |
| 7 | demand_total_yoy3_pct | demand | percent | 2000-01 | 2026-06 | 304 | 14 | 70 |
| 8 | demand_gasoline_yoy3_pct | demand | percent | 2000-01 | 2026-06 | 318 | 0 | 84 |
| 9 | demand_distillate_yoy3_pct | demand | percent | 2000-01 | 2026-06 | 318 | 0 | 84 |
| 10 | demand_jet_yoy3_pct | demand | percent | 2000-01 | 2026-06 | 318 | 0 | 84 |
| 11 | north_america_production_change_mbd | supply | million barrels/day | 2000-06 | 2026-06 | 313 | 5 | 84 |
| 12 | selected_exporter_production_change_mbd | supply | million barrels/day | 2000-06 | 2026-06 | 313 | 5 | 84 |
| 13 | refinery_crude_seasonal_pct | refinery | percent | 2000-01 | 2026-06 | 318 | 0 | 84 |
| 14 | refinery_utilization_seasonal_pp | refinery | percentage points | 2000-01 | 2026-06 | 318 | 0 | 84 |
| 15 | global_liquids_balance_mbd | balance_capacity | million barrels/day | 2000-01 | 2024-12 | 300 | 18 | 84 |
| 16 | global_liquids_balance_3m_mbd | balance_capacity | million barrels/day | 2000-01 | 2024-12 | 300 | 18 | 84 |
| 17 | opec_spare_capacity_mbd | balance_capacity | million barrels/day | 2000-01 | 2026-06 | 318 | 0 | 84 |
| 18 | world_ip_yoy3_pct | activity_dollar | percent | 2001-03 | 2026-06 | 304 | 14 | 84 |
| 19 | broad_dollar_month_change_pct | activity_dollar | percent | 2006-02 | 2026-06 | 245 | 73 | 84 |
| 20 | geopolitical_threats_log1p | geopolitics | log1p index | 2000-01 | 2026-06 | 318 | 0 | 84 |
| 21 | geopolitical_acts_log1p | geopolitics | log1p index | 2000-01 | 2026-06 | 318 | 0 | 84 |

## 1. `crude_seasonal_pct`

Formula: 100*(current/prior_same_calendar_month_5yr_mean-1). Unit: percent. Source: MCESTUS1; before 2005 WCESTUS1. Missingness: >=3 valid compatible prior same-month observations; no zero denominator; current missing => missing; 2005 crude break excluded. Status: collected live/source snapshot. Oracle: realized target-month observations and revised estimates; no later observation months.

## 2. `cushing_seasonal_pct`

Formula: 100*(current/prior_same_calendar_month_5yr_mean-1). Unit: percent. Source: W_EPC0_SAX_YCUOK_MBBL. Missingness: >=3 valid compatible prior same-month observations; no zero denominator; current missing => missing; 2005 crude break excluded. Status: collected live/source snapshot. Oracle: realized target-month observations and revised estimates; no later observation months.

## 3. `crude_stock_build_mbd`

Formula: (stock(t)-stock(t-1))/calendar_days(t). Unit: million barrels/day. Source: MCESTUS1; before 2005 WCESTUS1. Missingness: Adjacent valid months; transition January 2005 suppressed; positive build; early weekly approximation flagged. Status: collected live/source snapshot. Oracle: realized target-month observations and revised estimates; no later observation months.

## 4. `gasoline_stocks_seasonal_pct`

Formula: 100*(current/prior_same_calendar_month_5yr_mean-1). Unit: percent. Source: MGTSTUS1. Missingness: >=3 valid compatible prior same-month observations; no zero denominator; current missing => missing; 2005 crude break excluded. Status: collected live/source snapshot. Oracle: realized target-month observations and revised estimates; no later observation months.

## 5. `distillate_stocks_seasonal_pct`

Formula: 100*(current/prior_same_calendar_month_5yr_mean-1). Unit: percent. Source: MDISTUS1. Missingness: >=3 valid compatible prior same-month observations; no zero denominator; current missing => missing; 2005 crude break excluded. Status: collected live/source snapshot. Oracle: realized target-month observations and revised estimates; no later observation months.

## 6. `demand_total_seasonal_pct`

Formula: 100*(current/prior_same_calendar_month_5yr_mean-1). Unit: percent. Source: MTTUPUS2. Missingness: At least3 compatible prior observations; January 2021 methodology boundary excluded. Status: collected live/source snapshot. Oracle: realized target-month observations and revised estimates; no later observation months.

## 7. `demand_total_yoy3_pct`

Formula: 100*(mean(t,t-1,t-2)/mean(t-12,t-13,t-14)-1). Unit: percent. Source: MTTUPUS2. Missingness: All six observations required; nonzero denominator; total windows crossing January 2021 break suppressed. Status: collected live/source snapshot. Oracle: realized target-month observations and revised estimates; no later observation months.

## 8. `demand_gasoline_yoy3_pct`

Formula: 100*(mean(t,t-1,t-2)/mean(t-12,t-13,t-14)-1). Unit: percent. Source: MGFUPUS2. Missingness: All six observations required; nonzero denominator; total windows crossing January 2021 break suppressed. Status: collected live/source snapshot. Oracle: realized target-month observations and revised estimates; no later observation months.

## 9. `demand_distillate_yoy3_pct`

Formula: 100*(mean(t,t-1,t-2)/mean(t-12,t-13,t-14)-1). Unit: percent. Source: MDIUPUS2. Missingness: All six observations required; nonzero denominator; total windows crossing January 2021 break suppressed. Status: collected live/source snapshot. Oracle: realized target-month observations and revised estimates; no later observation months.

## 10. `demand_jet_yoy3_pct`

Formula: 100*(mean(t,t-1,t-2)/mean(t-12,t-13,t-14)-1). Unit: percent. Source: MKJUPUS2. Missingness: All six observations required; nonzero denominator; total windows crossing January 2021 break suppressed. Status: collected live/source snapshot. Oracle: realized target-month observations and revised estimates; no later observation months.

## 11. `north_america_production_change_mbd`

Formula: sum_group_mean(t,t-1,t-2)-sum_group_mean(t-3,t-4,t-5). Unit: million barrels/day. Source: INTL.57-1-USA-TBPD.M;INTL.57-1-CAN-TBPD.M. Missingness: Every fixed group member required in all six months; no partial sum; selected exporter group is not global supply. Status: collected live/source snapshot. Oracle: realized target-month observations and revised estimates; no later observation months.

## 12. `selected_exporter_production_change_mbd`

Formula: sum_group_mean(t,t-1,t-2)-sum_group_mean(t-3,t-4,t-5). Unit: million barrels/day. Source: INTL.57-1-SAU-TBPD.M;INTL.57-1-RUS-TBPD.M;INTL.57-1-IRQ-TBPD.M;INTL.57-1-ARE-TBPD.M;INTL.57-1-KWT-TBPD.M;INTL.57-1-IRN-TBPD.M. Missingness: Every fixed group member required in all six months; no partial sum; selected exporter group is not global supply. Status: collected live/source snapshot. Oracle: realized target-month observations and revised estimates; no later observation months.

## 13. `refinery_crude_seasonal_pct`

Formula: 100*(current/seasonal_mean-1). Unit: percent. Source: PET.MCRRIUS2.M. Missingness: At least3 of preceding5 same-calendar-month observations; reported utilization retained; crude intake not gross inputs. Status: collected live/source snapshot. Oracle: realized target-month observations and revised estimates; no later observation months.

## 14. `refinery_utilization_seasonal_pp`

Formula: reported_utilization(t)-seasonal_mean. Unit: percentage points. Source: PET.MOPUEUS2.M. Missingness: At least3 of preceding5 same-calendar-month observations; reported utilization retained; crude intake not gross inputs. Status: collected live/source snapshot. Oracle: realized target-month observations and revised estimates; no later observation months.

## 15. `global_liquids_balance_mbd`

Formula: world_total_liquids_production-world_total_liquids_consumption. Unit: million barrels/day. Source: STEO.PAPR_WORLD.M;STEO.PATC_WORLD.M. Missingness: Both compatible global liquids historical estimates required; all forecast values excluded. Status: collected live/source snapshot. Oracle: realized target-month observations and revised estimates; no later observation months.

## 16. `global_liquids_balance_3m_mbd`

Formula: mean(balance(t),balance(t-1),balance(t-2)). Unit: million barrels/day. Source: STEO.PAPR_WORLD.M;STEO.PATC_WORLD.M. Missingness: Three consecutive valid historical balances. Status: collected live/source snapshot. Oracle: realized target-month observations and revised estimates; no later observation months.

## 17. `opec_spare_capacity_mbd`

Formula: published OPEC total spare crude production capacity. Unit: million barrels/day. Source: STEO.COPS_OPEC.M. Missingness: Historical only; OPEC scope; revised definition December 2025 documented; not global spare. Status: collected live/source snapshot. Oracle: realized target-month observations and revised estimates; no later observation months.

## 18. `world_ip_yoy3_pct`

Formula: 100*(mean(IP(t:t-2))/mean(IP(t-12:t-14))-1). Unit: percent. Source: CPB inpro_out/ipz_w1_qnmi_sp; world production-weighted SA IP excluding construction;2021=100. Missingness: All six observations required; nonzero denominator; no fills before source start; revised seasonal adjustment uses source method. Status: collected live/source snapshot. Oracle: realized target-month observations and revised estimates; no later observation months.

## 19. `broad_dollar_month_change_pct`

Formula: 100*(monthly_avg_broad_index(t)/monthly_avg_broad_index(t-1)-1). Unit: percent. Source: Federal Reserve/FRED TWEXBGSMTH;goods and services broad nominal;Jan2006=100. Missingness: Adjacent valid monthly averages; starts February 2006; no splice to discontinued TWEXBMTH. Status: collected live/source snapshot. Oracle: realized target-month observations and revised estimates; no later observation months.

## 20. `geopolitical_threats_log1p`

Formula: log(1+published_index). Unit: log1p index. Source: GPRT;Caldara-Iacoviello current recent index;1985-2019=100. Missingness: Source gaps remain missing; raw component saved; no event labels or direction assignment. Status: collected live/source snapshot. Oracle: realized target-month observations and revised estimates; no later observation months.

## 21. `geopolitical_acts_log1p`

Formula: log(1+published_index). Unit: log1p index. Source: GPRA;Caldara-Iacoviello current recent index;1985-2019=100. Missingness: Source gaps remain missing; raw component saved; no event labels or direction assignment. Status: collected live/source snapshot. Oracle: realized target-month observations and revised estimates; no later observation months.

Compact sets retain four original levels: national commercial crude, Cushing crude, total products supplied, refiner/blender crude intake; both keep calendar sin/cos plus all 14 derived definitions. `compact` additionally retains USA and Canada production levels (22 physical/calendar candidates); `compact_small` omits those two (20). Initial coverage screen can exclude some registered candidates, notably Cushing seasonal deviation; exact retained features saved per fold. B adds only the original three lagged-price/change fields, never current WTI. A excludes every price-derived predictor. Raw GPR/IP/dollar values are preserved as context, not additional model candidates.
