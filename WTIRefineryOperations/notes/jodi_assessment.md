# JODI-Oil refinery-intake assessment and pilot

Assessment date: 2026-10-10. This is a sampled-year pilot, separate from established U.S. histories. It is not a continuous international history or a global aggregate. Source attribution: International Energy Forum (IEF), Joint Organizations Data Initiative (JODI), accessed via the dated retrieval manifests.

## Official access and codes

- Download directory: https://www.jodidata.org/oil/database/data-downloads.aspx
- Primary annual CSV samples: https://www.jodidata.org/_resources/files/downloads/oil-data/annual-csv/primary/2002.csv ; https://www.jodidata.org/_resources/files/downloads/oil-data/annual-csv/primary/2025.csv ; https://www.jodidata.org/_resources/files/downloads/oil-data/annual-csv/primary/primaryyear2026.csv . All are linked from the official directory, free without an account. REST API requires an account and was not used.
- Code guide: https://www.jodidata.org/_resources/files/downloads/oil-data/jodi-oil-wdb-item-names-ver2017.pdf
- Country metadata: https://www.jodidata.org/_resources/files/downloads/oil-data/jodi-oil-country-note.xlsx
- Definitions: https://www.jodidata.org/oil/support/user-guide/data-available-in-the-jodi-oil-world-database.aspx
- Assessment: https://www.jodidata.org/oil/support/user-guide/assessments.aspx
- Update calendar: https://www.jodidata.org/oil/support/update-calendar.aspx

CSV dimensions: REF_AREA (ISO alpha-2 economy code), TIME_PERIOD (YYYY-MM), ENERGY_PRODUCT, FLOW_BREAKDOWN, UNIT_MEASURE, OBS_VALUE, ASSESSMENT_CODE. Only flow REFINOBS (refinery intake) is extracted. Products: CRUDEOIL, NGL, OTHERCRUDE, TOTCRUDE. CRUDEOIL includes lease condensate and excludes NGL; OTHERCRUDE includes feedstocks, additives/oxygenates and other hydrocarbons; TOTCRUDE is their primary-liquids total. Other flows in untouched bulk files are not extracted.

Units: KBD thousand barrels/day; KBBL thousand barrels/month; KL thousand kilolitres/month; KTONS thousand metric tons/month; CONVBBL published barrels per thousand metric tons conversion factor. CONVBBL is metadata, not a throughput observation. Only published KBD and KBBL are standardized to million barrels/day (KBBL divided by actual month length). Mass and litre units remain native. No universal density or independent mass-to-barrel conversion is applied. Published volume series may themselves use partner/country conversion factors; native mass and published factor are retained for the focus countries.

Assessment codes: 1 reasonable comparability (blue); 2 consult metadata/use with caution (yellow); 3 not assessed (white); 4 under verification. They are assessment categories, not numerical error bars or original-release vintage flags. Observed nonnumeric tokens include N/A, -, ..; x occurs elsewhere in bulk data. Preserve tokens as null/uninterpreted, never silently zero. Exact distinctions between dash, unavailable and unreported markers are not established here; resolving those semantics is required before treating nil-looking tokens as zero.

## Live pilot findings

Raw annual files were downloaded intact. Processed sample: data/processed/jodi_pilot/refinery_intake_sample.csv; coverage by sampled year: coverage_by_sample_year.csv; country notes: focus_country_metadata.csv. Index and checksums support offline rebuild. 13,704 selected rows: 12,216 intake rows plus 1,488 conversion-factor rows, 118 economy codes including missing-only reporters. 6,372 rows have missing/uninterpreted tokens. There are 972 matched published KBD/KBBL comparisons, all within 0.000001 million barrels/day. This verifies unit parsing and month-length arithmetic, not the accuracy of national reporting or mass conversions.

|Focus economies, CRUDEOIL/KBD|2002 numeric months|2025 numeric months|2026 numeric months through July|2025 assessment|
|---|---:|---:|---:|---|
|China|12|12|7|3|
|India|12|12|3|3|
|Japan, South Korea, Canada|12 each|12 each|7 each|1|
|Germany, France, UK, Italy, Spain, Netherlands, Belgium|12 each|12 each|7 each|1|

India April-July 2026 is missing in the retrieved snapshot. Germany's 2026 assessment includes codes 1 and 2. Other economies with twelve numeric 2025 crude-intake months include Australia, Mexico, Norway, Poland, Portugal, Greece, Finland, Sweden, Indonesia, Thailand, Taiwan and Saudi Arabia; completeness alone does not establish comparability. Some other reporters have numeric zero intake, which is not evidence of a material refining sector.

Official advertised history begins January 2002; the sampled current file ends July 2026. The pilot does not verify continuity during 2003-2024. Different economies and products have different coverage and lags. Submission assessment uses a deadline within two months after the reference month; this is a target, not a verified release date. Partner deadlines and website update calendar cannot establish historical per-observation availability. Files are currently revised snapshots; annual filename is a data year, not a publication vintage. Release and availability fields remain unknown. Preserve future dated snapshots; no historical original-release recovery was implemented for JODI.

## Comparability and recommendation

JODI defines intake as actual refinery throughputs rather than deliveries, but country notes override a simple cross-country assumption. China's metadata explicitly says intake is calculated from other supply flows, differs from NBS processing-volume surveys, and January/February totals have been disaggregated since 2015. This is a derived supply-balance series, not an independently observed monthly refinery survey; keep it separate. India is unassessed and has recent missingness. Neither should be silently pooled with assessed OECD series.

EIA crude net inputs and JODI crude intake differ in population, condensate/feedstock treatment, country methods and conversion factors. JODI TOTCRUDE is not EIA atmospheric-distillation gross inputs: it does not establish which processing units received the liquids. There is no JODI operable-capacity denominator in this pilot and no international utilization reconstruction.

Recommended next comparable rollout: monthly CRUDEOIL/REFINOBS/KBD for Japan, South Korea, Canada and DE/FR/GB/IT/ES/NL/BE from 2002 onward, retaining KBBL, native KTONS, country metadata and assessment flags. Confirm continuity and national coverage first. Evaluate Australia/Mexico/Norway next. Keep China as a separately defined derived indicator; defer India rollout until recent reporting gaps and country coverage are reviewed. Never describe any country sum as complete global activity.
