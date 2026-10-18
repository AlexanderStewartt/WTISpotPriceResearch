# Official source inventory

Public downloads require no credentials. All URLs below are source-owned; no accounts or third-party APIs are used. Exact resolved annual/report URLs, bytes, retrieval UTC, HTTP headers, and SHA-256 are in adjacent `*.manifest.json` files. HTTP Last-Modified is not an observation release date. No download pagination is required for these full history/annual files. Transport uses three attempts, 15-second connect/90-second read timeouts, and checksum-verified local caching. `--refresh` creates another raw version; it never overwrites prior bytes.

## EIA

- [History table](https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?n=PET&s=WRPUPUS2&f=W); query `n=PET`, `s=<series>`, `f=W` or `M`.
- XLS template: `https://www.eia.gov/dnav/pet/hist_xls/{series}{w|m}.xls`, sheet `Data 1`, header row 3. Each history is a full file, not a paginated API. No EIA API key required.

| Measurement | Weekly | Monthly | Original units |
|---|---|---|---|
| Published total products supplied (monthly includes direct crude use) | WRPUPUS2 | MTTUPUS2 | thousand barrels/day |
| Finished motor gasoline products supplied | WGFUPUS2 | MGFUPUS2 | same |
| Distillate fuel oil products supplied | WDIUPUS2 | MDIUPUS2 | same |
| Kerosene-type jet fuel products supplied | WKJUPUS2 | MKJUPUS2 | same |

National US geography. Weekly periods are Friday week-ending dates; monthly periods are calendar months. No seasonal adjustment. Divide rates by 1,000 for million barrels/day. The monthly total's exact title is **U.S. Product Supplied of Crude Oil and Petroleum Products** (MTTUPUS2); it includes direct crude use. MTPUPUS2 is **Finished Petroleum Products** and is excluded from the core total. Source titles and frequency-specific definitions are retained; the two totals are not declared identical or spliced. Products supplied measures disappearance from primary supply and includes nonfuel uses; it is derived from supply/disposition accounting, with production, imports, exports, stocks, and refinery movements contributing. It is not independent evidence from other accounting modules or a direct end-user consumption survey. Published total is retained unchanged, never summed with its components. Monthly estimates are independently compiled rather than a weekly splice.

Material live check: 124 weekly spreadsheet omissions were recovered from official HTML histories. Collector retains both forms and writes per-series comparisons. One total-series gap, 1991-05-03, remains absent in HTML; it predates the target interval. No interpolation. Exact coverage/counts are in `eia_coverage.csv`.

[Weekly notes](https://www.eia.gov/dnav/pet/pet_sum_sndw_a_epooxe_yir_mbblpd_w.htm) describe ethanol/blending-component adjustments for national finished motor gasoline, a June 4, 2010 change in allocation, and the June 2023 gasoline-export classification change. [Monthly methodology](https://www.eia.gov/petroleum/supply/annual/volume2/pdf/psmnotes.pdf) describes the January 2021 inclusion of formerly adjusted biodiesel/other biofuel quantities in products supplied. Flags mark known changes conservatively; they are not a comprehensive census of historical methodology breaks. Weekly totals also inherit component definition changes. Review before long-window comparisons.

EIA display legend: `-` no data reported, `--` not applicable, `NA` unavailable, `W` withheld. Numeric negative products supplied is retained and flagged for review. Typical releases are weekly WPSR and monthly PSM, but schedules are not used to assign historical timestamps. Explicit workbook cover-sheet release dates are retained as **current dataset release** metadata, not initial releases of each historical observation. History downloads are revised current histories. Historical observation release dates/times and information sets have not been recovered. [WPSR](https://www.eia.gov/petroleum/supply/weekly/) and [PSM](https://www.eia.gov/petroleum/supply/monthly/) provide report/archive entry points; expanded EIA vintage recovery is deferred.

## JODI-Oil

[Download index](https://www.jodidata.org/oil/database/data-downloads.aspx) publishes annual CSV partitions from 2002 onward. Use **secondary** products table, `FLOW_BREAKDOWN=TOTDEMO`; the primary table is not a substitute. Standard annual template is `https://www.jodidata.org/_resources/files/downloads/oil-data/annual-csv/secondary/{year}.csv`; current-year filename is `secondaryyear2026.csv`, discovered from the index. Pilot: 2025, CN/IN/US/JP/DE/CA, 720 KBD/KTONS rows; 696 numeric. Bulk: all annual links/all economies, with annual schema, year, duplicate-key and row-count checks. Availability begins in January 2002, so 2000–2001 is unavailable here.

| Product code | Retained definition |
|---|---|
| TOTPRODS | Total oil products demand, including direct crude/NGL/other use under JODI definition |
| GASOLINE | Motor **and aviation** gasoline |
| GASDIES | Gas/diesel oil, automotive and other uses |
| JETKERO | Kerosene-type jet fuel |
| KEROSENE | Total kerosenes, including jet; retained separately |

No crude imports, refinery intake, or independently constructed totals enter processed demand. JETKERO is a subset of KEROSENE: never add them. These products are components of TOTPRODS: never add them to total. US JODI is a separate comparison source, not incremental consumption alongside EIA.

Metadata: [item codes](https://www.jodidata.org/_resources/files/downloads/oil-data/jodi-oil-wdb-item-names-ver2017.pdf), [country notes workbook](https://www.jodidata.org/_resources/files/downloads/oil-data/jodi-oil-country-note.xlsx), [manual](https://www.jodidata.org/_resources/files/downloads/manuals/jodi-oil-2nd-manual.pdf), [definitions](https://www.jodidata.org/oil/support/definitions.aspx), [participation assessment](https://www.jodidata.org/oil/participants/participation-assessment.aspx). All are preserved locally. Country notes are extracted without modifying text to `jodi_country_notes.csv`, retaining supplying organization and provenance. Geographic codes follow ISO alpha-2 with source exceptions retained.

Demand includes deliveries/sales for inland uses, refinery fuel, and international marine/aviation bunkers under the manual; total additionally includes direct crude/NGL/other use. Biofuels are included where reported, including direct pure biogasoline use. Country practices differ. China demand is supply-balance-derived apparent consumption; since 2015 January/February are disaggregated from combined reporting by the source; stock-change reporting stopped in October 2020; earlier stock-change recalculation affects demand from January 2004. Country notes must accompany research use. Other countries' published TOTDEMO values are labeled reported demand, which does not assert a direct end-user survey or exclude source estimation/accounting.

Units in raw: KBD (thousand barrels/day), KBBL (thousand barrels/month), KL (**thousand** kilolitres/month), KTONS (thousand metric tons/month), CONVBBL (source conversion factor). Processed library retains KBD and KTONS separately; KBD /1,000 becomes million barrels/day; mass is never converted using universal density. Other volume representations remain available in raw. Quality assessment: 1 reasonable comparability; 2 consult metadata/use caution; 3 not assessed; 4 under verification. Quality code is not missingness. The [official null distinction](https://www.jodidata.org/oil/support/user-guide/assessments.aspx) verifies `N/A` = data not applicable, `x` = unit not applicable, `..` = conversion factor unavailable, `-` = data not reported. The source-specific decoder preserves all tokens; no token is zero. Confidential codes are retained if encountered; unknown tokens fail parsing.

Annual files are current revised partitions, **not** original annual release vintages. JODI monthly updates may revise prior periods. Release dates/times are not assigned from annual filenames or periods. Assessment page availability is preserved, but historical participation assessments/vintages are not reconstructed. Sparse histories remain in library. Candidate screen requires at least 120 valid observations and 95% expected-calendar completeness within the first-to-last valid span; full-source-history completeness remains a separate field. This is not a comparability endorsement or influence ranking. No covered-country aggregate or global total is produced.

## FHWA

[Traffic Volume Trends index](https://www.fhwa.dot.gov/policyinformation/travel_monitoring/tvt.cfm) links official monthly Excel report vintages. Latest resolved workbook includes `SAVMT`, columns OBS_DATE, VMT, VMT_D11: January 2000 onward, million vehicle miles; scale by 1,000 to billion vehicle miles. VMT is unadjusted; VMT_D11 is published seasonal adjustment, never mixed. US all roads and streets. No fuel-volume inference.

Estimates use state traffic counters (about 5,000 continuous sites), annually benchmarked to HPMS and continually revised. [FAQ](https://www.fhwa.dot.gov/policyinformation/travel_monitoring/faq.cfm) and report explanations should accompany use. `Data.PUBLISH_DATE` provides a **report-vintage** date, not each observation's first release. No exact time/timezone assigned. January 2025 archive recovery pilot compares report-contained histories with latest; archived workbook history is distinct from latest table. Historical 1970/1992/2002 archive workbooks exist but are not necessary for the 2000 target covered by SAVMT.

## BTS

[Official Airline Fuel Cost and Consumption report](https://www.transtats.bts.gov/fuel.asp) supports a public POST form at `https://www.transtats.bts.gov/fuel.asp?20=E`. Collector reads the all-carrier option directly from official form and submits `Service=Nyy` (All Service). This is the official published report interface, not an undocumented third-party API. Domestic/international/total monthly quantity columns are millions of US gallons; fuel expenditure and price columns are excluded. Annual totals/YTD/change rows are not monthly observations. Component discrepancies above 0.21 million gallons are flagged, allowing independent one-decimal rounding; material discrepancies fail collection.

F41 Schedule P12A: reporting US carriers above $20 million annual operating revenue; all scheduled and nonscheduled service. This is carrier reporting scope rather than a territorial national consumption measure. International consumption is not exclusively within US territory. Reporting carrier scope can change over time. Quantity is gallons consumed as reported in this accounting schedule, not EIA products supplied. Report caveat: individual carrier quantities may subtract fuel paid for by another party; quarterly P5.1/P5.2 account Z9210 may better measure physical consumption. Preserve this comparability limitation even for aggregate research.

The full report has histories since January 2000. Collector uses explicit report `as of` date as database update, with date precision, never release time. Explicit preliminary intervals are parsed; unknown status is left blank. Revised full histories cannot recreate old releases. Historical 1977–1999 summary has a different scope and is not spliced. [AFF P12A carrier-group dataset](https://data.transportation.gov/d/33xp-y9fx) was assessed but is annual and therefore not used for monthly histories.

January 2018 domestic + international is 0.5 million gallons below published total, above simple rounding tolerance. Preserve and flag this small source inconsistency. Deviations above 1% or 1 million gallons (whichever greater) fail collection.

1 petroleum barrel = 42 US gallons; rate = million gallons /42 /actual days in calendar month. This is a volume conversion, not a mass-density assumption. No published forecasts are collected anywhere in this module.
