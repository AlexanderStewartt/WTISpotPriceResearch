# WTI spot prices and published oil-market expectations

Can an oil agency's forecast or a producer's announced cut improve an estimate of the current month's Cushing WTI spot price? I built a physical-market baseline, then used parallel research agents and eight rented GPUs to turn publications into two months of forward-looking inputs for XGBoost. **The full packet model had higher error than the flat control in all three specifications in the later 42-month evaluation.**

## 1. Choose the factors and establish a baseline

- Built separate Python modules for [production](WTIGlobalSupply), [demand](WTIGlobalDemand), [inventories](WTIGlobalInventory), [refinery operations](WTIRefineryOperations), and [monthly modeling](WTIModelResearch). The country production panel alone yielded 62,135 numeric observations beginning in January 2000.
- Tested Ridge and XGBoost on the price level and on the monthly dollar change. Carrying last month's price forward provided a simple benchmark. Changes, seasonal comparisons, price lags and macro indicators supplemented physical levels.

## 2. Decide what was worth collecting

- Ran research agents in parallel to assess archive depth, continuity, authority and relevance across 18 candidate publication streams. I selected document types within publishers: a production decision might be in a ministerial statement while the country allocations appeared only in a linked PDF or table image.
- Ran collection agents concurrently, retaining source dates, original text, tables, images and parent-attachment relationships. The OPEC search alone examined 799 archive entries and recovered 77 table extractions from 56 packages.
- The final cloud input comprised **4,382 distinct document bodies and table packages** across four publishers. The source tables below distinguish the production corpus from the earlier pilot and proposed sources.

## 3. Pilot the reader, then scale extraction

- Ran Qwen3-4B locally on **49 documents from 10 streams**. Seventy batches produced 470 initial findings, with passages and processing history stored in SQLite.
- Used local and cloud pilots to refine the extraction rules. A recap of weak demand, an old decision repeated in a new article, or a statement without enough detail to map to a variable could yield an empty result. Each retained JSON packet linked a claim to its passage, variable, amount, units, timing and quantity type.
- Rented **eight NVIDIA L40S GPUs** across two Runpod instances. Parallel Qwen readers covered **4,836 of 4,839 sections** and produced **4,724 JSON packets**. [Extraction prompt and schema](expectations/reader)

## 4. Screen packets and map them to monthly data

- Filtered to 2,171 candidates and ran a second local Qwen pass with two concurrent requests. The screen returned 1,523 KEEP, 414 REVIEW and 180 REMOVE decisions. Another 54 had no valid decision.
- The strict integration used 170 packets. In the expanded experiment, I attempted **all 1,523 KEEP packets**. **1,027 (67.4%)** contributed to months with observed WTI labels. Of these, **451** affected physical projections and **576** contributed only to separate expectation features. Coverage counts packets across the modeling calendar, including training months.
- Kept scope and units explicit. A regional production outlook can enter as a regional expectation even when it cannot set the U.S. production level. The expanded design records 724 expectation columns, including horizon-specific values and presence flags. A published price forecast was eligible only in the price-change specifications.
- Preserved each month's observed value and constructed +1 and +2 month scenarios. Undated effects defaulted to three months after publication. Dated endpoints followed their stated period, with eligible paths interpolated linearly from each month's observation. Duplicate or superseded announcements did not stack.

## 5. Inspect a projection, then test the model

On April 9, 2014, EIA expected U.S. summer gasoline consumption to average **almost 9 million barrels/day**. The model encoded that as 9.0 and applied its default three-month window to **May, June and July**. The exact window is a modeling assumption. This variable has 142 entries in the direct-contribution ledger across the full experiment.

![Nine months of observed and projected U.S. gasoline demand, with the April packet's five affected projections highlighted](expectations/gasoline-packet-window.png)

Read the chart by the month the projection was made. In April the packet raised the May and June estimates by 45,000 barrels/day relative to carrying April forward. In May it lowered the June and July estimates by 23,000. By June only the July estimate still qualified. The August estimate already followed the flat baseline. The packet's level stayed fixed while its impact changed with each new observation.

[Original EIA outlook](https://www.eia.gov/todayinenergy/detail.php?id=15771) · [Chart values and packet ID](expectations/gasoline-packet-window.csv) · [Linear endpoint example for U.S. crude production](expectations/us-production-outlook.png)

The table reports mean absolute error in **USD per barrel**. Each annual fold trained through the previous December with frozen hyperparameters. All arms estimated the same month's price or price change. “Flat” carries the latest physical value forward. “Direct” adjusts the physical scenarios. “Full” also supplies separate expectation features.

| Target | Evaluation | Flat | Direct | Full |
| --- | --- | --- | --- | --- |
| WTI price level | 2016–2022 | 13.30 | 13.64 | 13.17 |
| WTI price level | 2023–Jun 2026 | 10.44 | 10.04 | 11.04 |
| Monthly price change | 2016–2022 | 4.17 | 4.24 | 4.24 |
| Monthly price change | 2023–Jun 2026 | 4.54 | 4.77 | 4.80 |
| Compact U.S. changes | 2016–2022 | 4.45 | 4.55 | 4.56 |
| Compact U.S. changes | 2023–Jun 2026 | 4.65 | 4.72 | 4.68 |

The full model improved the level model slightly during validation, but all three full models lost to their flat controls in the later period. The data use revised contemporaneous fundamentals and monthly publication dates. The later period had been inspected previously. These are exploratory historical comparisons. [Monthly predictions](expectations/predictions.csv) · [All scores](expectations/metrics.csv) · [Model settings and candidates](expectations/model-plan.json)

## Sources and variables

<details><summary>Production corpus · document types and counts</summary>

| Publisher | Material supplied to the reader | Distinct bodies or packages |
| --- | --- | --- |
| EIA | Today in Energy analytical articles | 3319 |
| SPA | Additional Saudi releases awaiting category review | 410 |
| IEA | Monthly Oil Market Report highlights | 250 |
| IEA | News releases | 80 |
| OPEC | Production and compensation tables | 71 |
| SPA | Saudi production decisions | 66 |
| SPA | Saudi future production capacity | 63 |
| OPEC | Conference statements | 44 |
| OPEC | OPEC+ ministerial decisions | 39 |
| IEA | Agency commentary | 30 |
| OPEC | Resolutions, tables and annexes | 10 |

[Document index with dates, titles and original URLs](expectations/document-index.csv)

</details>

<details><summary>18 source streams assessed for the 2008–2009 expansion</summary>

The access assessment below is specific to 2008–2009. Later archive collections and the 2020 pilot had different coverage.

| Stream | Articles or information sought | Archive assessment |
| --- | --- | --- |
| EIA Short-Term Energy Outlook | Production, demand, stocks, spare-capacity forecasts and revisions; assumptions and causal explanations. | verified archive |
| IEA Oil Market Report | World and country demand/supply forecasts, refinery outlooks, forecast revisions and scenario qualifications. | verified archive |
| OPEC ministerial decisions | Production targets, cuts, baselines, effective dates, exemptions and conditional commitments. | historical document found index access uncertain |
| Country voluntary production adjustments | Country-specific commitments beyond collective targets; implementation and reversal conditions. | cross tag not independent feed |
| Saudi petroleum ministry via SPA | Original minister announcements of output changes, spare capacity and project startup dates. | historical spa page found enumeration unresolved |
| DOE SPR announcements | Purchases, loans, repayments, delivery windows, solicitations and awards. | historical document found |
| IEA emergency-action announcements | Concrete response decisions, quantities, timing and readiness statements if issued in period. | no collective release in period |
| OPEC compensation plans | No planned 2008/2009 collection for modern compensation schedules. | not applicable modern stream |
| Libya NOC operational releases | Field/terminal closure and reopening, force majeure, expected production changes and new capacity. | historical archive unresolved |
| Russian government energy measures | Effective export measures, pipeline commissioning decisions, supply plans and oil-sector fiscal changes. | historical archive access unresolved |
| OPEC JMMC | None for 2008/2009. | not applicable established 2016 |
| EIA Weekly Petroleum Status Report | Exceptional disruption/restart information, forward operational guidance and relevant methodological changes. | current archive verified 2008 2009 route unresolved |
| EIA Petroleum Supply Monthly | Only previously missing operational details or meaningful definition/revision notices. | verified archive local probe |
| Canadian regulator analysis (NEB predecessor) | Canadian oil production/demand outlooks, infrastructure constraints and scenario revisions. | verified predecessor archive |
| Offshore shut-in notices (MMS predecessor) | Oil shut-in volumes, expected restart dates, prolonged damage and operational updates. | verified historical archive |
| Coast Guard port notices | Port closure/reopening, draft limits, vessel restrictions, effective times and expected duration. | historical notice archive unresolved |
| PHMSA pipeline restrictions | Oil/product pipeline shutdowns, pressure restrictions, restart conditions and subsequent amendments. | verified case index |
| Canadian pipeline regulatory decisions (NEB) | Oil pipeline approvals, operating limits, capacity changes, startup schedules and conditions. | verified historical document |

</details>

<details><summary>2020 pilot · the ten original streams</summary>

| Publisher | Publication type | Pilot documents |
| --- | --- | --- |
| OPEC | OPEC decisions and official statements | 7 |
| OPEC | Monthly Oil Market Report | 4 |
| IEA | Oil Market Report public highlights and commentary | 4 |
| EIA | Short-Term Energy Outlook | 4 |
| EIA | Weekly Petroleum Status Report highlights | 10 |
| EIA | Petroleum Supply Monthly: US supply and disposition | 4 |
| US Department of Energy | Strategic Petroleum Reserve announcements | 4 |
| White House (NARA archived) | Presidential energy statements | 4 |
| US Treasury OFAC | Oil-related sanctions actions | 4 |
| Canada Energy Regulator | Oil market snapshots | 4 |

</details>

<details><summary>Physical, price, derived and compact-model variables · individual source series</summary>

H1 and H2 denote projections one and two months ahead. Target rows are outcome/reference fields. The [full column dictionary](expectations/variable-dictionary.csv) lists individual horizon columns and whether each column passed selection in any annual fold.

| Variable | Publisher or input series | Definition or calculation | Unit | Role |
| --- | --- | --- | --- | --- |
| `supply_USA` | EIA INTL.57-1-USA-TBPD.M | USA crude including lease condensate; extraction geography monthly daily-average production | million barrels/day | Observed + H1/H2 |
| `supply_USA_change` | EIA INTL.57-1-USA-TBPD.M | USA adjacent monthly production change | million barrels/day | Monthly |
| `supply_CAN` | EIA INTL.57-1-CAN-TBPD.M | CAN crude including lease condensate; extraction geography monthly daily-average production | million barrels/day | Observed + H1/H2 |
| `supply_CAN_change` | EIA INTL.57-1-CAN-TBPD.M | CAN adjacent monthly production change | million barrels/day | Monthly |
| `supply_SAU` | EIA INTL.57-1-SAU-TBPD.M | SAU crude including lease condensate; extraction geography monthly daily-average production | million barrels/day | Observed + H1/H2 |
| `supply_SAU_change` | EIA INTL.57-1-SAU-TBPD.M | SAU adjacent monthly production change | million barrels/day | Monthly |
| `supply_RUS` | EIA INTL.57-1-RUS-TBPD.M | RUS crude including lease condensate; extraction geography monthly daily-average production | million barrels/day | Observed + H1/H2 |
| `supply_RUS_change` | EIA INTL.57-1-RUS-TBPD.M | RUS adjacent monthly production change | million barrels/day | Monthly |
| `supply_IRQ` | EIA INTL.57-1-IRQ-TBPD.M | IRQ crude including lease condensate; extraction geography monthly daily-average production | million barrels/day | Observed + H1/H2 |
| `supply_ARE` | EIA INTL.57-1-ARE-TBPD.M | ARE crude including lease condensate; extraction geography monthly daily-average production | million barrels/day | Observed + H1/H2 |
| `supply_BRA` | EIA INTL.57-1-BRA-TBPD.M | BRA crude including lease condensate; extraction geography monthly daily-average production | million barrels/day | Observed + H1/H2 |
| `supply_NOR` | EIA INTL.57-1-NOR-TBPD.M | NOR crude including lease condensate; extraction geography monthly daily-average production | million barrels/day | Observed + H1/H2 |
| `demand_us_total_petroleum` | EIA MTTUPUS2 | Disappearance from primary petroleum supply chain; published total includes direct crude use; total_petroleum | million barrels/day | Observed + H1/H2 |
| `demand_us_total_petroleum_yoy` | EIA MTTUPUS2 | Same-calendar-month absolute total petroleum products-supplied change | million barrels/day | Monthly |
| `demand_us_finished_motor_gasoline` | EIA MGFUPUS2 | Disappearance from primary petroleum supply chain; products supplied; finished_motor_gasoline | million barrels/day | Observed + H1/H2 |
| `demand_us_distillate_fuel_oil` | EIA MDIUPUS2 | Disappearance from primary petroleum supply chain; products supplied; distillate_fuel_oil | million barrels/day | Observed + H1/H2 |
| `demand_us_kerosene_type_jet_fuel` | EIA MKJUPUS2 | Disappearance from primary petroleum supply chain; products supplied; kerosene_type_jet_fuel | million barrels/day | Observed + H1/H2 |
| `refinery_us_crude_inputs_refiner_blender` | EIA PET.MCRRIUS2.M | Refinery and blender net input of crude oil; separate reporting population from refiner-only inputs. | million barrels/day | Observed + H1/H2 |
| `refinery_us_gross_inputs` | EIA PET.MGIRIUS2.M | Gross input to atmospheric crude oil distillation units, including crude and other eligible liquid feedstocks. | million barrels/day | Observed + H1/H2 |
| `refinery_us_utilization` | EIA PET.MOPUEUS2.M | Published gross atmospheric distillation input divided by applicable operable calendar-day capacity, in percent. | percent | Observed + H1/H2 |
| `refinery_us_operable_capacity` | EIA PET.MOCLEUS2.M | Operating plus qualifying idle atmospheric crude oil distillation capacity, calendar-day basis. | million barrels/day | Observed + H1/H2 |
| `stocks_us_commercial` | EIA WCESTUS1 | Commercial crude oil excluding SPR; refinery, tank farm, pipeline and in-transit primary stocks; excludes lease stocks from January 2005 | million barrels | Observed + H1/H2 |
| `stocks_us_commercial_change` | EIA WCESTUS1 | Change between adjacent in-month stock approximations; positive build, negative draw | million barrels | Monthly |
| `stocks_cushing` | EIA W_EPC0_SAX_YCUOK_MBBL | Cushing commercial crude oil excluding SPR; component of PADD 2 and U.S. commercial crude stocks | million barrels | Monthly |
| `stocks_cushing_change` | EIA W_EPC0_SAX_YCUOK_MBBL | Change between adjacent in-month stock approximations; positive build, negative draw | million barrels | Monthly |
| `intl_demand_JP` | JODI Oil TOTPRODS.TOTDEMO.KBD | JODI TOTDEMO; includes refinery fuel and international bunkers; total includes direct crude/NGL/other use; biofuels included where reported; consult country notes; JP total oil demand | million barrels/day | Observed + H1/H2 |
| `intl_demand_KR` | JODI Oil TOTPRODS.TOTDEMO.KBD | JODI TOTDEMO; includes refinery fuel and international bunkers; total includes direct crude/NGL/other use; biofuels included where reported; consult country notes; KR total oil demand | million barrels/day | Monthly |
| `intl_demand_DE` | JODI Oil TOTPRODS.TOTDEMO.KBD | JODI TOTDEMO; includes refinery fuel and international bunkers; total includes direct crude/NGL/other use; biofuels included where reported; consult country notes; DE total oil demand | million barrels/day | Observed + H1/H2 |
| `intl_demand_CN` | JODI Oil TOTPRODS.TOTDEMO.KBD | JODI TOTDEMO; includes refinery fuel and international bunkers; total includes direct crude/NGL/other use; biofuels included where reported; consult country notes; CN total oil demand | million barrels/day | Observed + H1/H2 |
| `intl_demand_IN` | JODI Oil TOTPRODS.TOTDEMO.KBD | JODI TOTDEMO; includes refinery fuel and international bunkers; total includes direct crude/NGL/other use; biofuels included where reported; consult country notes; IN total oil demand | million barrels/day | Observed + H1/H2 |
| `intl_demand_GB` | JODI Oil TOTPRODS.TOTDEMO.KBD | JODI TOTDEMO; includes refinery fuel and international bunkers; total includes direct crude/NGL/other use; biofuels included where reported; consult country notes; GB total oil demand | million barrels/day | Monthly |
| `intl_stocks_JP` | JODI Oil JODI-OIL.JP.CRUDEOIL.CLOSTLV.KBBL.M | JP crude including lease condensate excluding NGL; primary calendar-month closing stocks | million barrels | Observed + H1/H2 |
| `intl_stocks_KR` | JODI Oil JODI-OIL.KR.CRUDEOIL.CLOSTLV.KBBL.M | KR crude including lease condensate excluding NGL; primary calendar-month closing stocks | million barrels | Monthly |
| `intl_stocks_DE` | JODI Oil JODI-OIL.DE.CRUDEOIL.CLOSTLV.KBBL.M | DE crude including lease condensate excluding NGL; primary calendar-month closing stocks | million barrels | Monthly |
| `season_sin` | Calendar  | Deterministic month-of-year seasonality | unitless | Monthly |
| `season_cos` | Calendar  | Deterministic month-of-year seasonality | unitless | Monthly |
| `wti_price` | EIA RWTC | Monthly mean of available daily Cushing WTI spot observations | USD/barrel | Target |
| `price_lag1` | Official EIA RWTC available-daily monthly means | eligible available-daily monthly mean at t-1 | dollars/barrel | Monthly |
| `price_change` | EIA RWTC | Current monthly mean minus prior month | USD/barrel | Target |
| `price_change_lag1` | Official EIA RWTC available-daily monthly means | monthly dollar change at t-1: price(t-1) minus price(t-2) | dollars/barrel | Monthly |
| `price_change_lag2` | Official EIA RWTC available-daily monthly means | monthly dollar change at t-2: price(t-2) minus price(t-3) | dollars/barrel | Monthly |
| `crude_seasonal_pct` | EIA MCESTUS1; before2005 WCESTUS1 | 100*(current/prior_same_calendar_month_5yr_mean-1) | percent | Monthly |
| `cushing_seasonal_pct` | EIA W_EPC0_SAX_YCUOK_MBBL | 100*(current/prior_same_calendar_month_5yr_mean-1) | percent | Monthly |
| `gasoline_stocks_seasonal_pct` | EIA MGTSTUS1 | 100*(current/prior_same_calendar_month_5yr_mean-1) | percent | Monthly |
| `distillate_stocks_seasonal_pct` | EIA MDISTUS1 | 100*(current/prior_same_calendar_month_5yr_mean-1) | percent | Monthly |
| `crude_stock_build_mbd` | EIA MCESTUS1; before2005 WCESTUS1 | (stock(t)-stock(t-1))/calendar_days(t) | million barrels/day | Monthly |
| `demand_total_seasonal_pct` | EIA MTTUPUS2 | 100*(current/prior_same_calendar_month_5yr_mean-1) | percent | Monthly |
| `demand_total_yoy3_pct` | EIA MTTUPUS2 | 100*(mean(t,t-1,t-2)/mean(t-12,t-13,t-14)-1) | percent | Monthly |
| `demand_gasoline_yoy3_pct` | EIA MGFUPUS2 | 100*(mean(t,t-1,t-2)/mean(t-12,t-13,t-14)-1) | percent | Monthly |
| `demand_distillate_yoy3_pct` | EIA MDIUPUS2 | 100*(mean(t,t-1,t-2)/mean(t-12,t-13,t-14)-1) | percent | Monthly |
| `demand_jet_yoy3_pct` | EIA MKJUPUS2 | 100*(mean(t,t-1,t-2)/mean(t-12,t-13,t-14)-1) | percent | Monthly |
| `north_america_production_change_mbd` | EIA INTL.57-1-USA-TBPD.M;INTL.57-1-CAN-TBPD.M | sum_group_mean(t,t-1,t-2)-sum_group_mean(t-3,t-4,t-5) | million barrels/day | Monthly |
| `selected_exporter_production_change_mbd` | EIA INTL.57-1-SAU-TBPD.M;INTL.57-1-RUS-TBPD.M;INTL.57-1-IRQ-TBPD.M;INTL.57-1-ARE-TBPD.M;INTL.57-1-KWT-TBPD.M;INTL.57-1-IRN-TBPD.M | sum_group_mean(t,t-1,t-2)-sum_group_mean(t-3,t-4,t-5) | million barrels/day | Monthly |
| `refinery_crude_seasonal_pct` | EIA PET.MCRRIUS2.M | 100*(current/seasonal_mean-1) | percent | Monthly |
| `refinery_utilization_seasonal_pp` | EIA PET.MOPUEUS2.M | reported_utilization(t)-seasonal_mean | percentage points | Monthly |
| `global_liquids_balance_mbd` | EIA STEO.PAPR_WORLD.M;STEO.PATC_WORLD.M | world_total_liquids_production-world_total_liquids_consumption | million barrels/day | Observed + H1/H2 |
| `global_liquids_balance_3m_mbd` | EIA STEO.PAPR_WORLD.M;STEO.PATC_WORLD.M | mean(balance(t),balance(t-1),balance(t-2)) | million barrels/day | Monthly |
| `opec_spare_capacity_mbd` | EIA STEO.COPS_OPEC.M | published OPEC total spare crude production capacity | million barrels/day | Observed + H1/H2 |
| `world_ip_yoy3_pct` | CPB inpro_out/ipz_w1_qnmi_sp; world production-weighted SA IP excluding construction;2021=100 | 100*(mean(IP(t:t-2))/mean(IP(t-12:t-14))-1) | percent | Monthly |
| `broad_dollar_month_change_pct` | Federal Reserve/FRED TWEXBGSMTH;goods and services broad nominal;Jan2006=100 | 100*(monthly_avg_broad_index(t)/monthly_avg_broad_index(t-1)-1) | percent | Monthly |
| `geopolitical_threats_log1p` | GPRT;Caldara-Iacoviello current recent index;1985-2019=100 | log(1+published_index) | log1p index | Monthly |
| `geopolitical_acts_log1p` | GPRA;Caldara-Iacoviello current recent index;1985-2019=100 | log(1+published_index) | log1p index | Monthly |
| `demand_global_oil` | EIA STEO.PATC_WORLD.M | World petroleum and other liquids consumption | million barrels/day | Observed + H1/H2 |
| `supply_global_liquids` | EIA STEO.PAPR_WORLD.M | World petroleum and other liquids production | million barrels/day | Observed + H1/H2 |
| `stocks_us_gasoline` | EIA MGTSTUS1 | U.S. motor gasoline stocks | million barrels | Observed + H1/H2 |
| `stocks_us_distillate` | EIA MDISTUS1 | U.S. distillate fuel oil stocks | million barrels | Observed + H1/H2 |
| `us_commercial_crude_stock_change_mb` | EIA MCESTUS1 from2005; WCESTUS1 latest-in-month weekly before2005 | level(t)-level(t-1) | million barrels | Monthly |
| `us_commercial_crude_stock_change_mb_seasonal_adjusted` | EIA MCESTUS1 from2005; WCESTUS1 latest-in-month weekly before2005 | raw_change(t)-mean(raw_change(t-12*k),k=1..5) | million barrels | Monthly |
| `us_crude_production_change_mbd` | EIA INTL.57-1-USA-TBPD.M | level(t)-level(t-1) | million barrels/day | Monthly |
| `us_crude_production_change_mbd_seasonal_adjusted` | EIA INTL.57-1-USA-TBPD.M | raw_change(t)-mean(raw_change(t-12*k),k=1..5) | million barrels/day | Monthly |
| `us_distillate_stock_change_mb` | EIA MDISTUS1 | level(t)-level(t-1) | million barrels | Monthly |
| `us_distillate_stock_change_mb_seasonal_adjusted` | EIA MDISTUS1 | raw_change(t)-mean(raw_change(t-12*k),k=1..5) | million barrels | Monthly |
| `us_gasoline_stock_change_mb` | EIA MGTSTUS1 | level(t)-level(t-1) | million barrels | Monthly |
| `us_gasoline_stock_change_mb_seasonal_adjusted` | EIA MGTSTUS1 | raw_change(t)-mean(raw_change(t-12*k),k=1..5) | million barrels | Monthly |
| `us_products_supplied_change_mbd` | EIA MTTUPUS2 | level(t)-level(t-1) | million barrels/day | Monthly |
| `us_products_supplied_change_mbd_seasonal_adjusted` | EIA MTTUPUS2 | raw_change(t)-mean(raw_change(t-12*k),k=1..5) | million barrels/day | Monthly |
| `us_refinery_crude_change_mbd` | EIA PET.MCRRIUS2.M | level(t)-level(t-1) | million barrels/day | Monthly |
| `us_refinery_crude_change_mbd_seasonal_adjusted` | EIA PET.MCRRIUS2.M | raw_change(t)-mean(raw_change(t-12*k),k=1..5) | million barrels/day | Monthly |

</details>

<details><summary>Packet-derived variables · scope, measure, contributing publisher and exact suffixes</summary>

Each row gives a column stem and its exported suffixes. Join them with an underscore for the exact name. A presence flag distinguishes a recorded zero from absence of a signal. The [feature ledger](expectations/expectation_feature_contributions.csv) links each populated feature and month to its packet IDs, and the [packet index](expectations/packets.jsonl) links those IDs to publication URLs.

| Feature stem | Contributing publisher(s) | Column suffixes |
| --- | --- | --- |
| `packet_ARE_crude_supply_change_million_barrels_day_absolute` | IEA, OPEC, SPA | h1, h1_present, h2, h2_present |
| `packet_ARE_crude_supply_direction_direction` | OPEC | h1, h1_present, h2, h2_present |
| `packet_ARE_crude_supply_level_million_barrels_day_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_ARE_production_capacity_level_million_barrels_day_absolute` | SPA | h1, h1_present, h2, h2_present |
| `packet_BRA_crude_supply_change_million_barrels_day_absolute` | EIA, OPEC | h1, h1_present, h2, h2_present |
| `packet_BRA_crude_supply_direction_direction` | OPEC | h1, h1_present, h2, h2_present |
| `packet_BRA_crude_supply_level_million_barrels_day_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_CAN_crude_supply_change_million_barrels_day_absolute` | EIA, OPEC | h1, h1_present, h2, h2_present |
| `packet_CAN_crude_supply_direction_direction` | OPEC | h1, h1_present, h2, h2_present |
| `packet_CAN_crude_supply_level_million_barrels_day_absolute` | IEA | h1, h1_present, h2, h2_present |
| `packet_CAN_liquids_supply_level_million_barrels_day_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_CN_jet_demand_direction_direction` |  | h1, h1_present, h2, h2_present |
| `packet_CN_liquids_supply_level_million_barrels_day_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_CN_oil_demand_change_million_barrels_day_absolute` | EIA, IEA | h1, h1_present, h2, h2_present |
| `packet_CN_oil_demand_level_million_barrels_day_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_FRA_refinery_crude_inputs_level_million_barrels_absolute` | SPA | h1, h1_present, h2, h2_present |
| `packet_IN_oil_demand_change_million_barrels_day_absolute` | EIA, IEA | h1, h1_present, h2, h2_present |
| `packet_IN_oil_demand_level_million_barrels_day_absolute` |  | h1, h1_present, h2, h2_present |
| `packet_IRN_crude_supply_change_million_barrels_day_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_IRN_crude_supply_level_million_barrels_day_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_IRN_oil_demand_direction_direction` | IEA | h1, h1_present, h2, h2_present |
| `packet_IRN_production_capacity_change_million_barrels_absolute` | IEA | h1, h1_present, h2, h2_present |
| `packet_IRQ_crude_supply_change_million_barrels_day_absolute` | OPEC | h1, h1_present, h2, h2_present |
| `packet_IRQ_crude_supply_direction_direction` | OPEC | h1, h1_present, h2, h2_present |
| `packet_IRQ_crude_supply_level_million_barrels_day_absolute` | SPA | h1, h1_present, h2, h2_present |
| `packet_IRQ_oil_demand_level_million_barrels_day_absolute` | OPEC | h1, h1_present, h2, h2_present |
| `packet_IRQ_production_capacity_change_million_barrels_absolute` | IEA | h1, h1_present, h2, h2_present |
| `packet_JP_oil_demand_level_million_barrels_day_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_JP_oil_imports_level_million_barrels_day_absolute` | EIA, IEA | h1, h1_present, h2, h2_present |
| `packet_KWT_crude_supply_change_million_barrels_absolute` | SPA | h1, h1_present, h2, h2_present |
| `packet_LBY_production_capacity_level_million_barrels_day_absolute` | IEA | h1, h1_present, h2, h2_present |
| `packet_MEX_crude_supply_change_million_barrels_day_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_MEX_crude_supply_level_million_barrels_day_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_NOR_crude_supply_change_million_barrels_day_absolute` | EIA, OPEC | h1, h1_present, h2, h2_present |
| `packet_NOR_crude_supply_direction_direction` | OPEC | h1, h1_present, h2, h2_present |
| `packet_NOR_crude_supply_level_million_barrels_day_absolute` | EIA, IEA | h1, h1_present, h2, h2_present |
| `packet_OMN_refinery_capacity_level_million_barrels_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_OMN_refinery_capacity_level_million_barrels_day_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_RUS_crude_supply_change_million_barrels_day_absolute` | EIA, OPEC | h1, h1_present, h2, h2_present |
| `packet_RUS_crude_supply_direction_direction` | OPEC | h1, h1_present, h2, h2_present |
| `packet_RUS_crude_supply_level_million_barrels_day_absolute` | EIA, OPEC | h1, h1_present, h2, h2_present |
| `packet_RUS_liquids_supply_level_million_barrels_day_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_RUS_production_policy_cut_policy_million_barrels_day_absolute` | SPA | h1, h1_present, h2, h2_present |
| `packet_SAU_crude_supply_change_million_barrels_day_absolute` | EIA, OPEC | h1, h1_present, h2, h2_present |
| `packet_SAU_crude_supply_direction_direction` | OPEC, SPA | h1, h1_present, h2, h2_present |
| `packet_SAU_crude_supply_level_million_barrels_absolute` | SPA | h1, h1_present, h2, h2_present |
| `packet_SAU_crude_supply_level_million_barrels_day_absolute` | EIA, OPEC, SPA | h1, h1_present, h2, h2_present |
| `packet_SAU_oil_demand_direction_direction` | SPA | h1, h1_present, h2, h2_present |
| `packet_SAU_oil_demand_revision_million_barrels_day_absolute` | IEA | h1, h1_present, h2, h2_present |
| `packet_SAU_production_capacity_change_million_barrels_day_absolute` | SPA | h1, h1_present, h2, h2_present |
| `packet_SAU_production_capacity_direction_direction` | SPA | h1, h1_present, h2, h2_present |
| `packet_SAU_production_capacity_level_million_barrels_day_absolute` | SPA | h1, h1_present, h2, h2_present |
| `packet_SAU_production_policy_cut_direction_direction` | SPA | h1, h1_present, h2, h2_present |
| `packet_SAU_production_policy_cut_policy_million_barrels_absolute` | SPA | h1, h1_present, h2, h2_present |
| `packet_SAU_production_policy_cut_policy_million_barrels_day_absolute` | OPEC, SPA | h1, h1_present, h2, h2_present |
| `packet_SAU_refinery_crude_inputs_level_million_barrels_day_absolute` | SPA | h1, h1_present, h2, h2_present |
| `packet_USA_brent_price_level_dollars_barrel_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_USA_crude_stocks_direction_direction` | EIA | h1, h1_present, h2, h2_present |
| `packet_USA_crude_stocks_level_percent_relative_percent` | EIA | h1, h1_present, h2, h2_present |
| `packet_USA_crude_supply_change_million_barrels_day_absolute` | EIA, IEA, OPEC | h1, h1_present, h2, h2_present |
| `packet_USA_crude_supply_change_percent_relative_percent` | EIA | h1, h1_present, h2, h2_present |
| `packet_USA_crude_supply_direction_direction` | EIA, OPEC | h1, h1_present, h2, h2_present |
| `packet_USA_crude_supply_level_million_barrels_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_USA_crude_supply_level_million_barrels_day_absolute` | EIA, IEA | h1, h1_present, h2, h2_present |
| `packet_USA_crude_supply_revision_million_barrels_day_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_USA_crude_supply_revision_percent_relative_percent` | EIA | h1, h1_present, h2, h2_present |
| `packet_USA_distillate_demand_level_million_barrels_day_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_USA_distillate_demand_level_percent_relative_percent` | EIA | h1, h1_present, h2, h2_present |
| `packet_USA_distillate_demand_revision_million_barrels_day_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_USA_gasoline_demand_change_million_barrels_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_USA_gasoline_demand_change_million_barrels_day_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_USA_gasoline_demand_change_percent_relative_percent` | EIA | h1, h1_present, h2, h2_present |
| `packet_USA_gasoline_demand_direction_direction` | EIA | h1, h1_present, h2, h2_present |
| `packet_USA_gasoline_demand_level_million_barrels_day_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_USA_gasoline_stocks_level_million_barrels_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_USA_growth_share_level_percent_relative_percent` | IEA | h1, h1_present, h2, h2_present |
| `packet_USA_liquids_supply_change_million_barrels_day_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_USA_liquids_supply_level_million_barrels_day_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_USA_market_share_level_percent_relative_percent` | EIA | h1, h1_present, h2, h2_present |
| `packet_USA_oil_demand_change_million_barrels_day_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_USA_oil_demand_level_million_barrels_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_USA_oil_demand_level_million_barrels_day_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_USA_oil_demand_level_percent_relative_percent` | EIA | h1, h1_present, h2, h2_present |
| `packet_USA_oil_exports_level_million_barrels_day_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_USA_oil_imports_level_million_barrels_day_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_USA_oil_stocks_level_million_barrels_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_USA_product_price_direction_direction` | EIA | h1, h1_present, h2, h2_present |
| `packet_USA_production_capacity_change_million_barrels_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_USA_production_capacity_change_million_barrels_day_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_USA_production_capacity_direction_direction` | EIA | h1, h1_present, h2, h2_present |
| `packet_USA_production_capacity_level_million_barrels_day_absolute` | IEA | h1, h1_present, h2, h2_present |
| `packet_USA_production_policy_cut_policy_million_barrels_day_absolute` | OPEC | h1, h1_present, h2, h2_present |
| `packet_USA_refinery_capacity_change_million_barrels_day_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_USA_refinery_crude_inputs_change_million_barrels_day_absolute` | IEA | h1, h1_present, h2, h2_present |
| `packet_USA_refinery_crude_inputs_direction_direction` | IEA | h1, h1_present, h2, h2_present |
| `packet_USA_refinery_crude_inputs_level_million_barrels_day_absolute` | EIA, IEA | h1, h1_present, h2, h2_present |
| `packet_USA_refinery_crude_inputs_revision_million_barrels_day_absolute` | IEA | h1, h1_present, h2, h2_present |
| `packet_USA_refinery_gross_inputs_level_million_barrels_day_absolute` | IEA | h1, h1_present, h2, h2_present |
| `packet_USA_refinery_utilization_change_million_barrels_day_absolute` | IEA | h1, h1_present, h2, h2_present |
| `packet_USA_refinery_utilization_level_million_barrels_day_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_USA_refinery_utilization_level_percent_relative_percent` | EIA | h1, h1_present, h2, h2_present |
| `packet_USA_wti_price_change_dollars_barrel_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_USA_wti_price_direction_direction` | EIA | h1, h1_present, h2, h2_present |
| `packet_USA_wti_price_level_dollars_barrel_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_USA_wti_price_level_percent_relative_percent` | EIA | h1, h1_present, h2, h2_present |
| `packet_bakken_crude_supply_change_million_barrels_day_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_bakken_crude_supply_level_million_barrels_day_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_collective_policy_production_policy_cut_policy_million_barrels_absolute` | SPA | h1, h1_present, h2, h2_present |
| `packet_collective_policy_production_policy_cut_policy_million_barrels_day_absolute` | OPEC, SPA | h1, h1_present, h2, h2_present |
| `packet_eagle_ford_crude_supply_change_million_barrels_day_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_eagle_ford_crude_supply_level_million_barrels_day_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_lower48_crude_supply_change_million_barrels_day_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_lower48_crude_supply_direction_direction` | EIA | h1, h1_present, h2, h2_present |
| `packet_lower48_crude_supply_level_million_barrels_day_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_non_oecd_oil_demand_change_million_barrels_day_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_non_opec_call_on_opec_crude_revision_million_barrels_day_absolute` | IEA | h1, h1_present, h2, h2_present |
| `packet_non_opec_crude_supply_change_million_barrels_absolute` | OPEC | h1, h1_present, h2, h2_present |
| `packet_non_opec_crude_supply_change_million_barrels_day_absolute` | EIA, IEA | h1, h1_present, h2, h2_present |
| `packet_non_opec_crude_supply_level_million_barrels_day_absolute` | IEA, OPEC | h1, h1_present, h2, h2_present |
| `packet_non_opec_crude_supply_revision_million_barrels_day_absolute` | IEA | h1, h1_present, h2, h2_present |
| `packet_non_opec_liquids_supply_change_million_barrels_day_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_non_opec_oil_demand_change_million_barrels_day_absolute` | IEA | h1, h1_present, h2, h2_present |
| `packet_non_opec_spare_capacity_level_million_barrels_day_absolute` | IEA | h1, h1_present, h2, h2_present |
| `packet_oecd_oil_demand_change_million_barrels_day_absolute` | IEA | h1, h1_present, h2, h2_present |
| `packet_oecd_oil_demand_level_million_barrels_day_absolute` | IEA | h1, h1_present, h2, h2_present |
| `packet_opec_call_on_opec_crude_change_million_barrels_day_absolute` | IEA | h1, h1_present, h2, h2_present |
| `packet_opec_call_on_opec_crude_level_million_barrels_day_absolute` | IEA, OPEC | h1, h1_present, h2, h2_present |
| `packet_opec_crude_supply_change_million_barrels_day_absolute` | EIA, IEA, OPEC | h1, h1_present, h2, h2_present |
| `packet_opec_crude_supply_direction_direction` | EIA | h1, h1_present, h2, h2_present |
| `packet_opec_crude_supply_level_million_barrels_day_absolute` | EIA, IEA, OPEC | h1, h1_present, h2, h2_present |
| `packet_opec_crude_supply_revision_million_barrels_day_absolute` | IEA | h1, h1_present, h2, h2_present |
| `packet_opec_liquids_supply_change_million_barrels_day_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_opec_liquids_supply_direction_direction` | EIA | h1, h1_present, h2, h2_present |
| `packet_opec_liquids_supply_level_million_barrels_day_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_opec_oil_demand_change_million_barrels_day_absolute` | IEA | h1, h1_present, h2, h2_present |
| `packet_opec_oil_demand_level_million_barrels_day_absolute` | IEA | h1, h1_present, h2, h2_present |
| `packet_opec_plus_oil_demand_level_million_barrels_day_absolute` | OPEC | h1, h1_present, h2, h2_present |
| `packet_opec_plus_production_policy_cut_policy_million_barrels_day_absolute` | OPEC, SPA | h1, h1_present, h2, h2_present |
| `packet_opec_production_capacity_change_million_barrels_day_absolute` | IEA | h1, h1_present, h2, h2_present |
| `packet_opec_production_policy_cut_policy_million_barrels_day_absolute` | EIA, OPEC | h1, h1_present, h2, h2_present |
| `packet_opec_spare_capacity_change_million_barrels_day_absolute` | EIA, IEA | h1, h1_present, h2, h2_present |
| `packet_opec_spare_capacity_level_million_barrels_day_absolute` | EIA, IEA | h1, h1_present, h2, h2_present |
| `packet_permian_crude_supply_change_million_barrels_day_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_permian_crude_supply_level_million_barrels_day_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_shale_regions_crude_supply_change_million_barrels_day_absolute` | IEA | h1, h1_present, h2, h2_present |
| `packet_shale_regions_crude_supply_direction_direction` | EIA | h1, h1_present, h2, h2_present |
| `packet_shale_regions_crude_supply_level_million_barrels_day_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_world_avoided_oil_demand_level_million_barrels_day_absolute` | IEA | h1, h1_present, h2, h2_present |
| `packet_world_brent_price_level_dollars_barrel_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_world_crude_supply_change_million_barrels_day_absolute` | EIA | h1, h1_present, h2, h2_present |
| `packet_world_gasoline_demand_revision_million_barrels_day_absolute` | IEA | h1, h1_present, h2, h2_present |
| `packet_world_growth_share_level_percent_relative_percent` | IEA | h1, h1_present, h2, h2_present |
| `packet_world_jet_demand_level_million_barrels_day_absolute` | IEA | h1, h1_present, h2, h2_present |
| `packet_world_jet_demand_revision_million_barrels_day_absolute` | IEA | h1, h1_present, h2, h2_present |
| `packet_world_liquids_balance_change_million_barrels_day_absolute` | EIA, IEA | h1, h1_present, h2, h2_present |
| `packet_world_liquids_balance_level_million_barrels_day_absolute` | EIA, IEA | h1, h1_present, h2, h2_present |
| `packet_world_liquids_supply_change_million_barrels_day_absolute` | EIA, IEA | h1, h1_present, h2, h2_present |
| `packet_world_liquids_supply_level_million_barrels_day_absolute` | EIA, IEA, OPEC | h1, h1_present, h2, h2_present |
| `packet_world_liquids_supply_revision_million_barrels_day_absolute` | IEA | h1, h1_present, h2, h2_present |
| `packet_world_oil_demand_change_million_barrels_day_absolute` | EIA, IEA, OPEC | h1, h1_present, h2, h2_present |
| `packet_world_oil_demand_direction_direction` | EIA, IEA | h1, h1_present, h2, h2_present |
| `packet_world_oil_demand_level_million_barrels_absolute` | EIA, IEA, OPEC | h1, h1_present, h2, h2_present |
| `packet_world_oil_demand_level_million_barrels_day_absolute` | EIA, IEA, OPEC | h1, h1_present, h2, h2_present |
| `packet_world_oil_demand_revision_million_barrels_absolute` | IEA | h1, h1_present, h2, h2_present |
| `packet_world_oil_demand_revision_million_barrels_day_absolute` | EIA, IEA | h1, h1_present, h2, h2_present |
| `packet_world_petrochemical_demand_change_million_barrels_absolute` |  | h1, h1_present, h2, h2_present |
| `packet_world_production_capacity_change_million_barrels_day_absolute` | IEA | h1, h1_present, h2, h2_present |
| `packet_world_production_capacity_level_million_barrels_day_absolute` | IEA, SPA | h1, h1_present, h2, h2_present |
| `packet_world_production_policy_cut_direction_direction` | SPA | h1, h1_present, h2, h2_present |
| `packet_world_production_policy_cut_policy_million_barrels_absolute` | SPA | h1, h1_present, h2, h2_present |
| `packet_world_production_policy_cut_policy_million_barrels_day_absolute` | IEA, OPEC, SPA | h1, h1_present, h2, h2_present |
| `packet_world_refinery_crude_inputs_change_million_barrels_day_absolute` | IEA | h1, h1_present, h2, h2_present |
| `packet_world_refinery_crude_inputs_direction_direction` | IEA | h1, h1_present, h2, h2_present |
| `packet_world_refinery_crude_inputs_level_million_barrels_day_absolute` | IEA | h1, h1_present, h2, h2_present |
| `packet_world_refinery_crude_inputs_revision_million_barrels_day_absolute` | IEA | h1, h1_present, h2, h2_present |
| `packet_world_refinery_gross_inputs_change_million_barrels_day_absolute` | IEA | h1, h1_present, h2, h2_present |
| `packet_world_refinery_gross_inputs_level_million_barrels_day_absolute` | IEA | h1, h1_present, h2, h2_present |
| `packet_world_refinery_utilization_change_million_barrels_day_absolute` | IEA | h1, h1_present, h2, h2_present |
| `packet_world_refinery_utilization_level_million_barrels_day_absolute` | IEA | h1, h1_present, h2, h2_present |
| `packet_world_spare_capacity_change_percent_relative_percent` | IEA | h1, h1_present, h2, h2_present |
| `packet_world_spare_capacity_level_million_barrels_day_absolute` | IEA | h1, h1_present, h2, h2_present |

</details>

## Explore the experiment

- [1,523 structured packets](expectations/packets.jsonl) include extracted quantities, passage IDs, publication links and mapping decisions. Publisher articles and images remain at their original URLs.
- [Observed monthly data](expectations/monthly_observations.csv) · [Flat scenarios](expectations/three_month_flat.csv) · [Packet scenarios](expectations/three_month_packet_adjusted.csv) · [Expectation feature matrix](expectations/packet_model_features.csv)
- [Direct projection ledger](expectations/direct_projection_contributions.csv) · [Annual feature selections](expectations/fold_audit.json) · [Full variable dictionary](expectations/variable-dictionary.csv)
- [Original model results](WTIModelResearch/notes/experiment_report.md) · [Feature-engineering experiments](WTIModelResearch/notes/feature_engineering_report.md) · [Compact U.S. model](WTIModelResearch/experiments/us_changes_small/report.md)

## Reproduce a model fold

With pandas, NumPy and XGBoost 3.2.0 installed, run this from the repository root:

```bash
python expectations/replay_fold.py --model B_price_change --arm best_effort_all --year 2026
```

The script fits on preceding years and verifies predictions against the archived monthly output. The published [pipeline code](expectations/pipeline) includes the cloud queue, quantity interpretation, endpoint interpolation and packet mapping. Re-extracting the original packets requires the full source passages and model weights. Rebuilding the mappings from scratch also requires the original full-evidence packets and historical source snapshots.

## Running the modules

Each module has its own dependencies and commands. Run commands from inside the relevant module directory and follow its README. Keep modules as siblings, as shown here. Some older instructions and saved provenance refer to the author's former Windows paths; adjust workspace locations rather than interpreting these as portable commands.

The physical modules use separately collected source snapshots. This release includes the processed packet experiment and saved results. Original downloads and fitted model binaries remain outside the repository.
