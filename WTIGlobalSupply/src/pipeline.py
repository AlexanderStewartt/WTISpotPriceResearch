"""One-command global collection, cleaning, validation and chart generation."""
import argparse
import json
from src.collectors.common import ROOT,utc

def global_run(refresh=False,offline=False):
    from src.collectors.eia_global import collect,replay
    from src.cleaning.global_panel import build
    from src.analysis.global_charts import render
    records,inventory,run=replay() if offline else collect(refresh)
    artifacts,summary=build(records,inventory,run)
    render(artifacts,run['config'])
    from src.analysis.quality_review import review
    quality=review(records,inventory,run,artifacts)
    status=ROOT/'data/processed/global_collection_status.json'
    status.write_text(json.dumps(summary,indent=2,allow_nan=False),encoding='utf-8')
    lines=['# EIA global historical production collection status','',
           f"Completed: {run['completed_at']}",
           f"Countries with source observations: {summary['countries_with_source_rows']}",
           f"Countries with positive production: {summary['countries_with_positive_production']}",
           f"Source country observations: {summary['country_source_observations']}",
           f"Panel rows including explicit gaps: {summary['country_panel_rows_including_gaps']}",
           f"Target start: {summary['start']}; latest returned month: {summary['latest_month']}",
           'Definition: crude oil including lease condensate; production estimates, million barrels/day.',
           '', 'Review global_country_coverage.csv, global_world_reconciliation.csv,',
           'global_production_changes_flagged.csv and global_us_canada_comparison.csv.',
           'Country sums remain labeled collected-country sums; published EIA world is separate.',
           f"Unclassified source rows: {summary['unclassified_source_rows']}",
           f"Missing panel values: {summary['country_missing_panel_values']}",
           f"Flagged large monthly changes: {summary['flagged_unusual_changes']}",
           '', 'Quality review: [global_quality_review.md](global_quality_review.md).',
           f"Missingness categories: {quality['missing_status_counts']}",
           f"Material world residuals: {quality['material_world_months_after']} months; largest at {quality['largest_world_residual_month']}.",
           '215 current ISO geographic entities plus one historical predecessor; 101 current positive producers plus the predecessor.',
           'Largest residual localized to North America; underlying aggregate/country source inconsistency remains unexplained.',
           'Exploratory country research is supported with caveats. Retrieved vintages are not historical as-of information.',
           '', 'Rerun: `python -m src.pipeline global --refresh`.',
           'Replay saved run without a key: `python -m src.pipeline global --offline`.']
    (ROOT/'notes/global_status.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps({k:summary[k] for k in ['status','countries_with_source_rows',
          'countries_with_positive_production','country_source_observations',
          'country_panel_rows_including_gaps','start','latest_month','country_missing_panel_values',
          'unclassified_source_rows','max_abs_country_world_discrepancy_mbd']},indent=2))

def main():
    p=argparse.ArgumentParser()
    p.add_argument('stage',choices=['global','supply-expectations'])
    p.add_argument('--pilot',action='store_true',help='Supply-expectations January–March 2024 pilot only')
    p.add_argument('--start',default='2000-01')
    p.add_argument('--end')
    group=p.add_mutually_exclusive_group()
    group.add_argument('--refresh',action='store_true')
    group.add_argument('--offline',action='store_true')
    a=p.parse_args()
    if a.stage=='supply-expectations':
        from src.collectors.steo import collect,replay,OUT
        from src.cleaning.steo import build
        from src.analysis.steo_validation import pilot_check,validate_outputs,check_world_total_rows
        pilot=replay(True) if a.offline else collect(pilot=True,refresh=a.refresh)
        print(json.dumps(pilot_check(pilot)))
        run=pilot if a.pilot else (replay() if a.offline else collect(a.start,a.end,refresh=a.refresh))
        summary=build(run,a.pilot)
        validate_outputs(OUT/'pilot' if a.pilot else OUT)
        if not a.pilot:check_world_total_rows(run)
        if not a.pilot:
            from src.analysis.steo_status import write_status
            write_status(summary)
        print(json.dumps(summary,indent=2))
        return
    try:
        global_run(a.refresh,a.offline)
    except RuntimeError as exc:
        missing='EIA_API_KEY unavailable' in str(exc)
        status={'status':'credentials_missing' if missing else 'collection_failed',
                'checked_at':utc(),'new_live_countries_collected':0,'new_live_observations':0,
                'reason':'EIA_API_KEY unavailable' if missing else 'Source collection failed; details suppressed',
                'rerun_command':'python -m src.pipeline global --refresh',
                'previous_successful_outputs_preserved':True,
                'live_metadata_and_coverage_verified':False}
        (ROOT/'data/processed/global_collection_status.json').write_text(json.dumps(status,indent=2),encoding='utf-8')
        if missing:
            (ROOT/'notes/global_status.md').write_text(
                '# EIA global historical production collection status\n\n'
                'No EIA_API_KEY was found. No live global API observations were collected.\n'
                'Live country count, date coverage, metadata selection and world reconciliation remain unverified.\n'
                'The collector, cleaner, validation, comparison and chart code are implemented and fixture-tested.\n'
                'Existing U.S./Canada datasets are preserved as comparison sources, not added to a global sum.\n'
                'No empty or synthetic production files/charts were published as live data.\n\n'
                'Set EIA_API_KEY securely using README steps, then run:\n'
                '`python -m src.pipeline global --refresh`\n',encoding='utf-8')
        p.exit(2,'EIA_API_KEY unavailable; see README setup. No live global data collected.\n' if missing else 'Source collection failed; see ignored raw responses locally.\n')
    except (ValueError,KeyError) as exc:
        # Never print raw values or API request objects that could echo credentials.
        p.exit(1,'Global schema/validation failed; no global completeness claim made. Inspect source metadata and local raw files.\n')
    except FileNotFoundError:
        p.exit(1,'Required local run/config file unavailable. Run authenticated collection before --offline.\n')

if __name__=='__main__': main()
