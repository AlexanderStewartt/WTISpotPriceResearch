"""Run with python -m src.pipeline assess|collect|rebuild."""
import argparse
import json
import re
import html
from pathlib import Path
import pandas as pd
from src.collectors.eia import ROOT, fetch, manifests, verify, load_env
from src.cleaning.inventory import parse_history, parse_archive
from src.analysis.validation import validate, changes

def config():
    # JSON is a YAML subset, avoiding a YAML dependency.
    return json.loads((ROOT/'config/sources.yaml').read_text())

def assess(refresh=False):
    urls=['https://www.eia.gov/opendata/documentation.php',
          'https://www.eia.gov/petroleum/supply/weekly/pdf/appendixb.pdf',
          'https://www.eia.gov/petroleum/supply/weekly/pdf/table1.pdf',
          'https://www.eia.gov/petroleum/supply/weekly/pdf/table4.pdf',
          'https://www.eia.gov/dnav/pet/pet_stoc_wstk_dcu_NUS_W.htm',
          'https://www.eia.gov/petroleum/supply/weekly/archive/']
    for url in urls: fetch(url,'documentation',refresh=refresh)
    for s in config()['weekly']:
        for sid,frequency in [(s['series_id'],'W'),(s['monthly_id'],'M')]:
            fetch(f'https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?n=PET&s={sid}&f={frequency}', 'metadata', sid, refresh)
    print('Official documentation and ten weekly/monthly metadata pages preserved.')

def collect(refresh=False, first=False):
    load_env()
    specs=config()['weekly'][:1] if first else config()['weekly']
    for spec in specs:
        sid=spec['series_id']
        m=fetch(f'https://www.eia.gov/dnav/pet/hist_xls/{sid}w.xls','history',sid,refresh)
        rows=parse_history(spec,m)
        result=validate(pd.DataFrame(rows))
        print(f"Validated {sid}: {len(rows)} records, {len(result['warnings'])} review flags")
    if not first:
        for date in config()['archive_pilot']:
            base=f"https://www.eia.gov/petroleum/supply/weekly/archive/{date[:4]}/{date}/"
            page=fetch(base+f'wpsr_{date}.php','archive_page',refresh=refresh)
            fetch(base+'pdf/table4.pdf','archive_units',refresh=refresh)
            m=fetch(base+'csv/table4.csv','archive_stock',refresh=refresh)
            validate(pd.DataFrame(parse_archive(specs,m,page)))
    rebuild()

def rebuild():
    cfg=config()
    ms=manifests()
    for m in ms: verify(m)
    monthly=[]
    for s in cfg['weekly']:
        m=next((m for m in reversed(ms) if m['kind']=='metadata' and m['series_id']==s['monthly_id']),None)
        if not m: continue
        text=(ROOT/m['raw_file']).read_text(errors='replace')
        periods=[]
        for block in re.findall(r'<tr[^>]*>(.*?)</tr>',text,re.S|re.I):
            cells=[html.unescape(re.sub('<[^>]+>','',c)).strip() for c in re.findall(r'<td[^>]*>(.*?)</td>',block,re.S|re.I)]
            if cells and re.fullmatch(r'(?:19|20)\d{2}',cells[0]):
                for month,value in enumerate(cells[1:13],1):
                    if re.fullmatch(r'[\d,]+',value): periods.append(f'{cells[0]}-{month:02d}')
        monthly.append(dict(candidate_series_id=s['monthly_id'],status='metadata_verified' if periods else 'unverified_error_page',first_displayed=min(periods) if periods else '',last_displayed=max(periods) if periods else '',displayed_numeric_months=len(periods),raw_file=m['raw_file'],sha256=m['sha256']))
    pd.DataFrame(monthly).to_csv(ROOT/'notes/monthly_assessment.csv',index=False)
    allrows=[]
    for s in cfg['weekly']:
        for m in ms:
            if m['kind']=='history' and m['series_id']==s['series_id']:
                allrows.extend(parse_history(s,m))
    if not allrows: raise ValueError('No histories: collect first')
    snapshots=pd.DataFrame(allrows)
    result=validate(snapshots)
    # Use one complete most recent snapshot per series; never splice missing periods across vintages.
    latest=pd.concat([g[g.retrieved_at==g.retrieved_at.max()] for _,g in snapshots.groupby('series_id')],ignore_index=True)
    archives=[]
    for m in ms:
        if m['kind']=='archive_stock':
            base=m['url'].split('csv/')[0]
            pages=[p for p in ms if p['kind']=='archive_page' and p['url'].startswith(base) and p['retrieved_at']<=m['retrieved_at']]
            if not pages: raise ValueError('Archive release evidence missing')
            archives.extend(parse_archive(cfg['weekly'],m,pages[-1]))
    vintage=pd.DataFrame(archives)
    if not vintage.empty:
        # Repeated retrievals are distinct local snapshots of the same published report.
        vintage=vintage.sort_values('retrieved_at').drop_duplicates(['source','series_id','observation_period','vintage_id'],keep='last')
        validate(vintage)
    out=ROOT/'data/processed'; out.mkdir(parents=True,exist_ok=True)
    snapshots.to_csv(out/'snapshots_weekly.csv',index=False)
    latest.to_csv(out/'inventory_weekly.csv',index=False)
    vintage.to_csv(out/'archive_vintages_weekly.csv',index=False)
    derived=changes(latest)
    derived.to_csv(out/'changes_weekly.csv',index=False)
    coverage=latest.groupby('series_id').agg(first=('observation_period','min'),last=('observation_period','max'),observations=('observation_period','size'),missing=('inventory_million_barrels',lambda v:v.isna().sum()))
    coverage['observations_since_2000']=latest[latest.observation_period>='2000-01-01'].groupby('series_id').size()
    coverage.to_csv(out/'coverage.csv')
    gaps=[]
    for sid,g in latest.groupby('series_id'):
        actual=pd.to_datetime(g.observation_period)
        # Friday schedule is documented in WPSR; unusual dates are flagged independently.
        expected=pd.date_range(actual.min(),actual.max(),freq='W-FRI')
        for date in expected.difference(pd.DatetimeIndex(actual)):
            gaps.append(dict(series_id=sid,missing_observation_period=date.strftime('%Y-%m-%d'),flag='absent_source_row_no_imputation'))
    pd.DataFrame(gaps,columns=['series_id','missing_observation_period','flag']).to_csv(out/'missing_observations.csv',index=False)
    national=latest[latest.series_id.eq('WCESTUS1')][['observation_period','inventory_million_barrels']]
    cushing=latest[latest.series_id.eq('W_EPC0_SAX_YCUOK_MBBL')][['observation_period','inventory_million_barrels']]
    relation=cushing.merge(national,on='observation_period',suffixes=('_cushing','_us'))
    if (relation.inventory_million_barrels_cushing>relation.inventory_million_barrels_us).any():
        raise ValueError('Cushing exceeds national commercial crude')
    pd.DataFrame(result['warnings'],columns=['series_id','vintage_id','period','issue','detail']).to_csv(out/'validation_flags.csv',index=False)
    # Compare archived reported values to retrieved history, never backdate revised values.
    if not vintage.empty:
        comparisons=vintage.merge(latest[['series_id','observation_period','inventory_million_barrels']],on=['series_id','observation_period'],suffixes=('_archive','_latest'))
        comparisons['revision_difference_million_barrels']=comparisons.inventory_million_barrels_latest-comparisons.inventory_million_barrels_archive
        comparisons.to_csv(out/'archive_comparison.csv',index=False)
    result['raw_files_verified']=len(ms)
    result['archive_records']=len(vintage)
    result['missing_expected_friday_rows']=len(gaps)
    result['component_relationship_rows_checked']=len(relation)
    (out/'validation_summary.json').write_text(json.dumps(result,indent=2))
    charts(latest,derived)
    (ROOT/'notes/coverage.md').write_text('# Live collection coverage\n\n'+coverage.to_csv()+'\nSource units: thousand barrels. Standardized units: million barrels.\n')
    print(coverage.to_string())
    print(f'Offline rebuild passed; {len(ms)} raw files verified; {len(vintage)} archive records.')

def charts(df,derived):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    path=ROOT/'charts'; path.mkdir(exist_ok=True)
    fig,axs=plt.subplots(len(df.series_id.unique()),1,figsize=(13,3*df.series_id.nunique()),squeeze=False)
    fig2,axs2=plt.subplots(len(df.series_id.unique()),1,figsize=(13,3*df.series_id.nunique()),squeeze=False)
    for (sid,g), ax,ax2 in zip(df.groupby('series_id'),axs[:,0],axs2[:,0]):
        g=g.sort_values('observation_period'); g=g[g.observation_period>='2000-01-01']
        d=derived[(derived.series_id==sid)&(derived.observation_period>='2000-01-01')]
        stock=g.set_index(pd.to_datetime(g.observation_period)).inventory_million_barrels
        calendar=pd.date_range(stock.index.min(),stock.index.max(),freq='W-FRI').union(stock.index)
        stock=stock.reindex(calendar).sort_index()
        ax.plot(stock.index,stock,lw=.9)
        ax.scatter(pd.to_datetime(g.observation_period),g.inventory_million_barrels,s=1,alpha=.4)
        ax2.plot(pd.to_datetime(d.observation_period),d.consecutive_change_million_barrels,lw=.6,label='Weekly')
        ax2.plot(pd.to_datetime(d.observation_period),d.four_week_change_million_barrels,lw=.6,alpha=.6,label='Four-week')
        ax2.axhline(0,color='black',lw=.6); ax2.legend(loc='upper right')
        for a in (ax,ax2):
            product=next(s['archive_label'] for s in config()['weekly'] if s['series_id']==sid)
            if sid=='WCESTUS1': product='Commercial crude oil excluding SPR'
            if sid=='W_EPC0_SAX_YCUOK_MBBL': product='Crude oil excluding SPR'
            a.set_title(product+' | '+g.geography_name.iloc[0]+' | '+g.inventory_category.iloc[0]+' | weekly')
            a.set_ylabel('Million barrels'); a.minorticks_on(); a.grid(which='major',alpha=.45); a.grid(which='minor',alpha=.15)
    fig.tight_layout(); fig.savefig(path/'stock_levels.png',dpi=140); plt.close(fig)
    fig2.tight_layout(); fig2.savefig(path/'inventory_changes.png',dpi=140); plt.close(fig2)

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('command',choices=['assess','collect','rebuild']); p.add_argument('--refresh',action='store_true'); p.add_argument('--first',action='store_true'); a=p.parse_args()
    for folder in ['data/raw','data/processed','notes','charts','logs']: (ROOT/folder).mkdir(parents=True,exist_ok=True)
    if a.command=='assess': assess(a.refresh)
    elif a.command=='collect': collect(a.refresh,a.first)
    else: rebuild()
