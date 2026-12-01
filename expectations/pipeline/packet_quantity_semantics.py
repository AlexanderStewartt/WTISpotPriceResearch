"""Conservative quote-anchored interpretation. Abstains rather than trusts extracted labels.

These rules establish explicit textual/numeric support, not independent factual truth.
No raw source documents or model services are needed.
"""
import re

UNIT = r'''(?:millions?\s+(?:of\s+)?barrels?(?:\s+(?:per\s+day|a\s+day))?|billion\s+barrels?|thousands?\s+(?:of\s+)?(?:barrels?|bbl)(?:\s+per\s+day)?|million\s+(?:b/d|bbl/d|bpd)|thousand\s+(?:b/d|bbl/d)|mmbl/d|mmbbl/d|mmbpd|mmbd|mb/d|kb/d|tb/d|bbl/d|b/d|bpd|mbd|kbd|million\s+barrels|percentage\s+points?|percent(?:age)?|%|dollars?\s+per\s+barrel|per\s+barrel|\$/bbl|\$/b|/bbl|/barrel|barrels?)'''
MENTION = re.compile(r'(?<![\w.])(?P<n>[+-]?(?:\d[\d,]*(?:\.\d+)?|\.\d+))\s*(?P<u>'+UNIT+r')(?!\w)', re.I)
COUNTRIES = {
    'USA': r'\b(?:united states|u\.?s\.?a?\.?|american)\b',
    'CAN': r'\bcanad(?:a|ian)\b', 'SAU': r'\bsaudi(?: arabia)?\b',
    'RUS': r'\brussi(?:a|an)\b', 'IRQ': r'\biraq(?:i)?\b',
    'ARE': r'\b(?:uae|u\.?a\.?e\.?|united arab emirates|emirati)\b',
    'BRA': r'\bbrazil(?:ian)?\b', 'NOR': r'\b(?:norway|norwegian)\b',
    'JP': r'\bjapan(?:ese)?\b', 'KR': r'\b(?:south korea|korean?)\b',
    'DE': r'\bgerman(?:y)?\b', 'CN': r'\bchin(?:a|ese)\b',
    'IN': r'\bindia(?:n)?\b', 'GB': r'\b(?:united kingdom|uk|britain|british)\b',
}
DOWN = r'(?:fall|fell|declin|decreas|reduc|cut|contract|drop|plung|plummet|shrink|loss|lose|lost)'
UP = r'(?:grow|grew|grown|growth|increas|ris|rose|rais|gain|expand|expansion|add|climb|surge|boost)'


def normalized_unit(s):
    s = s.lower().strip()
    if s.startswith('/'):
        return 'dollars/barrel'
    if s.startswith('dollar'):
        return 'dollars/barrel'
    if s == 'percentage points':
        return 'percentagepoints'
    return s


def scope_supported(variable, clause, before, after):
    """Require the quoted subject to match the saved variable, including geography/coverage."""
    near = before[-150:] + after[:50]
    if variable == 'demand_global_oil':
        if not re.search(r'\b(?:demand|consumption)\b', clause):
            return False, 'quote_not_about_demand'
        subjects = list(re.finditer(r'\b(?:global|world(?:wide)?|oecd|non-oecd|europe|european|china|chinese|india|indian|us|u\.s\.|united states|gasoline|diesel|jet|petrochemical|non-oe?cd)\b', before))
        if not subjects or subjects[-1].group().lower() not in ('global','world','worldwide'):
            return False, 'global_scope_not_established_at_quantity'
        if re.search(r'\b(?:jet|gasoline|diesel|petrochemical|naphtha|fuel oil)\b', near):
            return False, 'product_component_is_not_global_total'
        return True, ''
    if variable == 'global_liquids_balance_mbd':
        if not re.search(r'\b(?:balance|surplus|deficit|stock build|stock draw|inventory build|inventory draw)\b', near):
            return False, 'supply_or_demand_alone_is_not_balance'
        if not re.search(r'\b(?:global|world|worldwide)\b', clause):
            return False, 'global_scope_not_established_at_quantity'
        return True, ''
    if variable == 'opec_spare_capacity_mbd':
        if not re.search(r'\bopec\b', clause) or not re.search(r'\bspare (?:crude |oil |production )?capacity\b', near):
            return False, 'quote_not_opec_spare_capacity'
        return True, ''
    if variable == 'wti_price':
        if not re.search(r'\b(?:wti|west texas intermediate)\b', clause):
            return False, 'quote_not_wti'
        if re.search(r'\b(?:spread|premium|discount|brent)\b', near):
            return False, 'price_spread_or_other_benchmark'
        return True, ''
    if variable.startswith('supply_'):
        country = variable.removeprefix('supply_')
        if not re.search(COUNTRIES[country], clause):
            return False, 'country_not_supported_in_quote'
        located = [(m.start(),key) for key,pattern in COUNTRIES.items() for m in re.finditer(pattern,before)]
        if located and max(located)[1]!=country:
            return False, 'nearest_country_subject_disagrees_with_variable'
        if re.search(r'\b(?:permian|bakken|eagle ford|offshore|shale|tight oil|lower 48|seven regions|new well|gulf of mexico|opec\+|non-opec|ngl|natural gas liquids|total liquids|crude oil and (?:other )?liquids|petroleum and other liquids|exports?|imports?)\b', near):
            return False, 'regional_or_liquids_scope_mismatch'
        if not re.search(r'\bcrude\b', clause) or not re.search(r'\b(?:production|output|supply)\b', clause):
            return False, 'crude_production_scope_not_explicit'
        return True, ''
    if variable.startswith('intl_'):
        country = variable.rsplit('_',1)[-1]
        if not re.search(COUNTRIES[country], clause):
            return False, 'country_not_supported_in_quote'
        if '_demand_' in variable:
            if not re.search(r'\b(?:demand|consumption)\b', clause) or re.search(r'\b(?:gasoline|diesel|jet|naphtha)\b', near):
                return False, 'country_total_demand_scope_mismatch'
        elif not re.search(r'\bcrude\b', clause) or not re.search(r'\b(?:stock|stocks|inventor)', clause):
            return False, 'crude_inventory_scope_mismatch'
        return True, ''
    if not re.search(COUNTRIES['USA'], clause):
        return False, 'us_scope_not_explicit_in_quote'
    if variable.startswith('refinery_'):
        if not re.search(r'\brefiner', clause):
            return False, 'quote_not_about_refinery'
        needed = (r'\butili[sz]ation\b' if variable.endswith('utilization') else
                  r'\b(?:operable|operating) capacity\b' if variable.endswith('capacity') else
                  r'\bgross inputs?\b' if variable.endswith('gross_inputs') else r'\bcrude\b.*\b(?:input|intake|run)')
        return (bool(re.search(needed, clause)), 'refinery_measure_not_explicit')
    if variable.startswith('stocks_'):
        if not re.search(r'\bcrude\b', clause) or not re.search(r'\b(?:stocks?|inventor)', clause):
            return False, 'quote_not_crude_stocks'
        if variable == 'stocks_us_commercial' and not re.search(r'\b(?:commercial|excluding.*spr)\b', clause):
            return False, 'commercial_inventory_scope_not_explicit'
        return True, ''
    if variable.startswith('demand_us_'):
        if not re.search(r'\b(?:demand|consumption|supplied)\b', clause):
            return False, 'quote_not_about_demand'
        topic = (r'\b(?:total petroleum|total liquid fuels|petroleum products|petroleum consumption)\b' if variable.endswith('total_petroleum') else
                 r'\bgasoline\b' if variable.endswith('gasoline') else
                 r'\bdistillate\b' if variable.endswith('fuel_oil') else r'\bjet\b')
        return (bool(re.search(topic, clause)), 'product_demand_scope_not_explicit')
    return False, 'unsupported_variable_scope'


def interpret_mention(before, after, variable, value):
    b = before[-180:]
    a = after[:70]
    if re.search(r'\b(?:from|versus|vs\.?|compared with|compared to)\s+(?:about |around |approximately |a |an )*$', b):
        return None, None, None, 'number_is_a_comparison_baseline_not_target'
    # Revised BY a number changes a prior forecast (possibly its growth), not observed supply/demand.
    if re.search(r'(?:revis\w*|downgrad\w*|upgrad\w*|adjust\w*|cut|rais\w*|down|up)[^.;!?]{0,65}\bby\s+(?:about |around |a further |another |a |an |record )*$', b) and re.search(r'forecast|outlook|projection|estimate|growth', b):
        return None, None, None, 'revision_delta_requires_verified_prior_forecast'
    if re.match(r'\s*(?:less|more|lower|higher) than (?:previously |last month|forecast|projected|expected)', a):
        return None, None, None, 'revision_delta_requires_verified_prior_forecast'
    # Deficits and surpluses are balance LEVELS, not total supply or demand.
    if variable == 'global_liquids_balance_mbd' and re.search(r'\b(?:deficit|surplus)\b[^.;!?]{0,50}(?:of|at|to)\s*$', b):
        return 'level', 'decrease' if 'deficit' in b else 'increase', 'none', ''
    by_change = (re.search(r'(?:'+UP+'|'+DOWN+r')\w*[^.;!?]{0,55}\bby\s+(?:about |around |approximately |a further |another |a |an |record )*$', b)
                 or re.search(r'\b(?:increase|decrease|growth|gain|decline|reduction|cut|loss|expansion)\s+of\s+(?:about |around |approximately |a further |another |a |an |record )*$', b))
    direct_change = re.search(r'(?:'+UP+'|'+DOWN+r')\w*\s+(?:by |about |around |approximately |a further |another |a |an |record )*$', b)
    trailing_change = re.match(r'\s*(?:annual |year-on-year |y-o-y )?(?:increase|decrease|gain|loss|growth|decline|reduction|cut)\b', a)
    growth = re.search(r'\b(?:growth|expansion|gain)\b', b)
    level_cue = re.search(r'\b(?:to|at|of|average|averaging|reach|reaching|total|totalling|totaling)\s+(?:about |around |approximately |an estimated |a record |nearly |roughly )*$', b)
    if by_change or direct_change or trailing_change or growth:
        # "demand falls TO 90" is a level; "growth falls TO 1.2" is still a growth amount.
        if level_cue and not growth and not by_change and not trailing_change:
            return 'level', 'unchanged', 'none', ''
        if growth and re.search(r'\b(?:slow|decelerat|eas|moderate|declin|decreas|fall|reduc|drop)\w*[^.;!?]*\bby\s*$', b):
            return None, None, None, 'change_in_growth_is_not_change_in_total'
        if value < 0:
            direction = 'decrease'
        elif growth and not by_change and (level_cue or not direct_change):
            direction = 'increase'  # Slower positive growth still increases the total.
        else:
            # Closest directional verb/noun before the number decides the sign.
            signs = list(re.finditer(UP+'|'+DOWN, b))
            direction = 'decrease' if signs and re.match(DOWN, signs[-1].group()) else 'increase'
            if trailing_change and re.match(r'\s*(?:annual |year-on-year |y-o-y )?(?:decrease|loss|decline|reduction|cut)', a):
                direction = 'decrease'
        return 'change', direction, 'needs_comparison_period', ''
    if level_cue:
        return 'level', 'unchanged', 'none', ''
    return None, None, None, 'numeric_role_not_explicit_in_quote'


def audit_packet(record, entry, convert):
    p = record['packet']
    result = dict(packet_id=record['packet_id'], original_kind=p.get('quantity_kind'),
                  original_direction=p.get('direction'), status='excluded', reason='',
                  interpreted_kind='', interpreted_direction='', baseline_rule='',
                  supporting_excerpt='', matched_mentions=0)
    try:
        value, mode = convert(p.get('quantity'), entry['base_unit'], 'change')
    except ValueError as e:
        result['reason'] = str(e)
        return result
    if p.get('upper_quantity'):
        result['reason'] = 'range_requires_joint_semantic_interpretation'
        return result
    accepted, failures = [], []
    quotes = list(dict.fromkeys(str(e.get('quote','')) for e in (p.get('evidence') or []) if isinstance(e,dict)))
    for quote in quotes:
        q = quote.lower().replace('\u2212','-').replace('\u2013','-')
        q = re.sub(r'(?<=\d)[ \u00a0](?=\d{3}(?:\D|$))','',q)
        for m in MENTION.finditer(q):
            try:
                n, qm = convert(dict(number_text=m.group('n'), units_text=normalized_unit(m.group('u'))), entry['base_unit'], 'change')
            except ValueError:
                continue
            if qm != mode or abs(abs(n)-abs(value)) > max(1e-8,abs(value)*1e-6):
                continue
            result['matched_mentions'] += 1
            # Do not split periods in decimal numbers or US abbreviations.
            left = max([q.rfind(sep,0,m.start()) for sep in (';','!','?','\n')] + [-1]) + 1
            for sentence in re.finditer(r'\.\s+(?=[a-z])', q[:m.start()]):
                if not re.search(r'\b(?:u\.s|u\.s\.a|mr|dr|nov|dec)$',q[max(0,sentence.start()-6):sentence.start()]):
                    left = max(left,sentence.end())
            right = len(q)
            endmatch = re.search(r'[;!?]|\.\s+(?=[a-z])',q[m.end():])
            if endmatch:
                right = m.end()+endmatch.start()
            clause = q[left:right]
            before, after = q[left:m.start()],q[m.end():right]
            # A nearby explicit year attached to the matched number must agree with its target.
            target_years = re.findall(r'\b(?:19|20)\d{2}\b',str(p.get('target_period_text') or ''))
            attached = re.match(r'\s*(?:in|for|during)\s+((?:19|20)\d{2})\b',after)
            if attached and target_years and attached.group(1) not in target_years:
                failures.append('quoted_quantity_year_disagrees_with_target')
                continue
            ok, reason = scope_supported(entry['base_factor'],clause,before,after)
            if not ok:
                failures.append(reason)
                continue
            kind, direction, baseline, reason = interpret_mention(before,after,entry['base_factor'],n)
            if not kind:
                failures.append(reason)
                continue
            if kind == 'change':
                if re.search(r'\b(?:month-on-month|m-o-m|month over month)\b',clause):
                    baseline = 'previous_month'
                elif re.search(r'\b(?:quarter-on-quarter|q-o-q)\b',clause):
                    baseline = 'previous_quarter'
                elif re.search(r'\b(?:year-on-year|y-o-y|annual|growth|expansion)\b',before+after) or p.get('period_basis') == 'annual_average':
                    baseline = 'previous_year_same_period'
                elif re.search(r'\b(?:by|increase|decrease|reduction|cut|gain|loss)\b',before+after):
                    baseline = 'asof_one_off_change'
                else:
                    failures.append('change_comparison_period_not_established')
                    continue
            accepted.append((kind,direction,baseline,quote[max(0,left):min(len(quote),right)]))
    meanings = {(k,d,b) for k,d,b,_ in accepted}
    if len(meanings) != 1:
        result['reason'] = 'conflicting_numeric_meanings_in_quotes' if len(meanings)>1 else (failures[0] if failures else 'quantity_and_units_not_matched_in_quote')
        return result
    kind,direction,baseline = next(iter(meanings))
    result.update(status='supported', reason='quote_anchored_quantity_and_scope',interpreted_kind=kind,
                  interpreted_direction=direction,baseline_rule=baseline,supporting_excerpt=accepted[0][3])
    return result
