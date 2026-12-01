"""Quote-anchored endpoint discovery and monthly straight-line scenarios.

Does not turn annual averages, production capacity, or policy expiry dates into endpoints.
"""
import re
from urllib.parse import urlparse

import pandas as pd

from packet_quantity_semantics import MENTION, normalized_unit, scope_supported

MONTH=r'(?:january|february|march|april|may|june|july|august|september|october|november|december|jan\.?|feb\.?|mar\.?|apr\.?|jun\.?|jul\.?|aug\.?|sep\.?|oct\.?|nov\.?|dec\.?)'
YEAR=r'(?:19|20)\d{2}'
QUARTER=r'(?:(?:first|second|third|fourth) quarter(?: of)?(?: '+YEAR+r')?|[1-4]q(?:\d{4}|\d{2}))'
DATE=(r'(?:(?:the )?(?:end|start|middle)(?: of)? (?:the )?(?:'+MONTH+r'(?: '+YEAR+r')?|'+QUARTER+r'|next year|this year|year|decade|'+YEAR+r')'
      r'|end[- ]'+YEAR+r'|(?:\d{1,2}(?:st|nd|rd|th)? )?'+MONTH+r'(?: '+YEAR+r')?|'+YEAR+r'|next year|this year|year[- ]end)')
TEMPORAL=re.compile(r'\b(?P<link>by|at|towards?|in)\s+(?P<date>'+DATE+r')\b',re.I)
LEVEL=re.compile(r'\b(?:reach(?:es|ing)?|hit|to|at|of|total(?:ling|ing)?|stand at)\s+(?:an estimated |about |around |nearly |approximately |roughly )*$',re.I)
CHANGE=re.compile(r'\b(?P<verb>increase|grow|rise|gain|add|expand|fall|decline|decrease|reduce|cut|drop|contract)\w*\s+(?:by|of)\s+(?:about |around |nearly |approximately |roughly |a further |another )*$',re.I)


def endpoint_date(raw, pub, parse_span, target_text):
    s=raw.lower()
    assumption='explicit_month_or_period_end'
    if 'decade' in s:
        # "end of the decade" has competing calendar meanings; require an explicit target year.
        years=re.findall(YEAR,str(target_text))
        unique=sorted(set(years))
        if not unique or len(unique)>2 or (len(unique)==2 and int(unique[-1])-int(unique[0])>10):
            raise ValueError('ambiguous_decade_endpoint')
        s=unique[-1]
        assumption='decade_resolved_from_explicit_packet_target_year'
    if s in ('year','end of year','end of the year','year-end'):
        s=str(pub.year)
    span=parse_span(s,pub,'end_period')
    if span is None:
        raise ValueError('unparsed_endpoint_date')
    end=span[1]
    if re.fullmatch(YEAR,s):
        assumption='year_only_deadline_assumed_december'
    if re.search(r'\bstart\b',s) and not re.search(MONTH,s):
        end=pd.Period(f'{end.year}-01',freq='M')
    if re.search(r'\bmiddle\b',s) and not re.search(MONTH,s):
        end=pd.Period(f'{end.year}-06',freq='M')
    # Month names without a year refer to the next occurrence, including the publication month.
    if not re.search(YEAR,s) and re.search(MONTH,s) and end<pub:
        end+=12
        assumption+=';month_without_year_assumed_next_occurrence'
    return end,assumption


def discover_endpoint(record,entry,convert,parse_span):
    p=record['packet'];pub=pd.Period(record['publication_date'][:7],freq='M')
    result=dict(packet_id=record['packet_id'],status='not_endpoint',reason='no_number_attached_to_endpoint_date',
                endpoint_month='',endpoint_kind='',endpoint_value=None,direction='',date_assumption='',
                baseline_value=None,baseline_rule='',supporting_quote='',scope_assumption='')
    if p.get('upper_quantity'):
        result['reason']='range_not_a_single_endpoint'
        return result
    try:
        amount,mode=convert(p.get('quantity'),entry['base_unit'],'change')
    except ValueError as e:
        result['reason']=str(e)
        return result
    accepted=[];failures=[]
    for ev in p.get('evidence') or []:
        quote=str(ev.get('quote',''))
        q=quote.lower().replace('\u2212','-').replace('\u2013','-')
        mentions=[]
        for m in MENTION.finditer(q):
            try:
                n,unitmode=convert(dict(number_text=m.group('n'),units_text=normalized_unit(m.group('u'))),entry['base_unit'],'change')
                mentions.append((m,n,unitmode))
            except ValueError:
                continue
        primary=[item for item in mentions if item[2]==mode and abs(abs(item[1])-abs(amount))<=max(1e-8,abs(amount)*1e-6)]
        for m,n,unitmode in mentions:
            primary_match=any(m.start()==other.start() for other,_,_ in primary)
            secondary=(not primary_match and unitmode=='absolute' and any(0<m.start()-other.end()<250 for other,_,_ in primary)
                       and bool(re.search(r'\breach(?:es|ing)?\b[^.!?]{0,55}$',q[max(0,m.start()-80):m.start()])))
            if not (primary_match or secondary):
                continue
            # Keep linked clauses (e.g. 11.3 by 2021 AND 11.9 by 2022), but not separate sentences.
            left=0
            for stop in re.finditer(r'[;!?]|\.\s+(?=[a-z])',q[:m.start()]):
                if not re.search(r'\bu\.s$',q[max(0,stop.start()-4):stop.start()]):
                    left=stop.end()
            right=len(q)
            endstop=re.search(r'[;!?]|\.\s+(?=[a-z])',q[m.end():])
            if endstop:right=m.end()+endstop.start()
            before=q[left:m.start()];after=q[m.end():right];clause=q[left:right]
            # An immediately following until/through is a hold/expiry, not a gradual move.
            if re.match(r'\s*(?:until|through)\b',after):
                failures.append('expiry_or_hold_not_endpoint');continue
            after_clean=re.sub(r'^\s*\([^)]*\)\s*',' ',after)
            date_match=TEMPORAL.match(after_clean.lstrip(' ,'))
            if date_match is None:
                # A deadline stated before the number may govern the whole clause.
                previous=list(TEMPORAL.finditer(before))
                date_match=previous[-1] if previous else None
                if date_match is None:continue
                if before[date_match.end():].strip()=='':
                    continue  # Do not attach the date in a baseline to a different target number.
            raw_date=date_match.group('date');link=date_match.group('link').lower()
            if link=='in' and not re.search(MONTH,raw_date):
                continue  # "in 2025" alone may mean an annual average.
            level=bool(LEVEL.search(before))
            change=CHANGE.search(before)
            if re.search(r'\b(?:growth|pace of expansion|pace of increase)\b',before[-130:]):
                failures.append('endpoint_is_growth_rate_not_total');continue
            # A second item can share the earlier explicit "will reach" predicate.
            if not level and not change and re.search(r'\band\s*$',before) and re.search(r'\breach\b',before):
                level=True
            if not (level or change):
                continue
            if re.search(r'\b(?:annual average|yearly average|average|averaging|on average)\b',before[-100:]) and not re.search(MONTH,raw_date):
                failures.append('annual_average_not_endpoint');continue
            if re.search(r'\b(?:until|extend|maintain|unchanged|phase|phased|gradual(?:ly)?)\b',before[-130:]) and not re.search(r'\breach\b',before[-80:]):
                failures.append('hold_or_piecewise_schedule_not_simple_ramp');continue
            if entry['base_factor'].startswith('supply_') and re.search(r'\b(?:capacity|capability)\b',clause):
                failures.append('capacity_is_not_production');continue
            if entry['base_factor']=='demand_global_oil' and re.search(r'\b(?:displace|displacement|avoid|avoided)\w*\b',clause):
                failures.append('counterfactual_displacement_not_total_demand');continue
            if entry['base_factor']=='demand_global_oil' and re.search(r'\b(?:refinery crude demand|global refinery|global refining|refinery intake)\b',clause):
                failures.append('refinery_demand_is_not_total_oil_demand');continue
            if re.search(r'\b(?:at least|more than|less than|up to|at most)\s*$',before):
                failures.append('bound_is_not_exact_endpoint');continue
            scoped_before=before
            scope_assumption=''
            hostname=(urlparse(record.get('source_url') or '').hostname or '').lower()
            if entry['base_factor']=='supply_USA' and (hostname=='eia.gov' or hostname.endswith('.eia.gov')) and re.search(r'\beia\b',clause) and re.search(r'\bdomestic crude oil production\b',clause):
                scoped_before='united states '+before
                clause='united states '+clause
                scope_assumption='EIA_domestic_crude_production_identifies_US'
            ok,why=scope_supported(entry['base_factor'],clause,scoped_before,after)
            if not ok:failures.append(why);continue
            try:
                if 'decade' in raw_date.lower():
                    yrs=re.findall(YEAR,str(p.get('target_period_text') or ''))
                    if not yrs or max(yrs) not in q:
                        raise ValueError('decade_endpoint_year_not_explicit_in_quote')
                deadline,date_assumption=endpoint_date(raw_date,pub,parse_span,p.get('target_period_text'))
            except ValueError as e:failures.append(str(e));continue
            if deadline<=pub:
                failures.append('deadline_not_after_publication_month');continue
            # Reject a clearly attached deadline that disagrees with the saved target year/month.
            try:
                saved=parse_span(p.get('target_period_text'),pub,'unspecified')
            except ValueError:
                saved=None
            if saved and not (saved[0]<=deadline<=saved[1]):
                failures.append('quote_deadline_disagrees_with_packet_target');continue
            item=dict(endpoint_month=str(deadline),endpoint_kind='change' if change else 'level',
                      endpoint_value=n,direction='decrease' if change and re.match(r'fall|declin|decreas|reduc|cut|drop|contract',change.group('verb')) else 'increase',
                      endpoint_mode=unitmode,date_assumption=date_assumption,baseline_value=None,
                      baseline_rule='not_needed_for_absolute_level' if not change else 'publication_month_baseline_assumed',
                      supporting_quote=quote,scope_assumption=scope_assumption)
            if secondary:
                item['baseline_rule']='absolute_endpoint_in_supporting_quote_of_change_packet'
            if change:
                # Prefer an explicitly quoted absolute endpoint, e.g. "increase BY 6.9 ... TO 104.7".
                extra=[]
                for other,on,omode in mentions:
                    if other.start()<=m.end() or other.start()>=right:continue
                    between=q[m.end():other.start()]
                    if re.search(r'\bto\s*(?:about |around |approximately )*$',between) and omode=='absolute':
                        extra.append(on)
                if len(set(extra))==1:
                    item.update(endpoint_kind='level',endpoint_value=extra[0],endpoint_mode='absolute',
                                baseline_rule='absolute_endpoint_also_quoted_with_change',
                                date_assumption=date_assumption+';explicit_absolute_target_preferred')
                elif extra:
                    failures.append('multiple_possible_absolute_endpoints');continue
                else:
                    if re.search(r'\b(?:year-on-year|y-o-y|annual growth|compared with|compared to|than in|between)\b',clause):
                        failures.append('change_requires_specific_comparison_baseline');continue
                    baselines=[on for other,on,omode in mentions if omode=='absolute' and re.search(r'\bfrom\s*$',q[left:other.start()])]
                    if len(set(baselines))==1:
                        item.update(baseline_value=baselines[0],baseline_rule='explicit_quoted_absolute_baseline')
                    elif len(set(baselines))>1:
                        failures.append('multiple_comparison_baselines');continue
            elif unitmode=='relative_percent' and entry['base_unit']!='percent':
                failures.append('percent_is_not_absolute_level');continue
            accepted.append(item)
    unique={(a['endpoint_month'],a['endpoint_kind'],a['endpoint_value'],a['endpoint_mode'],a['baseline_value']) for a in accepted}
    if len(unique)==1:
        result.update(accepted[0],status='eligible',reason='quote_anchored_dated_endpoint')
    elif len(unique)>1:
        result.update(status='excluded',reason='conflicting_quoted_endpoints')
    elif failures:
        reason=failures[0]
        result.update(status='not_endpoint' if reason in ('expiry_or_hold_not_endpoint','annual_average_not_endpoint','endpoint_is_growth_rate_not_total','hold_or_piecewise_schedule_not_simple_ramp') else 'excluded',reason=reason)
    return result


def linear_value(current_value,asof,target,deadline,endpoint_value,start=None):
    """Re-anchor each row to its current observation; reach but never overshoot the endpoint."""
    if pd.isna(current_value):raise ValueError('missing_current_baseline_for_linear_path')
    if deadline<=asof:raise ValueError('endpoint_expired_asof')
    anchor=max(asof,start) if start is not None else asof
    if anchor>=deadline:raise ValueError('linear_start_not_before_endpoint')
    fraction=max(0.,min(1.,(target.ordinal-anchor.ordinal)/(deadline.ordinal-anchor.ordinal)))
    return float(current_value+(endpoint_value-current_value)*fraction),fraction,anchor
