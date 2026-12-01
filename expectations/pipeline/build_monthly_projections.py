"""Build a separate, auditable naive monthly projection dataset. Never modifies inputs."""
from __future__ import annotations

import argparse
import calendar
import hashlib
import html
import json
import math
import re
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA = ROOT.parent / 'WTIModelResearch/data/processed/features'
PACKETS = ROOT / 'QwenBatch/local_review/full-2171-20261121/keep-packets.jsonl'
MAPPING = ROOT / 'reader/mapping.json'
OUTPUT = ROOT / 'PacketIntegration/monthly_projection_v2'
MONTHS = {name.lower(): n for n in range(1, 13)
          for name in (calendar.month_name[n], calendar.month_abbr[n])}
MONTH_RE = r'\b(' + '|'.join(sorted(MONTHS, key=len, reverse=True)) + r')\.?\b'


class Unusable(ValueError):
    pass


def digest(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def text(value):
    return '' if value is None or str(value).strip().lower() in ('null', 'none', 'nan') else str(value).strip()


def number(value):
    s = text(value).replace(',', '').replace('\u2212', '-').strip()
    s = re.sub(r'(?<=\d)[ \u00a0](?=\d{3}(?:\D|$))', '', s)
    s = re.sub(r'^(?:about|around|approximately|roughly|circa|~)\s*', '', s, flags=re.I)
    if not re.fullmatch(r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)', s):
        raise Unusable('quantity_not_a_single_number')
    n = float(s)
    if not math.isfinite(n):
        raise Unusable('quantity_not_finite')
    return n


def unit_conversion(units, base_unit, kind):
    """Return scale and mode; reject unrelated commodities and ambiguous dimensions."""
    u = text(units).lower().replace(' ', '').replace('.', '')
    if u in ('%', 'percent', 'percentage'):
        return 1.0, 'relative_percent' if kind != 'level' else 'percent_level'
    if u in ('pp', 'percentagepoint', 'percentagepoints', 'percentpoints'):
        return 1.0, 'percentage_points'
    if base_unit == 'million barrels/day':
        if u in ('mb/d', 'mbd', 'mmbd', 'mmbpd', 'mmbbl/d', 'millionb/d', 'millionbbl/d', 'millionbpd'):
            return 1., 'absolute'
        if re.fullmatch(r'millions?of?barrels(?:perday|aday)(?:\([^)]*\))?', u) or re.fullmatch(r'millionbarrels?(?:perday|aday)(?:\([^)]*\))?', u):
            return 1., 'absolute'
        if re.fullmatch(r'mb/d(?:y-o-y)?', u):
            return 1., 'absolute'
        if u in ('kb/d', 'kbd', 'tb/d', 'thousandb/d', 'thousandbbl/d', 'thousandbarrelsperday'):
            return .001, 'absolute'
        if u in ('b/d', 'bpd', 'bbl/d', 'barrelsperday', 'barrelsaday', 'barrelsperday(b/d)'):
            return .000001, 'absolute'
    elif base_unit == 'million barrels':
        if u in ('mb', 'mmbbl', 'millionbarrels'):
            return 1., 'absolute'
        if u == 'billionbarrels':
            return 1000., 'absolute'
        if u in ('bbl', 'barrels'):
            return .000001, 'absolute'
        if u in ('thousandbarrels', 'kbbl'):
            return .001, 'absolute'
    elif base_unit == 'dollars/barrel':
        if u in ('$/b', '$/bbl', '$/barrel', 'dollars/barrel', 'dollarsperbarrel', 'usd/barrel', 'perbarrel', 'perbarrel(b)'):
            return 1., 'absolute'
    raise Unusable('incompatible_or_ambiguous_units')


def quantity(q, base_unit, kind):
    if not isinstance(q, dict):
        raise Unusable('missing_quantity')
    scale, mode = unit_conversion(q.get('units_text'), base_unit, kind)
    raw_number = text(q.get('number_text'))
    if mode in ('relative_percent', 'percent_level'):
        raw_number = raw_number.removesuffix('%').strip()
    n = number(raw_number)
    if mode == 'percent_level' and base_unit != 'percent':
        raise Unusable('percent_level_cannot_define_absolute_volume')
    if mode == 'percentage_points' and base_unit != 'percent':
        raise Unusable('percentage_points_require_percent_variable')
    return n * scale, mode


def parse_span(raw, pub, basis='unspecified'):
    """Parse month/year/quarter/half-year intervals, never use unrelated evidence dates."""
    s = text(raw).lower().replace('\u2013', '-').replace('\u2014', '-')
    # A comparison period is a baseline, not a second target interval.
    s = re.split(r'\b(?:vs\.?|versus|compared (?:with|to))\b', s)[0]
    if not s:
        return None
    if re.search(r'phased|gradual|then|decade|between.+increase', s):
        raise Unusable('complex_or_ambiguous_target_timing')
    s = s.replace('next year', str(pub.year + 1)).replace('this year', str(pub.year))
    s = s.replace('next month', str(pub + 1)).replace('this month', str(pub))
    s = s.replace('last month', str(pub - 1))
    s = s.replace('year as a whole', str(pub.year)).replace('remainder of the year', f'remainder of {pub.year}')
    s = s.replace('through year-end', f'through December {pub.year}')
    if s in ('year-on-year', 'per year', 'annual basis'):
        return None  # A measurement basis is not an expiry date.
    if s == 'mid-year':
        return (pd.Period(f'{pub.year}-06', freq='M'),) * 2
    if s == 'end of quarter':
        return (pd.Period(f'{pub.year}-{((pub.month-1)//3+1)*3:02}', freq='M'),) * 2
    years = [int(y) for y in re.findall(r'\b(?:19|20)\d{2}\b', s)]
    points = []
    # Explicit ISO dates: days are deliberately discarded.
    for y, m in re.findall(r'\b((?:19|20)\d{2})-(0?[1-9]|1[0-2])(?:-\d{1,2})?\b', s):
        points.append((pd.Period(f'{int(y)}-{int(m):02}', freq='M'),) * 2)
    # 2Q20, Q2 2020, second quarter of 2020.
    qhits = []
    qhits += [(int(q), int(y) + (2000 if len(y) == 2 else 0))
              for q, y in re.findall(r'\b([1-4])q\s*[- ]?\s*(\d{4}|\d{2})\b', s)]
    qhits += [(int(q), int(y) + (2000 if len(y) == 2 else 0))
              for q, y in re.findall(r'\bq([1-4])\s*[- ]?\s*(\d{4}|\d{2})\b', s)]
    words = {'first': 1, 'second': 2, 'third': 3, 'fourth': 4}
    if 'quarter' in s:
        for word, q in words.items():
            if re.search(r'\b' + word + r'\b', s):
                qhits.append((q, years[-1] if years else pub.year))
    for q, y in qhits:
        start = pd.Period(f'{y}-{(q-1)*3+1:02}', freq='M')
        points.append((start, start + 2))
    hhits = [(int(h), int(y) + (2000 if len(y) == 2 else 0))
             for h, y in re.findall(r'\b([12])h\s*(\d{4}|\d{2})\b', s)]
    if re.search(r'first (?:half|six months)', s):
        hhits.append((1, years[-1] if years else pub.year))
    if re.search(r'second half', s):
        hhits.append((2, years[-1] if years else pub.year))
    for h, y in hhits:
        start = pd.Period(f'{y}-{(h-1)*6+1:02}', freq='M')
        points.append((start, start + 5))
    mhits = list(re.finditer(MONTH_RE, s))
    for hit in mhits:
        # Prefer the next explicit year, otherwise nearest preceding year, then publication year.
        after = re.search(r'\b((?:19|20)\d{2})\b', s[hit.end():])
        before = re.findall(r'\b((?:19|20)\d{2})\b', s[:hit.start()])
        y = int(after.group(1)) if after else (int(before[-1]) if before else pub.year)
        p = pd.Period(f'{y}-{MONTHS[hit.group(1)]:02}', freq='M')
        points.append((p, p))
    if not points and years:
        if basis == 'end_period' or re.search(r'\bend[- ]|end of|year[- ]end', s):
            points = [(pd.Period(f'{y}-12', freq='M'),) * 2 for y in years]
        else:
            points = [(pd.Period(f'{y}-01', freq='M'), pd.Period(f'{y}-12', freq='M')) for y in years]
    if not points:
        if re.search(r'\d|next|following|until|through|quarter|half|year|month', s):
            raise Unusable('unresolved_target_timing')
        return None
    start, end = min(p[0] for p in points), max(p[1] for p in points)
    if re.search(r'\b(?:until|through|rest of|remainder of)\b', s) and len(points) == 1:
        start = pub + 1
    if basis == 'end_period' and not re.search(r'\b(?:until|through|from|between)\b', s):
        start = end
    if end < start:
        # Past explicit forecasts are valid records but cannot affect future horizons.
        start = end
    return start, end


def packet_window(p, pub):
    target = parse_span(p.get('target_period_text'), pub, p.get('period_basis'))
    effective = parse_span(p.get('effective_date_text'), pub)
    if target is None:
        start, end = pub + 1, pub + 3
        mode = 'default_three_months_after_publication'
        if effective:
            start = effective[0]
            end = effective[1] if effective[1] > start else start + 2
            mode = 'effective_date_three_months_or_explicit_range'
    else:
        start, end = target
        mode = 'explicit_target_period'
        if effective:
            start = max(start, effective[0])
            if effective[1] > effective[0]:
                end = min(end, effective[1])
    # Structured packets have no expiry field. Use explicit expiry fields if ever provided,
    # plus unambiguous until/through dates in qualification. Never mine the evidence for dates.
    expiry = text(p.get('expiry_date_text')) or text(p.get('expiration_date_text'))
    qual = text(p.get('qualification'))
    if not expiry:
        match = re.search(r'\b(?:until|through|expires? (?:in|on))\s+(.+)', qual, flags=re.I)
        if match:
            expiry = match.group(1)
    if expiry:
        span = parse_span(expiry, pub)
        if span:
            end = min(end, span[1])
            mode += ';explicit_expiry'
    return start, end, mode


def implied_value(event, flat, previous=None):
    n = event['amount']
    if event['kind'] == 'level':
        return n, 'published_level'
    if event['kind'] == 'forecast_revision':
        base = event.get('baseline') if event.get('baseline') is not None else previous
        assumption = 'revision_to_explicit_baseline' if event.get('baseline') is not None else 'revision_to_previous_packet_forecast'
        if base is None or pd.isna(base):
            raise Unusable('revision_without_previous_forecast')
    else:
        base = event.get('baseline')
        if base is None:
            base = flat
            assumption = 'change_to_asof_flat_baseline'
        else:
            assumption = 'change_to_explicit_packet_baseline'
    if base is None or pd.isna(base):
        raise Unusable('missing_baseline')
    signed = -abs(n) if event['direction'] == 'decrease' else (0 if event['direction'] == 'unchanged' else abs(n))
    if event['direction'] == 'unspecified':
        if n < 0:
            signed = n
        else:
            raise Unusable('change_direction_unspecified')
    return (base * (1 + signed / 100) if event['mode'] == 'relative_percent' else base + signed), assumption


def build(data_dir=DEFAULT_DATA, output=OUTPUT, linear_endpoints=False):
    from packet_quantity_semantics import audit_packet
    from linear_endpoints import discover_endpoint, linear_value
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    matrix_path = Path(data_dir) / 'monthly_model_matrix.csv'
    context_path = Path(data_dir) / 'all_source_context_and_features.csv'
    inputs = [matrix_path, context_path, PACKETS, MAPPING]
    hashes = {str(p): digest(p) for p in inputs}
    source = pd.read_csv(matrix_path).set_index('month')
    source.index = pd.PeriodIndex(source.index, freq='M')
    context = pd.read_csv(context_path, usecols=['month', 'global_liquids_consumption_raw']).set_index('month')
    context.index = pd.PeriodIndex(context.index, freq='M')
    with PACKETS.open(encoding='utf-8') as packet_file:
        packets = [json.loads(line) for line in packet_file if line.strip()]
    assert len({p['packet_id'] for p in packets}) == len(packets), 'duplicate packet IDs'
    latest_pub = max(pd.Period(x['publication_date'][:7], freq='M') for x in packets)
    months = pd.period_range(source.index.min(), max(source.index.max(), latest_pub), freq='M')
    observed = source.reindex(months).copy()
    observed['demand_global_oil'] = context['global_liquids_consumption_raw'].reindex(months)
    observed.index.name = 'month'
    baseline = observed.ffill()  # Forward only. Observed missing cells stay missing in h0.
    last_source = pd.DataFrame(index=months)
    for v in observed.columns:
        last_source[v] = pd.Series([str(m) if pd.notna(value) else None for m, value in observed[v].items()], index=months).ffill()
    mapping = json.loads(MAPPING.read_text(encoding='utf-8'))
    mapping['outlook_demand_global_oil'] = dict(base_factor='demand_global_oil', base_unit='million barrels/day', definition='EIA STEO world petroleum and other liquids consumption; proxy for packet global oil demand.')
    events, audit, semantics, endpoints = [], {}, [], []
    for record in packets:
        p = record['packet']
        pid = record['packet_id']
        a = dict(packet_id=pid, publication_month=record['publication_date'][:7], signal_variable=p.get('signal_variable'),
                 document_id=record.get('document_id'), source_url=record.get('source_url'), quantity_kind=p.get('quantity_kind'),
                 quantity_text=text((p.get('quantity') or {}).get('number_text')), units_text=text((p.get('quantity') or {}).get('units_text')),
                 target_period_text=text(p.get('target_period_text')), effective_date_text=text(p.get('effective_date_text')),
                 period_basis=p.get('period_basis'), status='unapplied', reason='', eligible_cells=0, contributing_cells=0,
                 changed_cells=0, cell_rejections=Counter())
        audit[pid] = a
        try:
            entry = mapping.get(p.get('signal_variable'))
            if not entry or entry['base_factor'] not in observed:
                raise Unusable('unmapped_variable')
            a['variable'] = entry['base_factor']
            meaning = audit_packet(record, entry, quantity)
            endpoint = None
            if linear_endpoints:
                endpoint=discover_endpoint(record,entry,quantity,parse_span)
                endpoint.update(variable=entry['base_factor'],publication_month=a['publication_month'],
                                original_semantic_status=meaning['status'])
                endpoints.append(endpoint)
                a.update(endpoint_status=endpoint['status'],endpoint_reason=endpoint['reason'])
                if endpoint['status']=='eligible':
                    meaning=dict(meaning,status='supported',reason='quote_anchored_linear_endpoint',
                                 interpreted_kind=endpoint['endpoint_kind'],interpreted_direction=endpoint['direction'],
                                 baseline_rule='linear_endpoint',supporting_excerpt=endpoint['supporting_quote'])
                elif endpoint['status']=='excluded':
                    meaning=dict(meaning,status='excluded',reason='unsafe_endpoint:'+endpoint['reason'])
            semantics.append(meaning)
            a.update(original_quantity_kind=p.get('quantity_kind'), semantic_status=meaning['status'],
                     semantic_reason=meaning['reason'], interpreted_kind=meaning['interpreted_kind'],
                     interpreted_direction=meaning['interpreted_direction'], baseline_rule=meaning['baseline_rule'])
            if meaning['status'] != 'supported':
                raise Unusable('semantic:'+meaning['reason'])
            kind = meaning['interpreted_kind']
            if kind not in ('level', 'change', 'forecast_revision'):
                raise Unusable('unknown_quantity_kind')
            if endpoint and endpoint['status']=='eligible':
                amount,mode=endpoint['endpoint_value'],endpoint['endpoint_mode']
            else:
                amount, mode = quantity(p.get('quantity'), entry['base_unit'], kind)
            assumptions = []
            if p.get('upper_quantity'):
                upper, upper_mode = quantity(p['upper_quantity'], entry['base_unit'], kind)
                if upper_mode != mode:
                    raise Unusable('range_units_disagree')
                amount = (amount + upper) / 2
                assumptions.append('range_midpoint')
            # Old baseline_quantity fields may themselves be growth/revision amounts.
            # Derive change baselines from observed comparison periods, never trust that field.
            base = None
            pub = pd.Period(a['publication_month'], freq='M')
            if endpoint and endpoint['status']=='eligible':
                deadline=pd.Period(endpoint['endpoint_month'],freq='M')
                start,end,timing=pub+1,deadline+1,'linear_path_until_deadline;hold_endpoint_for_horizon_overshoot'
            else:
                start, end, timing = packet_window(p, pub)
            if end < start:
                raise Unusable('empty_target_window')
            if amount < 0 and kind == 'level' and entry['base_factor'] != 'global_liquids_balance_mbd':
                raise Unusable('negative_physical_level')
            a.update(window_start=str(start), window_end=str(end), timing_rule=timing, converted_amount=amount, converted_mode=mode)
            e = dict(id=pid, variable=entry['base_factor'], pub=pub, start=start, end=end, kind=kind,
                     amount=amount, mode=mode, baseline=base, direction=meaning['interpreted_direction'],
                     baseline_rule=meaning['baseline_rule'], assumptions=assumptions)
            if kind == 'level' and entry['base_factor']=='global_liquids_balance_mbd' and meaning['interpreted_direction']=='decrease':
                e['amount'] = -abs(amount)
            if endpoint and endpoint['status']=='eligible':
                anchor_start=pub
                effective=parse_span(p.get('effective_date_text'),pub)
                if effective:anchor_start=max(pub,effective[0])
                if anchor_start>=deadline:
                    raise Unusable('linear_start_not_before_endpoint')
                end_value=amount
                pub_base=endpoint.get('baseline_value')
                if pub_base is None:pub_base=baseline.at[pub,entry['base_factor']]
                if kind=='change':
                    if pd.isna(pub_base):raise Unusable('missing_publication_baseline_for_endpoint_change')
                    signed=-abs(amount) if endpoint['direction']=='decrease' else abs(amount)
                    end_value=pub_base*(1+signed/100) if mode=='relative_percent' else pub_base+signed
                pub_flat=baseline.at[pub,entry['base_factor']]
                if entry['base_factor']!='global_liquids_balance_mbd' and end_value<0:
                    raise Unusable('negative_physical_endpoint')
                if pd.notna(pub_flat) and pub_flat>0 and entry['base_factor']!='global_liquids_balance_mbd':
                    lo,hi=(.5,1.5) if entry['base_factor']=='demand_global_oil' else (.25,4.)
                    if not lo*pub_flat<=end_value<=hi*pub_flat:
                        raise Unusable('endpoint_fails_publication_baseline_sanity_check')
                e.update(linear=True,deadline=deadline,linear_start=anchor_start,endpoint_value=end_value,
                         endpoint_change_baseline=pub_base if kind=='change' else None)
                a.update(endpoint_month=str(deadline),endpoint_value=end_value,endpoint_baseline_rule=endpoint['baseline_rule'])
            events.append(e)
        except Unusable as exc:
            a['reason'] = str(exc)
    groups = {}
    for e in events:
        groups.setdefault(e['variable'], []).append(e)
    wide_flat = pd.DataFrame({f'{v}__h{h}': observed[v] if h == 0 else baseline[v]
                              for v in observed for h in range(3)}, index=months)
    wide_adjusted = wide_flat.copy()
    cells = []
    candidates_log = []
    for asof in months:
        for h in (1, 2):
            target = asof + h
            for variable, pool in groups.items():
                active = [e for e in pool if e['pub'] <= asof and e['start'] <= target <= e['end']
                          and (not e.get('linear') or asof<e['deadline'])]
                if not active:
                    continue
                flat = baseline.at[asof, variable]
                previous = None
                selected = []
                for pub in sorted({e['pub'] for e in active}):
                    local = []
                    for e in (e for e in active if e['pub'] == pub):
                        a = audit[e['id']]
                        a['eligible_cells'] += 1
                        try:
                            current = e.copy()
                            base_start = base_end = None
                            linear_context={}
                            if e.get('linear'):
                                value,fraction,anchor=linear_value(flat,asof,target,e['deadline'],e['endpoint_value'],e['linear_start'])
                                assumption='linear_endpoint_reanchored_to_current_observation'
                                linear_context=dict(linear_anchor_month=str(anchor),linear_anchor_value=flat,
                                                    linear_fraction=fraction,endpoint_month=str(e['deadline']),endpoint_value=e['endpoint_value'],
                                                    endpoint_change_baseline=e.get('endpoint_change_baseline'))
                            elif e['kind']=='change' and e['baseline_rule']!='asof_one_off_change':
                                if e['baseline_rule']=='previous_year_same_period':
                                    base_start, base_end = e['start']-12, e['end']-12
                                elif e['baseline_rule']=='previous_month':
                                    base_start = base_end = target-1
                                elif e['baseline_rule']=='previous_quarter':
                                    base_start, base_end = e['start']-3, e['end']-3
                                if base_start is None or base_end>asof:
                                    raise Unusable('comparison_baseline_not_yet_observed')
                                baseline_months = pd.period_range(base_start,base_end,freq='M')
                                reference = observed[variable].reindex(baseline_months)
                                if reference.isna().any():
                                    raise Unusable('comparison_baseline_missing')
                                current['baseline'] = float(reference.mean())
                            if not e.get('linear'):
                                value, assumption = implied_value(current, flat, previous=None)
                                if e['kind']=='change':
                                    assumption = e['baseline_rule']
                            if not math.isfinite(value):
                                raise Unusable('nonfinite_projection')
                            if value < 0 and variable != 'global_liquids_balance_mbd':
                                raise Unusable('negative_physical_projection')
                            if variable == 'refinery_us_utilization' and not 0 <= value <= 100:
                                raise Unusable('utilization_outside_0_100')
                            # Reject implausible levels; never clamp them or reinterpret solely by size.
                            if pd.notna(flat) and flat>0 and variable!='global_liquids_balance_mbd':
                                lo,hi = (.5,1.5) if variable=='demand_global_oil' else (.25,4.)
                                if not lo*flat <= value <= hi*flat:
                                    raise Unusable('projection_fails_baseline_relative_sanity_check')
                            if variable=='global_liquids_balance_mbd' and abs(value)>30:
                                raise Unusable('balance_outside_sanity_bounds')
                            context_e = dict(e, comparison_start=str(base_start) if base_start else '',
                                             comparison_end=str(base_end) if base_end else '',
                                             comparison_value=current.get('baseline') if e['kind']=='change' else None,
                                             **linear_context)
                            local.append((context_e, value, assumption))
                        except Unusable as exc:
                            a['cell_rejections'][str(exc)] += 1
                    if local:
                        # Same publication month: shortest target interval wins. Days never decide.
                        span = min(e['end'].ordinal-e['start'].ordinal for e, _, _ in local)
                        chosen = [item for item in local if item[0]['end'].ordinal-item[0]['start'].ordinal == span]
                        if any(e['kind']=='level' for e,_,_ in chosen):
                            chosen = [item for item in chosen if item[0]['kind']=='level']
                        previous = float(np.median(sorted({round(value, 12) for _, value, _ in chosen})))
                        selected = chosen
                if not selected:
                    continue
                value = previous
                wide_adjusted.at[asof, f'{variable}__h{h}'] = value
                changed = pd.isna(flat) or not math.isclose(value, flat, rel_tol=1e-12, abs_tol=1e-12)
                ids = [e['id'] for e, _, _ in selected]
                distinct = {round(v, 12) for _, v, _ in selected}
                row = dict(asof_month=str(asof), target_month=str(target), horizon=h, variable=variable,
                           flat_value=flat, adjusted_value=value, changed=changed, packet_ids=';'.join(ids),
                           selected_publication_month=str(selected[0][0]['pub']), same_month_conflict=len(distinct)>1,
                           baseline_source_month=last_source.at[asof, variable],
                           assumptions=';'.join(sorted({a for e, _, a in selected} | {a for e, _, _ in selected for a in e['assumptions']})))
                cells.append(row)
                for e, implied, assumption in selected:
                    audit[e['id']]['contributing_cells'] += 1
                    audit[e['id']]['changed_cells'] += int(changed)
                    candidates_log.append(dict(asof_month=str(asof), target_month=str(target), variable=variable,
                                               packet_id=e['id'], implied_value=implied, selected_cell_value=value,
                                               assumption=assumption, interpreted_kind=e['kind'],
                                               comparison_start=e.get('comparison_start'),comparison_end=e.get('comparison_end'),
                                               comparison_value=e.get('comparison_value'), interpreted_amount=e['amount'],
                                               interpreted_mode=e['mode'], interpreted_direction=e['direction'],
                                               linear_anchor_month=e.get('linear_anchor_month'),linear_anchor_value=e.get('linear_anchor_value'),
                                               linear_fraction=e.get('linear_fraction'),endpoint_month=e.get('endpoint_month'),endpoint_value=e.get('endpoint_value'),
                                               endpoint_change_baseline=e.get('endpoint_change_baseline')))
    for a in audit.values():
        if a['contributing_cells']:
            a['status'] = 'applied'
            a['reason'] = 'contributes_to_projection'
        elif not a['reason']:
            a['reason'] = ('superseded_or_lower_priority' if a['eligible_cells'] > sum(a['cell_rejections'].values())
                           else ('no_eligible_future_month_in_dataset' if not a['eligible_cells'] else 'all_eligible_cells_rejected'))
        a['cell_rejections'] = json.dumps(dict(a['cell_rejections']), sort_keys=True)
    manifest = []
    for v in observed:
        matches = [entry for entry in mapping.values() if entry.get('base_factor') == v]
        role = 'target_or_price_history_reference' if v.startswith(('wti_price', 'price_')) else 'existing_model_input'
        if v == 'demand_global_oil':
            role = 'new_global_demand_proxy'
        manifest.append(dict(variable=v, role=role, packet_targeted=v in groups,
                             units=matches[0]['base_unit'] if matches else 'original_model_units',
                             observed_months=int(observed[v].notna().sum()),
                             first_observed_month=str(observed[v].first_valid_index()),
                             last_observed_month=str(observed[v].last_valid_index()),
                             packet_mapping_definition=matches[0].get('definition', '') if matches else 'Copied from original model matrix'))
    # Every row includes target-month labels and baseline age; h0 is never imputed/adjusted.
    long = []
    lookup = {(x['asof_month'], x['horizon'], x['variable']): x for x in cells}
    for asof in months:
        for h in range(3):
            for v in observed:
                src = last_source.at[asof, v] if h else (str(asof) if pd.notna(observed.at[asof, v]) else None)
                update = lookup.get((str(asof), h, v), {})
                long.append(dict(asof_month=str(asof), target_month=str(asof+h), horizon=h, variable=v,
                                 flat_value=wide_flat.at[asof, f'{v}__h{h}'], adjusted_value=wide_adjusted.at[asof, f'{v}__h{h}'],
                                 baseline_source_month=src, baseline_age_months=asof.ordinal-pd.Period(src, freq='M').ordinal if src else None,
                                 packet_ids=update.get('packet_ids', ''), packet_adjusted=update.get('changed', False)))
    observed.to_csv(output/'monthly_observations.csv')
    for name, frame in [('three_month_flat.csv', wide_flat), ('three_month_packet_adjusted.csv', wide_adjusted)]:
        frame.index.name = 'asof_month'
        frame = frame.copy()
        frame.insert(0, 'h1_target_month', [str(m+1) for m in months])
        frame.insert(1, 'h2_target_month', [str(m+2) for m in months])
        frame.to_csv(output/name)
    pd.DataFrame(long).to_csv(output/'projection_comparison_long.csv', index=False)
    audit_df = pd.DataFrame(audit.values())
    audit_df.to_csv(output/'packet_application_log.csv', index=False)
    semantic_df = pd.DataFrame(semantics)
    semantic_df.to_csv(output/'packet_semantic_audit.csv', index=False)
    if linear_endpoints:
        endpoint_df=pd.DataFrame(endpoints)
        endpoint_df['contributing_cells']=endpoint_df.packet_id.map(lambda x:audit[x]['contributing_cells'])
        endpoint_df['application_status']=endpoint_df.packet_id.map(lambda x:audit[x]['status'])
        endpoint_df.to_csv(output/'linear_endpoint_audit.csv',index=False)
    pd.DataFrame(cells).to_csv(output/'cell_update_log.csv', index=False)
    pd.DataFrame(candidates_log).to_csv(output/'selected_packet_contributions.csv', index=False)
    pd.DataFrame(manifest).to_csv(output/'variable_manifest.csv', index=False)
    # Invariants exercise actual outputs, not only the synthetic test cases.
    pd.testing.assert_frame_equal(observed.loc[source.index, source.columns], source, check_names=False)
    for v in observed:
        pd.testing.assert_series_equal(wide_adjusted[f'{v}__h0'], observed[v], check_names=False)
        pd.testing.assert_series_equal(wide_flat[f'{v}__h1'], baseline[v], check_names=False)
        pd.testing.assert_series_equal(wide_flat[f'{v}__h2'], baseline[v], check_names=False)
    assert len(audit_df) == len(packets)
    assert all(digest(p) == hashes[str(p)] for p in inputs), 'input changed during build'
    summary = dict(months=len(months), first_month=str(months[0]), last_asof_month=str(months[-1]), last_target_month=str(months[-1]+2),
                   variables=len(observed.columns), original_model_columns=len(source.columns), packet_target_types=len({x['packet']['signal_variable'] for x in packets}),
                   retained_packets=len(packets), packets_applied=int((audit_df.status=='applied').sum()),
                   packets_unapplied=int((audit_df.status!='applied').sum()), unapplied_reasons=audit_df.loc[audit_df.status!='applied', 'reason'].value_counts().to_dict(),
                   projection_cells_with_packet_contributions=len(cells), projection_cells_changed=sum(x['changed'] for x in cells),
                   conflicting_same_month_cells=sum(x['same_month_conflict'] for x in cells),
                   changed_cells_by_variable=dict(Counter(x['variable'] for x in cells if x['changed'])),
                   historical_values_unchanged=True, input_hashes_verified_unchanged=True, input_sha256=hashes,
                   global_demand_last_observation=str(observed.demand_global_oil.last_valid_index()),
                   semantic_packets_checked=len(semantic_df),
                   semantic_packets_supported=int((semantic_df.status=='supported').sum()),
                   semantic_kind_corrections=int(((semantic_df.status=='supported') & (semantic_df.original_kind!=semantic_df.interpreted_kind)).sum()),
                   supported_kind_counts=semantic_df.loc[semantic_df.status=='supported','interpreted_kind'].value_counts().to_dict(),
                   linear_endpoints_enabled=linear_endpoints,
                   validated_for_training=False)
    if linear_endpoints:
        used={e['id'] for e in events if e.get('linear') and audit[e['id']]['contributing_cells']}
        linear_rows=[c for c in candidates_log if c['assumption']=='linear_endpoint_reanchored_to_current_observation']
        summary.update(linear_endpoint_packets_eligible=int((endpoint_df.status=='eligible').sum()),
                       linear_endpoint_packets_applied=len(used),linear_endpoint_cells=len({(c['asof_month'],c['target_month'],c['variable']) for c in linear_rows}))
    (output/'summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
    write_report(output, summary, audit_df, pd.DataFrame(cells), pd.DataFrame(manifest))
    return summary


def write_report(output, summary, audit, cells, manifest):
    policy = '''VERSION 2: supersedes the incorrect version 1 projections. This is a conservative, quote-anchored monthly scenario dataset, not a trained model or an independently fact-checked forecast.
Historical monthly values are copied unchanged. The 62 original model columns plus global oil demand make 63 variables.
For each as-of month h0 is the actual saved observation; h1/h2 initially repeat the latest observation at or before that month.
Missing current observations remain missing in h0. Future baselines may carry older observations; the long table records their source month and age.
No realized future observations are used to initialize future values. The underlying historical inputs are revised/hindsight series, and release lags are not modeled, so this is NOT a point-in-time backtest dataset.

All 1,523 retained KEEP packets receive a new semantic audit. Extracted level/change/revision labels are not trusted.
The number and compatible units must occur in a supporting quote, with explicit syntax establishing its role and explicit subject/geography/commodity coverage matching the target variable.
Ambiguous quantities, ranges, regional/component-to-total mismatches and unsupported revisions are excluded. This is conservative rule-based evidence checking, not exhaustive language understanding or factual verification.
Packets are available from their publication MONTH, ignoring days as requested. Undated effects last publication+1 through publication+3 inclusive.
Explicit target months, quarters, half-years, years, effective dates and clear expiry dates govern the applicable future months. Unsupported/complex timing is left unapplied.
Annual/quarterly average forecast levels are broadcast as constant monthly scenario values across that period; these are not genuine monthly forecasts.
No monthly interpolation or phased schedule is invented. End-period values affect their stated month.
Year-on-year/annual growth uses the observed mean of the matching target period one year earlier, adding/subtracting the quoted amount ONCE. If that whole comparison period is not observed as of the row month, the packet is not applied.
Month-on-month and quarter-on-quarter changes require their actual corresponding prior period. Explicit one-off changes without a stated comparison period use the as-of flat baseline, an intentional naive assumption recorded per cell.
Extracted baseline quantities are ignored: they often contain growth rates rather than absolute totals.
Forecast revision DELTAS and changes in growth rates are excluded without a verified prior forecast. An explicitly restated forecast LEVEL or annual GROWTH AMOUNT is interpreted as that quantity, not added as a revision.
Levels replace; changes add/subtract; percentage changes multiply the baseline; percentage points add to percent variables. Supported units are normalized to the variable's units.
Malformed numbers, ambiguous units, incompatible dimensions, negative physical levels and utilization outside 0–100 are rejected. Baseline-relative sanity checks exclude implausible values; numbers are never clamped to a floor or silently fixed by magnitude alone.
Latest publication MONTH wins. Same-month ties prefer the shortest target interval, then explicitly quoted absolute levels over derived changes, then use the median of DISTINCT implied values. Revisions never chain. Packet effects never compound across rolling as-of rows.
The packet log records every packet, including conflicts/supersession, parse failures and out-of-window information. A contributor may produce the same number as the flat baseline.

Global oil demand uses EIA STEO world petroleum/other-liquids consumption as a proxy. Source coverage may differ from IEA/OPEC packet definitions. Last observation is December 2024; later projections carry it forward and explicitly record staleness, not new observations.
Only directly targeted variables are adjusted. Existing lag/change/ratio/seasonality features stay flat in this first version and are not recomputed from adjusted levels.
WTI price and its history/change columns are retained as target/reference data, not automatically approved predictors. Do not feed every exported column into training indiscriminately.
No training, source edits, cloud compute or new model calls were performed.
'''
    (output/'README.txt').write_text(policy, encoding='utf-8')
    if summary.get('linear_endpoints_enabled'):
        policy='''VERSION 3 — LINEAR DATED ENDPOINTS. Supersedes v2 only for the projection build; saved v2 XGBoost comparisons remain results for v2.
For eligible quote-backed dated endpoints, each as-of row draws a straight line from its current known value to the fixed target value at the deadline. Only h1/h2 are modified; h0 is unchanged.
For a dated change with no explicit numeric baseline, the endpoint is derived ONCE from the publication-month observation, not recomputed by adding the change each later month. Explicit quoted absolute endpoints take priority over a quoted change amount.
Paths re-anchor from each later month's observed/current known baseline toward the SAME endpoint. A future effective start keeps projections flat until that start.
Year-only deadlines are explicitly assumed to mean December. Ambiguous decade dates require an explicit target year also present in the quote. No linear path is invented from an annual-average forecast, expiry/hold date, capacity/production mismatch, counterfactual displacement, range, or unsupported comparison baseline.
The path stops at the endpoint without overshooting. If h2 extends past the deadline while the as-of month is still before it, h2 holds the endpoint. Once the as-of month reaches the deadline, that old endpoint packet expires.
Latest-publication and target-specificity conflict rules still apply. Therefore an eligible endpoint may be superseded by a newer or more specific forecast.
Straight-line paths are a modeling assumption, not monthly forecasts stated by the publisher. See linear_endpoint_audit.csv and selected_packet_contributions.csv for dates, endpoints, anchors and interpolation fractions.

'''+policy.replace('VERSION 2: supersedes the incorrect version 1 projections. ','')
        policy=policy.replace('No monthly interpolation or phased schedule is invented. End-period values affect their stated month.',
                              'Apart from the explicit linear endpoint paths above, no monthly interpolation or phased schedule is invented. Other end-period records retain their existing target-month behavior.')
        (output/'README.txt').write_text(policy,encoding='utf-8')
    metrics = {k:v for k,v in summary.items() if not isinstance(v, dict)}
    tables = '<h2>Dataset</h2>'+pd.DataFrame(metrics.items(), columns=['Measure','Value']).to_html(index=False)
    tables += '<h2>Packets not applied</h2>'+audit.loc[audit.status!='applied','reason'].value_counts().rename_axis('Reason').reset_index(name='Packets').to_html(index=False)
    if not cells.empty:
        tables += '<h2>Changes by variable</h2>'+cells[cells.changed].groupby('variable').size().rename('Changed future cells').reset_index().to_html(index=False)
    tables += '<h2>Variables and coverage</h2>'+manifest.to_html(index=False)
    if summary.get('linear_endpoints_enabled'):
        endpoint_table=pd.read_csv(output/'linear_endpoint_audit.csv')
        endpoint_table=endpoint_table[endpoint_table.status=='eligible'][['packet_id','variable','publication_month','endpoint_month','endpoint_value','contributing_cells','application_status','date_assumption']]
        tables='<h2>Quote-backed linear endpoint forecasts</h2>'+endpoint_table.to_html(index=False)+tables
    links = ['three_month_packet_adjusted.csv','three_month_flat.csv','monthly_observations.csv','projection_comparison_long.csv','packet_semantic_audit.csv','packet_application_log.csv','cell_update_log.csv','variable_manifest.csv','summary.json']
    if summary.get('linear_endpoints_enabled'):links.insert(4,'linear_endpoint_audit.csv')
    page = '<!doctype html><meta charset="utf-8"><title>Monthly packet projections</title><style>body{font:16px system-ui;max-width:1200px;margin:40px auto;padding:0 20px;color:#182637}table{border-collapse:collapse;font-size:14px}td,th{padding:7px 12px;border-bottom:1px solid #ddd;text-align:left}h1,h2{color:#123c63}pre{white-space:pre-wrap;font:15px/1.6 system-ui}a{color:#1262a2}</style><h1>Monthly packet projections</h1><p>Separate dataset • historical values preserved • current month + two projected months</p>'
    page += '<p>'+' · '.join(f'<a href="{n}">{html.escape(n)}</a>' for n in links)+'</p>'+tables+'<h2>Rules and limitations</h2><pre>'+html.escape(policy)+'</pre>'
    (output/'REPORT.html').write_text(page, encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--data-dir', type=Path, default=DEFAULT_DATA)
    parser.add_argument('--output', type=Path, default=None)
    parser.add_argument('--linear-endpoints',action='store_true')
    args = parser.parse_args()
    chosen_output=args.output or (ROOT/'PacketIntegration/monthly_projection_v3_linear' if args.linear_endpoints else OUTPUT)
    result = build(args.data_dir, chosen_output,linear_endpoints=args.linear_endpoints)
    print(json.dumps({k:v for k,v in result.items() if k!='input_sha256'}, indent=2))
