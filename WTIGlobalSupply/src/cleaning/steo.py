"""Supply-only vintage extraction, conservative availability and comparable revisions."""
import calendar
import hashlib
import io
import json
import re
import tempfile
from pathlib import Path
import numpy as np
import openpyxl
import pandas as pd
import pycountry
import pymupdf
import xlrd
from bs4 import BeautifulSoup
from src.collectors.common import ROOT
from src.collectors.steo import OUT,MONTHS

MISSING={'','-','--','na','n/a','nan','none','null'}
FIELDS=['release_id','issue_period','release_date','release_time','release_timezone','timing_precision',
    'availability_date','availability_status','forecast_completion_date','source','source_series_id','native_series_id',
    'entity_id','entity_name','entity_kind','target_period','frequency','reported_value','original_value',
    'original_unit','value_mbd','unit','product_definition','definition_regime','observation_type',
    'native_value_status','native_history_flag','classification_evidence','missingness_flag','methodology_flag','source_sheet',
    'source_cell','download_url','retrieved_at','raw_path','raw_sha256','timing_evidence_url']
NAME_ALIASES={'U.S. (50 States)':'USA','United States':'USA','U.S.':'USA','U.S. total':'USA',
    'Russia':'RUS','South Sudan':'SSD','Iran':'IRN','Vietnam':'VNM','Venezuela':'VEN','Bolivia':'BOL',
    'Korea, South':'KOR','South Korea':'KOR','Turkiye':'TUR','Turkey':'TUR','Taiwan':'TWN',
    'Congo (Brazzaville)':'COG','Congo-Brazzaville':'COG','Congo':'COG','Burma':'MMR',
    "Cote d'Ivoire":'CIV','United Kingdom':'GBR'}
DATE_RE=r'(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+\d{4}'

def numeric(value):
    if value is None or str(value).strip().lower() in MISSING:return np.nan
    try:result=float(value)
    except (TypeError,ValueError):raise ValueError('Unrecognized STEO supply numeric value') from None
    if not np.isfinite(result) or result<0:raise ValueError('Nonfinite or negative STEO production value')
    return result

def period(value):
    if not isinstance(value,(int,float)) or not np.isfinite(value) or abs(value-round(value))>1e-6:return None
    token=str(int(value))
    if not re.fullmatch(r'(19|20)\d{2}(0[1-9]|1[0-2])',token):return None
    return token[:4]+'-'+token[4:]

class Workbook:
    def __init__(self,path):
        self.xlsx=path.suffix.lower()=='.xlsx'
        if self.xlsx:
            self.book=openpyxl.load_workbook(path,data_only=True,read_only=True)
            self.names=self.book.sheetnames
            self.tables={}
        else:
            self.book=xlrd.open_workbook(path,formatting_info=True,logfile=io.StringIO())
            self.names=self.book.sheet_names()
    def shape(self,sheet):
        if self.xlsx:
            if sheet not in self.tables:
                self.tables[sheet]=[[(x.value,bool(x.font.bold) if x.font else False,bool(x.font.italic) if x.font else False) for x in row] for row in self.book[sheet].iter_rows()]
            rows=self.tables[sheet]
            return len(rows),max((len(r) for r in rows),default=0)
        s=self.book[sheet] if self.xlsx else self.book.sheet_by_name(sheet)
        return (s.max_row,s.max_column) if self.xlsx else (s.nrows,s.ncols)
    def cell(self,sheet,r,c):
        if self.xlsx:
            self.shape(sheet)
            rows=self.tables[sheet]
            return rows[r][c] if r<len(rows) and c<len(rows[r]) else (None,False,False)
        s=self.book.sheet_by_name(sheet)
        if r>=s.nrows or c>=s.ncols:return None,False,False
        x=s.cell(r,c)
        v=None if x.ctype in [xlrd.XL_CELL_EMPTY,xlrd.XL_CELL_BLANK] else x.value
        f=self.book.font_list[self.book.xf_list[s.cell_xf_index(r,c)].font_index]
        return v,bool(f.bold),bool(f.italic)
    def row(self,sheet,r):return [self.cell(sheet,r,c)[0] for c in range(self.shape(sheet)[1])]
    def close(self):
        if self.xlsx:self.book.close()

def pdf_text(ref):
    if not ref:return ''
    with pymupdf.open(ROOT/ref['raw_path']) as doc:return ' '.join(' '.join(p.get_text().split()) for p in doc)

def completion(workbook,text):
    if workbook and 'Dates' in workbook.names:
        for r in range(min(workbook.shape('Dates')[0],12)):
            row=workbook.row('Dates',r)
            if 'modeling and analysis completion' in str(row[0]).lower():
                token=next((re.search(DATE_RE,str(v)) for v in row[1:] if re.search(DATE_RE,str(v))),None)
                if token:return pd.Timestamp(token[0]).date().isoformat(),'workbook_Dates_modeling_analysis_completion'
    m=re.search(r'(?:completed modeling and analysis for this report on|Forecast [Cc]ompleted:)\s*(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)?\s*('+DATE_RE+')',text,re.I)
    if m:return pd.Timestamp(m[1]).date().isoformat(),'explicit_report_completion_statement'
    return '','not_supplied_or_not_established'

def timing(release,notice):
    out=dict(release,availability_date=release['release_date'],availability_status='dated_archived_issue_no_known_reposting',
        correction_notice_date='',correction_timing_evidence='',correction_time_text='',correction_timezone='',
        original_first_posting_guaranteed=False)
    if release['release_date_review_flag']:
        out.update(availability_date='',availability_status='archive_date_requires_review')
    if release['notice_url']:
        if not notice:
            return dict(out,availability_date='',availability_status='correction_notice_not_retrieved')
        soup=BeautifulSoup((ROOT/notice['raw_path']).read_bytes(),'html.parser')
        head=next((x for x in soup.find_all(['h1','h2']) if 'Outlook Notice' in x.get_text()),None)
        if head is None:return dict(out,availability_date='',availability_status='correction_notice_format_unresolved')
        # Isolate the notice body, excluding the live site's current-release header.
        body=' '.join(head.parent.get_text(' ',strip=True).split())
        m=re.search(r'Released:\s*('+DATE_RE+')',body,re.I)
        if not m:return dict(out,availability_date='',availability_status='correction_notice_date_unresolved',correction_timing_evidence=body)
        corrected=pd.Timestamp(m[1]).date().isoformat()
        # A later explicit repost date supersedes the notice date; never parse target
        # years or filenames as availability dates.
        repost=re.findall(r'(?:reposted|corrected|updated|republished)[^.]{0,100}?on\s*(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)?[,]?\s*('+DATE_RE+')',body,re.I)
        corrected=max([corrected]+[pd.Timestamp(x).date().isoformat() for x in repost])
        out.update(correction_notice_date=corrected,correction_timing_evidence=body,
            correction_raw_path=notice['raw_path'],correction_raw_sha256=notice['sha256'])
        if corrected<release['release_date']:
            out.update(availability_date='',availability_status='correction_date_precedes_release_requires_review')
        else:
            out.update(availability_date=corrected,availability_status='conservative_whole_artifact_reposting_date')
    return out

def geography(label,code,sheet):
    label=str(label).strip()
    if label in NAME_ALIASES:return NAME_ALIASES[label],label,'country'
    try:c=pycountry.countries.lookup(label);return c.alpha_3,label,'country'
    except LookupError:pass
    if code=='papr_world':return 'WORLD',label,'world'
    if re.search(r'opec|oecd|world|total|other|africa|america|europe|eurasia|soviet|asia|oceania|middle east',label,re.I) or code.startswith(('t3b_papr_','copr_opec')):
        return 'STEO:'+code,label,'aggregate'
    return 'STEO:'+code,label,'unclassified_geography'

def membership_fingerprint(text,group):
    # Compare the explicitly printed membership paragraph, not a present-day roster.
    match=re.search(r'\b'+group+r'\s*=\s*([^\n]+)',text,re.I)
    if not match:return 'membership_not_established'
    phrase=match[1]
    for marker in ['Notes:','Historical data:','Forecasts:','OPEC+ =','OECD =','OPEC =']:
        phrase=phrase.split(marker)[0]
    # Membership is a list, not substring matching (Guinea != Equatorial Guinea).
    phrase=phrase.split(':',1)[-1]
    aliases=dict(NAME_ALIASES,**{'Czech Republic':'CZE','Slovakia':'SVK'})
    found=set()
    for token in re.split(r',|;|\band\b',phrase):
        name=token.strip(' .')
        if not name:continue
        if name in aliases:found.add(aliases[name]);continue
        try:found.add(pycountry.countries.lookup(name).alpha_3)
        except LookupError:return 'membership_not_established'
    return ','.join(sorted(found)) if found else 'membership_not_established'

def extract(release,refs):
    ref=refs.get('workbook')
    wb=Workbook(ROOT/ref['raw_path']) if ref else None
    try:return _extract(release,refs,wb)
    finally:
        if wb:wb.close()

def _extract(release,refs,wb):
    ref=refs.get('workbook');text=pdf_text(refs.get('pdf'))
    done,evidence=completion(wb,text)
    info=timing(release,refs.get('notice'))
    info.update(forecast_completion_date=done,completion_evidence=evidence,
        pdf_raw_path=refs.get('pdf',{}).get('raw_path',''),pdf_raw_sha256=refs.get('pdf',{}).get('sha256',''))
    if done and done>release['release_date']:
        info.update(availability_date='',availability_status='completion_after_release_requires_review')
    if not wb:return [],dict(info,parse_status='pdf_only_no_monthly_machine_file',rows=0)
    records={};modern=any(s.lower()=='3atab' for s in wb.names)
    date_map={}
    if modern and 'Dates' in wb.names:
        for r in range(wb.shape('Dates')[0]):
            row=wb.row('Dates',r)
            if any('DATEX' in str(v) for v in row[:2]):
                date_map={c:period(v) for c,v in enumerate(row) if period(v)}
                if date_map:break
        if not date_map:raise ValueError('STEO Dates monthly header not established')
        sheets=[s for wanted in ['3btab','3ctab','3atab','4atab'] for s in wb.names if s.lower()==wanted]
        fmt='table_workbook_bold_italic'
    elif modern:
        # Older table files expose explicit year/month headers without a Dates tab.
        header=next(s for s in wb.names if s.lower()=='3atab')
        year=None
        for c in range(wb.shape(header)[1]):
            y=wb.cell(header,2,c)[0];m=str(wb.cell(header,3,c)[0])
            if isinstance(y,(int,float)) and y==int(y) and 1900<=y<=2100:year=int(y)
            month_tokens=[x[:3] for x in MONTHS]
            if m in month_tokens:
                if year is None:raise ValueError('Monthly column lacks explicit year header')
                date_map[c]=f'{year}-{month_tokens.index(m)+1:02d}'
        if not date_map:raise ValueError('Explicit table monthly headers absent')
        sheets=[s for wanted in ['3btab','3ctab','3atab','4atab'] for s in wb.names if s.lower()==wanted]
        fmt='table_native_year_month_headers_bold_italic'
    else:
        sheets=[s for s in wb.names if s.strip().lower() in ['petroleum','petroleum us']]
        fmt='legacy_analysis_workbook_unmarked'
        if not sheets:
            wb.close();return [],dict(info,parse_status='unsupported_workbook_layout',rows=0)
        for r in range(min(10,wb.shape(sheets[0])[0])):
            row=wb.row(sheets[0],r)
            if str(row[0]).strip().upper()=='DATEX':date_map={c:period(v) for c,v in enumerate(row) if period(v)};break
        if not date_map:raise ValueError('Legacy monthly DATEX header missing')
    if len(set(date_map.values()))!=len(date_map):raise ValueError('Duplicate target-month headers')
    if set(pd.period_range(min(date_map.values()),max(date_map.values()),freq='M').astype(str))!=set(date_map.values()):raise ValueError('Internal target-month header gap')
    # Workbook footnote continuation rows retain reading order across PDF pages.
    membership_text=' '.join(str(v) for s in wb.names if s.lower()=='3atab' for r in range(wb.shape(s)[0]) for v in wb.row(s,r)[:2] if v is not None)
    memberships={g:membership_fingerprint(membership_text,g) for g in ['OPEC','OECD']}
    history_flags={}
    if 'Dates' in wb.names:
        for r in range(wb.shape('Dates')[0]):
            if str(wb.cell('Dates',r,1)[0]).strip()=='Historical':
                history_flags={c:wb.cell('Dates',r,c)[0] for c in date_map}
                break
    for sheet in sheets:
        rows,cols=wb.shape(sheet)
        sheet_text=' '.join(str(v) for r in range(rows) for v in wb.row(sheet,r)[:2] if v is not None)
        if modern and not re.search(r'million barrels per day',sheet_text,re.I):raise ValueError('Table production units not explicitly established')
        table_title=str(wb.cell(sheet,0,1)[0])
        for r in range(rows):
            native=str(wb.cell(sheet,r,0)[0] or '').strip();code=native.lower()
            selected=(code=='coprpus' if not modern or sheet.lower()=='4atab' else
                code.startswith(('papr_','t3b_papr_')) if sheet.lower() in ['3atab','3btab'] else
                code.startswith('copr_') and 'opecplus' not in code)
            if not selected or code in ['papr_nonopec_i_opecnc']:continue
            label=wb.cell(sheet,r,1)[0]
            if label is None:raise ValueError('Selected series label absent')
            if not modern and not re.search(r'MMBD|million barrels',str(label),re.I):raise ValueError('Legacy COPRPUS units not confirmed')
            if code=='coprpus':entity,name,kind='USA','United States','country';definition='crude_plus_lease_condensate'
            else:
                entity,name,kind=geography(label,code,sheet)
                definition='crude_only' if code.startswith('copr_') else 'petroleum_and_other_liquids'
            regime=definition
            if kind!='country' and ('opec' in code or sheet.lower()=='3btab'):
                regime+='|OPEC_members:'+memberships['OPEC']
            if kind!='country' and 'oecd' in code:regime+='|OECD_members:'+memberships['OECD']
            # Conservative separation across naming/scope transitions in liquids tables.
            if definition=='petroleum_and_other_liquids':
                regime+='|'+('petroleum_other_liquids_title' if 'petroleum and other' in table_title.lower() else 'older_oil_liquid_fuels_title')
                if entity=='USA':regime+='|'+('renewable_fuels_scope_2021_onward' if release['issue_period']>='2021-01' else 'earlier_renewables_scope')
            for c,target in date_map.items():
                if c>=cols:raise ValueError('Series target column absent from workbook')
                original,bold,italic=wb.cell(sheet,r,c);value=numeric(original)
                native_status='historical_bold' if bold and not italic else ('estimate_or_forecast_italic' if italic else 'unmarked')
                missing='source_missing_value' if pd.isna(value) else ''
                if target<release['issue_period']:
                    obs_type='reported_historical_estimate';basis='past_target_in_archived_STEO; native_typography_retained; not_first_publication'
                elif history_flags.get(c)==0:
                    obs_type='agency_supply_forecast';basis='explicit_Dates_Historical_0_and_current_future_target; native_typography_retained'
                elif bold and not italic:
                    obs_type='classification_unresolved';basis='future_or_current_target_marked_historical_requires_review'
                elif native_status=='unmarked' and target==release['issue_period']:
                    obs_type='classification_unresolved';basis='legacy_release_month_nowcast_or_forecast_not_separable'
                else:
                    obs_type='agency_supply_forecast';basis=('report_estimate_forecast_typography_and_current_future_target' if italic else 'published_STEO_future_production_target; legacy_typography_unmarked')
                if definition=='crude_only' and kind=='country' and pd.isna(value) and target>=release['issue_period']:
                    obs_type='unpublished_forecast_slot';missing='individual_OPEC_forecast_not_published';basis='explicit_report_note_no_individual_OPEC_forecasts'
                item={k:info.get(k,'') for k in FIELDS}
                item.update(source_series_id='STEO:'+code+':M',native_series_id=native,entity_id=entity,entity_name=name,entity_kind=kind,
                    target_period=target,frequency='monthly',reported_value=value,original_value='' if original is None else str(original),
                    original_unit='million barrels per day' if modern else 'MMBD',value_mbd=value,unit='million_barrels_per_day',
                    product_definition=definition,definition_regime=regime,observation_type=obs_type,native_value_status=native_status,native_history_flag=history_flags.get(c,''),
                    classification_evidence=basis,missingness_flag=missing,
                    methodology_flag=fmt+(';geography_requires_review' if kind=='unclassified_geography' else '')+(';total_row_bold_not_historical_source_dates_flag_used' if target>=release['issue_period'] and bold and not italic and history_flags.get(c)==0 else ''),
                    source_sheet=sheet,source_cell=f'{openpyxl.utils.get_column_letter(c+1)}{r+1}',
                    download_url=ref['download_url'],retrieved_at=ref['retrieved_at'],raw_path=ref['raw_path'],raw_sha256=ref['sha256'])
                key=(code,target)
                if key in records:
                    prev=records[key]['reported_value']
                    if not ((pd.isna(prev) and pd.isna(value)) or (pd.notna(prev) and pd.notna(value) and abs(prev-value)<1e-8)):
                        raise ValueError('Duplicate native series across tables has inconsistent values')
                    continue
                records[key]=item
    wb.close()
    return list(records.values()),dict(info,parse_status=fmt,rows=len(records),opec_membership_as_printed=memberships['OPEC'],oecd_membership_as_printed=memberships['OECD'])

def revisions(forecasts,releases):
    keys=['source_series_id','entity_id','target_period','frequency','product_definition']
    if forecasts.empty:return pd.DataFrame()
    f=forecasts[forecasts.value_mbd.notna()].sort_values(keys+['issue_period']).copy()
    groups=f.groupby(keys,dropna=False)
    for col in ['release_id','issue_period','release_date','availability_date','value_mbd','definition_regime','raw_path','raw_sha256']:
        f['previous_'+col]=groups[col].shift()
    f=f[f.previous_release_id.notna()].copy()
    f['consecutive_monthly_issues']=[pd.Period(a,freq='M').ordinal-pd.Period(b,freq='M').ordinal==1 for a,b in zip(f.issue_period,f.previous_issue_period)]
    f['comparable_definition']=f.definition_regime.eq(f.previous_definition_regime) & ~f.definition_regime.str.contains('membership_not_established',na=True)
    # Other regional/subset memberships were not independently established.
    # Keep their forecasts, but do not advertise their revisions as comparable.
    kinds=f.get('entity_kind',pd.Series('country',index=f.index))
    f['comparable_definition'] &= ~((kinds.eq('aggregate') & ~f.source_series_id.str.contains('opec|oecd',case=False)) | kinds.eq('unclassified_geography'))
    f['availability_order_verified']=f.availability_date.fillna('').ne('') & f.previous_availability_date.fillna('').ne('') & f.availability_date.fillna('').gt(f.previous_availability_date.fillna(''))
    valid=f.consecutive_monthly_issues & f.comparable_definition & f.availability_order_verified
    f['revision_mbd']=np.where(valid,f.value_mbd-f.previous_value_mbd,np.nan)
    f['pair_status']=np.where(valid,'comparable_successive_forecasts','excluded_gap_definition_or_availability')
    f['interpretation']='agency forecast revision; not a market surprise'
    cols=keys+['release_id','issue_period','release_date','availability_date','previous_release_id','previous_issue_period','previous_release_date','previous_availability_date',
        'value_mbd','previous_value_mbd','revision_mbd','unit','definition_regime','previous_definition_regime','consecutive_monthly_issues','comparable_definition',
        'availability_order_verified','pair_status','interpretation','raw_path','raw_sha256','previous_raw_path','previous_raw_sha256']
    return f[cols]

def available_before(frame,prediction_date):
    """Unknown intraday timing: allow only a fully preceding publication day."""
    cutoff=pd.Timestamp(prediction_date).date().isoformat()
    valid=frame.availability_date.fillna('').ne('') & frame.availability_date.fillna('').lt(cutoff)
    return frame[valid].copy()

def build(run,pilot=False):
    OUT.mkdir(parents=True,exist_ok=True)
    refmap={}
    for a in run['artifacts']:refmap.setdefault(a['release_id'],{})[a['artifact_kind']]=a
    releases=[];coverage=[];counts={};nonmissing={};series_info={};errors=[]
    # Stream release frames to staging files, avoiding retaining a million row dicts.
    destination=OUT/'pilot' if pilot else OUT;destination.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='build_',dir=destination) as folder:
        stage=Path(folder)
        table_names=['reported_estimates','published_forecasts','unavailable_or_unclassified']
        for name in table_names:pd.DataFrame(columns=FIELDS).to_csv(stage/(name+'.csv'),index=False)
        for n,release in enumerate(run['releases'],1):
            refs=refmap.get(release['release_id'],{})
            try:
                rows,info=extract(release,refs)
                frame=pd.DataFrame(rows,columns=FIELDS)
                if frame.duplicated(['release_id','source_series_id','target_period']).any():raise ValueError('Duplicate vintage/series/target key')
                if not frame.empty:
                    if not frame.unit.eq('million_barrels_per_day').all():raise ValueError('Mixed supply units')
                    if not np.allclose(frame.reported_value,frame.value_mbd,equal_nan=True):raise ValueError('Unjustified unit transformation')
                    if frame.source_series_id.str.contains(r'patc|pasc|padi|copc|cops|price',case=False).any():raise ValueError('Out-of-scope series selected')
                    pieces={'reported_estimates':frame[frame.observation_type.eq('reported_historical_estimate')],
                            'published_forecasts':frame[frame.observation_type.eq('agency_supply_forecast')],
                            'unavailable_or_unclassified':frame[~frame.observation_type.isin(['reported_historical_estimate','agency_supply_forecast'])]}
                    for name,part in pieces.items():
                        part.to_csv(stage/(name+'.csv'),index=False,mode='a',header=False)
                        counts[name]=counts.get(name,0)+len(part);nonmissing[name]=nonmissing.get(name,0)+int(part.value_mbd.notna().sum())
                    for (id,definition),part in frame.groupby(['source_series_id','product_definition']):
                        coverage.append({'release_id':release['release_id'],'issue_period':release['issue_period'],'series_id':id,
                            'entity_id':part.entity_id.iloc[0],'entity_name':part.entity_name.iloc[0],'entity_kind':part.entity_kind.iloc[0],
                            'product_definition':definition,'target_start':part.target_period.min(),'target_end':part.target_period.max(),
                            'rows':len(part),'numeric_values':int(part.value_mbd.notna().sum()),'missing_values':int(part.value_mbd.isna().sum()),
                            'numeric_forecasts':int((part.observation_type.eq('agency_supply_forecast') & part.value_mbd.notna()).sum()),
                            'unpublished_forecast_slots':int(part.observation_type.eq('unpublished_forecast_slot').sum())})
                        series_info[(id,definition)]={'source_series_id':id,'native_series_id':part.native_series_id.iloc[0],
                            'entity_id':part.entity_id.iloc[0],'entity_name':part.entity_name.iloc[0],'entity_kind':part.entity_kind.iloc[0],
                            'product_definition':definition,'frequency':'monthly','unit':'million_barrels_per_day'}
            except (ValueError,KeyError,StopIteration,OSError) as exc:
                errors.append({'release_id':release['release_id'],'error_type':type(exc).__name__,'reason':str(exc)[:200]})
                info=timing(release,refs.get('notice'));info.update(parse_status='parse_failed_quarantined',rows=0,forecast_completion_date='')
            releases.append(info)
            if n%20==0 or n==len(run['releases']):print(f'STEO cleaning: {n}/{len(run["releases"])} issues; parse failures {len(errors)}.',flush=True)
        for name in table_names:(stage/(name+'.csv')).replace(destination/(name+'.csv'))
    r=pd.DataFrame(releases).fillna('');r.to_csv(destination/'releases.csv',index=False)
    pd.DataFrame(run['artifacts']).to_csv(destination/'source_artifacts.csv',index=False)
    pd.DataFrame(errors,columns=['release_id','error_type','reason']).to_csv(destination/'parse_failures.csv',index=False)
    pd.DataFrame(run['failures'],columns=['release_id','artifact_kind','download_url','status']).to_csv(destination/'download_failures.csv',index=False)
    cov=pd.DataFrame(coverage);cov.to_csv(destination/'coverage_by_release_series.csv',index=False)
    pd.DataFrame(series_info.values()).to_csv(destination/'series_inventory.csv',index=False)
    if len(cov):
        cov.groupby(['series_id','entity_id','entity_name','entity_kind','product_definition']).agg(first_issue=('issue_period','min'),last_issue=('issue_period','max'),vintages=('release_id','nunique'),rows=('rows','sum'),numeric_values=('numeric_values','sum'),missing_values=('missing_values','sum'),numeric_forecasts=('numeric_forecasts','sum'),unpublished_forecast_slots=('unpublished_forecast_slots','sum')).reset_index().to_csv(destination/'coverage_by_series.csv',index=False)
    forecasts=pd.read_csv(destination/'published_forecasts.csv',dtype={'target_period':str,'availability_date':str},low_memory=False)
    rev=revisions(forecasts,r);rev.to_csv(destination/'forecast_revision_pairs.csv',index=False)
    if not rev.empty:rev[rev.pair_status.eq('comparable_successive_forecasts')].to_csv(destination/'forecast_revisions.csv',index=False)
    expected=pd.period_range(run['selection']['start'],max(x['issue_period'] for x in run['releases']),freq='M').astype(str)
    absent=sorted(set(expected)-set(r.issue_period)) if not pilot else []
    pd.DataFrame([{'issue_period':m,'status':'not_listed_in_retrieved_official_archive','release_date':''} for m in absent],columns=['issue_period','status','release_date']).to_csv(destination/'missing_releases.csv',index=False)
    # Demonstration has no price target or fixed forecast horizon. It excludes the
    # same-day February release, includes only the preceding January vintage.
    demo=available_before(forecasts,'2024-02-06')
    demo=demo[demo.source_series_id.isin(['STEO:coprpus:M','STEO:papr_world:M']) & demo.target_period.eq('2024-06')]
    demo.sort_values('issue_period').groupby('source_series_id').tail(1).to_csv(destination/'availability_demo_2024_02_06.csv',index=False)
    protected=ROOT/'logs/steo_review/production_hashes.json'
    checked=0
    if protected.exists():
        for path,digest in json.loads(protected.read_text()).items():
            if hashlib.sha256((ROOT/path).read_bytes()).hexdigest()!=digest:raise ValueError('Existing production source/output changed')
            checked+=1
    summary={'status':'validated_with_documented_gaps','source':'EIA archived STEO','release_count':len(r),
        'first_issue':r.issue_period.min(),'last_issue':r.issue_period.max(),'artifacts_collected':len(run['artifacts']),
        'machine_files_collected':sum(a['artifact_kind']=='workbook' for a in run['artifacts']),
        'pdf_only_releases':int(r.parse_status.eq('pdf_only_no_monthly_machine_file').sum()),
        'parse_failures':len(errors),'download_failures':len(run['failures']),'missing_listed_releases':absent,
        'rows_by_table':counts,'numeric_rows_by_table':nonmissing,'series_definition_combinations':len(series_info),
        'comparable_forecast_revisions':int(rev.pair_status.eq('comparable_successive_forecasts').sum()) if len(rev) else 0,
        'excluded_revision_pairs':int(rev.pair_status.ne('comparable_successive_forecasts').sum()) if len(rev) else 0,
        'original_release_timing_precision':'date','intraday_release_timestamps_verified':0,
        'correction_notice_releases':int(r.notice_url.ne('').sum()),
        'unresolved_availability_releases':int(r.availability_date.eq('').sum()),
        'forecast_completion_dates_supplied':int(r.forecast_completion_date.ne('').sum()),
        'original_first_posting_guaranteed':False,'protected_production_files_verified':checked,
        'run_manifest':run.get('run_manifest',''),'collector_completed_at':run['completed_at'],
        'module_semantics':'reported archived vintages; agency forecasts are not market consensus; no current revised values backdated'}
    (destination/'validation_summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    return summary
