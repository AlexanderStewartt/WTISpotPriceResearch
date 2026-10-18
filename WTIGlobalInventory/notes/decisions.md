# Decisions log

2026-10-10:

- Confirmed empty workspace `C:\Users\admin\OneDrive\WTIGlobalInventory`. Saved the user's original project requirements in AGENTS.md. Separate WTIGlobalSupply was not accessed or changed.
- Chose EIA official small XLS histories over API: credential-free, full-file download, no pagination and exact source keys in file. API assessment is documented; no untested API collector is claimed.
- Inspected metadata and documentation before collection; validated WCESTUS1 alone before the other series. Retained full available earlier history and separately counted 2000 onward.
- Cushing is a component, SPR is separate, gasoline includes blending components but not separate ethanol. No inventory totals are computed.
- Preserved every download version with timestamp, checksum and safe manifest; cached retrieval is default, `--refresh` takes new snapshots. Raw files and any future credential-bearing responses are local and ignored.
- Archived three reports; kept only the five relevant stock rows in derived data. Archive CSV stock units checked against archived PDFs. Release dates read from explicit page text, not inferred from paths or observation dates. Exact release times remain unknown.
- Current monthly Cushing candidate failed metadata lookup; other monthly metadata assessed, not collected or derived from weekly data. Monthly metadata display ranges may be shorter than full downloadable history.
- Early Cushing rows are sparse through July 2007. Friday gaps are explicit and changes are suppressed across them. Four early gaps in the 1982/1983 national crude/distillate/SPR histories are also preserved. No imputation.
- Commercial crude build of 21.563 million barrels for 2021-02-26 is the only level-change threshold flag. Official archived 2021-03-03 Table 4 corroborates current 484.605, prior 463.042 and change 21.563 million barrels. The source stock values and review flag were retained. No exhaustive inspection of minor differences.
- Date-only archived vintages can support daily availability with caution but cannot establish exact intraday knowledge or guarantee unchanged first-release archives. Broad archive recovery remains a next step; current snapshots are useful immediately.
- Eight meaningful tests cover live parsing, metadata mismatch, duplicate rejection, raw integrity rejection, conversions, gap/missing handling, change signs and a network-blocked offline rebuild. Fixture scenarios are separate from the live downloaded data.

## 2026-10-10: authorized international continuation

- Verified cwd remains C:\Users\admin\OneDrive\WTIGlobalInventory; C:\Users\admin\Projects\WTIGlobalInventory does not exist. Read the original instructions, README, source docs and code before edits. The new user request authorizes JODI implementation beyond the prior stage.
- Used JODI's linked annual CSV downloads and official manual, code guide, quality/null definitions, country notes, availability workbook and participation assessment. No API account, credentials, purchases or third-party petroleum source.
- Validated a six-economy crude pilot first (72 rows, 60 numeric, 12 China missing), then downloaded all 50 official annual primary/secondary files. Preserve full original bytes; extract only crude, motor/aviation gasoline and gas/diesel closing stocks plus reported stock changes.
- Kept all EIA code/commands unchanged and verified original processed outputs and charts against the pre-continuation SHA-256 baseline. International commands, raw manifests, full-run snapshots, outputs and charts are separate.
- Canonical stocks use source KBBL divided by 1000. Preserve source KTONS/KL/CONVBBL separately; never sum alternative unit representations or invent mass density. Zero and official null codes remain distinct. Negative source levels are retained/flagged, with derived changes touching them unavailable.
- China has no numeric closing stocks. India's May 2020 scope change and incomplete private coverage are explicit. Austria's crude includes NGL from January 2016; Hungary excludes pipelines/service stations from January 2004. Document other stock/reporting breaks, suppress bridges conservatively, and state when affected product scope is unspecified.
- Resolve newer Serbia RS rows missing from the older JODI name workbook using documented ISO alpha-2 coding and official UN country-name/status evidence. Preserve the original name workbook and explicit supplement; no regional aggregates or US states are included.
- Stock-change discrepancies and implausible levels remain review flags, not arbitrary repairs. Focused checks corroborate priority India/Italy large changes against reported STOCKCH, while noting suspect Russian and South African observations. No exhaustive manual row inspection.
- Current official files are revised histories. No embedded version, per-observation release date, exact public time or original-release vintage was recovered. File HTTP Last-Modified is transport metadata only. A local dataset snapshot is a cohort of separately retrieved annual files, not an atomic JODI publication timestamp. Exact cohort membership and per-file timestamps remain in immutable run manifests.
- No regional sum, global-inventory claim, price modeling, forecasting or cross-project integration. Long-history candidates are inspection candidates, not selected WTI predictors.
