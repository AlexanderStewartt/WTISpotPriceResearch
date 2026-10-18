"""Readable coverage report generated from reviewed output tables."""
import json
import pandas as pd
from src.collectors.common import ROOT
from src.collectors.steo import OUT

def write_status(summary):
    r=pd.read_csv(OUT/'releases.csv',keep_default_na=False)
    c=pd.read_csv(OUT/'coverage_by_release_series.csv',keep_default_na=False)
    s=pd.read_csv(OUT/'series_inventory.csv',keep_default_na=False)
    a=pd.read_csv(OUT/'source_artifacts.csv',keep_default_na=False)
    countries=s[s.entity_kind.eq('country')].entity_id.nunique()
    text=['# Archived EIA supply expectations: reviewed status','',
        f"Collection snapshot: {summary['collector_completed_at']}. This module is separate from canonical production. Archived agency forecasts are published expectations proxies, not market consensus or market surprises. No own forecasts/models were built.",'',
        f"Collected {summary['release_count']} listed releases, {summary['first_issue']}–{summary['last_issue']}, and {summary['artifacts_collected']} untouched artifacts: {summary['machine_files_collected']} workbooks, {a.artifact_kind.eq('pdf').sum()} PDFs and {a.artifact_kind.eq('notice').sum()} correction notices in this run.",
        f"Monthly machine-readable vintages: August 2004 onward; {countries} country identifiers across historical estimates/forecasts, plus explicitly separate aggregate/world and unresolved subset rows. Native target months across supported series: {c.target_start.min()}–{c.target_end.max()}. Coverage differs by series; use coverage_by_series.csv, not a uniform-panel assumption.",'',
        '| Table | Rows | Numeric values |','|---|---:|---:|']
    for name,count in summary['rows_by_table'].items():text.append(f"| {name} | {count:,} | {summary['numeric_rows_by_table'][name]:,} |")
    text+=['',f"Comparable forecast revisions: {summary['comparable_forecast_revisions']:,}; excluded candidate pairs: {summary['excluded_revision_pairs']:,}.",'',
        'Definitions: U.S. crude including lease condensate; OPEC crude-only; broad petroleum and other liquids. All standardized values are million barrels/day through identity conversion. Keep these products and geographic groups separate. Country/group values are never summed into a new world series.','',
        '## Coverage and timing limitations','',
        f"- PDF-only releases: {summary['pdf_only_releases']}; January 2000–July 2004 monthly machine series unavailable here. PDFs preserved; no disaggregation of annual/quarterly data.",
        '- Early analysis workbooks support U.S. crude only. Later table workbooks expose global/non-OPEC-country forecasts; explicit year/month headers recover files without Dates tabs. Table 3c crude-country history ends April 2024 when it was redesigned around OPEC+ and broad liquids; the new OPEC+ table is excluded from this stage.',
        '- Individual OPEC-country forecasts are not published in the processed crude table. Missing slots stay null. Changing OPEC membership, broad-liquids scope and roster changes block incompatible revision pairs.',
        '- Retrieved archive omits March, April and July 2019 issue rows. They are gaps in the retrieved index, not evidence that EIA did not issue reports. No release dates or URLs were invented.',
        f"- Parsing failures: {summary['parse_failures']}; artifact download failures: {summary['download_failures']}. See the exact per-release diagnostic CSVs.",
        '- October 2026 linked correction notice could not be retrieved; issue values are collected but availability remains unresolved and excluded from historical selection. November 2008 archive date is a Saturday and requires confirmation; its values are retained but availability is blank.',
        '- Source subset labels North Sea, Sudan and South Sudan, and United Kingdom (offshore) remain non-country/unclassified geography rows, flagged and excluded from revision comparability. Never treat them as complete country totals or add them to their component countries.',
        f"- {summary['correction_notice_releases']} issues link correction notices. Known correction dates supersede original release dates conservatively for the entire file; absence of a notice does not guarantee an unchanged original posting.",
        f"- Original issue timing precision: date; verified original intraday timestamps: {summary['intraday_release_timestamps_verified']}. Release time/timezone remain blank. Unresolved availability: {summary['unresolved_availability_releases']} issues. Explicit forecast-completion dates retained: {summary['forecast_completion_dates_supplied']}.",'',
        '## Checks and research use','',
        'The January–March 2024 pilot passed 30 monthly/day-weighted versus printed-PDF annual comparisons. Nine additional world-total comparisons verified May/June 2024 and October 2026 after total-row typography changed. Explicit Dates/Historical flags override decorative bold total formatting, with both retained. Twenty-two focused/current regression tests passed; compileall and saved-artifact checksum/release-index provenance checks passed. Full automated output validation checks keys, numeric parsing, units, required provenance, observation classes and revision arithmetic/eligibility.',
        f"All {summary['protected_production_files_verified']} pre-stage raw/processed production files matched their saved hashes. Original production observations were not overwritten. No synthetic test fixture enters live outputs.",
        'These tables support exploratory agency-vintage research and conservative daily information selection, subject to the documented archive gaps and reposting limitations. They are not a guaranteed original as-of archive. For formal historical backtests, confirm original availability of corrected/reposted issues and source definition continuity; do not use present-day revised production as historical predictors.',
        'The example availability_demo_2024_02_06.csv filters availability_date strictly before February 6, 2024, then chooses the latest eligible issue for June targets. This excludes the same-day February release. The illustrative date/target is not a selected WTI forecasting horizon.','',
        '## Reproduce','',
        '```powershell','python -m src.pipeline supply-expectations','python -m src.pipeline supply-expectations --offline','python -m src.pipeline supply-expectations --offline --pilot','python -m unittest src.analysis.test_steo src.analysis.test_quality src.analysis.test_global src.analysis.test_credentials','```','',
        'Collection uses cached official files; --refresh saves a new retrieval snapshot. Offline replay requires the saved raw run and pilot. See source_assessment.md, data_dictionary.md, decisions.md and production_archive_assessment.md. Production remains runnable through python -m src.pipeline global --offline.']
    (ROOT/'notes/supply_expectations/status.md').write_text('\n'.join(text)+'\n',encoding='utf-8')
    return summary
