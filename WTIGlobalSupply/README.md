# WTIGlobalSupply

Standalone historical oil-production data module for WTI pricing research. Historical production estimates only; no forecasting, inventories, demand or price model.

## Global stage status and one-command rerun

**Global quality review completed.** Reviewed 76,437 original API rows across 16 pages. The canonical panel now has 215 current ISO extraction geographies (including territories) plus the nonoverlapping historical Serbia/Montenegro predecessor: **62,135 numeric observations, 68,688 rows and 6,553 nulls**, Jan 2000?Jun 2026. There are 101 current positive producers plus the historical predecessor. Nineteen priority histories cover the full target; Guyana starts Jan 2004 and retains 48 leading nulls. All previously unclassified rows have explicit mappings; ambiguous legacy territories remain separately excluded.

Missingness is 5,946 leading absent months, 37 internal absent months and 570 outside EIA statistical entity applicability; no applicable supplied null remains unexplained and no values were interpolated. All 533 unusual-change flags remain, with automated rankings and official context for major cases. World residual remains **0.910354 million barrels/day in Aug 2007** (96 material months in 2000?2007), localized entirely to the USA/CAN/MEX versus published North America aggregate; its source-level cause remains unresolved. From Jan 2008 the country sum matches world numerically, which does not prove missing geographies produced zero.

Ready for **exploratory country-level research with caveats**; aggregate closure, exact shock attribution and historical as-of backtesting are not established. These are retrieved vintages, **not a historical as-of information archive**. Original raw/national datasets are unchanged. Read [the full quality review](notes/global_quality_review.md), [shared output specification proposal](notes/shared_data_output_spec.md), and `data/processed/global_quality_summary.json`.

Reproduce this reviewed vintage and all diagnostics/charts without a key: `python -m src.pipeline global --offline`. A refresh creates a new source vintage.

Credential troubleshooting: the earlier collector read only shell environment variables, and the provided key had been entered in `.env.example`. Credentials were moved to ignored `.env`, the example was cleared, and the collector now automatically reads the **project-root `.env`**. A nonempty shell EIA_API_KEY takes precedence. `.env.example` is never used for authentication. Refresh now prints safe metadata/download progress messages.

After installing `requirements.txt` and configuring the key in ignored `.env` or the shell (steps below), rerun the entire global stage:

```powershell
Set-Location 'C:\Users\admin\OneDrive\WTIGlobalSupply'
python -m src.pipeline global --refresh
```

Use `.\.venv\Scripts\python.exe` in place of `python` if using the project virtual environment. Omit `--refresh` to reuse cache. `python -m src.pipeline global --offline` rebuilds a completed saved run without any API calls/key. A first collection still requires a key. `python -m unittest src.analysis.test_quality src.analysis.test_global src.analysis.test_credentials` runs focused quality/global/credential tests without credentials; `python -m src.analysis.verify` verifies the preserved first-stage data.

The global mode extends the EIA source collector, using official metadata to confirm monthly product 57 (crude including lease condensate), activity 1 (production) and TBPD units, then preflighting U.S./Canada and retrieving all responsive entities with 5,000-row pages. Bulk requests are unrestricted by the priority list. Configured definitions must match live metadata; it will stop if they differ. These selectors have now been authenticated and verified. Original API responses and complete run manifests are saved under ignored `data/raw/eia_global/`.

The canonical dataset will be **`global_country_month.csv` in million barrels/day**. It replaces any multi-source sum for global analysis: U.S./Canada are included once as country-labeled EIA rows. Earlier `production_long.csv` is a preserved collection of multiple sources/components and must not be appended to the canonical panel or summed globally. Country output excludes world/regional/OPEC totals, company quantities and subnational components. ISO territories are distinct geographic entities; non-ISO/historical codes follow documented reviewed mappings before aggregation. No missing values are interpolated and no other liquids definition is substituted.

Generated after successful authenticated collection:

| Artifact in data/processed/ | Purpose |
|---|---|
| global_country_month.csv | Unique country/month/definition estimates, original values/units and provenance; explicit internal and edge missing-month rows |
| global_country_coverage.csv | Every classified metadata country plus priority gaps: starts/ends, source rows, numeric observations, missing values/months, positive-production indicator |
| eia_global_entity_inventory.csv / eia_global_source_plan.json | Official facet IDs/names, conservative geographic classification, exact reviewed endpoint/selection before bulk download |
| eia_global_aggregate_observations.csv | Published world and group observations kept separate |
| eia_global_unclassified_observations.csv | Explicitly excluded aliases, historical/legacy territorial and out-of-lifetime observations; filename retained for compatibility |
| global_world_reconciliation.csv | Collected-country sum, matching published EIA world, residual, country gaps and unclassified entities by month |
| global_production_changes_flagged.csv | Large month-to-month changes for investigation; original values remain in panel |
| global_us_canada_comparison.csv | Overlap comparisons with existing EIA/StatCan/CER files, definition warnings and differences; no extra supply added |
| global_validation_summary.json / eia_global_run.json | Coverage, page counts, reported total, gaps, flags and raw run references |

`global_collection_status.json` and [notes/global_status.md](notes/global_status.md) record the current attempt, including missing credentials. Live production tables/charts are not created from empty data. On success, `charts/global_major_producers`, `global_production_changes` and `global_world_coverage` are saved as PNG/SVG with major/minor grids. The world chart labels EIA's separately published matching world series explicitly and labels the country sum **collected-country sum**. Reconciliation tolerance is 0.02 million barrels/day, a diagnostic tolerance rather than a completeness guarantee. Missing/unclassified coverage and discrepancies must be investigated before an unqualified global-sum claim.

The global pipeline validates monthly metadata/data fields, selected product/activity/unit, numeric parsing, duplicates and page ordering, API totals, required panel fields, the complete month grid and provenance. EIA provides no transactional snapshot guarantee: total/ordering/duplicates are checked, but equal totals cannot rule out revisions during a multi-page run. Refresh restarts the collection. Unusual-change flags use an absolute 0.25 million barrels/day change or a 25% change when the previous month is at least 0.05 million barrels/day; values are never deleted for these flags. Global settings are read from `config/eia_global.yaml`.

Workspace confirmed: `C:\Users\admin\OneDrive\WTIGlobalSupply`. Initial files were empty; the existing `.vscode/extensions.json` was preserved. Instructions are in [AGENTS.md](AGENTS.md), source assessment in [notes/source_inventory.md](notes/source_inventory.md), and definitions in [notes/data_dictionary.md](notes/data_dictionary.md).

## Completed coverage

| Source | Selected monthly history | Series | Observations |
|---|---|---:|---:|
| EIA U.S., crude including lease condensate | January 1920–July 2026 | 1 | 1,279 |
| Statistics Canada historical crude/components | January 1985–February 2016 | 7 | 2,618 |
| Statistics Canada newer crude and equivalent-products, separately | January 2016–July 2026 | 2 | 254 |
| CER Canadian national total and provincial components | January 2000–December 2024 | 20 | 6,000 |
| Total | Different sources/definitions remain distinct | 30 | 10,151 |

Selected histories have no missing months or values. These are latest retrieved source vintages, **not a historical as-of publication archive**. Do not add all rows: national aggregates, components, overlapping sources and bitumen subcomponents would double count supply. StatCan historical and newer tables are explicitly not directly comparable. CER equivalents are not proven equivalent to EIA crude plus lease condensate. Plant condensate and pentanes plus must not be silently included in EIA-comparable crude series.

## Artifacts

- `data/raw/{eia,statcan,cer}/`: untouched payloads named by SHA256, safe request manifests and cache pointers. ZIPs are retained intact, not rewritten. Raw files are locally retained and git-ignored because API JSON can echo credentials.
- `data/processed/production_long.csv`: all 10,151 observations in thousand barrels/day, with native values and conversion/provenance fields.
- `data/processed/production_long_2000_onward.csv`: research-window subset.
- Per-source CSVs retain native monthly volume units for StatCan; `coverage.csv` and per-source coverage files document series spans.
- `charts/us_canada_production.png` and `.svg`: separate definition panels with major/minor gridlines; visually reviewed.
- `logs/verification.json`: local verification result. [notes/decisions.md](notes/decisions.md) records important choices and continuation tasks.

## Run locally (PowerShell, from this workspace)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m src.collectors.eia us-xls
.\.venv\Scripts\python.exe -m src.collectors.statcan 25100014
.\.venv\Scripts\python.exe -m src.collectors.statcan 25100063
.\.venv\Scripts\python.exe -m src.collectors.cer
.\.venv\Scripts\python.exe -m src.cleaning.build
.\.venv\Scripts\python.exe -m src.analysis.charts
.\.venv\Scripts\python.exe -m src.analysis.verify
```

Collectors reuse cached bytes and original retrieval timestamps until `--refresh` is passed. Refresh preserves distinct raw payloads; per-source and combined processed CSVs represent the latest successful run, not every vintage. Each collector has 10-second connection and 60-second read timeouts and at most four attempts. Retry only transient network/429/5xx failures. EIA data/facet pagination checks totals and truncation; full-table/CSV/XLS downloads are single-resource, so pagination does not apply. First-stage sources.yaml describes implemented constants; global mode reads eia_global.yaml.

## EIA key setup and next collection gate

The international collector is now authenticated and live-verified. It accepts a nonempty EIA_API_KEY from the shell, otherwise reads EIA_API_KEY from project-root `.env`. Keep `.env.example` blank; it is a shareable template, not a credential store.

1. If you already have an EIA key, use it. Otherwise personally visit [EIA Open Data](https://www.eia.gov/opendata/) and request its free API key using your email. No account was created on your behalf.
2. For local configuration, save `EIA_API_KEY=your_actual_key` in the project-root file named **`.env`** (not `.env.example` or `.env.txt`). It is automatically loaded and git-ignored. Alternatively, set the key in the current PowerShell process without printing it or placing the literal value in command history:

```powershell
$eiaSecureKey = Read-Host 'EIA API key' -AsSecureString
$eiaCredential = [System.Net.NetworkCredential]::new('', $eiaSecureKey)
$env:EIA_API_KEY = $eiaCredential.Password
Remove-Variable eiaSecureKey, eiaCredential
```

3. Run the global stage, which performs live metadata validation and U.S./Canada preflight automatically before bulk downloads:

```powershell
.\.venv\Scripts\python.exe -m src.pipeline global --refresh
```

`.env.example` documents the variable name; `.env` is ignored and automatically loaded via python-dotenv without overriding a nonempty shell key. Do not paste your key into chat or source files. If schema/labels differ, the collector stops for inspection. The raw API response may contain the key and stays local/ignored. If using the shell method, set the variable in the same PowerShell session that launches Python; another already-running app will not inherit a variable set afterward.

4. Review the automatically generated global_country_coverage.csv (especially priority gaps), global_world_reconciliation.csv, entity inventory and global_us_canada_comparison.csv. A valid numeric comparison is not a reason to splice Canadian definitions. Old U.S./Canada-only API commands remain available for focused diagnostics, but are not required to rerun the global pipeline.

## Remaining limitations and continuation

The archived supply-expectations module is now separate from historical production. See [coverage and validation](notes/supply_expectations/status.md), [source assessment](notes/supply_expectations/source_assessment.md), [data dictionary and leakage rules](notes/supply_expectations/data_dictionary.md), and [production archive assessment](notes/supply_expectations/production_archive_assessment.md). It preserves archived EIA STEO agency forecasts and reported estimates; forecasts are not market consensus. Original issue dates have date precision, and corrected files use conservative availability dates. Raw artifacts and canonical production files remain separate.

Install dependencies with `python -m pip install -r requirements.txt`, then run:

```powershell
python -m src.pipeline supply-expectations
python -m src.pipeline supply-expectations --offline
python -m src.pipeline supply-expectations --offline --pilot
python -m unittest src.analysis.test_steo src.analysis.test_quality src.analysis.test_global src.analysis.test_credentials
```

The first command uses cached official artifacts when available; append `--refresh` to retrieve a new archive snapshot. No API key is needed for this stage. Each collection verifies the consecutive January–March 2024 pilot against printed PDFs before expansion. Offline rebuild verifies saved artifact hashes and uses no network. Output tables live under `data/processed/supply_expectations/`; `availability_demo_2024_02_06.csv` demonstrates a strictly prior-day cutoff. Keep crude-only, lease-condensate and broad-liquids definitions separate. The existing `python -m src.pipeline global --offline` command retains its previous behavior.

North America's pre-2008 source aggregate/country inconsistency is unresolved; do not adjust country values to force closure. Preserve Guyana's 48 early missing months, other leading availability limits and 37 internal gaps. Legacy territorial geography overlap remains explicitly excluded; no positive production was found in those ambiguous rows. Three metadata geographies have no monthly series. U.S. international/domestic revisions and Canadian incompatible definitions remain comparison evidence, not correction factors. Many unusual-change causes are unresolved. Publication dates are absent in the international observations.

The remaining production-quality investigation is official EIA clarification or documented historical vintage evidence for the North America boundary at January 2008. The separate archived supply-expectations stage is documented above. Current CER workbook ingestion remains optional future Canadian detail, not necessary to replace the canonical Canada series.
