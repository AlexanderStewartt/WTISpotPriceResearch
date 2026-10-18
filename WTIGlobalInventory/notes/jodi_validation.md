# JODI live coverage and validation

Verified live outputs: 103,968 country-month-product stock rows, including 68,335 numeric values and 35,633 explicit source-missing values.
Window: 2002-01 to 2026-07; 50 linked annual files, 22,526,400 original rows scanned. No January 2000–December 2001 observations are supplied by the linked files.

| Product | Economies with numeric values | Numeric country-months |
|---|---:|---:|
| CRUDEOIL | 95 | 21,976 |
| GASDIES | 101 | 23,234 |
| GASOLINE | 100 | 23,125 |

## Priority crude coverage

| Economy | First numeric month | Last numeric month | Numeric months | Missing source rows | Interior gaps |
|---|---|---|---:|---:|---:|
| China (CN) | unavailable | unavailable | 0 | 295 | 0 |
| India (IN) | 2011-03 | 2026-03 | 181 | 114 | 0 |
| Japan (JP) | 2002-01 | 2026-07 | 295 | 0 | 0 |
| Korea (KR) | 2002-01 | 2026-07 | 295 | 0 | 0 |
| Germany (DE) | 2002-01 | 2026-07 | 295 | 0 | 0 |
| France (FR) | 2002-01 | 2026-07 | 295 | 0 | 0 |
| Italy (IT) | 2002-01 | 2026-07 | 295 | 0 | 0 |
| Spain (ES) | 2002-01 | 2026-07 | 295 | 0 | 0 |
| Netherlands (NL) | 2002-01 | 2026-07 | 295 | 0 | 0 |
| United Kingdom (GB) | 2002-01 | 2026-07 | 295 | 0 | 0 |
| Canada (CA) | 2002-01 | 2026-07 | 295 | 0 | 0 |
| United States of America (US) | 2002-01 | 2026-07 | 295 | 0 | 0 |

Gasoline and gas/diesel histories share these numeric coverage dates/counts for the priority economies in this retrieved snapshot. Product definitions and quantities remain separate. The US rows are JODI comparison observations, not additional EIA inventory.

## Material checks and limits

No hard parser/provenance/conversion/uniqueness errors. 63 retrieval-manifest files verified. 462 country-product months have no source row inside the common dataset window; these are distinguished from 35,633 explicit source-missing rows.
8 negative closing levels are source anomalies retained with explicit flags; derived changes touching them are unavailable. 0 material KL/KBBL volume-conversion discrepancy flags. Source quality codes are retained even on numeric rows.
1223 adjacent-month derived/reported STOCKCH differences exceed 1 million barrels and require source review; values are not repaired or spliced. Large moves and zero values are retained with review flags.

India is refinery-only before May 2020 and broader, still incomplete, PSU coverage afterward; changes crossing May 2020 are suppressed. Source-note stock/reporting breaks for other countries are listed in methodology_events.csv, including Netherlands and UK, with conservative potential-break flags where product scope is unspecified. Austria crude includes NGL from January 2016 and is explicitly given a different product definition. Hungary excludes pipelines/service-station holdings from January 2004. China has no numeric closing levels. Russia has an undated warning about excluding unexplained reserves, retained without inventing an effective date.

Focused review of the largest derived/reported discrepancy found Russia crude in December 2005 and several unassessed South African product observations. These raw values are source-reported but suspect for analytical use; no arbitrary correction is made. Priority India/Italy large changes agree with reported STOCKCH at source precision. Eight negative levels appear in Belize, Ecuador, Malta and Venezuela; they are never interpreted as normal physical inventories.

Zero original observation-release dates, exact release times, embedded dataset versions or first-release vintages were recovered. HTTP Last-Modified is retained only at source-file scope, not a public observation release. Local snapshots provide future retrieval-vintage evidence. The older country-note workbook has a Serbia name omission, resolved explicitly using the documented ISO alpha-2 convention and official UN country-name evidence.

See coverage.csv, priority_coverage.csv, country_notes.csv, quality_flags.csv, annual_file_audit.csv and validation_summary.json under data/processed/international. Collection does not designate model inputs; no regional/global inventory sum is produced.
