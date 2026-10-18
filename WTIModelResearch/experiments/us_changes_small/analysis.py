"""Paired diagnostics and four static research figures; no model selection here."""
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import AutoMinorLocator
from features import HERE
from models import metric

LABELS={'raw':'Raw 6','adjusted':'Adjusted 6','both':'Both 12','raw_history':'Raw + history','adjusted_history':'Adjusted + history','both_history':'Both + history','price_only':'Price only','original_core':'Original B','persistence':'Persistence'}
COLORS={'xgb':'#2375ad','ridge':'#d57622','baseline':'#666666'}

def dependence(g):
    g=g.sort_values('month'); periods=pd.PeriodIndex(g.month,freq='M')
    errors=g.signed_error.to_numpy(); pairs=[];all_pairs=[];runs=[];current=None
    for i,(month,error) in enumerate(zip(periods,errors)):
        adjacent=i>0 and month==periods[i-1]+1
        same_refit=adjacent and month.year==periods[i-1].year
        if adjacent:all_pairs.append((errors[i-1],error))
        if same_refit:pairs.append((errors[i-1],error))
        sign=int(np.sign(error)) if abs(error)>.01 else 0
        if sign and current is not None and same_refit and sign==current['sign']:
            current['length']+=1;current['end']=str(month)
        else:
            if current is not None:runs.append(current)
            current=dict(start=str(month),end=str(month),sign=sign,length=1) if sign else None
    if current is not None:runs.append(current)
    def corr(p):
        a=np.array(p)
        return float(np.corrcoef(a[:,0],a[:,1])[0,1]) if len(p)>2 and a[:,0].std()>0 and a[:,1].std()>0 else np.nan
    return dict(lag1_error_correlation=corr(pairs),lag1_pairs=len(pairs),lag1_cross_refit_correlation=corr(all_pairs),lag1_cross_refit_pairs=len(all_pairs),
        longest_underprediction_run=max([r['length'] for r in runs if r['sign']==1],default=0),
        longest_overprediction_run=max([r['length'] for r in runs if r['sign']==-1],default=0),signed_run_count=len(runs)),runs

def analyze(predictions):
    rows=[];run_rows=[]
    for keys,g in predictions.groupby(['phase','family','variant'],sort=False):
        base=dict(zip(['phase','family','variant'],keys))
        dep,runs=dependence(g)
        run_rows.extend([dict(**base,**r) for r in runs])
        for subset,h in [('all',g),('large_moves',g[g.actual_change.abs()>=5])]+[(str(y),h) for y,h in g.groupby('year')]:
            rows.append(dict(**base,subset=subset,**metric(h),**(dep if subset=='all' else {})))
    metrics=pd.DataFrame(rows);metrics.to_csv(HERE/'metrics.csv',index=False)
    pd.DataFrame(run_rows).to_csv(HERE/'signed_error_runs.csv',index=False)
    comparisons=[];monthly=[]
    for (phase,family,variant),g in predictions.groupby(['phase','family','variant'],sort=False):
        if family=='baseline':continue
        for comparator,cfamily in [('persistence','baseline'),('price_only',family),('original_core',family)]:
            c=predictions[(predictions.phase==phase)&(predictions.family==cfamily)&(predictions.variant==comparator)]
            paired=g.merge(c,on='month',suffixes=('','_control'),validate='one_to_one')
            assert len(paired)==len(g)==len(c)
            np.testing.assert_array_equal(paired.actual_price,paired.actual_price_control)
            np.testing.assert_array_equal(paired.actual_change,paired.actual_change_control)
            for subset,h in [('all',paired),('large_moves',paired[paired.actual_change.abs()>=5])]+[(str(y),h) for y,h in paired.groupby('year')]:
                comparisons.append(dict(phase=phase,family=family,variant=variant,comparator=comparator,subset=subset,n=len(h),
                    mae_difference=float(h.signed_error.abs().mean()-h.signed_error_control.abs().mean()),
                    rmse_difference=float(np.sqrt((h.signed_error**2).mean())-np.sqrt((h.signed_error_control**2).mean()))))
            monthly.extend([dict(phase=phase,family=family,variant=variant,comparator=comparator,month=r.month,
                absolute_error_difference=abs(r.signed_error)-abs(r.signed_error_control),squared_error_difference=r.signed_error**2-r.signed_error_control**2) for r in paired.itertuples()])
    pd.DataFrame(comparisons).to_csv(HERE/'comparisons.csv',index=False)
    pd.DataFrame(monthly).to_csv(HERE/'paired_monthly_differences.csv',index=False)
    return metrics

def grid(ax):
    ax.minorticks_on();ax.grid(which='major',alpha=.3);ax.grid(which='minor',alpha=.12);ax.set_axisbelow(True)

def charts(p,m,selection):
    folder=HERE/'charts';folder.mkdir(exist_ok=True)
    def save(fig,name):
        fig.savefig(folder/(name+'.png'),dpi=170,bbox_inches='tight');plt.close(fig)
    variants=list(LABELS)[:-1];val=m[(m.phase=='validation')&(m.subset=='all')]
    fig,ax=plt.subplots(figsize=(11,5));x=np.arange(len(variants))
    for offset,family in [(-.18,'xgb'),(.18,'ridge')]:
        h=val[val.family==family].set_index('variant').loc[variants]
        ax.bar(x+offset,h.mae,width=.36,color=COLORS[family],label=family.upper())
    persist=float(val[val.family=='baseline'].mae.iloc[0]);ax.axhline(persist,color=COLORS['baseline'],ls='--',label=f'Persistence {persist:.3f}')
    ax.set_xticks(x,[LABELS[v] for v in variants],rotation=20,ha='right');ax.axvline(2.5,color='#777',lw=.7);ax.axvline(5.5,color='#777',lw=.7)
    ax.set(title='Validation 2016–2022: primary / with price history / controls',ylabel='MAE ($/barrel)');grid(ax);ax.legend();fig.tight_layout();save(fig,'validation_mae')
    chosen=p[(p.family=='baseline')|p.apply(lambda r:r.variant==selection.get(r.family),axis=1)]
    actual=p[p.family=='baseline'].sort_values('month');dates=pd.to_datetime(actual.month)
    for name,value,actual_col,title in [('monthly_changes','predicted_change','actual_change','Monthly dollar changes'),('prices','prediction','actual_price','Reconstructed monthly prices')]:
        fig,axes=plt.subplots(2,1,figsize=(12,7),sharex=True)
        for ax,family in zip(axes,['xgb','ridge']):
            g=chosen[chosen.family==family].sort_values('month')
            ax.plot(dates,actual[actual_col],color='#222',lw=1.3,label='Actual')
            ax.plot(pd.to_datetime(g.month),g[value],color=COLORS[family],lw=1.15,label=f'{family.upper()}: {LABELS[selection[family]]}')
            if value=='prediction':ax.plot(dates,actual.prediction,color='#888',lw=.8,ls='--',label='Persistence')
            else:ax.axhline(0,color='#888',lw=.6)
            ax.axvline(pd.Timestamp('2023-01-01'),color='#984995',ls='--',lw=1);ax.set_ylabel('$/barrel');grid(ax);ax.legend(loc='upper left',fontsize=8)
        axes[0].set_title(title+' — compact selections fixed using validation MAE\n2016–2022 validation; 2023 onward exploratory, previously inspected');fig.tight_layout();save(fig,name)
    fig,axes=plt.subplots(2,2,figsize=(13,8))
    for ax,family in zip(axes[:,0],['xgb','ridge']):
        g=chosen[chosen.family==family].sort_values('month')
        ax.plot(pd.to_datetime(g.month),g.signed_error,color=COLORS[family],lw=1,label=LABELS[selection[family]])
        ax.plot(dates,actual.signed_error,color='#888',lw=.7,alpha=.7,label='Persistence');ax.axhline(0,color='black',lw=.7)
        ax.axvline(pd.Timestamp('2023-01-01'),color='#984995',ls='--',lw=.9)
        ax.set(title=f'{family.upper()} signed errors: actual − estimate',ylabel='$/barrel');grid(ax);ax.legend(fontsize=8)
    compact=variants[:6]
    for ax,phase in zip(axes[:,1],['validation','exploratory']):
        h=m[(m.phase==phase)&(m.subset=='large_moves')];x=np.arange(len(compact))
        for offset,family in [(-.18,'xgb'),(.18,'ridge')]:
            ax.bar(x+offset,h[h.family==family].set_index('variant').loc[compact].mae,width=.36,color=COLORS[family],label=family.upper())
            control=h[(h.family==family)&(h.variant=='original_core')].mae.iloc[0]
            ax.axhline(control,color=COLORS[family],ls=':',label=f'Original B {family.upper()}')
        ax.axhline(h[h.family=='baseline'].mae.iloc[0],color='#666',ls='--',label='Persistence')
        ax.set_xticks(x,[LABELS[v] for v in compact],rotation=25,ha='right');ax.set(title=f'{phase.title()}: |actual change| ≥ $5; n={int(h.n.iloc[0])}',ylabel='MAE ($/barrel)');grid(ax);ax.legend(fontsize=7)
    fig.suptitle('Signed errors and large moves: all six compact configurations retained');fig.tight_layout();save(fig,'errors_and_large_moves')

def table(d,cols):
    def value(v):
        if isinstance(v,(float,np.floating)):return f'{v:.3f}'
        return str(v)
    return '| '+' | '.join(cols)+' |\n| '+' | '.join(['---']*len(cols))+' |\n'+'\n'.join('| '+' | '.join(value(r[c]) for c in cols)+' |' for _,r in d.iterrows())

def report(m,selection,verification):
    def get(f,v,phase='validation',subset='all'):
        return m[(m.family==f)&(m.variant==v)&(m.phase==phase)&(m.subset==subset)].iloc[0]
    compact=list(LABELS)[:6];lines=['# Small U.S. monthly-change experiment B','',
        '**Hindsight/oracle; reused validation and exploratory history. No independent confirmation.**',
        '', '## Answers', '']
    for f in ['xgb','ridge']:
        primary=min(compact[:3],key=lambda v:get(f,v).mae);best=selection[f];core=get(f,'original_core');price=get(f,'price_only');b=get(f,best)
        lines += [f'**{f.upper()}**: best primary = {LABELS[primary]} (MAE ${get(f,primary).mae:.3f}); best compact for charts = {LABELS[best]} (${b.mae:.3f}).', '',
            f'1. Shrinking fundamentals: primary versus existing B MAE difference ${get(f,primary).mae-core.mae:+.3f}; best compact difference ${b.mae-core.mae:+.3f}. Existing B includes price history, so the primary comparison also removes those predictors; the secondary comparisons isolate shrinking more closely.',
            f'2. Seasonal adjustment: adjusted minus raw MAE ${get(f,"adjusted").mae-get(f,"raw").mae:+.3f} primary; ${get(f,"adjusted_history").mae-get(f,"raw_history").mae:+.3f} with history.',
            f'3. Combining: both minus better single variant ${get(f,"both").mae-min(get(f,"raw").mae,get(f,"adjusted").mae):+.3f} primary; ${get(f,"both_history").mae-min(get(f,"raw_history").mae,get(f,"adjusted_history").mae):+.3f} with history.',
            '4. Adding price history: '+', '.join(f'{LABELS[v]} MAE difference ${get(f,v+"_history").mae-get(f,v).mae:+.3f}' for v in compact[:3])+'.',
            f'5. Best compact MAE versus matched price-only ${b.mae-price.mae:+.3f}; versus existing B ${b.mae-core.mae:+.3f}. Configurations beating both on MAE: '+(', '.join(LABELS[v] for v in compact if get(f,v).mae<min(price.mae,core.mae)) or 'none')+'. Configurations beating both on RMSE: '+(', '.join(f'{LABELS[v]} (${get(f,v).rmse:.3f} versus existing B ${core.rmse:.3f})' for v in compact if get(f,v).rmse<min(price.rmse,core.rmse)) or 'none')+'.',
            f'6. Best compact large-move MAE ${get(f,best,subset="large_moves").mae:.3f}, versus existing B ${get(f,"original_core",subset="large_moves").mae:.3f}, price-only ${get(f,"price_only",subset="large_moves").mae:.3f}, persistence ${get("baseline","persistence",subset="large_moves").mae:.3f}; predicted-change SD / actual-change SD {b.change_sd_ratio:.3f}, versus existing B {core.change_sd_ratio:.3f}.', '']
    lines += ['Negative error differences indicate improvement. All answers above use validation; exploratory results below never selected settings or revised inputs. **No compact configuration improves original B on validation MAE, and none beats either matched trained control on exploratory pooled MAE.** The small validation RMSE improvement for XGBoost Both + history coexists with worse MAE and worse large-move MAE; it does not establish a general improvement. Seasonal adjustment improves validation MAE relative to raw changes in both families; combining helps XGBoost but hurts Ridge. Price history helps all Ridge variants and only adjusted XGBoost. Selected compact models retain compressed change variability (33% and 38% of actual variability) and remain worse than original B on large moves, though better than price-only and persistence on validation large-move MAE.', '',
        '## Complete comparison', '', 'Primary: Raw 6, Adjusted 6, Both 12 contain only fundamentals. Secondary: the same features plus exactly three B price-history predictors. Controls: price only, original B core, persistence. MAE/RMSE are $/barrel. Direction is exact up/down/neutral agreement, with |change| ≤ $0.01 neutral; a zero-change persistence prediction receives no artificial 50% credit.', '']
    for phase in ['validation','exploratory']:
        allm=m[(m.phase==phase)&(m.subset=='all')].copy()
        large=m[(m.phase==phase)&(m.subset=='large_moves')][['family','variant','mae']].rename(columns={'mae':'large_mae'})
        allm=allm.merge(large,on=['family','variant'],validate='one_to_one')
        for comparator,label in [('persistence','delta_persistence'),('price_only','delta_price_only'),('original_core','delta_B')]:
            allm[label]=allm.apply(lambda r:r.mae-get('baseline' if comparator=='persistence' else r.family,comparator,phase).mae if r.family!='baseline' or comparator=='persistence' else np.nan,axis=1)
        lines += [f'### {phase.title()} ({"2016–2022" if phase=="validation" else "2023–June 2026; previously inspected"})','',
            table(allm,['family','variant','n','mae','rmse','delta_persistence','delta_price_only','delta_B','directional_accuracy','large_mae','change_sd_ratio']),'']
    lines += ['## Year-by-year error','',table(m[~m.subset.isin(['all','large_moves'])],['phase','family','variant','subset','n','mae','rmse']),'',
        '## Consecutive errors and lag-one dependence','',
        'Signed error = actual price minus reconstructed price: positive means underprediction. Runs reset at a missing calendar month, January annual refit, or neutral error within ±$0.01. Primary lag-one correlations use exact adjacent calendar pairs within the same annual refit; sensitivity includes refit boundaries. No significance or independence claims. Full run dates/signs are in signed_error_runs.csv.', '',
        table(m[m.subset=='all'],['phase','family','variant','lag1_error_correlation','lag1_pairs','lag1_cross_refit_correlation','lag1_cross_refit_pairs','longest_underprediction_run','longest_overprediction_run']),'',
        '## Sources, formulas and missingness','',
        'Target: existing verified official EIA monthly Cushing WTI spot matrix, January 2000–June 2026 (318 months). Dollar-change target = price(t) − price(t−1); prediction = previous actual monthly price + predicted change. No logarithms, clipping, or removal of negative prices. B history predictors: price_lag1 = price(t−1), price_change_lag1 = price(t−1)−price(t−2), price_change_lag2 = price(t−2)−price(t−3). The anchor is never a primary model input.', '',
        '| Input | Cached source | Units and convention |','| --- | --- | --- |',
        '| U.S. crude + lease condensate production | supply.csv, INTL.57-1-USA-TBPD.M, USA country row | million barrels/day; excludes aggregate duplication |',
        '| Total petroleum products supplied | demand_us.csv, MTTUPUS2 | million barrels/day; consumption proxy |',
        '| Refinery/refiner-blender crude intake | refinery.csv, PET.MCRRIUS2.M | million barrels/day; distinct from gross inputs |',
        '| Commercial crude excluding SPR | canonical_crude_stock_raw; MCESTUS1 monthly from 2005, WCESTUS1 earlier | million barrels; earlier latest weekly observation within month |',
        '| Total gasoline stocks | gasoline_stock_raw, MGTSTUS1 | million barrels; native monthly stock |',
        '| Distillate stocks | distillate_stock_raw, MDISTUS1 | million barrels; native monthly stock |','',
        'Raw = level(t)−level(t−1), requiring adjacent calendar observations. Seasonal adjustment = raw(t)−mean(raw(t−12k), k=1,…,5), requiring at least three numeric references from the current compatible regime. Current and later observations are excluded. No interpolation or bridging gaps. Native stock sources are converted from thousand barrels to million barrels in the preserved verified feature-engineering context.', '',
        'The January 2005 crude-stock change is missing across the lease-stock/basis transition; post-transition seasonal references exclude all pre-2005 changes. January 2021 demand change is missing across the definition break; post-break seasonal references exclude pre-2021 changes. Thus adjusted demand is unavailable during 2021–2023 and January 2024; it is imputed within Ridge training folds and left native-missing in XGBoost. Production lacks cached pre-2000 context, so January 2000 raw change and insufficient-history seasonal values remain missing. Other compatible historical context is reused before 2000. Weekly crude measurement dates, age and approximation flags are saved outside predictors in inventory_quality_flags.csv.', '',
        table(pd.DataFrame(json.loads((HERE/'feature_manifest.json').read_text())),['feature','source_context_start','initial_train_numeric','validation_numeric','exploratory_numeric']),'',
        'Every model shares the same target eligibility and initial 192-month training calendar, 84 validation months and 42 exploratory months. Individual missing predictors never remove rows. Original training coverage rule (≥65% and ≥96 numeric months) is retained; fold_audit.json records candidate/retained/dropped/entirely-unavailable columns, numeric counts, evaluation missingness, and fitted Ridge medians/scales. See verification.json for retained feature-count ranges and empty-training flags.', '',
        '## Frozen protocol and verification','',
        'Annual expanding refits use all preceding months, initially 2000–2015. XGBoost compact and original-core models use the frozen B core settings; the price-only control uses its own frozen settings. Ridge uses the original frozen alpha and training-only median imputation/standard scaling. No hyperparameter search, feature changes after outcomes, early stopping, forced variability, or difficult-month exclusions. The original-core columns are read directly from the saved original manifest. validation_predictions_before_exploratory.csv and validation_selection.json are written before exploratory evaluation. All sixteen trained configurations are then evaluated, with no exploratory selection.', '',
        'Verification completed: '+json.dumps(verification,sort_keys=True)+'.', '',
        '## Charts','']
    for name in ['validation_mae','monthly_changes','prices','errors_and_large_moves']:
        lines += [f'![{name}](charts/{name}.png)','']
    lines += ['## Limits and rerun','',
        'These are revised-vintage realized fundamentals and reused historical outcomes, not a deployable forecast or causal result. Only 84 validation and 42 exploratory monthly targets exist; some regimes and definition-break periods are sparse. A lower pooled error can coexist with compressed changes and worse large-move estimates. The compact chart selections reuse validation outcomes and cannot constitute independent confirmation. Paired differences are descriptive, not significance tests.', '',
        'From C:\\Users\\admin\\Desktop\\WTIModelResearch:', '', '```powershell',
        '.\\.venv\\Scripts\\python.exe -B experiments/us_changes_small/run.py --offline',
        '.\\.venv\\Scripts\\python.exe -B -m unittest discover -s experiments/us_changes_small -p "test_*.py" -v',
        '.\\.venv\\Scripts\\python.exe -B experiments/us_changes_small/run.py --offline --verify', '```', '',
        'The last command reruns the entire experiment offline, compares all deterministic CSV hashes, and reloads every saved model to check its predictions. It overwrites only this experiment directory. The protected project hash inventory is compared on every run; all pre-existing files must remain unchanged.']
    (HERE/'report.md').write_text('\n'.join(lines),encoding='utf-8')
