import numpy as np
import pandas as pd

def measures(actual,predicted):
    a,p=np.asarray(actual,dtype=float),np.asarray(predicted,dtype=float)
    if len(a)==0: return dict(n=0,mae=np.nan,rmse=np.nan,bias=np.nan)
    if not np.isfinite(a).all() or not np.isfinite(p).all(): raise ValueError('Nonfinite scored observations')
    error=a-p
    return dict(n=len(a),mae=float(np.abs(error).mean()),rmse=float(np.sqrt(np.mean(error**2))),bias=float(error.mean()))

def pair_baseline(model,baseline,tolerance=.01):
    if model.month.duplicated().any() or baseline.month.duplicated().any(): raise ValueError('Duplicate paired months')
    if set(model.month)!=set(baseline.month): raise ValueError('Mismatched evaluated months')
    p=model.merge(baseline[['month','actual','prediction']],on='month',validate='one_to_one',suffixes=('','_baseline'))
    if not np.allclose(p.actual,p.actual_baseline,atol=1e-9,rtol=0): raise ValueError('Inconsistent paired targets')
    p['absolute_error']=np.abs(p.actual-p.prediction)
    p['baseline_absolute_error']=np.abs(p.actual-p.prediction_baseline)
    p['absolute_error_difference']=p.absolute_error-p.baseline_absolute_error
    p['outcome']=np.where(p.absolute_error_difference< -tolerance,'win',np.where(p.absolute_error_difference>tolerance,'loss','tie'))
    p['cumulative_difference']=p.sort_values('month').absolute_error_difference.cumsum().reindex(p.index)
    return p.sort_values('month')

def compression(actual,predicted):
    a,p=np.asarray(actual,dtype=float),np.asarray(predicted,dtype=float)
    m=measures(a,p)
    ar=float(np.ptp(a)); pr=float(np.ptp(p)); ast=float(np.std(a,ddof=1)); pst=float(np.std(p,ddof=1))
    slope=float(np.cov(a,p,ddof=1)[0,1]/np.var(a,ddof=1)) if ast>0 else np.nan
    m.update(actual_min=float(a.min()),actual_max=float(a.max()),predicted_min=float(p.min()),predicted_max=float(p.max()),
             actual_std=ast,predicted_std=pst,std_ratio=pst/ast if ast>0 else np.nan,range_ratio=pr/ar if ar>0 else np.nan,
             predicted_on_actual_slope=slope,correlation=float(np.corrcoef(a,p)[0,1]) if ast>0 and pst>0 else np.nan)
    return m

def error_runs(frame,tolerance=.01):
    d=frame.sort_values('month').copy(); d['period']=pd.PeriodIndex(d.month,freq='M')
    rows=[]; current=None
    for r in d.itertuples():
        state=1 if r.signed_error>tolerance else (-1 if r.signed_error< -tolerance else 0)
        continuation=current and state==current['state'] and r.period.ordinal==current['last_ordinal']+1 and r.year==current['year']
        if not continuation:
            if current: rows.append(current)
            current=None if state==0 else dict(state=state,year=r.year,start=r.month,end=r.month,n=0,total_error=0.,last_ordinal=r.period.ordinal)
        if current:
            current['n']+=1; current['end']=r.month; current['total_error']+=r.signed_error;current['last_ordinal']=r.period.ordinal
    if current: rows.append(current)
    for r in rows:
        r['direction']='underprediction' if r.pop('state')>0 else 'overprediction';r['mean_signed_error']=r.pop('total_error')/r['n'];r.pop('last_ordinal')
    return pd.DataFrame(rows)

def lag_pairs(frame,max_lag=6):
    x=frame.copy(); x.index=pd.PeriodIndex(x.month,freq='M'); x=x.sort_index()
    x=x.reindex(pd.period_range(x.index.min(),x.index.max(),freq='M'))
    rows=[]
    for boundary in ['within_refit_year','including_refit_boundaries']:
        for lag in range(1,max_lag+1):
            z=pd.DataFrame({'current':x.signed_error,'lagged':x.signed_error.shift(lag),'same_year':x.year.eq(x.year.shift(lag))})
            if boundary=='within_refit_year': z=z[z.same_year]
            z=z.dropna(subset=['current','lagged'])
            rows.append(dict(boundary_policy=boundary,lag=lag,n_pairs=len(z),error_correlation=float(z.current.corr(z.lagged)) if len(z)>2 and z.current.std()>0 and z.lagged.std()>0 else np.nan))
    return pd.DataFrame(rows)

def rolling_errors(frame,window=6):
    d=frame.copy();d.index=pd.PeriodIndex(d.month,freq='M');d=d.sort_index()
    d=d.reindex(pd.period_range(d.index.min(),d.index.max(),freq='M'))
    return pd.DataFrame({'month':d.index.astype(str),'trailing_bias':d.signed_error.rolling(window,min_periods=window).mean().to_numpy(),
                         'trailing_mae':d.signed_error.abs().rolling(window,min_periods=window).mean().to_numpy(),
                         'window_numeric_months':d.signed_error.rolling(window,min_periods=1).count().to_numpy()})
