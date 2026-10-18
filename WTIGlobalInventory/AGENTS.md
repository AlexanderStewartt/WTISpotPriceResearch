Build a standalone inventory-data module for the WTIFuturesPricing research project.

Work in the currently opened WTIGlobalInventory folder. First confirm the absolute workspace path and inspect existing files. Do not modify the separate WTIGlobalSupply workspace.

OBJECTIVE

Collect, validate, and document historical petroleum inventory data. Do not build a price model, forecast inventories, or collect supply/demand datasets in this stage.

Proceed autonomously using official free sources. Prioritize useful coverage and material data-quality issues rather than exhaustive investigation of minor discrepancies.

PROJECT SETUP

Create the following structure where missing, preserving existing files:

WTIGlobalInventory/
  AGENTS.md
  README.md
  requirements.txt
  .gitignore
  .env.example
  config/
    sources.yaml
  data/
    raw/
    processed/
  src/
    collectors/
    cleaning/
    analysis/
  notes/
    source_inventory.md
    data_dictionary.md
    decisions.md
  charts/
  logs/

Save these project requirements in AGENTS.md. Keep dependencies minimal and provide straightforward collection and offline-rebuild commands.

INITIAL DATA SCOPE

Use official EIA sources. Begin with these five weekly U.S. inventory histories:

1. U.S. commercial crude oil stocks, excluding the Strategic Petroleum Reserve.
2. Cushing, Oklahoma crude oil stocks.
3. U.S. total motor gasoline stocks.
4. U.S. distillate fuel oil stocks.
5. U.S. Strategic Petroleum Reserve crude oil stocks.

Verify each source’s exact definition, exclusions, geography, units, and series identifier before collection.

Target January 2000 onward, retaining earlier history when straightforward. If a series begins later, document its actual coverage without manufacturing earlier observations.

Assess corresponding monthly series, but keep weekly and monthly observations separate. Validate the first collector before expanding to the remaining series.

SOURCE ASSESSMENT

First inspect official EIA API documentation, available series metadata, and Weekly Petroleum Status Report documentation.

Before large downloads, document in notes/source_inventory.md:
- Exact API endpoint or official download URL.
- Source series identifier.
- Product and inventory definition.
- Geographic coverage and relationship to broader totals.
- Frequency and measurement-date convention.
- Units and historical coverage.
- Access requirements.
- Known methodology changes and revisions.
- Availability of historical reports and release-date evidence.

Use documented official APIs where practical. Official downloadable files are acceptable when better suited to historical archives.

CREDENTIALS

Use EIA_API_KEY without printing or committing it. Support an optional local .env file, document how it is loaded, and git-ignore it. Provide .env.example containing only the variable name and a placeholder.

Do not ask me to paste credentials into chat. Do not purchase data or create accounts. If credentials are unavailable, complete the assessment and implementation, clearly identify what remains unverified, and provide secure local setup instructions.

SOURCE PRESERVATION AND COLLECTION

Preserve untouched response bytes and downloaded files in data/raw/, with safe retrieval manifests and checksums.

Use timeouts, bounded retries, caching, and pagination where required. Preserve distinct retrieved versions rather than overwriting raw source files.

API responses may echo credentials. Keep raw responses local and ignored; never expose them in logs, reports, or terminal output.

DATA STRUCTURE

Create a documented long-format inventory dataset retaining:
- Source and series identifier.
- Stable geographic identifier and geographic name.
- Product definition.
- Inventory category, including commercial versus strategic.
- Observation date or period.
- Frequency.
- Original value and units.
- Standardized inventory level in million barrels.
- Retrieval timestamp.
- Explicitly supported release date/time and timestamp precision.
- Source report/vintage identifier where available.
- Raw-file reference and checksum.
- Missingness and methodology-change flags.

Inventory levels are stocks measured in barrels, not production flows in barrels/day.

Do not sum weekly inventory levels to produce monthly inventories. Do not silently merge weekly and monthly series or assume that their measurement methods match.

AVOID DOUBLE-COUNTING

Cushing is a geographic component, not additional inventory to add to the U.S. national total.

Keep commercial crude and SPR stocks separate. Preserve total/component relationships and product distinctions. Do not add national totals to regional components or product totals to their subcomponents.

RELEASE DATES AND HISTORICAL VINTAGES

Build historical information availability into the design from the beginning.

Distinguish:
- When stocks were measured.
- When a particular report became public.
- What value that report contained.
- When our collector retrieved it.

A current revised value with an old release date does not reconstruct what was known historically.

Assess official archived reports for recoverable release dates and reported values. Begin with a small archive pilot, then expand where practical.

Keep latest retrieved histories and archived report vintages clearly separated. Link them through series identifiers and observation periods rather than overwriting values.

Do not invent release dates from observation dates, filenames, retrieval timestamps, or the usual release schedule. Record exact release times/timezones only when verified. If only a date is known, retain date precision.

Where historical vintages are unavailable, document the limitation and implement dated snapshots going forward. Do not let incomplete archive recovery block useful historical stock collection.

VALIDATION

Use automated checks for:
- Required fields and numeric parsing.
- Unique source-series-period-vintage records, as applicable.
- Units and conversion accuracy.
- Date ranges and expected observation frequency.
- Missing observations and source missing values.
- Pagination completeness.
- Raw-file integrity and provenance.
- Impossible or suspicious inventory levels.
- Material discontinuities and methodology changes.

Do not assume every weekly interval is exactly seven days without checking source conventions. Flag unusual changes for review rather than automatically deleting them.

Investigate issues that could affect units, definitions, double-counting, or model timing. Summarize minor uncertainties instead of manually inspecting every row.

DERIVED MEASURES

After verifying stock histories, create separate derived tables for:
- Consecutive reported inventory changes.
- Four-week changes where observation spacing supports them.

Document sign conventions: positive means a build; negative means a draw. Do not compute changes across missing intervals as though they were ordinary weekly changes.

Seasonal baselines can be a later extension. Do not label inventory changes “surprises”; surprises require an independently recorded expectation available before the release.

CHARTS AND DOCUMENTATION

Create readable stock-level and inventory-change charts with major and minor gridlines. Clearly label products, geography, units, and frequency.

Maintain README.md, source inventory, data dictionary, decisions log, coverage tables, and validation summaries.

Document an output interface suitable for later integration with WTIGlobalSupply: stable geography IDs, observation periods, frequency, definitions, units, release availability, vintage IDs, and source provenance. Do not merge the two projects yet.

INTERNATIONAL NEXT STAGE

After completing and validating the U.S. core, briefly assess the official JODI monthly closing-stock database for future international expansion.

Document candidate countries, definitions, coverage, missingness, and access limitations. Do not implement international collection in this task. Never describe a partial country panel as complete global inventories.

FINISHING REPORT

Report:
- Confirmed workspace and created structure.
- Sources and series actually collected.
- Coverage, observation counts, units, and definitions.
- Release dates and historical vintages actually recovered.
- Checks and tests actually run.
- Important unresolved gaps and limitations.
- Exact collection and offline-rebuild commands.
- Recommended next international source.

Complete the useful first-stage implementation and live collection where access permits. Clearly distinguish verified live results from fixture tests or planned functionality.

## Authorized continuation: official JODI international inventories

The new user request supersedes the initial stage's prohibition on implementing international collection. Verify the active project location before writing; do not edit other modules or an outdated copy. Keep verified EIA weekly histories, commands and outputs intact.

Collect monthly country/economy crude oil closing stocks from official JODI-Oil bulk files after a validated small pilot, then all available countries efficiently. Assess China, India, Japan, South Korea, Germany, France, Italy, Spain, Netherlands, UK and Canada explicitly. Collect motor/aviation gasoline and gas/diesel closing stocks separately. Preserve JODI US monthly rows for comparison, never add them to EIA inventories.

Preserve untouched downloads and manifests in data/raw/jodi; country-month observations, source quality/missingness, coverage and derived changes in data/processed/international. Use dedicated JODI collectors/cleaners and separate collection/rebuild commands. Target 2000 onward but preserve actual source starts, gaps and earlier data where available. No manufactured observations, price models or forecasts.

Verify official URLs, product/flow codes, units, null/quality codes, country metadata, update/version evidence and revision limitations before bulk collection. Primary closing stocks may include government holdings; never classify them as commercial or SPR-excluding without source support. National-territory holdings differ from ownership and stockholding obligations. Keep products, components, totals, source overlaps and any aggregates distinct. No partial-country sum may be labeled global inventories.

Long-format outputs retain source/economy identifiers and names, observation month, product and stock definitions, scope caveats, original value/units, supported standardized million-barrel values, quality/status flags, retrieval timestamp, verified release/update evidence and its scope, local dataset snapshot/vintage identifiers, raw provenance/checksums and missingness/methodology flags. Current revised histories are not first-release vintages. Credentials/account creation/purchases and undocumented third-party APIs are outside scope. The supplied continuation ended at the word “Dataset”; any further requirements will be incorporated if provided.
