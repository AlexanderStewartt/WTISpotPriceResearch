# JODI-Oil source assessment before bulk collection

Verified active workspace: `C:\Users\admin\OneDrive\WTIGlobalInventory`; the suggested Projects copy does not exist. International expansion is authorized by the new user request, superseding the previous stage's no-international-collection restriction. EIA commands and outputs remain separate.

## Official files and access

[Download index](https://www.jodidata.org/oil/database/data-downloads.aspx) links annual machine-readable files for 2002 onward. Use discovered links, not guessed third-party endpoints:

- Primary historical pattern: `https://www.jodidata.org/_resources/files/downloads/oil-data/annual-csv/primary/2025.csv`.
- Current primary: `https://www.jodidata.org/_resources/files/downloads/oil-data/annual-csv/primary/primaryyear2026.csv`.
- Secondary historical pattern: `https://www.jodidata.org/_resources/files/downloads/oil-data/annual-csv/secondary/2025.csv`.
- Current secondary: `https://www.jodidata.org/_resources/files/downloads/oil-data/annual-csv/secondary/secondaryyear2026.csv`.
- [Country notes](https://www.jodidata.org/_resources/files/downloads/oil-data/jodi-oil-country-note.xlsx).
- [Country availability](https://www.jodidata.org/_resources/files/downloads/oil-data/jodi_oil_data_availability_by_country.xlsx?iid=181).
- [Item code guide](https://www.jodidata.org/_resources/files/downloads/oil-data/jodi-oil-wdb-item-names-ver2017.pdf), September 2017 edition.
- [Manual, second edition](https://www.jodidata.org/_resources/files/downloads/manuals/jodi-oil-2nd-manual.pdf), sections 4.6 and 4.9.
- [Participation assessment](https://www.jodidata.org/oil/participants/participation-assessment.aspx), [quality/null definitions](https://www.jodidata.org/oil/support/user-guide/assessments.aspx), [product definitions](https://www.jodidata.org/oil/support/definitions.aspx), [update calendar](https://www.jodidata.org/oil/support/update-calendar.aspx).

Public CSV/XLSX/PDF files require no key or account. The official REST API requires an account and is not used. Annual files contain other flows/products; those complete original bytes must be preserved untouched, but the processed library extracts only selected closing stocks and reported stock changes. No supply/demand outputs are collected or constructed.

The source offers revised annual histories, not first-release vintages. No embedded dataset update date/version was found in the pilot CSV (header plus data only). HTTP Last-Modified is captured at **file** scope as transport metadata, never used as an observation release date. The pilot 2025 primary file's header says 2026-09-22, country notes 2023-11-07, and availability workbook 2026-09-22. These are file modification headers, not verified first-publication dates. The calendar is a planned schedule, not per-observation release evidence. Dataset snapshot IDs are generated from complete retrieval-run manifests; revisions can be assessed between local snapshots going forward.

A full local snapshot is a cohort of separately retrieved annual files. It is not an atomic source publication; per-file retrieval times and exact run membership retain that distinction. Actual latest numeric months must come from coverage tables, not the source's general M-1 availability claim. This retrieval's main window ends July 2026 and India's numeric history ends March 2026.

## Codes, units and definitions

CSV columns verified in the small 2025 pilot: REF_AREA, TIME_PERIOD, ENERGY_PRODUCT, FLOW_BREAKDOWN, UNIT_MEASURE, OBS_VALUE, ASSESSMENT_CODE. REF_AREA uses ISO alpha-2 economy identifiers with source exceptions (Kosovo); country names come from the official notes workbook. No U.S. states are collected. Unknown or aggregate identifiers must remain outside national observations until classified.

Select CRUDEOIL from primary files, GASOLINE and GASDIES from secondary files, with CLOSTLV (month-end stocks). STOCKCH is the separately reported stock change. Crude includes lease condensate and excludes NGL. GASOLINE includes motor **and aviation** gasoline. GASDIES covers automotive and other gas/diesel oil. Do not splice these definitions into EIA weekly series.

The manual's intended stock basis is primary holdings in national territory, including government/stockholding bodies as applicable, regardless of ownership. Foreign-owned oil on a territory belongs to that territory's report, not the owner's country. Common reporting exceptions mean actual government inclusion is not proven by the general definition. Use country-note caveats; never call all rows commercial or SPR-excluding. Positive stock change is a build, negative a draw. Difference of closing levels is a derived check and may differ from reported STOCKCH because of revisions, coverage and statistical discrepancies.

KBBL = thousand barrels, standardized /1000 to million barrels. KL = thousand kilolitres (volume), KTONS = thousand metric tonnes (mass). CONVBBL is a source conversion factor, not a stock quantity. KBD is a flow rate and is inappropriate for closing-stock levels. The canonical country-month stocks use source KBBL; all relevant source-unit records are retained separately for unit assessment. No generic density converts KTONS. Missing KBBL remains unavailable even if unconverted local-unit stocks exist.

Official null distinctions: `-` data not reported; `N/A` not applicable; `x` unit not applicable; `..` conversion factor unavailable. Blank/null tokens, if encountered, are flagged separately, not zeros. Unexpected tokens fail numeric validation. Assessment codes: 1 reasonable comparability, 2 consult metadata/use caution, 3 not assessed, 4 under verification. Numeric rows under codes 2/3/4 are retained with flags, not endorsed as model inputs. Participation timeliness/completeness/sustainability scores apply broadly to submissions, not proof of stock-level completeness.

## Material country notes already inspected

- China: official notes state no closing stocks; stock-change reporting stopped October 2020. Pilot closing-stock rows are unavailable. Do not reconstruct levels from changes or balances.
- India: refinery-only stocks through April 2020; broader PSU depot/terminal coverage from May 2020, still excluding private/joint-venture marketing stocks and one nonreporting private refinery. Old-coverage submissions after the change may be suppressed by JODI. Flag the May 2020 stock break and suppress derived changes across it.
- Netherlands: reporting breaks January 2007 and January 2018; the latter includes more accurate stock data. Flag and suppress changes across these documented breaks.
- UK: stock collection break January 2013; flag and suppress changes across it.
- Germany: latest product stock levels/changes are preliminary estimates and typically finalized later. No old release date can make revised values contemporaneous.
- US: excludes U.S. territories; most recent month can draw on weekly EIA information while older history uses monthly reporting. Preserve solely as a JODI comparison series. General January 2014 reporting-method change is retained as a caveat, without asserting a stock-specific discontinuity.

Country-note records with original sheet/row provenance will be exported for all economies. Coverage and missingness will be measured from actual stock rows after pilot validation, not inferred from economy participation. No regional or global sum is planned. Target 2000 onward, but official linked files start 2002; January 2000 through December 2001 will not be fabricated.

## Material all-country review after collection

The country-note pass identified additional stock/reporting breaks for Australia, Austria, Finland, Hungary, Ireland, Slovenia, Sweden and Ukraine. Exact country/product/month events are exported in `methodology_events.csv`. When a note says some/many products without naming them, the flag states potential/product scope unspecified and the bridge is conservatively suppressed; no false claim of an exact product-specific break is made. Other-product-only changes for Poland and Switzerland are not applied to the three collected products.

Austria's crude figures include NGL from January 2016; the affected product definition is overridden explicitly rather than falsely claiming international crude comparability. Hungary's stocks exclude pipelines and service stations from January 2004. Finland's military-to-government reclassification is evidence of government-stock classification for product reporting, but does not establish the precise per-product scope. Russia's unexplained-reserves exclusion has no effective date in the notes, so no date is invented.

Serbia RS appears in newer annual files but is omitted from the older name workbook. The supplemented name follows JODI's ISO alpha-2 convention; official UN M49 corroborates Serbia's country/name status. The downloaded UN metadata is provenance only, not an alternative petroleum source.
