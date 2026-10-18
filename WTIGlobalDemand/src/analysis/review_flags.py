"""Verify flagged negative readings against untouched source bytes; retain them."""
import pandas as pd,json
from src.collectors.common import ROOT
def main():
    d=pd.read_csv(ROOT/'data/processed/international/jodi_latest.csv',keep_default_na=False,na_values={'original_value':[''],'standardized_value':['']})
    negatives=d[d.original_value.lt(0)].copy()
    checked=[]
    for raw,g in negatives.groupby('raw_file'):
        original=pd.read_csv(ROOT/raw,dtype=str,keep_default_na=False)
        for r in g.itertuples(index=False):
            product,flow,unit=r.series_id.split('.')
            match=original[original.REF_AREA.eq(r.geography_id)&original.TIME_PERIOD.eq(r.period)&original.ENERGY_PRODUCT.eq(product)&original.FLOW_BREAKDOWN.eq(flow)&original.UNIT_MEASURE.eq(unit)]
            if len(match)!=1 or float(match.OBS_VALUE.iloc[0])!=r.original_value: raise ValueError('Negative-value raw verification failed')
            checked.append(dict(geography_id=r.geography_id,period=r.period,series_id=r.series_id,value=r.original_value,quality_code=r.quality_code,raw_token=match.OBS_VALUE.iloc[0],verified_in_raw=True,raw_file=raw,sha256=r.sha256))
    pd.DataFrame(checked).to_csv(ROOT/'notes/jodi_negative_source_review.csv',index=False)
    issues=pd.read_csv(ROOT/'logs/jodi_validation_issues.csv',keep_default_na=False)
    issues.groupby(['geography_id','series_id','issue']).size().reset_index(name='flags').to_csv(ROOT/'notes/jodi_flag_summary.csv',index=False)
    result=dict(negative_values=len(negatives),negative_raw_checks='passed',issue_counts=issues.issue.value_counts().to_dict(),interpretation='Source values retained; verification confirms parsing, not economic correctness; accounting/category issues remain for research review')
    (ROOT/'logs/jodi_source_review.json').write_text(json.dumps(result,indent=2)); print(json.dumps(result,indent=2))
if __name__=='__main__': main()
