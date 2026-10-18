import calendar, math
MISSING = {'': 'missing', '-':'not_reported', '--':'not_applicable', 'NA':'not_available', 'N/A':'not_available', 'W':'withheld', 'x':'not_applicable', '..':'missing', 'nan':'missing'}
def numeric(value,source=None):
    token=str(value).strip()
    if source=='jodi' and token in {'N/A','x','..','-'}:
        return None,{'N/A':'data_not_applicable','x':'unit_not_applicable','..':'conversion_factor_not_available','-':'not_reported'}[token]
    if token in MISSING: return None,MISSING[token]
    try:
        n=float(token.replace(',',''))
    except ValueError as exc: raise ValueError('Unknown numeric/status token: '+token) from exc
    if not math.isfinite(n): raise ValueError('Nonfinite value')
    return n,''
def rate(value,unit,period):
    if value is None: return None
    days=calendar.monthrange(int(period[:4]),int(period[5:7]))[1]
    if unit in ('KBD','thousand_barrels/day'): return value/1000
    if unit=='KBBL': return value/1000/days
    if unit=='KL': return value*1000/0.158987294928/1e6/days
    if unit=='gallons': return value/42/1e6/days
    return None
