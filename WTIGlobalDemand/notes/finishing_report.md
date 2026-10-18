# Finishing report

Completed in `C:\Users\admin\Desktop\WTIGlobalDemand` on October 10, 2026 (America/Grand_Turk). UTC retrieval timestamps can fall on October 11. All requested directories and files exist; initial workspace was empty. No adjacent workspace was modified.

## Verified live collection

| Source | Rows | Numeric rows | Geographic/reporting scopes |
|---|---:|---:|---:|
| EIA | 10,916 | 10,916 | 1 |
| JODI | 346,560 | 228,820 | 118 |
| FHWA | 640 | 640 | 1 |
| BTS | 960 | 960 | 1 |

EIA: four core measurements, each weekly and monthly. Monthly total MTTUPUS2 is the published crude-oil-and-petroleum-products total, including direct crude use; weekly total WRPUPUS2 is petroleum products supplied. Original thousand barrels/day, standardized million barrels/day. Products supplied is a primary-supply-disappearance consumption proxy, including accounting overlap with supply/trade/inventory. No frequency splice or component-total addition.

| EIA series | Frequency | First period | Latest period | Count |
|---|---|---|---|---:|
| MDIUPUS2 | M | 1945-01 | 2026-07 | 979 |
| MGFUPUS2 | M | 1945-01 | 2026-07 | 979 |
| MKJUPUS2 | M | 1965-01 | 2026-07 | 739 |
| MTTUPUS2 | M | 1963-01 | 2026-07 | 763 |
| WDIUPUS2 | W | 1991-02-08 | 2026-10-02 | 1861 |
| WGFUPUS2 | W | 1991-02-08 | 2026-10-02 | 1861 |
| WKJUPUS2 | W | 1991-02-08 | 2026-10-02 | 1861 |
| WRPUPUS2 | W | 1990-11-09 | 2026-10-02 | 1873 |

JODI: all 25 official annual secondary CSV partitions, January 2002–July 2026. 118 economies assessed; 111 with numeric selected demand. Five product categories (TOTPRODS, GASOLINE, GASDIES, JETKERO, KEROSENE), flow TOTDEMO, two original unit representations KBD/KTONS. 173,280 rows per unit. 228,820 numeric entries are representation rows, not independent measures of consumption. Mass retained without volume conversion. Rates standardized to million barrels/day.

92 economies have at least one provisional rate research candidate (120 numeric observations, at least 95% completeness within first-to-last valid span). Leading missing years remain explicit; full-history candidate status is separate. No global or covered-country aggregate constructed. Exact all-economy, series and priority coverage tables are provided.

| Priority economy | Total KBD numeric / source months | First valid | Last valid | Provisional candidate |
|---|---:|---|---|---|
| China | 271/295 | 2004-01 | 2026-07 | True |
| India | 291/295 | 2002-01 | 2026-03 | True |
| Germany | 295/295 | 2002-01 | 2026-07 | True |
| France | 295/295 | 2002-01 | 2026-07 | True |
| United Kingdom | 295/295 | 2002-01 | 2026-07 | True |
| Italy | 295/295 | 2002-01 | 2026-07 | True |
| Spain | 295/295 | 2002-01 | 2026-07 | True |
| Japan | 295/295 | 2002-01 | 2026-07 | True |
| Korea, Republic of | 295/295 | 2002-01 | 2026-07 | True |
| Canada | 295/295 | 2002-01 | 2026-07 | True |
| United States | 295/295 | 2002-01 | 2026-07 | True |

JODI gasoline includes aviation gasoline. Total kerosene includes jet fuel; both remain distinct. China demand is source-balance apparent consumption, with January/February source disaggregation and stock-reporting exceptions. Country-specific definitions, supplied organizations, exceptions and break flags are retained. JODI US overlaps EIA and is never added to it. Source missing: 97,916 not-reported entries and 19,824 data-not-applicable entries; no zero filling. Assessment codes include 1, 2, and 3, with source comparability/caution/unassessed meanings.

FHWA: January 2000–August 2026, 320 months each of unadjusted VMT and published seasonally adjusted VMT. Original million vehicle miles, standardized billion vehicle miles. All US roads and streets; traffic-count estimates benchmarked to HPMS and subject to revisions. Activity indicator, not petroleum volume.

BTS: January 2000–August 2026, 320 months each domestic, international and published total, all scheduled/nonscheduled service, reporting US carriers above $20 million annual operating revenue. Original million US gallons, standardized million barrels/day using 42 US gallons/barrel and actual month days. International is carrier scope, not exclusively US territorial consumption. Expenditure is excluded; aggregate/component relationships retained.

## Release and vintage evidence

FHWA archive pilot: January 2025 report, verified workbook PUBLISH_DATE 2025-03-05, 602 recovered observations, 26 revised against latest. Latest FHWA report date is October 2, 2026. These are report-vintage dates, not initial release dates of each observation. BTS report explicitly states database as-of October 10, 2026; its explicit preliminary interval is retained. EIA workbook cover sheets verify current weekly dataset release October 7, 2026 and monthly dataset release September 30, 2026. Those dates belong to current revised datasets, not historic information sets. No exact release times/timezones or comprehensive EIA/JODI/BTS historical observation vintages recovered. Raw retrieved versions and dated snapshots are preserved going forward.

## Validation actually performed

Nine synthetic focused tests passed: source-total title definition, missing/zero semantics, JODI-specific null codes, leap-month/volume conversion and unsupported mass, release non-inference, spacing/zero-growth, complete four-week windows, definition-break comparisons, and duplicate/unit/raw-tamper rejection. Fixtures are separate from live outputs. Live checks covered downloaded source schemas/titles, annual partition completeness, numeric parsing, unique keys, geography/period/frequency, required fields, unit conversion, raw checksums, source missingness, calendar gaps, suspicious/negative values, and product hierarchy/component relationships. Full offline rebuild from cached raw downloads completed; archive rebuild and figure rendering were also verified. No tests of a forecasting model were performed.

## Gaps, source flags and fixes

- EIA weekly XLS omissions: 124 observations recovered from official history HTML, with per-series discrepancy logs and untouched bytes retained. One 1991-05-03 total gap remains outside the January 2000 target; no imputation. Initial monthly subtotal selection was corrected to the exact published full total MTTUPUS2 and guarded by a regression test.
- JODI starts in 2002. Sparse, missing, unassessed and caution-coded values remain in the library. Negative readings were checked directly against raw official CSVs; this confirms parsing, not economic validity. Source values are retained with flags. Source category/rate conversion can cause apparent subset inconsistencies; review issue tables rather than altering reported quantities.
- BTS January 2018 total is 0.5 million gallons above domestic + international. This small published inconsistency is retained and flagged; other monthly totals reconcile within tolerance.
- Known country breaks are flagged; methodology history is not exhaustive. No harmonization of refinery fuel, bunkers, biofuels, direct use or source-specific accounting is asserted. No mass density is invented.
- Current revised values are insufficient for point-in-time research. Broader archive recovery remains future work. No GDP, PMI, industry, weather or mobility extension collected.

## Exact commands

Run from the confirmed workspace after `python -m pip install -r requirements.txt`:

```powershell
python -m src.run eia --refresh
python -m src.run jodi --pilot
python -m src.run jodi --refresh
python -m src.run fhwa --refresh
python -m src.run bts --refresh
python -m src.analysis.archive_pilot
python -m src.analysis.assessment
python -m src.analysis.review_flags
python -m src.analysis.charts
python -m src.analysis.report
```

Reproduce cached downloads entirely offline:

```powershell
python -m src.run all --offline
python -m src.analysis.archive_pilot --offline
python -m src.analysis.assessment
python -m src.analysis.review_flags
python -m src.analysis.charts
python -m src.analysis.report
python -m unittest discover -s tests -v
```

Each source also supports independent `python -m src.run <eia|jodi|fhwa|bts> --offline`. Public collection uses no account or API keys; optional local .env loading is documented. `--refresh` above is for new downloads and was not claimed to be run after every code change.

Recommended next demand extension: expand official archived demand-report vintages and independently verified availability metadata to support point-in-time research. Add independently recorded expectations before interpreting any release change as a surprise. This is future work, not a completed capability.