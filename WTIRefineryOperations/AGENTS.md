# Project requirements

Build a standalone refinery-operations data module for the WTIFuturesPricing research project.

Work in the currently opened WTIRefineryOperations folder. First confirm the absolute workspace path and inspect existing files. This project should reside outside OneDrive, preferably at C:\Users\admin\Projects\WTIRefineryOperations.

Do not modify the separate supply or inventory workspaces.

OBJECTIVE

Collect, validate, and document historical refinery operations. Begin with official EIA U.S. national and regional data. Do not build a price model, independently forecast refinery activity, or collect inventories or upstream production.

Prioritize useful coverage and material correctness. Do not spend excessive time investigating minor rounding differences or every unusual observation.

PROJECT SETUP

Create this structure where missing, preserving existing files:

WTIRefineryOperations/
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

Save these requirements in AGENTS.md. Use project-relative paths where possible so the folder remains portable.

INITIAL COLLECTION SCOPE

Collect these measurements for the U.S. national total and all five Petroleum Administration for Defense Districts (PADDs), where available:

1. Crude oil refinery inputs.
2. Gross inputs to atmospheric crude oil distillation units.
3. Published operable refinery utilization rates.
4. Operable atmospheric crude oil distillation capacity.

Target January 2000 onward through the latest available observation. Retain earlier histories when straightforward.

Collect weekly and monthly series separately where available. Do not assume every measurement exists at both frequencies. Preserve actual source frequency and coverage.

Use annual EIA Refinery Capacity Report data as a supplementary structural dataset for capacity changes. Begin with national/PADD totals; individual-refinery collection is not required.

SOURCE ASSESSMENT

First inspect official EIA API documentation, series metadata, Weekly Petroleum Status Report documentation, Petroleum Supply Monthly documentation, and Refinery Capacity Report archives.

Before large downloads, document:
- Exact endpoint or official download URL.
- Source series identifiers.
- Geography and relationship to national totals.
- Frequency and observation-period convention.
- Units and historical coverage.
- Measurement definitions and exclusions.
- Access requirements.
- Release-date and revision information.
- Known methodology changes.

Prefer documented official APIs and machine-readable downloads. Use PDFs only when needed to verify definitions or recover information unavailable in structured files.

Validate a small national-data pilot before expanding to all regions and histories.

DEFINITION REQUIREMENTS

Crude inputs and gross atmospheric distillation inputs are distinct measurements. Do not substitute one for the other.

Verify EIA’s utilization definition and denominator. Published utilization generally uses gross distillation inputs and applicable operable capacity, not simply crude inputs divided by capacity.

Keep:
- Operating versus operable capacity separate.
- Barrels per calendar day versus barrels per stream day separate.
- Actual observations versus estimates, forecasts, and projected capacity separate.
- Weekly, monthly, and annual series separate.

Do not infer physical spare capacity or outage volumes directly from 100% minus utilization.

Preserve reported values outside expected ranges and flag them for definition review rather than automatically clipping or deleting them.

REGIONAL ACCOUNTING

Collect all five PADDs:
- East Coast.
- Midwest.
- Gulf Coast.
- Rocky Mountain.
- West Coast.

Use stable region identifiers and document their boundaries. National totals must not be added to regional components.

Check regional sums against matching national flow/capacity totals where definitions and coverage align. Never sum utilization percentages; any reconstructed national utilization must use appropriate matched inputs and capacity.

CREDENTIALS AND COLLECTION

Use EIA_API_KEY without printing or committing it. Support an optional local .env file and document how it is loaded. Git-ignore .env and provide a placeholder-only .env.example.

Do not ask me to paste credentials into chat. Do not create accounts or purchase access.

Preserve untouched source responses/downloads in data/raw/, with safe retrieval manifests and checksums. API responses may echo credentials: keep raw responses local and ignored, and never expose their contents in terminal output or reports.

Implement timeouts, bounded retries, caching, and pagination where required. Preserve distinct raw versions.

If credentials are unavailable, finish source assessment and collector implementation, clearly identify unverified work, and provide secure setup instructions.

PROCESSED DATA

Create documented long-format tables retaining:
- Source and source series identifier.
- Stable geographic ID, name, and geographic level.
- Measurement identifier and definition.
- Observation period and frequency.
- Original value and units.
- Standardized value and units.
- Observation type.
- Retrieval timestamp.
- Verified report release date/time and timestamp precision, where available.
- Report/vintage identifier, where available.
- Raw-file reference and checksum.
- Missingness and methodology-change flags.

Standardize flow and compatible capacity rates to million barrels/day while preserving capacity basis. Keep utilization in percent and utilization changes in percentage points.

Do not silently interpolate missing data or combine incompatible definitions.

RELEASE TIMING AND VINTAGES

Distinguish observation dates, report release dates, and retrieval timestamps.

A currently revised history does not establish what was reported at each historical prediction date. Keep latest retrieved histories separate from archived report vintages.

Assess official archived reports for recoverable release dates and historical values. Start with a small pilot and expand where practical. Do not let difficult archive recovery block useful collection of core histories.

Do not invent publication dates from filenames, observation periods, retrieval timestamps, or routine schedules. Preserve date-only precision where exact release times are unavailable.

Annual capacity measured as of January 1 may be published months later. Never make that report available to a historical forecasting model before its verified release date.

Where historical availability cannot be established, document the limitation and preserve dated snapshots going forward.

VALIDATION

Automate checks for:
- Required fields and numeric parsing.
- Unique measurement/geography/period/vintage records, as applicable.
- Units and conversions.
- Dates, frequency conventions, and missing observations.
- Pagination completeness.
- Raw-file integrity and provenance.
- Matching national/regional reconciliation.
- Utilization consistency where suitable matched inputs and denominators exist.
- Material discontinuities and definition changes.

Do not apply a later capacity denominator to earlier observations as if it were historically available.

Investigate discrepancies large enough to indicate parsing, unit, definition, or geographic errors. Document minor or unresolved differences without forcing agreement.

Add focused tests for substantive parsing, accounting, and release-timing risks. Keep synthetic fixtures separate from live data.

DERIVED MEASURES

After validating histories, create separate tables for:
- Weekly changes in crude inputs.
- Four-week changes where observation spacing supports them.
- Utilization changes in percentage points.
- Capacity changes within consistent definitions.

Do not compute ordinary weekly changes across missing intervals. Do not label throughput declines as outages without event evidence, or changes as market surprises without independent prior expectations.

Seasonal features can follow later; any forecasting baseline must use only information available before the relevant prediction date.

CHARTS AND DOCUMENTATION

Produce readable charts for:
- National crude inputs and gross inputs.
- National and regional utilization.
- Regional crude inputs, with particular visibility for Midwest and Gulf Coast.
- Capacity changes.

Use clearly labeled units/frequencies and major/minor gridlines.

Maintain README, source inventory, data dictionary, decisions log, coverage tables, and validation summaries. Provide straightforward collection and offline-rebuild commands.

Document an output interface compatible with future supply/inventory integration: stable geography IDs, periods, frequency, measurement definitions, units, availability dates, vintages, and provenance. Do not merge projects yet.

LATER EXTENSIONS

Briefly assess official JODI monthly refinery-intake data for potential international expansion, documenting definitions and likely coverage. Do not implement international collection in this task.

List product output, detailed outages/maintenance, and crack spreads as later extensions. Do not implement them now or build a comprehensive individual-refinery database.

FINISHING REPORT

Report:
- Confirmed workspace and structure created.
- Sources and series actually collected.
- Geographic/date coverage and observation counts.
- Definitions, frequencies, and units.
- Release information and historical vintages actually recovered.
- Checks and tests actually run.
- Important unresolved issues and research limitations.
- Exact collection and offline-rebuild commands.
- Recommended next extension.

Complete live collection where access permits. Clearly distinguish verified live outputs from fixture tests and planned functionality.