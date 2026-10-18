# Archived EIA supply expectations: reviewed status

Collection snapshot: 2026-10-10T19:23:57.515040+00:00. This module is separate from canonical production. Archived agency forecasts are published expectations proxies, not market consensus or market surprises. No own forecasts/models were built.

Collected 319 listed releases, 2000-01–2026-10, and 601 untouched artifacts: 264 workbooks, 319 PDFs and 18 correction notices in this run.
Monthly machine-readable vintages: August 2004 onward; 39 country identifiers across historical estimates/forecasts, plus explicitly separate aggregate/world and unresolved subset rows. Native target months across supported series: 2001-01–2027-12. Coverage differs by series; use coverage_by_series.csv, not a uniform-panel assumption.

| Table | Rows | Numeric values |
|---|---:|---:|
| reported_estimates | 645,013 | 644,808 |
| published_forecasts | 176,265 | 176,265 |
| unavailable_or_unclassified | 46,370 | 178 |

Comparable forecast revisions: 95,038; excluded candidate pairs: 70,633.

Definitions: U.S. crude including lease condensate; OPEC crude-only; broad petroleum and other liquids. All standardized values are million barrels/day through identity conversion. Keep these products and geographic groups separate. Country/group values are never summed into a new world series.

## Coverage and timing limitations

- PDF-only releases: 55; January 2000–July 2004 monthly machine series unavailable here. PDFs preserved; no disaggregation of annual/quarterly data.
- Early analysis workbooks support U.S. crude only. Later table workbooks expose global/non-OPEC-country forecasts; explicit year/month headers recover files without Dates tabs. Table 3c crude-country history ends April 2024 when it was redesigned around OPEC+ and broad liquids; the new OPEC+ table is excluded from this stage.
- Individual OPEC-country forecasts are not published in the processed crude table. Missing slots stay null. Changing OPEC membership, broad-liquids scope and roster changes block incompatible revision pairs.
- Retrieved archive omits March, April and July 2019 issue rows. They are gaps in the retrieved index, not evidence that EIA did not issue reports. No release dates or URLs were invented.
- Parsing failures: 0; artifact download failures: 1. See the exact per-release diagnostic CSVs.
- October 2026 linked correction notice could not be retrieved; issue values are collected but availability remains unresolved and excluded from historical selection. November 2008 archive date is a Saturday and requires confirmation; its values are retained but availability is blank.
- Source subset labels North Sea, Sudan and South Sudan, and United Kingdom (offshore) remain non-country/unclassified geography rows, flagged and excluded from revision comparability. Never treat them as complete country totals or add them to their component countries.
- 19 issues link correction notices. Known correction dates supersede original release dates conservatively for the entire file; absence of a notice does not guarantee an unchanged original posting.
- Original issue timing precision: date; verified original intraday timestamps: 0. Release time/timezone remain blank. Unresolved availability: 2 issues. Explicit forecast-completion dates retained: 71.

## Checks and research use

The January–March 2024 pilot passed 30 monthly/day-weighted versus printed-PDF annual comparisons. Nine additional world-total comparisons verified May/June 2024 and October 2026 after total-row typography changed. Explicit Dates/Historical flags override decorative bold total formatting, with both retained. Twenty-two focused/current regression tests passed; compileall and saved-artifact checksum/release-index provenance checks passed. Full automated output validation checks keys, numeric parsing, units, required provenance, observation classes and revision arithmetic/eligibility.
All 165 pre-stage raw/processed production files matched their saved hashes. Original production observations were not overwritten. No synthetic test fixture enters live outputs.
These tables support exploratory agency-vintage research and conservative daily information selection, subject to the documented archive gaps and reposting limitations. They are not a guaranteed original as-of archive. For formal historical backtests, confirm original availability of corrected/reposted issues and source definition continuity; do not use present-day revised production as historical predictors.
The example availability_demo_2024_02_06.csv filters availability_date strictly before February 6, 2024, then chooses the latest eligible issue for June targets. This excludes the same-day February release. The illustrative date/target is not a selected WTI forecasting horizon.

## Reproduce

```powershell
python -m src.pipeline supply-expectations
python -m src.pipeline supply-expectations --offline
python -m src.pipeline supply-expectations --offline --pilot
python -m unittest src.analysis.test_steo src.analysis.test_quality src.analysis.test_global src.analysis.test_credentials
```

Collection uses cached official files; --refresh saves a new retrieval snapshot. Offline replay requires the saved raw run and pilot. See source_assessment.md, data_dictionary.md, decisions.md and production_archive_assessment.md. Production remains runnable through python -m src.pipeline global --offline.
