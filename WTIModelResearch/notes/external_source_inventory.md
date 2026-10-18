# External source inventory and observation audit

Credential-free official endpoints; no account or purchased source. Untouched responses and individual SHA-256/URL/headers/UTC retrieval manifests under `data/raw/external_signals/`. Collection uses35-second timeout,3 bounded attempts,4 workers, immutable cache. No API pagination is needed: these endpoints deliver complete XLS/CSV or bulk ZIP histories. Raw caches fail offline on missing/corrupt files.

## Global liquids and spare capacity

[EIA official bulk index](https://www.eia.gov/opendata/bulkfiles.php) supplies [STEO ZIP](https://www.eia.gov/opendata/bulk/STEO.zip), JSON lines. Verified PAPR_WORLD.M =world petroleum production including crude/lease condensate, natural-gas plant liquids, other liquids, refinery processing gains and alcohol; PATC_WORLD.M =world liquid-fuels consumption. Same global liquids accounting scope, million barrels/day, monthly average rates. Their difference is a modeled global balance, not our partial crude-country sum. Production minus consumption is surplus-positive;three-month average needs3 consecutive balances. STEO consumption is an agency estimate with model uncertainty, not directly measured end-user consumption; no target-price field is used as predictor.

Crucial metadata: October 6,2026 bulk vintage reports lastHistoricalPeriod=June 2026 for production/spare but **December 2024 for consumption**. Values after each series cutoff are preserved in `steo_observation_audit.csv` as `forecast_excluded` and never enter features. Therefore balance ends December 2024, even though2025–26 are past calendar dates. No archived forecasts are relabeled as observations, and no archive splice is used. `steo_series_metadata.json` preserves exact definitions/last-updated/cutoffs. Historical estimates start1993 for production/spare and 1990 for consumption; all forecast rows remain separate.

COPS_OPEC.M measures **OPEC total spare crude capacity**, not total production capacity COPC_OPEC.M and not global spare capacity. [EIA December 2025 methodology update](https://www.eia.gov/todayinenergy/detail.php?id=66904): surplus =effective capacity−actual crude production, effective capacity excludes disruptions. Current definition uses capacity reachable within90 days and sustained with sound operation. Older releases used a30-day startup/90-day sustain definition. One current published series/vintage is used, without splicing or independently recalculating capacities; the source definition update and OPEC membership evolution limit strict time comparability. History is revised and no guarantee of full retrospective harmonization is made.

## World industrial production

[CPB July 2026 release](https://www.cpb.nl/en/world-trade-monitor/cpb-world-trade-monitor-july-2026) was discovered on the official homepage after legacy URLs failed. Official linked XLSX and July 2024 technical description PDF are cached. Workbook timestamp September 21,2026; release page September 25,2026. Selected `inpro_out/ipz_w1_qnmi_sp`: **production-weighted World**, seasonally adjusted, fixed2021=100, industrial production excluding construction. Import-weighted alternative `ipz_w1_qnmi_sm` is explicitly excluded. Available2000 onward;three-month YOY startsMarch2001.

The technical description reports85 countries/~96% world industrial production (2021 coverage), fixed base-year nominal dollar industrial-value-added weights; mining/manufacturing/utilities, with oil production proxy for14 producers and manufacturing proxies in 3 cases. Source applies seasonal adjustment, supplements missing latest country data and can estimate remaining country observations from regional growth. We use the published world estimate as supplied, with no local interpolation. These source estimates and revised seasonal adjustment are documented oracle limitations. Source rebasing/current weights use later information; this is a current revised index, not an as-of reconstruction. Method/rebase revisions are not mixed with older files.

## Broad dollar

[Federal Reserve through FRED TWEXBGSMTH](https://fred.stlouisfed.org/series/TWEXBGSMTH): current nominal broad goods-and-services index, not seasonally adjusted, monthly average of daily figures, January 2006=100. Source startJanuary2006; adjacent-month percent change startsFebruary2006. The assessed older [TWEXBMTH goods-only index](https://fred.stlouisfed.org/series/TWEXBMTH) spans1973–2019 but is discontinued and incompatible; retained assessment response, never spliced or modeled. [Federal Reserve methodology](https://www.federalreserve.gov/releases/h10/summary/). We use reported monthly averages, not a selected single daily closing value.

## Geopolitical threats and acts

[Caldara–Iacoviello source](https://www.matteoiacoviello.com/gpr.htm), official `data_gpr_export.xls`: recent GPRT/GPRA components (not GPRHT/GPRHA historical alternative), monthly beginning 1985. Index normalization1985–2019=100, current revised methodology adopted2021. News searches cover10 newspapers; threats categories1–5, acts6–8. Raw components remain in source/context table; transforms are log(1+index), finite nonnegative observations only. No oil disruption quantity, manually assigned event or price sign. Component coverage is complete throughout the requested calendar. Their dependence on reporting, revised search dictionaries and normalization is distinct from physical-market measurement.

## Requested-field availability

| number | feature | status | first_numeric | last_numeric | numeric_months | missing_months |
| --- | --- | --- | --- | --- | --- | --- |
| 15 | global_liquids_balance_mbd | collected live/source snapshot | 2000-01 | 2024-12 | 300 | 18 |
| 16 | global_liquids_balance_3m_mbd | collected live/source snapshot | 2000-01 | 2024-12 | 300 | 18 |
| 17 | opec_spare_capacity_mbd | collected live/source snapshot | 2000-01 | 2026-06 | 318 | 0 |
| 18 | world_ip_yoy3_pct | collected live/source snapshot | 2001-03 | 2026-06 | 304 | 14 |
| 19 | broad_dollar_month_change_pct | collected live/source snapshot | 2006-02 | 2026-06 | 245 | 73 |
| 20 | geopolitical_threats_log1p | collected live/source snapshot | 2000-01 | 2026-06 | 318 | 0 |
| 21 | geopolitical_acts_log1p | collected live/source snapshot | 2000-01 | 2026-06 | 318 | 0 |

All seven external definitions have reliable collected historical data. Coverage limitations are handled by a separately labeled **February 2006–December 2024 common-period extension**. Same119 initial training months and 84 validation months for original, compact and every external group; same all-seven-field calendar even for single-group additions. For exploratory test this yields24 months2023–24, not42. No invented early dollar values or forecast balance values are supplied.
