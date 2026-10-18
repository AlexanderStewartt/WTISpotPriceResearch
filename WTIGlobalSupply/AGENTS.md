# WTIGlobalSupply project instructions

Build a standalone global-supply data module for WTI pricing research in this workspace. Stage one collects historical production only. Do not build a price model or independently forecast production.

First confirm the workspace path and inspect existing files. Maintain this structure: AGENTS.md, README.md, requirements.txt, .gitignore, .env.example; config/{sources,countries}.yaml; data/{raw,processed}/; src/{collectors,cleaning,analysis}/; charts/; notes/{decisions,data_dictionary,source_inventory}.md; logs/.

Inspect official EIA API documentation and international/U.S. production datasets first. Use EIA as the primary U.S. and comparable international historical source. Begin with U.S. and Canada, targeting the longest consistent monthly histories, preferably 2000 onward. Verify these before expanding country coverage. Assess major OPEC+ and other producers afterward. Check Statistics Canada and Canada Energy Regulator for Canadian detail and official OPEC publications for production, targets and policy decisions.

Before large downloads document exact endpoint/download URL, series ID, countries, coverage, frequency, units, product definition, observation type, publication dates and revisions in notes/source_inventory.md. Prefer documented official APIs and free downloads; do not purchase data or create accounts. Prefer one comparable international source rather than unnecessary country-source mixing.

Preserve untouched response bytes in data/raw/. Use one collector per source with timeouts, pagination where supported, bounded retries and caching. Record observation period, publication date where supplied, retrieval timestamp, units, definitions and source identifiers. Never invent publication dates; source update/release dates are not automatically original observation publication dates. Preserve vintages and provenance.

Keep crude-only, crude-plus-condensate and total-liquids separate. Keep estimates, forecasts and policy targets separate. Never treat exports or OPEC targets as actual production. Standardize comparable observations into a documented long-format dataset. Flag missing data and definition changes; never silently interpolate or splice incompatible series.

Use environment variables for API keys; git-ignore .env and never print secrets. If credentials are unavailable, finish assessment and collector implementation, document validation limits and precise setup steps. Source responses can echo credentials: keep such untouched responses local and ignored, and never expose them in logs or terminal output.

Run and verify each collector before expanding to another source. Save readable charts with major/minor gridlines. Maintain README.md, data dictionary and decisions log for continuation. Report completed coverage, gaps and the next source. Proceed autonomously within official free sources; ask only for credentials, paid access or a material choice between incompatible definitions.

## Global historical production stage

Use official EIA International Energy Statistics API and EIA_API_KEY from the environment. Target monthly crude oil including lease condensate from January 2000 through latest available; verify metadata, units and monthly coverage before bulk collection. Collect all available countries efficiently, not only the priority list. Priorities: U.S., Canada, Saudi Arabia, Russia, Iraq, UAE, Kuwait, Iran, Brazil, Guyana, Norway, Kazakhstan, Mexico, China, Nigeria, Libya, Algeria, Angola, Venezuela, Oman. This list is a collection priority, not an influence ranking.

Canonical country-month panel must use one EIA series per country/period/definition, in million barrels/day, retaining original values/units, stable geography IDs, period, definition, source ID, retrieval timestamp, and explicitly supplied publication dates (otherwise blank). Preserve existing U.S./Canada sources for comparison but never add them again. Assign extraction to country, not company HQ; no company-level production. Separate world/regional/OPEC totals and provincial/state components from countries. No total-liquids substitution, forecasts, targets, demand, inventories or models. Preserve missing data without interpolation.

Validate fields, numeric parsing, duplicates, units, dates, monthly gaps, pagination completeness and unusual changes automatically. Flag unusual changes for investigation, do not delete them. Compare aligned country sum with matching world total; disclose missing coverage and never label incomplete sums global production. Deliver rerunnable collector/cleaner, coverage table, major-producer/change/aggregate charts with major/minor grids, and updated documentation. Avoid national-source research unless EIA materially lacks a priority country. If key is missing, finish implementation/testing and precise setup instructions; never fabricate live outputs.


## Authorized subsequent stage: published supply expectations

The following user instructions authorize a separate agency-forecast archive module; prior no-forecast restrictions continue to apply to the canonical realized-production panel.

Continue in C:\Users\admin\OneDrive\WTIGlobalSupply after completing the current supply-data quality review.

Next objective: collect historical published supply forecasts and reconstruct when supply information became available. Collect forecasts made by official agencies; do not build our own forecasting or WTI pricing model.

Read AGENTS.md and the existing documentation first. Preserve the existing production pipeline, raw responses, and processed production datasets.

PRIORITIZE USEFUL WORK

Focus on issues that materially affect research: definitions, units, double-counting, publication timing, revisions, and future-information leakage.

Use automated summaries and targeted investigation. Do not manually investigate every missing observation, minor rounding discrepancy, or unusual production change. Document low-impact uncertainties and move on.

ORGANIZATION

Keep this work in the same workspace, but separate it clearly from realized-production data.

Prefer:
- data/raw/steo/ — untouched archived EIA STEO reports, data files, and retrieval manifests.
- data/processed/supply_expectations/ — published forecasts, historical reported estimates, release metadata, and derived forecast revisions.
- notes/supply_expectations/ — source assessment, data dictionary, implementation decisions, and coverage limitations.
- A dedicated STEO collector and cleaner within the existing src structure.
- A separate pipeline command for supply expectations, preserving the existing global-production command.

Adapt these names if the existing architecture suggests a better fit. Avoid a major restructuring. Never append forecasts to the canonical actual-production panel or replace existing production values with archived-report estimates.

PRIMARY SOURCE AND PILOT

Begin with official EIA Short-Term Energy Outlook (STEO) archives.

Before bulk collection, verify:
- Official archive locations and download URLs.
- Historical report and machine-readable file availability.
- Actual release dates, separately from forecast completion dates.
- Available supply series, geographic coverage, units, and product definitions.
- How historical estimates and forecasts are identified within each report.
- File-format and methodology changes.

Use a small pilot of consecutive archived releases before expanding. Prefer machine-readable files to PDF extraction. Validate the pilot against the corresponding official reports.

After the pilot passes, expand autonomously across the longest practical consistent archive, targeting 2000 onward where feasible. Explicitly document unavailable periods and incompatible formats rather than letting difficult edge cases block useful coverage.

DATA REQUIREMENTS

Maintain separate documented tables for:
1. Report releases and source artifacts.
2. Production estimates reported in each historical vintage.
3. Supply forecasts published in each historical vintage.
4. Derived revisions between successive forecasts for the same target period and series.

Retain, where applicable:
- Source and report/vintage identifier.
- Exact download URL and source series identifier.
- Geographic identifier and name, distinguishing countries from aggregates.
- Target observation or forecast period and frequency.
- Report release date.
- Release time and timezone only when verified.
- Timestamp precision and evidence/source for release timing.
- Forecast completion date separately, when supplied.
- Historical-estimate versus forecast classification and evidence.
- Reported value, original units, and product definition.
- Standardized value/unit only when conversion is justified.
- Retrieval timestamp and raw-file checksum/reference.
- Missingness and methodology-change flags.

Do not infer release dates from observation months, report filenames, retrieval times, or routine schedules. If only a release date is known, retain date precision; do not invent midnight or an exact intraday availability time.

Keep crude-only, crude-plus-condensate, and total-liquids forecasts separate. STEO series may differ from our existing international production definition. Document these differences; do not force them into a common production series.

HISTORICAL INFORMATION AVAILABILITY

A release date attached to a currently revised value does not establish what was known historically.

Preserve the value contained in each archived report. Do not overwrite earlier vintages with later revisions. Where an archive does not establish original publication history, describe the value as reported in that vintage, not necessarily its first publication.

For existing production sources, assess whether official archives provide historical values and release dates. Prioritize practical sources with recoverable history. If unavailable, document the limitation and propose dated snapshots going forward; do not claim that present-day downloads reconstruct past information availability.

DERIVED FEATURES

Calculate revisions only between comparable series and definitions for the same target period. Retain both contributing vintage identifiers and dates.

Optionally provide forecast-versus-subsequent-estimate comparisons where definitions align, clearly identifying which later estimate vintage is used. Treat these as retrospective forecast evaluation; they were not available at the original forecast date.

Agency forecasts are proxies for published expectations, not market consensus. Forecast revisions must not be labeled market surprises without independent expectation data.

VALIDATION AND REPRODUCIBILITY

Preserve untouched source files. Use timeouts, bounded retries, caching, and safe credential handling consistent with the existing collectors.

Check:
- Unique release/series/target-period records.
- Numeric parsing, units, definitions, and date consistency.
- Archive coverage and missing releases.
- Historical-estimate/forecast classifications.
- Comparability of revision pairs.
- Raw-file provenance and integrity.

Add focused tests for substantive parsing and timing risks. Keep fixtures separate from live datasets.

Provide an offline rebuild command and a short demonstration of selecting only reports available before a specified historical prediction date. If release time is unknown, use and document a conservative daily cutoff rather than assuming intraday availability.

Do not select a final WTI target or forecast horizon yet. Preserve target periods so multiple horizons can be evaluated later.

SCOPE LIMITS

Do not collect inventories, demand, prices, or train models. Do not implement OPEC+, spare-capacity, or disruption collectors in this task; list them as potential subsequent supply extensions.

Proceed autonomously with official free sources. Do not purchase access or create accounts.

DELIVERABLES

- Working, separately runnable archive collector and cleaner.
- Organized release, historical-vintage, forecast, and revision tables.
- Coverage and validation summaries.
- Updated README and dedicated documentation.
- A clear explanation of how these tables will join to production data and future model inputs without leakage.

Finish by reporting what was actually collected, historical coverage, definitions, verified timing precision, remaining limitations, checks run, and exact collection/offline-rebuild commands.
