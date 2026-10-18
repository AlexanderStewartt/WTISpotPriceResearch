# International collection verification

Completed on 2026-10-10 in `C:\Users\admin\OneDrive\WTIGlobalInventory`. The proposed `C:\Users\admin\Projects\WTIGlobalInventory` location did not exist.

The existing eight U.S. inventory tests passed. The final dedicated JODI run passed all thirteen tests (`python -m unittest discover -s tests -p test_jodi.py -v`). Its full rebuild disabled network access, verified the preserved raw download hashes, independently checked the annual file list against the saved official download index, and regenerated the international outputs. The existing U.S. processed outputs and charts matched the SHA256 preservation baseline.

Live pilot: six economies, 72 crude closing-stock rows in 2025, with 60 numeric values and 12 explicitly missing China values. Live full rebuild: 50 annual files, 22,526,400 original rows scanned, 103,968 canonical stock rows, and no hard validation errors. These live checks are separate from synthetic fixtures for missingness, calendar adjacency, methodology changes, duplicate rejection, numeric-token rejection, unit rejection, negative-level handling, and source-definition exceptions.

Cached assessment and pilot commands passed, and `python -m compileall -q src tests` passed. All six international charts were visually inspected for labels, units, product separation, gaps, and methodology markers.

Source anomalies remain explicitly flagged: eight negative levels and 1,223 material differences between consecutive-level changes and reported STOCKCH. No source values were arbitrarily corrected. Exact observation release dates and original first-release vintages were not recovered; this limitation is documented rather than inferred from HTTP file timestamps.

Collection and offline rebuild commands remain separate from the existing U.S. commands:

```powershell
python -m src.jodi_pipeline collect
python -m src.jodi_pipeline rebuild
```

See [jodi_validation.md](jodi_validation.md), [jodi_source_inventory.md](jodi_source_inventory.md), and [jodi_data_dictionary.md](jodi_data_dictionary.md) for measured coverage, official source evidence, and output contracts.
