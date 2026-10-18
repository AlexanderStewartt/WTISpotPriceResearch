# WTIGlobalDemand

Standalone demand-data research module for WTIFuturesPricing. Workspace: `C:\Users\admin\Desktop\WTIGlobalDemand`, confirmed empty before implementation. Supply, inventory, and refinery workspaces are untouched and are not runtime dependencies. Requirements are preserved in `AGENTS.md`.

The library separates EIA products-supplied proxies, JODI reported/apparent demand, FHWA activity, and BTS carrier fuel quantities. It contains no model training, forecasts, market surprises, inferred historical information sets, or chosen prediction horizon.

## Run from this folder

```powershell
python -m pip install -r requirements.txt
python -m src.run eia
python -m src.run jodi --pilot
python -m src.run jodi
python -m src.run fhwa
python -m src.run bts
python -m src.analysis.archive_pilot
python -m src.analysis.assessment
python -m src.analysis.review_flags
python -m src.analysis.charts
python -m src.analysis.report
python -m unittest discover -s tests -v
```

Each stage is independent. `python -m src.run all` runs in stage order. Downloads are cached; add `--refresh` to retrieve distinct new raw versions and rebuild latest tables. JODI pilot validates six economies in 2025 and writes separate `jodi_pilot_*` outputs without replacing bulk histories. No credentials required by implemented sources. Optional `.env` is loaded by python-dotenv without overriding environment variables; `.env` is ignored, and `.env.example` contains only a placeholder for a possible future EIA API implementation. Never put credentials in source code, command arguments, manifests, or chat.

## Fully offline rebuild

After the first successful collection, these commands make no network calls:

```powershell
python -m src.run all --offline
python -m src.analysis.archive_pilot --offline
python -m src.analysis.assessment
python -m src.analysis.review_flags
python -m src.analysis.charts
python -m src.analysis.report
python -m unittest discover -s tests -v
```

For one source use `python -m src.run eia --offline` (or jodi/fhwa/bts). Offline mode fails clearly if a required cached source file is missing or corrupt. It rebuilds processed histories from untouched raw bytes, validates provenance and schema, then writes coverage and derived tables. It selects the latest cached version for each endpoint, not a reconstructed historic as-of panel. Versioned raw files allow future explicit snapshot selection; an arbitrary-date vintage selection CLI is not implemented.

## Outputs

- `data/raw/{eia,jodi,fhwa,bts}`: untouched versioned downloads, adjacent safe `*.manifest.json`, UTC retrieval timestamp, SHA-256, exact URL, HTTP metadata. Kept local and ignored by Git.
- `data/processed/us/eia_weekly_latest.csv` and `eia_monthly_latest.csv`: separate frequencies. `eia_latest.csv` is a long-format index of both frequencies, never a splice.
- `data/processed/international/jodi_rates_latest.csv` and `jodi_mass_latest.csv`: KBD rates and unsupported KTONS mass kept separate. `jodi_latest.csv` retains the full selected long library. US JODI is independent from EIA.
- `data/processed/activity/{fhwa,bts}_latest.csv`; `fhwa_archived_report_vintages.csv` is distinct from latest.
- `data/processed/derived/*_changes.csv`: adjacent changes, YOY changes/growth, suitable trailing four-week averages; no interpolation or growth against zero. Known definition breaks suppress comparisons crossing them.
- `notes/*_coverage.csv`, `jodi_economy_assessment.csv`, `jodi_priority_coverage.csv`, `jodi_research_screen.csv`, `jodi_country_notes.csv`, `priority_country_definitions.md`, `fhwa_vintage_comparison.csv`. Research screen identifies completeness candidates with unresolved negative/hierarchy flags.
- `logs/*_validation.json`, issue tables, annual-download completeness, EIA XLS/HTML comparisons, BTS component reconciliation, and archive pilot report.
- `charts/us_core_proxies.png`, `international_selected.png`, `activity_and_airline_fuel.png`: readable source-separated figures with major/minor gridlines; gaps remain gaps.

Read `notes/source_inventory.md`, `notes/data_dictionary.md`, `notes/decisions.md`, and `notes/finishing_report.md` before integration. Candidate screens describe completeness, not a final influence ranking or methodological endorsement. Country-specific exceptions and source quality codes remain part of the research interface.

## Material limitations

EIA products supplied overlaps production/trade/inventory accounting. JODI gasoline includes aviation gasoline; total kerosene overlaps jet kerosene; country total definitions include additional uses. Unsupported mass is not converted. Neither JODI US plus EIA US nor totals plus components are additive. No partial country panel is labeled global demand.

Latest retrieved histories contain revisions. EIA/JODI/BTS original historical release vintages and exact publication times have not been reconstructed. FHWA dates recovered from report metadata refer to the report vintage, not initial releases of all observations. BTS as-of dates describe database updates. A usable contemporaneous backtest needs additional archived vintages and independently recorded availability/expectations.

Future integration uses stable geography, period, frequency, definition, measurement type, original/standard units, seasonal adjustment, release availability/precision, vintage, and raw provenance. It does not require or modify another module. Recommended next extension is broader official archived demand-report recovery with verified availability; broad GDP/PMI/weather/mobility collection is deferred.
