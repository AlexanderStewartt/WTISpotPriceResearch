# Official source assessment

International continuation: see [dedicated JODI assessment](jodi_source_inventory.md) and [JODI output contract](jodi_data_dictionary.md). EIA and JODI observations remain in separate output directories.

Assessment date: 2026-10-10. Documentation/metadata were inspected and preserved before historical downloads. Download XLS is the chosen, credential-free official transport: it provides a complete history in one small file, with source key and definition in the workbook. No API pagination is involved. API live retrieval is not implemented or verified; no key is needed for the actual collection.

## Weekly core

Each URL is `https://www.eia.gov/dnav/pet/hist_xls/{ID}w.xls`. Metadata is `https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?n=PET&s={ID}&f=W`.

| ID | Product/category | Geography and relationship | Source units |
|---|---|---|---|
| WCESTUS1 | Commercial crude excluding SPR | US; Cushing is included | Thousand barrels |
| W_EPC0_SAX_YCUOK_MBBL | Commercial crude excluding SPR | Cushing OK; component of PADD 2 and US | Thousand barrels |
| WGTSTUS1 | Total motor gasoline, including finished gasoline and blending components | US primary stocks; separate fuel ethanol excluded | Thousand barrels |
| WDISTUS1 | Distillate fuel oil, all sulfur grades | US primary stocks | Thousand barrels |
| WCSSTUS1 | SPR crude oil | US strategic stocks; excluded from commercial crude | Thousand barrels |

Stocks are primary inventories, not consumer inventories or production flows. Commercial crude includes domestic and customs-cleared foreign stocks held at refineries/tank farms, in pipelines and in transit. Product inventories cover the primary reporting system (refineries, bulk terminals, pipelines as applicable). Product stocks exclude the Northeast Heating Oil Reserve, Northeast Regional Refined Petroleum Product Reserve and New York strategic fuel reserve. All levels are end-of-report-period stocks. WPSR explanatory notes specify Friday 7:00 a.m. end of the weekly reporting period; the dataset retains the source date without assigning an observation timezone.

The official XLS and metadata pages show earlier history; actual dates and counts are generated in `coverage.md` and `data/processed/coverage.csv`. All earlier available rows are retained. No missing early Cushing history is manufactured.

## API assessment

[EIA API documentation](https://www.eia.gov/opendata/documentation.php): API v2 uses a free registered key. Candidate weekly route `https://api.eia.gov/v2/petroleum/stoc/wstk/` and data subroute `/data/`, frequency `weekly`, field `value`. Legacy identifiers can be translated using `https://api.eia.gov/v2/seriesid/PET.{ID}.W`. This is assessment only; API metadata/facet translation and live pagination remain unverified. Any later API implementation must use bounded offset/length pagination (JSON maximum 5,000), check reported total and retain every response locally because responses may echo credentials. Current download collection checks workbook source key, title and units, so does not depend on guessed API facets.

## Monthly assessment (not collected)

Monthly metadata inspected with `f=M`: MCESTUS1, MGTSTUS1, MDISTUS1 and MCSSTUS1 exist and are in thousand barrels. These are monthly end-period inventories from the monthly reporting system, not sums of weekly stocks. Candidate M_EPC0_SAX_YCUOK_MBBL returned an EIA Navigator error page: corresponding monthly Cushing series is not verified. Do not generate it from weekly values. Monthly page history coverage is documented in `monthly_assessment.csv`; no monthly observation output is built.

## Methodology and revisions

[WPSR documentation](https://www.eia.gov/petroleum/supply/weekly/pdf/appendixb.pdf) describes sample-based weekly estimates and imputation, rather than a full monthly census. [Stock table notes](https://www.eia.gov/dnav/pet/pet_stoc_wstk_dcu_NUS_W.htm) identify the January 2005 exclusion of lease stocks from crude inventory. The transition is flagged rather than adjusted. Older history needs care around survey changes; the single implemented flag is not an exhaustive chronology. Gasoline component reporting changed over time, but total gasoline is retained; sulfur-grade changes do not justify combining different distillate subseries. Current histories can contain revisions and are not historical information sets.

## Historical release/vintage pilot

[Official archive index](https://www.eia.gov/petroleum/supply/weekly/archive/) links dated pages, with explicit release dates and week ending dates. Three pilot reports: 2025-01-02, 2025-01-08 and 2025-01-15. Page URL pattern: `https://www.eia.gov/petroleum/supply/weekly/archive/2025/2025_01_08/wpsr_2025_01_08.php`. Relative `csv/table4.csv` and `pdf/table4.pdf` provide stock values and units. The parser uses only the first stock observation column and verifies its date against page text. It preserves the CSV and PDF unchanged, but extracts only five stock rows, no supply/demand dataset.

Release precision is date only, proven by page text with a checksummed evidence reference. No times/timezones are recovered or inferred. PDFs verify million-barrel units; exact value parsing uses CSV. Archives currently accessible may have been corrected since publication: recovered archived report values are evidence of the retained report, not proof of unchanged first-release bytes. Snapshots retain retrieval time and unknown original release availability. Archive and latest history stay separate, with comparison output rather than replacement. Expansion of archive recovery is deferred to a dedicated broader vintage pass.
