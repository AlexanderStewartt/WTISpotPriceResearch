"""Whole-packet, best-effort mapping and quantitative/proxy expectation features.

Evidence wins over generated notes. Notes resolve shorthand, never override an explicit
contradiction. Every retained packet is audited; no source is edited and no LLM is called.
"""
from __future__ import annotations
import hashlib
import json
import re
from collections import Counter,defaultdict
from pathlib import Path
from urllib.parse import urlparse
import numpy as np
import pandas as pd

from build_monthly_projections import ROOT,PACKETS,MAPPING,DEFAULT_DATA,quantity,number,parse_span,text,digest
from packet_quantity_semantics import MENTION,COUNTRIES,normalized_unit
from linear_endpoints import TEMPORAL,endpoint_date,linear_value

OUT=ROOT/'PacketIntegration/monthly_projection_v4_best_effort'
FLOW='million barrels/day'
EXTRA={'supply_global_liquids':('global_liquids_production_raw',FLOW),
       'stocks_us_gasoline':('gasoline_stock_raw','million barrels'),
       'stocks_us_distillate':('distillate_stock_raw','million barrels')}
NEG=r'\b(?:fall|fell|declin|decreas|reduc|cut|contract|drop|plung|plummet|shrink|loss|lose|lost)\w*'
POS=r'\b(?:grow|grew|grown|growth|increas|ris|rose|rais|gain|expand|expansion|add|climb|surge|boost)\w*'
COUNTRY_PATTERNS={**COUNTRIES,'IRN':r'\biran(?:ian)?\b','VEN':r'\bvenezuel(?:a|an)\b',
    'MEX':r'\bmexic(?:o|an)\b','KAZ':r'\bkazakh(?:stan)?\b','NGA':r'\bnigeri(?:a|an)\b',
    'LBY':r'\bliby(?:a|an)\b','DZA':r'\balgeri(?:a|an)\b','KWT':r'\bkuwait(?:i)?\b',
    'OMN':r'\boman(?:i)?\b','IDN':r'\bindonesi(?:a|an)\b','ARG':r'\bargentin(?:a|e|ian)\b',
    'AUS':r'\baustrali(?:a|an)\b','FRA':r'\b(?:france|french)\b','ESP':r'\bspain|spanish\b',
    'ITA':r'\bital(?:y|ian)\b','TUR':r'\bturk(?:ey|ish)\b'}


def clean(s):return re.sub(r'\s+',' ',text(s).lower().replace('\u2212','-').replace('\u2013','-'))
def slug(s):return re.sub(r'[^a-zA-Z0-9]+','_',s).strip('_')


def quotes_of(p):
    return list(dict.fromkeys(text(e.get('quote')) for e in p.get('evidence',[]) if isinstance(e,dict) and text(e.get('quote'))))


def numeric_mentions(quote):
    """Read printed numbers/units; keep unit dimensions separate."""
    q=clean(quote);out=[]
    for m in MENTION.finditer(q):
        unit=normalized_unit(m.group('u'))
        unit='thousand barrels per day' if unit in ('thousands of barrels per day','thousands barrels per day') else unit
        bases=('percent',) if '%' in unit or unit.startswith('percent') else (FLOW,'million barrels','dollars/barrel')
        for base in bases:
            try:
                n,mode=quantity(dict(number_text=m.group('n'),units_text=unit),base,'change')
                out.append(dict(n=n,mode=mode,unit=base,start=m.start(),end=m.end(),raw_n=float(m.group('n').replace(',','')),raw_unit=unit,q=q))
                break
            except ValueError:pass
    return out


def match_number(p,quotes):
    raw=text((p.get('quantity') or {}).get('number_text'))
    nums=re.findall(r'[+-]?(?:\d[\d,]*(?:\.\d+)?|\.\d+)',raw)
    nums=[float(x.replace(',','')) for x in nums]
    # A single number embedded in "about 1%" or "almost 2 million b/d" is recoverable.
    desired=nums[0] if len(nums)==1 else None
    converted=[]
    for base in (FLOW,'million barrels','percent','dollars/barrel'):
        try:converted.append((base,*quantity(p.get('quantity'),base,'change')))
        except ValueError:pass
    mentions=[m for q in quotes for m in numeric_mentions(q)]
    matches=[]
    for m in mentions:
        exact=any(base==m['unit'] and mode==m['mode'] and np.isclose(abs(n),abs(m['n']),rtol=1e-6,atol=1e-9) for base,n,mode in converted)
        raw_match=desired is not None and np.isclose(abs(desired),abs(m['raw_n']),rtol=1e-6,atol=1e-9)
        if exact or raw_match:
            before=m['q'][:m['start']];after=m['q'][m['end']:]
            # Avoid the old value in "FROM x TO y" and previous-year comparisons.
            baseline=bool(re.search(r'\b(?:from|versus|compared with|compared to)\s*$',before))
            forward=bool(re.search(r'forecast|expect|project|will|set to|outlook|anticipat',before[-240:]+' '+after[:90]))
            matches.append((int(exact)*4+int(forward)*2-int(baseline)*5,m))
    if matches:
        best=max(matches,key=lambda x:x[0])[1]
        if re.search(r'\bfrom\s*$',best['q'][:best['start']]):
            targets=[m for m in mentions if m['q']==best['q'] and m['start']>best['end'] and m['unit']==best['unit']
                     and re.search(r'\bto\s*(?:about |around |nearly )*$',m['q'][best['end']:m['start']])]
            if len(targets)==1:return targets[0],'target_recovered_from_explicit_from_to_quote'
        return best,'number_and_units_from_supporting_quote'
    unique={(m['unit'],m['mode'],m['n']) for m in mentions}
    if len(unique)==1 and any(re.search(r'forecast|expect|project|will|set to|anticipat',m['q']) for m in mentions):
        return mentions[0],'single_explicit_forecast_quantity_recovered_from_quote'
    # No forced recovery of a different number when several quantities are present.
    return None,'quantity_not_unambiguously_supported_by_quote'


def context_for(p,mention,quotes):
    evidence=clean(' '.join(quotes))
    notes=clean(' '.join(text(p.get(k)) for k in ['mapping_notes','reader_reason_summary','source_reason_text','baseline_text','forecast_assumptions']))
    if mention:
        q=mention['q'];i=mention['start'];end=mention['end']
        before=q[max(0,i-240):i];after=q[end:end+160]
        cut=0
        for stop in re.finditer(r'[;!?]|\.\s+(?=[a-z])',before):
            if not re.search(r'\bu\.s$',before[max(0,stop.start()-4):stop.start()]):cut=stop.end()
        before=before[cut:]
        # Scope resolution uses the latest stated subject in this numerical neighbourhood.
        local=before+' '+after
    else:before=evidence[-240:];after='';local=evidence
    return evidence,notes,before,after,local


def resolve_scope(p,record,before,after,evidence,notes,shared_policy=False):
    original=p['signal_variable'];original_country=original.rsplit('_',1)[-1]
    regions=[(r'\bpermian\b','permian'),(r'\bbakken\b','bakken'),(r'\beagle ford\b','eagle_ford'),
             (r'\blower 48\b','lower48'),(r'\bnon-oecd\b','non_oecd'),(r'(?<!non-)\boecd\b','oecd'),
             (r'\bnon-opec\b','non_opec'),(r'\bemerging econom','emerging_economies'),
             (r'\b(?:producers )?outside (?:the )?alliance\b','non_opec_plus'),
             (r'\b(?:shale|tight oil)\b','shale_regions')]
    if shared_policy:return 'collective_policy','duplicate_country_mappings_share_collective_quote'
    if re.search(r'\b(?:these countries|their additional voluntary|opec\+|opec plus|opec and non-opec)\b',before[-180:]) and re.search(r'cut|adjustment',before+after):
        return 'opec_plus','explicit_collective_policy'
    locations=[(m.start(),country) for country,pattern in COUNTRY_PATTERNS.items() for m in re.finditer(pattern,before)
               if not re.search(r'(?:driven by|led by|supported by|especially|notably|because of)\s*$',before[:m.start()])]
    locations += [(m.start(),region) for pattern,region in regions for m in re.finditer(pattern,before)]
    globals_=list(re.finditer(r'\b(?:global|world(?:wide)?)\b',before))
    if locations and (not globals_ or max(locations)[0]>globals_[-1].start()):return max(locations)[1],'explicit_country_subject'
    if globals_:return 'world','explicit_global_subject'
    if re.search(r'\b(?:opec)\b',before[-140:]):return 'opec','explicit_opec_subject'
    if re.search(r'\b(?:kingdom|saudi)\b|المملكة|السعودية',evidence):return 'SAU','kingdom_or_saudi_context'
    host=(urlparse(record.get('source_url') or '').hostname or '').lower()
    if ('eia.gov'==host or host.endswith('.eia.gov')) and re.search(r'domestic|u\.s\.|united states',evidence+' '+notes):
        return 'USA','EIA_domestic_or_US_packet_context'
    if original_country in COUNTRIES:
        # Original mapping may resolve pronouns, unless a conflicting explicit subject won above.
        return original_country,'original_country_mapping_and_packet_context'
    if original.startswith(('outlook_demand_us_','outlook_refinery_us_','outlook_stocks_us_')):
        if ('iea.org' in host) and re.search(r'global|all regions|world',evidence):return 'world','IEA_explicit_global_context'
        return 'USA','original_US_mapping_and_packet_context'
    if 'global' in original:return 'world','original_global_mapping_and_packet_context'
    if 'opec' in original:return 'opec','original_opec_mapping_and_packet_context'
    if 'wti' in original:return 'USA','WTI_benchmark_context'
    return 'unspecified','scope_unresolved'


def resolve_measure(p,scope,before,after,evidence,notes,unit):
    original=p['signal_variable'];local=before[-180:]
    if not re.search(r'demand|consumption|production|supply|capacity|stock|inventor|refiner|price',local):local+=' '+after[:80]
    if unit=='percent' and (re.search(r'account(?:ing|s)? for|share of|portion of',before[-100:]) or re.search(r'^\s*of (?:the )?(?:growth|increase)',after)):
        return 'growth_share' if re.search(r'growth|increase',local+' '+after[:60]) else 'market_share'
    if re.search(r'displac|avoid|avert',local) and re.search(r'oil|demand',local+' '+after[:50]):return 'avoided_oil_demand'
    if re.search(r'\b(?:spr|strategic petroleum reserve)\b',local):return 'spr_release' if re.search(r'release|draw|sell',local) else 'spr_stocks'
    if re.search(r'call on opec|demand for opec crude',local):return 'call_on_opec_crude'
    if re.search(r'\b(?:price|prices|wti|brent)\b',local) and (unit=='dollars/barrel' or re.search(r'\$|dollar|per barrel|cents',local)):
        if re.search(r'\b(?:spread|premium|discount)\b',local):return 'price_spread'
        if re.search(r'\bbrent\b',before[-120:]) and not re.search(r'\bwti\b',before[-70:]):return 'brent_price'
        if re.search(r'gasoline|diesel|jet fuel',before[-120:]):return 'product_price'
        return 'wti_price' if 'wti' in original or re.search(r'wti|west texas',evidence+' '+notes) else 'oil_price'
    if re.search(r'\bspare (?:crude |oil |production )?capacity\b',local):return 'spare_capacity'
    if re.search(r'\bcapacity\b|طاقة',before[-160:]):
        return 'refinery_capacity' if re.search(r'refiner|distillation',local) else 'production_capacity'
    if re.search(r'\butili[sz]ation\b',local):return 'refinery_utilization'
    if re.search(r'\b(?:inventor\w*|stocks?)\b',local) and unit=='million barrels':
        if re.search(r'gasoline',local):return 'gasoline_stocks'
        if re.search(r'distillate|diesel|heating oil',local):return 'distillate_stocks'
        if re.search(r'cushing',local):return 'cushing_stocks'
        return 'crude_stocks' if re.search(r'crude|commercial',local) else 'oil_stocks'
    if re.search(r'\b(?:voluntary cuts?|production cuts?|output cuts?|production adjustments?|voluntary adjustments?|extend.*cut)\b|خفض|تخفيض',local):return 'production_policy_cut'
    if re.search(r'\b(?:refinery crude demand|refinery intake|refinery runs|refinery activity|refinery throughput|refinery.*intake|refinery.*inputs?|refiners.*runs)\b',local):
        return 'refinery_gross_inputs' if re.search(r'\bgross\b',local) else 'refinery_crude_inputs'
    if re.search(r'\b(?:surplus|deficit|supply-demand balance|supply demand balance)\b',local):return 'liquids_balance'
    if re.search(r'\b(?:imports?|exports?)\b',before[-100:]):return 'oil_imports' if 'import' in before[-100:] else 'oil_exports'
    # Prefer explicit demand/production subject nearest the number, not a different clause.
    demand=list(re.finditer(r'\b(?:demand|consumption|products supplied)\b',before))
    supply=list(re.finditer(r'\b(?:production|output|supply)\b',before))
    is_demand=bool(demand) and (not supply or demand[-1].start()>supply[-1].start())
    if is_demand:
        if re.search(r'gasoline',local):return 'gasoline_demand'
        if re.search(r'distillate|diesel',local):return 'distillate_demand'
        if re.search(r'jet|kerosene',local):return 'jet_demand'
        if re.search(r'petrochemical|naphtha|feedstock',local):return 'petrochemical_demand'
        if re.search(r'\brefiner',before[-100:]):return 'refinery_crude_inputs'
        return 'oil_demand'
    if supply:
        if re.search(r'crude oil and liquids|total liquids|liquid fuels|petroleum and other liquids|oil and other liquids|ngl',local):return 'liquids_supply'
        return 'liquids_supply' if scope=='world' and not re.search(r'\bcrude\b',before[-120:]) else 'crude_supply'
    # Clear packet context can identify what an isolated "it" or table fragment refers to.
    fallback={'demand_global_oil':'oil_demand','wti_price':'wti_price','global_liquids_balance_mbd':'liquids_balance',
              'opec_spare_capacity_mbd':'spare_capacity','refinery_us_utilization':'refinery_utilization',
              'refinery_us_operable_capacity':'refinery_capacity','refinery_us_gross_inputs':'refinery_gross_inputs',
              'refinery_us_crude_inputs_refiner_blender':'refinery_crude_inputs'}
    name=original.removeprefix('outlook_')
    if name in fallback:return fallback[name]
    if name.startswith('supply_'):return 'crude_supply'
    if name.startswith('intl_demand_') or name=='demand_us_total_petroleum':return 'oil_demand'
    if name.startswith('intl_stocks_') or name.startswith('stocks_'):return 'crude_stocks'
    if 'gasoline' in name:return 'gasoline_demand'
    if 'distillate' in name:return 'distillate_demand'
    if 'jet' in name:return 'jet_demand'
    return 'unspecified'


def direct_variable(scope,measure):
    if measure=='wti_price':return None  # Forecast prices become separate expectation inputs, never actual prices.
    if measure=='liquids_balance' and scope=='world':return 'global_liquids_balance_mbd'
    if measure=='spare_capacity' and scope in ('opec','opec_plus'):return 'opec_spare_capacity_mbd'
    if measure=='oil_demand':
        if scope=='world':return 'demand_global_oil'
        if scope=='USA':return 'demand_us_total_petroleum'
        if scope in ('JP','KR','DE','CN','IN','GB'):return 'intl_demand_'+scope
    if measure=='crude_supply' and scope in ('USA','CAN','SAU','RUS','IRQ','ARE','BRA','NOR'):return 'supply_'+scope
    if measure=='liquids_supply' and scope=='world':return 'supply_global_liquids'
    if scope=='USA':
        return {'gasoline_demand':'demand_us_finished_motor_gasoline','distillate_demand':'demand_us_distillate_fuel_oil',
                'jet_demand':'demand_us_kerosene_type_jet_fuel','crude_stocks':'stocks_us_commercial',
                'gasoline_stocks':'stocks_us_gasoline','distillate_stocks':'stocks_us_distillate','cushing_stocks':'stocks_cushing',
                'refinery_capacity':'refinery_us_operable_capacity','refinery_utilization':'refinery_us_utilization',
                'refinery_gross_inputs':'refinery_us_gross_inputs','refinery_crude_inputs':'refinery_us_crude_inputs_refiner_blender'}.get(measure)
    if measure=='crude_stocks' and scope in ('JP','KR','DE'):return 'intl_stocks_'+scope
    return None


def meaning_of(p,mention,before,after,evidence,measure):
    around=before[-160:]+' '+after[:80];n=mention['n'] if mention else None
    if measure in ('growth_share','market_share'):return 'level',0,'share_of_growth_or_market_not_growth_rate'
    if measure=='production_policy_cut':return 'policy',-1,'policy_magnitude_not_new_production_drop'
    if re.search(r'\b(?:from|versus|compared with|compared to)\s*$',before):return 'direction',0,'quantity_is_comparison_baseline'
    if re.search(r'\b(?:less|more|lower|higher) than (?:last|previous|earlier)',after[:70]) or (re.search(r'revis|downgrad|upgrad|outlook|forecast|growth',before[-160:]) and re.search(r'(?:down|up|revis\w*|downgrad\w*|upgrad\w*)[^.;]{0,50}\bby\s*$',before)):
        return 'revision',-1 if re.search(r'down|downgrad|lower|less',around) else 1,'forecast_revision_signal_not_observed_level_delta'
    growth=bool(re.search(r'\b(?:growth|expansion|gain)\b',before[-130:]))
    level_cue=bool(re.search(r'\b(?:to|at|average|averaging|of|reach|reaching|total|totalling|totaling)\s+(?:about |around |nearly |an estimated |a record |approximately )*$',before))
    by=bool(re.search(r'(?:'+POS+'|'+NEG+r')[^.;]{0,70}\bby\s+(?:about |around |a further |another |a |an |record )*$',before)
            or re.search(r'\b(?:increase|decrease|gain|loss|growth|decline|reduction|cut) of\s*$',before))
    if level_cue and not growth and not by:return 'level',0,'explicit_total_or_to_value'
    signs=list(re.finditer(POS+'|'+NEG,before[-160:]))
    direction=-1 if (n is not None and n<0) or (signs and re.match(NEG,signs[-1].group())) else 1
    if growth:
        if re.search(r'(?:slow|decelerat|declin|decreas|fall)\w*[^.;]{0,50}\bby\s*$',before):return 'revision',-1,'change_in_growth_signal'
        return 'change',-1 if n is not None and n<0 else 1,'positive_growth_remains_increase_even_if_slowing'
    if by or re.match(r'\s*(?:increase|decrease|gain|loss|growth|decline|reduction)\b',after):return 'change',direction,'explicit_change_amount'
    if re.search(r'(?:'+POS+'|'+NEG+r')\s*$',before):return 'change',direction,'direct_change_verb'
    kind=p.get('quantity_kind')
    direction=-1 if p.get('direction')=='decrease' else (0 if p.get('direction')=='unchanged' else 1)
    if kind=='forecast_revision':return 'revision',direction,'whole_packet_revision_context'
    if kind=='change':return 'change',direction,'whole_packet_change_context'
    return 'level',0,'whole_packet_level_context'


def window_of(p,record,mention,before,after):
    pub=pd.Period(record['publication_date'][:7],freq='M');assumptions=[]
    try:span=parse_span(p.get('target_period_text'),pub,p.get('period_basis','unspecified'))
    except ValueError:span=None;assumptions.append('malformed_or_complex_target_defaulted_or_recovered')
    # Dates immediately attached to the exact quoted quantity outrank malformed extracted dates.
    attached=re.match(r'\s*(?:in|for|during)\s+((?:19|20)\d{2})\b',after)
    if attached and (span is None or not span[0].year<=int(attached.group(1))<=span[1].year):
        year=int(attached.group(1));span=(pd.Period(f'{year}-01','M'),pd.Period(f'{year}-12','M'));assumptions.append('target_year_recovered_from_quantity_quote')
    if span is None:
        span=(pub+1,pub+3);assumptions.append('default_three_months_after_publication')
    start,end=span
    try:effective=parse_span(p.get('effective_date_text'),pub)
    except ValueError:effective=None;assumptions.append('effective_date_unparsed')
    if effective:start=max(start,effective[0])
    return pub,start,end,assumptions


def resolve(record,shared_policy=False):
    p=record['packet'];quotes=quotes_of(p);mention,note=match_number(p,quotes)
    evidence,notes,before,after,local=context_for(p,mention,quotes)
    row=dict(packet_id=record['packet_id'],document_id=record.get('document_id'),publication_date=record['publication_date'],
             original_variable=p['signal_variable'],original_kind=p.get('quantity_kind'),status='resolved',reason='',
             assumptions=[note],numeric_source='supporting_quote' if mention else 'unavailable')
    scope,scope_basis=resolve_scope(p,record,before,after,evidence,notes,shared_policy)
    measure=resolve_measure(p,scope,before,after,evidence,notes,mention['unit'] if mention else None)
    kind,direction,kind_basis=meaning_of(p,mention,before,after,evidence,measure)
    pub,start,end,assumptions=window_of(p,record,mention,before,after)
    row.update(scope=scope,measure=measure,variable=direct_variable(scope,measure),kind=kind,direction=direction,
               scope_basis=scope_basis,kind_basis=kind_basis,pub=str(pub),start=str(start),end=str(end),
               amount=mention['n'] if mention else None,unit=mention['unit'] if mention else None,
               mode=mention['mode'] if mention else None,evidence_excerpt=mention['q'] if mention else evidence,
               target_period_text=text(p.get('target_period_text')),baseline_text=text(p.get('baseline_text')),
               baseline_rule='asof',endpoint_month=None,endpoint_value=None,endpoint_change_baseline=None)
    row['assumptions']+=assumptions
    if scope=='world' and measure=='crude_supply' and kind=='change':
        row['variable']='supply_global_liquids';row['assumptions'].append('crude_component_change_assumes_other_liquids_unchanged')
    if not quotes or measure=='unspecified' or scope=='unspecified':
        row.update(status='unusable',reason='subject_or_source_support_unresolved');return row
    if not re.search(r'forecast|expect|project|will|outlook|set to|anticipat|could|likely|should|predict|estimat|plan|decision|announc|extend|مستقبل|ست|خفض|تخفيض',evidence+' '+notes) and p.get('information_type')!='decision':
        if mention is not None and start>pub and p.get('information_type')=='forecast':
            row['assumptions'].append('forward_context_from_explicit_future_packet_target')
        else:row.update(status='unusable',reason='no_forward_expectation_or_decision_supported');return row
    if end<pub or end<start:
        row.update(status='expired',reason='explicit_target_precedes_publication_or_effective_date');return row
    if mention is None:
        if re.search(POS,evidence) or re.search(NEG,evidence) or re.search(r'خفض|تخفيض',evidence):
            row['kind']='direction';row['direction']=-1 if re.search(NEG,evidence) and not re.search(POS,evidence) else (-1 if p.get('direction')=='decrease' else 1)
            if measure.endswith('demand') and re.search(r'\b(?:growth|expansion)\b',evidence) and not re.search(r'negative growth|contraction',evidence):row['direction']=1
            row['assumptions'].append('direction_only_no_supported_numeric_magnitude')
        else:row.update(status='unusable',reason='no_supported_numeric_or_directional_statement');return row
    # Guard that printed units match the intended physical quantity. Keep incompatible forecasts
    # as separate, explicitly named signals rather than forcing a conversion onto a baseline.
    expected=('percent' if measure in ('refinery_utilization','growth_share','market_share') else 'million barrels' if measure.endswith('stocks') else 'dollars/barrel' if 'price' in measure else FLOW)
    if mention and row['unit']!=expected and row['mode'] not in ('relative_percent','percentage_points'):
        row['variable']=None;row['assumptions'].append('dimension_mismatch_separate_signal')
    if mention and row['kind']=='level' and row['mode']=='relative_percent' and expected!='percent':
        if re.search(POS+'|'+NEG,before):
            kind='change';row.update(kind=kind,direction=-1 if re.search(NEG,before[-100:]) and not re.search(POS,before[-100:]) else 1)
            row['assumptions'].append('percent_rate_of_change_not_absolute_volume')
        else:row['variable']=None;row['assumptions'].append('percent_share_not_absolute_volume')
    if measure=='production_policy_cut':
        row['variable']=None
        if re.search(r'extend|maintain|continue|تمدد|تمديد',evidence):row['assumptions'].append('extension_not_additional_cut')
    if kind=='revision':row['variable']=None
    if kind=='change':
        reference=clean(p.get('baseline_text'))
        years=re.findall(r'\b(?:19|20)\d{2}\b',reference)
        comparison=re.search(r'\b(?:than (?:in )?|compared (?:with|to) )((?:19|20)\d{2})\b',evidence)
        if comparison:row['baseline_rule']='year:'+comparison.group(1)
        elif len(set(years))==1 and re.search(r'year|average|level|baseline|\d{4}',reference):row['baseline_rule']='year:'+years[0]
        elif re.search(r'year-on-year|y-o-y|year-ago|year-earlier|a year earlier|annual|growth|expansion',before+' '+after) or p.get('period_basis')=='annual_average':row['baseline_rule']='previous_year_same_period'
        elif re.search(r'month-on-month|m-o-m',local):row['baseline_rule']='previous_month'
        elif re.search(r'quarter-on-quarter|q-o-q',local):row['baseline_rule']='previous_quarter'
        else:row['baseline_rule']='publication_baseline_for_one_off_change'
    # Exact dated endpoints get a linear path, with no inference of an annual average as a goal.
    if mention and kind in ('level','change') and row['variable'] and measure not in ('production_capacity','refinery_capacity'):
        matches=list(TEMPORAL.finditer(after[:100]))
        temporal=matches[0] if matches and matches[0].start()<12 else None
        if temporal is None:
            previous=list(TEMPORAL.finditer(before));temporal=previous[-1] if previous else None
        if temporal and temporal.group('link')!='in' and not re.search(r'\b(?:average|averaging|growth|annual)\b',before[-100:]):
            try:
                deadline,date_note=endpoint_date(temporal.group('date'),pub,parse_span,p.get('target_period_text'))
                if deadline>pub:
                    row.update(endpoint_month=str(deadline));row['assumptions'].append(date_note)
                    row['start']=str(pub+1);row['end']=str(deadline+1)
            except ValueError:pass
    if kind=='level' and row['variable']=='global_liquids_balance_mbd' and 'deficit' in before[-100:]:row['amount']=-abs(row['amount'])
    # Regional components, capacity, policy, revisions and qualitative statements remain usable
    # as separate expectation features. They never overwrite a mismatching observed total.
    row['route']='direct_projection' if row['variable'] and row['kind'] in ('level','change') else 'separate_expectation_feature'
    return row


def reference_value(event,asof,target,observed,flat):
    var=event['variable'];rule=event['baseline_rule'];pub=pd.Period(event['pub'],'M')
    if rule=='publication_baseline_for_one_off_change':
        return float(flat.at[pub,var]),'publication_month_known_baseline'
    if rule=='asof':return float(flat.at[asof,var]),'asof_known_baseline'
    start,end=pd.Period(event['start'],'M'),pd.Period(event['end'],'M')
    if rule.startswith('year:'):
        y=int(rule[5:]);periods=pd.period_range(f'{y}-01',f'{y}-12',freq='M')
    elif rule=='previous_month':periods=pd.period_range(target-1,target-1,freq='M')
    elif rule=='previous_quarter':periods=pd.period_range(start-3,end-3,freq='M')
    else:periods=pd.period_range(start-12,end-12,freq='M')
    if len(periods)>24:raise ValueError('comparison_period_too_long_or_ambiguous')
    known=observed[var].copy();known.loc[known.index>asof]=np.nan
    reference=known.reindex(periods)
    missing=int(reference.isna().sum())
    if missing:
        # Explicitly estimated baseline: only observations known AS OF the row are available.
        filler=flat.at[asof,var]
        if pd.isna(filler):raise ValueError('no_observed_baseline_available')
        reference=reference.fillna(filler)
    if reference.isna().any():raise ValueError('missing_comparison_baseline')
    return float(reference.mean()),f'{rule};estimated_missing_months={missing}/{len(periods)};no_future_observations'


def project(event,asof,target,observed,flat):
    var=event['variable'];base=flat.at[asof,var];n=event['amount']
    if pd.isna(base) or n is None:raise ValueError('missing_numeric_baseline')
    if event['kind']=='level':value=n;baseline_note='quoted_level'
    else:
        ref,baseline_note=reference_value(event,asof,target,observed,flat)
        delta=-abs(n) if event['direction']<0 else abs(n)
        value=ref*(1+delta/100) if event['mode']=='relative_percent' else ref+delta
    if event.get('endpoint_month'):
        deadline=pd.Period(event['endpoint_month'],'M')
        if asof>=deadline:raise ValueError('dated_endpoint_expired')
        if event['kind']=='change':
            pub=pd.Period(event['pub'],'M');pubref=flat.at[pub,var]
            delta=-abs(n) if event['direction']<0 else abs(n)
            value=pubref*(1+delta/100) if event['mode']=='relative_percent' else pubref+delta
        value,fraction,anchor=linear_value(base,asof,target,deadline,value)
        baseline_note+=';linear_from_asof;fraction='+str(fraction)
    if not np.isfinite(value):raise ValueError('nonfinite_projection')
    if var!='global_liquids_balance_mbd' and value<0:raise ValueError('negative_physical_projection')
    if var=='refinery_us_utilization' and value>100:raise ValueError('utilization_above_100')
    if var=='demand_global_oil' and not .7*base<=value<=1.5*base:raise ValueError('global_total_level_or_delta_implausible')
    if var.startswith(('intl_demand_','demand_us_')) and not .2*base<=value<=3*base:raise ValueError('demand_projection_implausible')
    if var.startswith('supply_') and not .2*base<=value<=3*base:raise ValueError('production_projection_implausible')
    return float(value),baseline_note


def build():
    OUT.mkdir(parents=True,exist_ok=True)
    with PACKETS.open(encoding='utf-8') as f:packets=[json.loads(s) for s in f if s.strip()]
    old=ROOT/'PacketIntegration/monthly_projection_v3_linear'
    source_files=[PACKETS,old/'monthly_observations.csv',DEFAULT_DATA/'all_source_context_and_features.csv',Path(__file__),
                  Path(__file__).with_name('build_monthly_projections.py'),Path(__file__).with_name('linear_endpoints.py')]
    hashes={str(p):digest(p) for p in source_files}
    obs=pd.read_csv(old/'monthly_observations.csv').set_index('month');obs.index=pd.PeriodIndex(obs.index,freq='M')
    context=pd.read_csv(DEFAULT_DATA/'all_source_context_and_features.csv').set_index('month');context.index=pd.PeriodIndex(context.index,freq='M')
    for variable,(raw,_) in EXTRA.items():obs[variable]=context[raw].reindex(obs.index)
    flat=obs.ffill();months=obs.index
    quote_groups=defaultdict(set)
    for rec in packets:
        for q in quotes_of(rec['packet']):quote_groups[clean(q)].add(rec['packet']['signal_variable'])
    resolved=[]
    for rec in packets:
        shared=any(len(quote_groups[clean(q)])>2 and re.search(r'their|these countries|voluntary|adjustment',clean(q)) for q in quotes_of(rec['packet']))
        resolved.append(resolve(rec,shared))
    # Deduplicate equivalent announcements, keeping every original ID as an alias in the audit.
    unique={};aliases={}
    for row in resolved:
        if row['status']!='resolved':continue
        key=(row['pub'],row['scope'],row['measure'],row['kind'],row['amount'],row['unit'],row['mode'],row['start'],row['end'],row['direction'])
        if key not in unique:unique[key]=dict(row,aliases=[row['packet_id']])
        else:unique[key]['aliases'].append(row['packet_id'])
        aliases[row['packet_id']]=unique[key]
    events=list(unique.values())
    adjusted={f'{v}__h{h}':(obs[v] if h==0 else flat[v]).copy() for v in obs for h in range(3)}
    flat_wide=pd.DataFrame(adjusted,index=months);new=flat_wide.copy()
    grouped=defaultdict(list)
    for e in events:
        e.update(pub_p=pd.Period(e['pub'],'M'),start_p=pd.Period(e['start'],'M'),end_p=pd.Period(e['end'],'M'))
        e['feature_group']=slug(e['scope']+'_'+e['measure'])
        grouped[e['feature_group']].append(e)
    feature_rows={};projection_log=[];feature_log=[];direct_used=Counter();feature_used=Counter();rejections=Counter()
    # Each scope/measure has separate magnitude roles and an explicit presence indicator.
    kinds=['level','change','revision','policy','direction']
    for e in events:
        dimension='direction' if e['kind']=='direction' else slug(str(e['unit'])+'_'+str(e['mode']))
        e['feature_stem']=f"packet_{e['feature_group']}_{e['kind']}_{dimension}"
    stems=sorted({e['feature_stem'] for e in events})
    columns=[stem+f'_h{h}'+suffix for stem in stems for h in (1,2) for suffix in ('','_present')]
    features=pd.DataFrame(0.,index=months,columns=columns)
    for asof in months:
        for h in (1,2):
            target=asof+h;direct=defaultdict(list)
            for group,pool in grouped.items():
                active=[e for e in pool if e['pub_p']<=asof and e['start_p']<=target<=e['end_p'] and (not e['endpoint_month'] or asof<pd.Period(e['endpoint_month'],'M'))]
                if not active:continue
                # Features retain the most recent distinct statements of EACH numerical role.
                for stem in sorted({e['feature_stem'] for e in active}):
                    role=[e for e in active if e['feature_stem']==stem];kind=role[0]['kind']
                    if not role:continue
                    latest=max(e['pub_p'] for e in role);role=[e for e in role if e['pub_p']==latest]
                    values=[];valid=[]
                    for e in role:
                        value=e['amount'] if kind=='level' else (e['direction'] if kind=='direction' else abs(e['amount'] or 0)*e['direction'])
                        if value is None:continue
                        # Never allow a known implausible total into a side feature as a workaround.
                        if kind=='level' and e['variable']=='demand_global_oil' and not .7*flat.at[asof,e['variable']]<=value<=1.5*flat.at[asof,e['variable']]:
                            rejections['implausible_global_total_feature']+=1;continue
                        if kind=='level' and e['variable'] and e['variable'].startswith('supply_'):
                            anchor=flat.at[asof,e['variable']]
                            if pd.notna(anchor) and anchor>0 and not .2*anchor<=value<=3*anchor:
                                rejections['implausible_production_total_feature']+=1;continue
                        if kind=='level' and e['variable'] and e['variable'].startswith(('intl_demand_','demand_us_')):
                            anchor=flat.at[asof,e['variable']]
                            if pd.notna(anchor) and anchor>0 and not .2*anchor<=value<=3*anchor:
                                rejections['implausible_demand_total_feature']+=1;continue
                        values.append(value);valid.append(e)
                    if not values:continue
                    for items in [valid]:
                        col=stem+f'_h{h}'
                        vals=[e['amount'] if kind=='level' else (e['direction'] if kind=='direction' else abs(e['amount'] or 0)*e['direction']) for e in items]
                        features.at[asof,col]=float(np.median(sorted(set(vals))))
                        features.at[asof,col+'_present']=1.
                        for e in items:
                            for pid in e['aliases']:feature_used[pid]+=1
                            feature_log.append(dict(asof_month=str(asof),target_month=str(target),horizon=h,feature=col,
                                                    packet_ids=';'.join(e['aliases']),value=features.at[asof,col],unit=e['unit'],mode=e['mode']))
                for e in active:
                    if e['route']!='direct_projection' or e['variable'] not in obs:continue
                    try:
                        value,note=project(e,asof,target,obs,flat)
                        direct[e['variable']].append((e,value,note))
                    except ValueError as exc:rejections[str(exc)]+=1
            for variable,candidates in direct.items():
                latest=max(e['pub_p'] for e,_,_ in candidates);chosen=[x for x in candidates if x[0]['pub_p']==latest]
                shortest=min((e['end_p']-e['start_p']).n for e,_,_ in chosen)
                chosen=[x for x in chosen if (x[0]['end_p']-x[0]['start_p']).n==shortest]
                if any(e['kind']=='level' for e,_,_ in chosen):chosen=[x for x in chosen if x[0]['kind']=='level']
                result=float(np.median(sorted({round(value,12) for _,value,_ in chosen})))
                new.at[asof,f'{variable}__h{h}']=result
                for e,value,note in chosen:
                    for pid in e['aliases']:direct_used[pid]+=1
                    projection_log.append(dict(asof_month=str(asof),target_month=str(target),horizon=h,variable=variable,
                                               flat_value=flat.at[asof,variable],implied_value=value,adjusted_value=result,
                                               packet_ids=';'.join(e['aliases']),kind=e['kind'],baseline_rule=e['baseline_rule'],
                                               baseline_assumption=note,amount=e['amount'],mode=e['mode'],direction=e['direction'],
                                               endpoint_month=e['endpoint_month']))
            if 'global_liquids_balance_mbd' not in direct and any(v in direct for v in ['supply_global_liquids','demand_global_oil']):
                prod=new.at[asof,f'supply_global_liquids__h{h}'];cons=new.at[asof,f'demand_global_oil__h{h}']
                if pd.notna(prod) and pd.notna(cons):new.at[asof,f'global_liquids_balance_mbd__h{h}']=prod-cons
    # Preserve zero-coded absence explicitly through presence flags; no claimed observed series
    # is filled with zero. These are expectation features, not historical fundamentals.
    features.index.name='asof_month'
    obs.index.name='month';obs.to_csv(OUT/'monthly_observations.csv')
    for name,frame in [('three_month_flat.csv',flat_wide),('three_month_packet_adjusted.csv',new)]:
        f=frame.copy();f.index.name='asof_month'
        f.insert(0,'h1_target_month',[str(m+1) for m in months]);f.insert(1,'h2_target_month',[str(m+2) for m in months]);f.to_csv(OUT/name)
    features.to_csv(OUT/'packet_model_features.csv',index_label='asof_month')
    for row in resolved:
        row.update(direct_cells=direct_used[row['packet_id']],expectation_feature_cells=feature_used[row['packet_id']])
        row['represented']=bool(row['direct_cells'] or row['expectation_feature_cells'])
        row['canonical_packet_id']=aliases[row['packet_id']]['packet_id'] if row['packet_id'] in aliases else None
    pd.DataFrame(resolved).to_csv(OUT/'packet_mapping_audit.csv',index=False)
    with (OUT/'resolved_packets.jsonl').open('w',encoding='utf-8') as f:
        for row in resolved:f.write(json.dumps(row,ensure_ascii=False)+'\n')
    pd.DataFrame(projection_log).to_csv(OUT/'direct_projection_contributions.csv',index=False)
    pd.DataFrame(feature_log).to_csv(OUT/'expectation_feature_contributions.csv',index=False)
    # Compatibility entry points for the fixed XGBoost runner.
    app=pd.DataFrame(resolved).rename(columns={'original_variable':'signal_variable'})
    app.to_csv(OUT/'packet_application_log.csv',index=False)
    cell=pd.DataFrame(projection_log)
    cell['changed']=~np.isclose(cell.flat_value,cell.adjusted_value,equal_nan=True)
    cell.to_csv(OUT/'cell_update_log.csv',index=False)
    coverage={}
    for log,kind in [(projection_log,'direct'),(feature_log,'expectation')]:
        ids=set()
        for row in log:
            if row['asof_month']<='2026-06':ids.update(row['packet_ids'].split(';'))
        coverage[kind]=ids
    represented=coverage['direct']|coverage['expectation']
    summary=dict(retained_packets=len(packets),resolved_packets=sum(r['status']=='resolved' for r in resolved),
                 unusable_packets=sum(r['status']=='unusable' for r in resolved),expired_packets=sum(r['status']=='expired' for r in resolved),
                 packets_represented_in_full_dataset=sum(r['represented'] for r in resolved),
                 packets_represented_in_labeled_model_months=len(represented),
                 direct_packets_in_labeled_months=len(coverage['direct']),expectation_packets_in_labeled_months=len(coverage['expectation']),
                 side_feature_only_packets_in_labeled_months=len(coverage['expectation']-coverage['direct']),
                 unique_resolved_events=len(events),expectation_feature_columns=len(features.columns),observed_variables=len(obs.columns),
                 global_balance_policy='Recompute projected production minus projected consumption when a component forecast is applied and no explicit balance forecast overrides it. Other derived features retain the pre-existing flat specification.',
                 direct_projection_rejection_counts=dict(rejections),source_sha256=hashes,
                 independent_semantic_verification=False,model_results_not_yet_run=True)
    assert len(resolved)==1523
    for v in obs:
        pd.testing.assert_series_equal(new[v+'__h0'],obs[v],check_names=False)
    assert all(digest(Path(p))==h for p,h in hashes.items())
    (OUT/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    (OUT/'model_feature_configuration.json').write_text(json.dumps(dict(additional_physical_variables=list(EXTRA),
           expectation_features=features.columns.tolist(),price_features=[c for c in features if '_price_' in c or 'price_spread' in c]),indent=2))
    return summary


if __name__=='__main__':print(json.dumps(build(),indent=2))
