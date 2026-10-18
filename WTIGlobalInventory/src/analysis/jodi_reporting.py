"""Readable international coverage report and separate priority charts."""
import pandas as pd

from src.collectors.jodi import ROOT
from src.cleaning.jodi import configuration


def report(stocks, coverage, validation):
    priorities = configuration()['priority_countries']
    crude = coverage[coverage.product_code.eq('CRUDEOIL')].set_index('country_id')
    lines = ['# JODI live coverage and validation', '',
             f"Verified live outputs: {validation['rows']:,} country-month-product stock rows, including {validation['numeric_rows']:,} numeric values and {validation['source_missing_rows']:,} explicit source-missing values.",
             f"Window: {validation['first_month']} to {validation['last_month']}; {validation['annual_files']} linked annual files, {validation['full_source_rows_scanned']:,} original rows scanned. No January 2000–December 2001 observations are supplied by the linked files.", '',
             '| Product | Economies with numeric values | Numeric country-months |', '|---|---:|---:|']
    for product, g in coverage.groupby('product_code'):
        lines.append(f'| {product} | {int(g.numeric_observations.gt(0).sum())} | {int(g.numeric_observations.sum()):,} |')
    lines += ['', '## Priority crude coverage', '', '| Economy | First numeric month | Last numeric month | Numeric months | Missing source rows | Interior gaps |', '|---|---|---|---:|---:|---:|']
    for country in priorities:
        if country not in crude.index:
            lines.append(f'| {country} | unavailable | unavailable | 0 | no source rows | unknown |'); continue
        row = crude.loc[country]
        lines.append(f"| {row.country_name} ({country}) | {row.first_numeric_month or 'unavailable'} | {row.last_numeric_month or 'unavailable'} | {row.numeric_observations} | {row.source_missing_rows} | {row.missing_inside_numeric_span} |")
    lines += ['', 'Gasoline and gas/diesel histories share these numeric coverage dates/counts for the priority economies in this retrieved snapshot. Product definitions and quantities remain separate. The US rows are JODI comparison observations, not additional EIA inventory.', '',
              '## Material checks and limits', '',
              f"No hard parser/provenance/conversion/uniqueness errors. {validation['raw_files_verified']} retrieval-manifest files verified. {validation['absent_source_months']} country-product months have no source row inside the common dataset window; these are distinguished from {validation['source_missing_rows']:,} explicit source-missing rows.",
              f"{validation['numeric_negative_source_levels']} negative closing levels are source anomalies retained with explicit flags; derived changes touching them are unavailable. {validation['volume_conversion_flags']} material KL/KBBL volume-conversion discrepancy flags. Source quality codes are retained even on numeric rows.",
              f"{validation['reported_change_difference_flags']} adjacent-month derived/reported STOCKCH differences exceed 1 million barrels and require source review; values are not repaired or spliced. Large moves and zero values are retained with review flags.", '',
              'India is refinery-only before May 2020 and broader, still incomplete, PSU coverage afterward; changes crossing May 2020 are suppressed. Source-note stock/reporting breaks for other countries are listed in methodology_events.csv, including Netherlands and UK, with conservative potential-break flags where product scope is unspecified. Austria crude includes NGL from January 2016 and is explicitly given a different product definition. Hungary excludes pipelines/service-station holdings from January 2004. China has no numeric closing levels. Russia has an undated warning about excluding unexplained reserves, retained without inventing an effective date.', '',
              'Focused review of the largest derived/reported discrepancy found Russia crude in December 2005 and several unassessed South African product observations. These raw values are source-reported but suspect for analytical use; no arbitrary correction is made. Priority India/Italy large changes agree with reported STOCKCH at source precision. Eight negative levels appear in Belize, Ecuador, Malta and Venezuela; they are never interpreted as normal physical inventories.', '',
              'Zero original observation-release dates, exact release times, embedded dataset versions or first-release vintages were recovered. HTTP Last-Modified is retained only at source-file scope, not a public observation release. Local snapshots provide future retrieval-vintage evidence. The older country-note workbook has a Serbia name omission, resolved explicitly using the documented ISO alpha-2 convention and official UN country-name evidence.', '',
              'See coverage.csv, priority_coverage.csv, country_notes.csv, quality_flags.csv, annual_file_audit.csv and validation_summary.json under data/processed/international. Collection does not designate model inputs; no regional/global inventory sum is produced.', '']
    (ROOT / 'notes/jodi_validation.md').write_text('\n'.join(lines), encoding='utf-8')


def charts(stocks, derived):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    priorities = configuration()['priority_countries']
    path = ROOT / 'charts/international'; path.mkdir(parents=True, exist_ok=True)
    for product in configuration()['products']:
        for measure, data, column in [('stocks', stocks, 'inventory_million_barrels'),
                                       ('changes', derived, 'consecutive_change_million_barrels')]:
            fig, axes = plt.subplots(4, 3, figsize=(15, 12), squeeze=False)
            for country, ax in zip(priorities, axes.flat):
                g = data[data.country_id.eq(country) & data.product_code.eq(product)].sort_values('observation_month')
                name = g.country_name.iloc[0] if len(g) else country
                ax.set_title(f'{name} ({country})', fontsize=10)
                if len(g) and g[column].notna().any():
                    series = g.set_index(pd.PeriodIndex(g.observation_month, freq='M'))[column]
                    series = series.reindex(pd.period_range(series.index.min(), series.index.max(), freq='M'))
                    ax.plot(series.index.to_timestamp(), series, lw=.8)
                else:
                    ax.text(.5, .5, 'No reported closing-stock levels', ha='center', va='center', transform=ax.transAxes, fontsize=8)
                for month in g.loc[g.methodology_change_flag.ne(''), 'observation_month']:
                    ax.axvline(pd.Timestamp(month), color='darkred', linestyle=':', lw=.7, alpha=.6)
                if measure == 'changes': ax.axhline(0, color='black', lw=.5)
                ax.set_ylabel('Million barrels', fontsize=8)
                ax.tick_params(labelsize=8); ax.minorticks_on(); ax.grid(which='major', alpha=.4); ax.grid(which='minor', alpha=.12)
            title = configuration()['products'][product]
            subtitle = 'Closing stocks' if measure == 'stocks' else 'Consecutive monthly change (positive build, negative draw)'
            fig.suptitle(f'JODI {title}\n{subtitle}; monthly reported scope varies by economy', fontsize=13)
            fig.tight_layout(rect=(0,0,1,.94))
            fig.savefig(path / f'{product.lower()}_{measure}.png', dpi=140)
            plt.close(fig)
