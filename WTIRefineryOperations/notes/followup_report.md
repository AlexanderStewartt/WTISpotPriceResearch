# Completed follow-up — 2026-10-10

Workspace: C:\Users\admin\Projects\WTIRefineryOperations. Original 66-series U.S. collection, definitions, raw files, derived outputs, charts and pipeline commands remain intact. No supply/inventory workspace was modified.

- **Targeted utilization review:** fresh PADD4 XLS values match the stored data. All five post-2000 monthly residuals are compatible with independent nearest-rounding sensitivity; this is not proof of the unrounded source values. August 1997 is -0.915385 percentage points and remains unresolved. Corrected the understated documentation range; no reported values changed. Evidence/results: targeted_utilization_review.md and data/processed/targeted_utilization_review.csv.
- **Archives:** recovered 790 WPSR reports released 2011-08-03 through 2026-09-30 (75,840 current/comparative observations), and 231 PSM reports released 2006-04-26 through 2025-06-30 (5,544 observations; consecutive reporting months 2006-02 through 2025-04). Total 81,384 observations, 450 missing, US/all PADDs and four requested measurements. Crude volumes, gross daily inputs, operable calendar-day capacity and published utilization remain distinct. Release dates are explicit and date-only; no exact clock times. Official archived-file contents were recovered, without assuming the files were never subsequently corrected. See archive_expansion.md and data/processed/vintages/releases.csv, refinery_observations.csv, coverage.csv and recovery_gaps.csv.
- **Availability:** comparative periods are later-report vintage values, not original-release observations. A 2025-02-01 demonstration admits 930 reports/73,008 observations, with latest release 2025-01-31. Release-day data are excluded with unknown clock time. Core and JODI latest revised histories retain unknown historical publication dates. No annual archived values were recovered. Future inventory coordination interface is documented in vintage_interface.md; no shared dependency is created.
- **JODI pilot:** official annual primary files sampled for 2002, 2025 and 2026; 13,704 selected rows across 118 economy codes (12,216 intake rows plus 1,488 published conversion-factor rows). Only REFINOBS is extracted. All twelve focus economies have twelve numeric 2025 crude-intake months; India has only January-March 2026, while the others have January-July. China/India are unassessed; China is supply-balance derived, with January-February disaggregation. Mass stays native; no universal density or global sum. Recommended next comparable series: CRUDEOIL/REFINOBS/KBD for Japan, South Korea, Canada and DE/FR/GB/IT/ES/NL/BE, preserving native units, partner conversion metadata and quality flags. Assess Australia/Mexico/Norway next; defer India gaps and keep China separately defined. See jodi_assessment.md and data/processed/jodi_pilot/.
- **Verification:** 24 tests pass (synthetic parser/rounding/API tests distinguished from live-file validation). 2,322 raw-manifest checksums pass. Network-disabled rebuilds reproduce eight new output files exactly and leave original core outputs unchanged. Archive structural validation passes; 10,128 regional comparisons have zero material flags. Of ten archive utilization residuals above 0.25 pp, nine fit coarse displayed rounding; US February 2022 (+0.545789 pp) remains unresolved, independently corroborated as a source value by the archived PDF. Seven further small strict-rounding residuals were retained without exhaustive investigation. JODI's 972 volume/rate checks pass. Recorded evidence: followup_verification.json, vintage_validation_summary.json and jodi_pilot_validation.json.

Remaining gaps: no main-index WPSR recovery before August 2011; three weekly pages have release conflicts and are excluded. Seventy-five PSM pages before the April 2006 release lack explicit release dates. PSM archive machine-readable recovery ends June 2025. JODI sampled years do not establish continuity in 2003-2024, and its token semantics and historical publication vintages remain incomplete. No authenticated EIA API verification was added. Highest-value next task: recover corroborated earlier report publication evidence and resolve the three excluded weekly releases; expand international histories only with the documented country/definition controls.

## Exact commands

Run from the workspace root. Default collection uses local cache; append --refresh for new immutable source versions. Execute archive collection commands sequentially.

```powershell
python -m src.analysis.utilization_review collect --refresh
python -m src.collectors.vintages collect --source WPSR --start 2000-01-01 --end 2026-10-10
python -m src.collectors.vintages collect --source PSM --start 2000-01-01 --end 2026-10-10
python -m src.collectors.jodi_pilot collect

python -m src.analysis.utilization_review rebuild
python -m src.collectors.vintages rebuild
python -m src.collectors.jodi_pilot rebuild

python -m src.collectors.vintages validate
python -m src.collectors.jodi_pilot validate
python -m src.collectors.vintages availability-demo --prediction-date 2025-02-01
python -B -m unittest discover -s tests -v

# Original core commands remain available; not rerun during this follow-up
python -m src.pipeline collect --refresh
python -m src.pipeline rebuild
```

Offline rebuilds require the indexed ignored raw files and safe manifests. No credentials should appear in commands, terminal output, reports or version control.
