# WTIGlobalInventory

Standalone historical petroleum inventory module for WTIFuturesPricing research. Official free EIA weekly U.S. histories and separate JODI monthly country/economy inventories, checked provenance, dated local snapshots, missingness/quality coverage and gap-aware changes. No price model, forecasting or integration with WTIGlobalSupply.

Workspace: `C:\Users\admin\OneDrive\WTIGlobalInventory`. The requirements are preserved in `AGENTS.md`. Configuration is JSON-compatible YAML, requiring no YAML dependency.

## Commands (PowerShell, from this folder)

```powershell
python -m pip install -r requirements.txt
python -m src.pipeline assess
python -m src.pipeline collect --first
python -m src.pipeline collect
python -m src.pipeline rebuild
python -m unittest discover -s tests -v
```

Collection uses cached raw files by default. To download a distinct dated version of all histories and pilot reports:

```powershell
python -m src.pipeline collect --refresh
```

`rebuild` does no network I/O and verifies all raw bytes against the retrieval manifest before processing. Keep `data/raw/` and its manifest for offline reproducibility. Offline tests that parse live files require a completed collection. Commands do not initialize Git or commit files.

## Access and secrets

Actual EIA XLS/archive downloads do not require credentials. Optional local `.env` is loaded by `collect` for `EIA_API_KEY` only; existing process environment takes precedence. For future API work, copy `.env.example` to `.env` and replace the placeholder locally, or set EIA_API_KEY securely in your environment. Never paste a key into chat. `.env`, raw responses and logs are ignored. This version does not send the key anywhere; API route assessment is separate from implemented download transport.

## Verified live results

9,899 latest weekly stock observations across five series, ending 2026-10-02. Four national series each have 1,396 observations since January 2000; Cushing has 1,090 since its April 2004 start. Source histories use thousand barrels, standardized levels use million barrels. Fifteen archived reported values from releases 2025-01-02, 2025-01-08 and 2025-01-15 were recovered with date precision; all matched latest history for the same periods in this retrieval. No exact release times were recovered.

See [coverage](notes/coverage.md), [source assessment](notes/source_inventory.md), [data dictionary/interface](notes/data_dictionary.md), [decisions](notes/decisions.md), [validation report](notes/validation.md) and [international assessment](notes/international_next_stage.md).

`data/processed/inventory_weekly.csv` is the latest-history interface. Separate snapshot, archive-vintage, change, coverage, missingness, validation and archive-comparison tables are alongside it. Charts are `charts/stock_levels.png` and `charts/inventory_changes.png`, showing 2000 onward with major/minor grids.

## International JODI commands

The verified active folder is still the OneDrive path above; the proposed `C:\Users\admin\Projects\WTIGlobalInventory` location does not exist. JODI has dedicated code and directories and does not rewrite EIA outputs.

```powershell
python -m src.jodi_pipeline assess
python -m src.jodi_pipeline pilot
python -m src.jodi_pipeline collect
python -m src.jodi_pipeline rebuild
```

`collect` validates a small live crude pilot before downloading every linked annual primary/secondary file, with a bounded three-worker pool. Downloads are cached by default. `python -m src.jodi_pipeline collect --refresh` takes a new dated retrieval of files and metadata. `rebuild` reads the latest complete local run with no network I/O. Keep the whole `data/raw/jodi/` directory, including immutable run manifests, for reproducibility. No key or account is required.

International outputs are in `data/processed/international/`. Canonical country-month stocks use source KBBL divided by 1000 to million barrels; all selected original inventory units are preserved separately. Product and source overlaps are not summed. JODI U.S. monthly observations are retained as a separate comparison subset.

Verified live collection spans January 2002–July 2026: 103,968 country-month-product rows for 118 source economies, including 68,335 numeric values. Crude has numeric data in 95 economies (21,976 observations), gasoline in 100 (23,125), and gas/diesel in 101 (23,234). Numeric coverage includes source-reported zero values; positive-history candidate coverage is assessed separately. All 50 linked annual files are preserved. Separate priority stock/change charts with major/minor grids are in `charts/international/`.

See [JODI source assessment](notes/jodi_source_inventory.md), [international data dictionary](notes/jodi_data_dictionary.md) and [measured coverage/validation](notes/jodi_validation.md). Closing-stock government/commercial coverage varies, country quality codes remain visible, and collection does not designate a model input.

## Limits

Cushing's early history is sparse through 2007. Current revised histories have unknown release availability and cannot be used as first-release vintages. Accessible EIA archived reports may have been corrected since original release; the three-report pilot is not complete historical vintage coverage. EIA monthly series are assessed only, and monthly Cushing remains unverified. EIA API transport/pagination is not implemented or live-tested.

JODI linked history starts January 2002, leaving 2000-2001 unavailable here. China does not report closing-stock levels in the inspected source; India has a May 2020 coverage break and incomplete private-stock coverage. Government-stock inclusion is not individually proven for every country. Selective source-note methodology flags do not exhaust every survey change. Official files are current revised histories; no original observation release dates or first-release vintages were recovered. HTTP file modification timestamps are provenance, not historical publication dates. No partial-country sum is labeled global inventories.
