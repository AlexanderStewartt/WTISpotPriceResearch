"""Summarize coverage and preserved official country notes, offline."""
from src.collectors.common import ROOT
import pandas as pd,json
def main():
    cov=pd.read_csv(ROOT/'notes/jodi_coverage.csv',keep_default_na=False)
    priority=['CN','IN','DE','FR','GB','IT','ES','JP','KR','CA','US']
    cov[cov.geography_id.isin(priority)].to_csv(ROOT/'notes/jodi_priority_coverage.csv',index=False)
    notes=pd.read_csv(ROOT/'notes/jodi_country_notes.csv',keep_default_na=False)
    lines=['# Priority economy definition review','','Exact official notes are preserved in `jodi_country_notes.csv`; these excerpts are not a harmonization. Country notes may describe historical practices and should be read together with current assessment codes.','']
    for geo in priority:
        lines += ['## '+geo,'']
        g=notes[notes.geography_id.eq(geo)]
        if g.empty: lines+=['No country-specific metadata recovered; do not assume standard coverage.','']
        for r in g.itertuples(index=False):
            if 'country specific' in r.note_type.lower() or 'outstanding' in r.note_type.lower(): lines += [r.organization+' — '+r.note_type+': '+r.note.replace('\\n','\n'),'']
    (ROOT/'notes/priority_country_definitions.md').write_text('\n'.join(lines),encoding='utf8')
    summary=cov.groupby('geography_id').agg(series=('series_id','size'),valid=('valid','sum'),candidate_series=('initial_candidate','sum')).reset_index()
    summary.to_csv(ROOT/'notes/jodi_economy_assessment.csv',index=False)
    issues=pd.read_csv(ROOT/'logs/jodi_validation_issues.csv',keep_default_na=False)
    counts=issues.groupby(['geography_id','series_id','issue']).size().unstack(fill_value=0).reset_index()
    screen=cov.merge(counts,on=['geography_id','series_id'],how='left')
    for col in ['negative_source_review','component_exceeds_parent_review','change_over_100pct_review']:
        if col not in screen: screen[col]=0
        screen[col]=screen[col].fillna(0).astype(int)
    screen['requires_accounting_review']=screen.negative_source_review.gt(0)|screen.component_exceeds_parent_review.gt(0)
    screen['candidate_without_accounting_flags']=screen.initial_candidate & ~screen.requires_accounting_review
    screen.to_csv(ROOT/'notes/jodi_research_screen.csv',index=False)
    d=pd.read_csv(ROOT/'data/processed/international/jodi_latest.csv',usecols=['original_value','quality_code','status_code','original_unit','period','geography_id'],keep_default_na=False)
    print(json.dumps(dict(economies=len(summary),economies_with_numeric= int((summary.valid>0).sum()),economies_with_candidates=int((summary.candidate_series>0).sum()),start=d.period.min(),end=d.period.max(),rows=len(d),units=d.original_unit.value_counts().to_dict(),quality=d.quality_code.value_counts().to_dict(),status=d.status_code.value_counts().to_dict()),indent=2))
if __name__=='__main__': main()
