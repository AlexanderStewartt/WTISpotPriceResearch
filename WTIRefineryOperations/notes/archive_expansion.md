# Official refinery report-vintage expansion

The follow-up collection preserves the original core histories and the original 96-row archive pilot. New outputs are under data/processed/vintages/, with source-specific untouched raw files under data/raw/eia_wpsr/ and data/raw/eia_psm/. All six geographies and four requested measurements are extracted. No inventory or product-output observations are extracted.

## Recovered coverage

|Report|Reports|Release dates|Current observation coverage|Rows|
|---|---:|---|---|---:|
|WPSR|790|2011-08-03 through 2026-09-30|2011-07-29 through 2026-09-25|75,840|
|PSM|231|2006-04-26 through 2025-06-30|2006-02 through 2025-04, 231 consecutive months|5,544|

Total 81,384 observations, 80,934 numeric and 450 source missing values. WPSR includes current, previous-week, year-ago and two-year-ago levels; its earliest comparative period is 2009-07-31. The comparative observations are available only in the later report vintage. Difference, percent-change and four-week-average columns are excluded. PSM values are current reporting-month levels, not annual or year-to-date amounts.

All release dates are date-only, explicitly verified from report-page Release Date/Released text. No clock time or timezone has been recovered; routine schedules are never applied. Raw release-page evidence, quote, SHA and retrieval time are retained. Source URL markers are used only to filter candidates and flag conflicts, never to fill availability. The demonstration for a prediction date of 2025-02-01 admits 930 reports / 73,008 observations, latest release 2025-01-31; no release-day data are admitted.

## Sources and parsing evidence

Official indexes: https://www.eia.gov/petroleum/supply/weekly/archive/ and https://www.eia.gov/petroleum/supply/monthly/archive/ . Exact successful page/table URLs are in releases.csv and report_index.json. The main weekly index lists reports from August 2011 onward. The monthly index lists 2000 onward candidates but older pages often omit an actual release date.

WPSR Table 2 CSV blocks are matched by measurement label and checked against all five PADD labels. Only explicitly dated level columns are selected. Old comparative no-data glyphs are preserved as missing, consistent with the unavailable early regional capacity/utilization coverage.

PSM input-table numbers change (including tables 29/30); table title identifies refiner-only input rather than blender input. Old CSV headers include title/month/units and multirow district labels; modern CSVs can omit month and unit title. For missing observation months, the archived input-table PDF heading supplies explicit period evidence. The selected national/PADD totals exclude refining subdistrict columns. Monthly crude is thousand barrels/month, divided by actual month length; atmospheric gross inputs and operable calendar-day capacity are daily rates; utilization is percent. Modern monthly title/units and utilization footnote were verified in the January 2025 table PDF; provenance is in notes/archive_table_evidence.json. No later annual capacity denominator is substituted.

## Validation, gaps and limitations

Pilot: nine consecutive weekly releases in January-February 2025 and three consecutive monthly releases January-March 2025 passed extraction and accounting before expansion. The complete recovery passes structural uniqueness, provenance, date-order, numeric conversion, missingness and unit checks. 10,128 complete five-PADD/national comparisons have no material differences. There are 20,121 matched utilization comparisons; ten exceed a conservative 0.25 percentage-point diagnostic threshold. These ten occur in 2022 monthly reports whose displayed utilization is rounded to whole percentages. Archived February/April 2022 PDFs corroborate the CSV's gross, capacity and integer utilization values. Nine of those ten fit the nearest-rounding sensitivity envelope; the US February 2022 residual of +0.545789 pp remains unresolved. Seven additional small residuals fail a strict rounding envelope but are below 0.08 pp and were not individually investigated. None is forced into agreement. See vintages/utilization_consistency.csv for displayed precision and sensitivity results.

Recovery gaps: three weekly pages are excluded: 2017-02-23 (page explicitly says March 1), 2026-06-24 (page release precedes table observation), 2026-10-07 (stale September release header versus October table observation). Archive-index labels suggest alternatives, but they have not been integrated as corroborated release evidence. Seventy-five PSM candidate pages from January 2000 through March 2006 lack explicit actual release dates; values are not assigned guessed dates. HTTP-200 error pages encountered during collection were retained and retried; recovered valid versions have separate immutable provenance.

Thus the 2000 target is not fully recovered. Earlier weekly report routes and pre-2006 monthly publication evidence need separate research. Monthly archive CSV recovery ends at the June 2025 report; the current PSM page says PDF/CSV files were discontinued. Archived original annual capacity values have not been added. Previously verified annual report release metadata remains separate.

An official archive retrieved today is evidence of that archived file's present contents. It is not proof that EIA never replaced/corrected the historical file. Table hashes and distinct snapshot IDs preserve versions recovered now and going forward. Latest revised history rows never receive these release dates. See vintage_interface.md for future inventory coordination and the conservative availability contract.

Focused tests use synthetic inputs; live validation operates on the recovered files. Network-disabled rebuild reproducibility and raw integrity results are recorded in followup_verification.json. No price model, market-surprise measure or forecasting baseline is built.
