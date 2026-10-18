import pandas as pd,json
from src.collectors.common import ROOT,fetch
from src.collectors.fhwa import parse
from src.run import prepare
from src.analysis.validate import validate
def main(offline=False):
    url='https://www.fhwa.dot.gov/policyinformation/travel_monitoring/25jantvt/25jantvt.xlsx'
    p,m=fetch('fhwa',url,offline)
    d=prepare(parse(p,m,url)); issues=validate(d)
    out=ROOT/'data/processed/activity/fhwa_archived_report_vintages.csv'; d.to_csv(out,index=False)
    latest=pd.read_csv(ROOT/'data/processed/activity/fhwa_latest.csv')
    comparison=d.merge(latest,on=['series_id','geography_id','period'],suffixes=('_archive','_latest'))
    comparison['revision']=comparison.original_value_latest-comparison.original_value_archive
    comparison[['series_id','geography_id','period','original_value_archive','original_value_latest','revision','vintage_id_archive','vintage_id_latest']].to_csv(ROOT/'notes/fhwa_vintage_comparison.csv',index=False)
    result=dict(rows=len(d),release_date=d.release_date.iloc[0],release_scope='report vintage, not first observation release',overlapping_rows=len(comparison),revised_rows=int(comparison.revision.ne(0).sum()),issues=len(issues),raw_file=m['raw_file'],sha256=m['sha256'])
    (ROOT/'logs/archive_pilot.json').write_text(json.dumps(result,indent=2)); print(json.dumps(result))
if __name__=='__main__':
    import sys
    main('--offline' in sys.argv)
