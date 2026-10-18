"""Paired diagnostics and publication figures for the registered experiment."""
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.ticker import AutoMinorLocator
from src.common import ROOT
from src.features.engineered import RESULTS
from src.modeling.feature_experiment import scores, paired
from src.diagnostics.calculations import compression, lag_pairs, error_runs

COLORS={'actual':'#202020','original':'#0072B2','selected':'#D55E00','persistence':'#999999','ridge':'#009E73'}

def run():
    p=pd.read_csv(RESULTS/'tables/predictions.csv')
    freeze=json.loads((RESULTS/'frozen_specification.json').read_text(encoding='utf-8'))
    metrics=pd.read_csv(RESULTS/'tables/metrics.csv')
    figdir=RESULTS/'charts';figdir.mkdir(exist_ok=True)
    chosen={s['experiment']:s for s in freeze['selected'] if s['pool']=='full'}
    val=p[p.phase.eq('validation')]
    def get(ex,role):
        model=chosen[ex]['model_id'] if role=='selected' else f'{ex}_canonical_full_original_xgb' if role=='original' else f'{ex}_canonical_full_persistence'
        return val[val.model_id.eq(model)].sort_values('month').copy()
    def dated(g):
        h=g.copy();h.index=pd.PeriodIndex(h.month,freq='M')
        return h.reindex(pd.period_range(h.index.min(),h.index.max(),freq='M')).set_axis(pd.period_range(h.index.min(),h.index.max(),freq='M').to_timestamp())
    def style(ax,time=False):
        ax.grid(True,alpha=.24);ax.minorticks_on();ax.grid(which='minor',alpha=.10)
        if time:
            ax.xaxis.set_major_locator(mdates.YearLocator());ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y'))
            ax.xaxis.set_minor_locator(mdates.MonthLocator(bymonth=[4,7,10]))
            for year in range(2017,2023):ax.axvline(pd.Timestamp(year,1,1),color='#888888',lw=.5,alpha=.3)
    def save(name,fig):
        fig.savefig(figdir/(name+'.png'),dpi=160,bbox_inches='tight');fig.savefig(figdir/(name+'.svg'),bbox_inches='tight');plt.close(fig)
    fig,axes=plt.subplots(2,1,figsize=(13,8),layout='constrained')
    for ex,ax in zip(['A','B'],axes):
        for role in ['original','selected']:
            h=dated(get(ex,role));ax.plot(h.index,h.prediction,label=role.capitalize()+' XGBoost',color=COLORS[role])
        ax.plot(h.index,h.actual,label='Actual monthly WTI',color=COLORS['actual'])
        ax.set_title(ex+' — validation price levels, n=84');ax.set_ylabel('Dollars/barrel');style(ax,True);ax.legend(ncol=3)
    fig.suptitle('Hindsight/oracle — official monthly target; validation 2016–2022')
    save('price_paths',fig)
    fig,axes=plt.subplots(2,1,figsize=(13,8),layout='constrained')
    consecutive_changes=[]
    for ex,ax in zip(['A','B'],axes):
        for role in ['original','selected']:
            h=dated(get(ex,role))
            change=h.prediction.diff() if ex=='A' else h.predicted_change
            ax.plot(h.index,change,label=role.capitalize()+' XGBoost',color=COLORS[role])
            if ex=='A':
                valid=change.notna()&h.actual_change.notna()
                consecutive_changes.append(dict(experiment=ex,role=role,definition='prediction(t)-prediction(t-1); consecutive evaluation months; includes annual refits',**compression(h.actual_change[valid],change[valid])))
        ax.plot(h.index,h.actual_change,color=COLORS['actual'],label='Actual dollar change');ax.axhline(0,color='#888888',lw=.7)
        ax.set_title('A — consecutive estimated-level changes, n=83' if ex=='A' else 'B — modeled dollar change, n=84');ax.set_ylabel('Change, dollars/barrel');style(ax,True);ax.legend(ncol=3)
    fig.suptitle('Validation 2016–2022; A subtracts previous estimate; B models change from previous actual')
    save('change_paths',fig)
    pd.DataFrame(consecutive_changes).to_csv(RESULTS/'tables/consecutive_level_change_diagnostics.csv',index=False)
    fig,axes=plt.subplots(2,2,figsize=(13,8),layout='constrained')
    for ex,row in zip(['A','B'],axes):
        for role in ['original','selected']:
            h=dated(get(ex,role));row[0].plot(h.index,h.signed_error,label=role.capitalize()+' XGBoost',color=COLORS[role])
            row[1].plot(h.index,h.signed_error.abs().rolling(6,min_periods=6).mean(),label=role.capitalize()+' XGBoost',color=COLORS[role])
        row[0].axhline(0,color='#888888',lw=.8);row[0].set_title(ex+' — actual minus predicted, n=84');row[0].set_ylabel('Signed error, dollars/barrel')
        row[1].set_title(ex+' — trailing six-calendar-month MAE');row[1].set_ylabel('MAE, dollars/barrel')
        for ax in row:style(ax,True);ax.legend()
    fig.suptitle('Validation errors; positive means underprediction; lines mark annual refits')
    save('signed_rolling_errors',fig)
    fig,axes=plt.subplots(2,2,figsize=(10,9),layout='constrained')
    for ex,row in zip(['A','B'],axes):
        for role,ax in zip(['original','selected'],row):
            h=get(ex,role);lo=min(h.actual.min(),h.prediction.min())-3;hi=max(h.actual.max(),h.prediction.max())+3
            ax.scatter(h.actual,h.prediction,color=COLORS[role],alpha=.75);ax.plot([lo,hi],[lo,hi],'--',color='#555555')
            ax.set(xlim=(lo,hi),ylim=(lo,hi),xlabel='Actual price, dollars/barrel',ylabel='Estimated price, dollars/barrel',title=ex+' / '+role+' XGBoost, n=84');ax.set_aspect('equal');style(ax)
    fig.suptitle('Official-target validation price scatter, 2016–2022')
    save('price_scatter',fig)
    paired_rows=[];regimes=[];comp=[];acf=[];runs=[];large=[]
    for ex in ['A','B']:
        for role in ['original','selected','persistence']:
            g=get(ex,role)
            for label,mask in [('all',np.ones(len(g),dtype=bool)),('low <=40',g.actual.le(40)),('middle 40–70',g.actual.gt(40)&g.actual.le(70)),('high >70',g.actual.gt(70)),('large |change|>=5',g.actual_change.abs().ge(5)),('small |change|<5',g.actual_change.abs().lt(5))]:
                h=g[mask];regimes.append(dict(experiment=ex,role=role,condition=label,**scores(h)))
            for response in ['price','change']:
                actual=g.actual if response=='price' else g.actual_change
                pred=g.prediction if response=='price' else g.predicted_change
                comp.append(dict(experiment=ex,role=role,response=response,**compression(actual,pred)))
            for r in lag_pairs(g).to_dict('records'):acf.append(dict(experiment=ex,role=role,**r))
            for r in error_runs(g).to_dict('records'):runs.append(dict(experiment=ex,role=role,**r))
        candidate=get(ex,'selected')
        for baseline in ['original','persistence']:
            b=get(ex,baseline);paired(candidate,b)
            for (_,r),(_,o) in zip(candidate.iterrows(),b.iterrows()):
                delta=abs(r.signed_error)-abs(o.signed_error)
                paired_rows.append(dict(experiment=ex,month=r.month,baseline=baseline,model_minus_baseline_absolute_error=delta,outcome='tie' if abs(delta)<=.01 else 'win' if delta<0 else 'loss'))
        if ex=='B':
            b=val[val.model_id.eq('B_canonical_full_price_only_xgb')].sort_values('month')
            paired(candidate,b)
            for (_,r),(_,o) in zip(candidate.iterrows(),b.iterrows()):
                delta=abs(r.signed_error)-abs(o.signed_error)
                paired_rows.append(dict(experiment=ex,month=r.month,baseline='price_only_xgb',model_minus_baseline_absolute_error=delta,outcome='tie' if abs(delta)<=.01 else 'win' if delta<0 else 'loss'))
        for role in ['original','selected','persistence']:
            g=get(ex,role);h=g[g.actual_change.abs().ge(5)]
            large.append(dict(experiment=ex,role=role,**scores(h)))
    for name,data in [('paired_monthly_comparisons',paired_rows),('regime_metrics',regimes),('compression',comp),('error_autocorrelation',acf),('signed_error_runs',runs),('large_moves',large)]:
        pd.DataFrame(data).to_csv(RESULTS/'tables'/(name+'.csv'),index=False)
    lg=pd.DataFrame(large)
    fig,axes=plt.subplots(1,2,figsize=(11,4),layout='constrained')
    for ex,ax in zip(['A','B'],axes):
        h=lg[lg.experiment.eq(ex)];ax.bar(h.role,h.mae,color=[COLORS[r] for r in h.role]);ax.set_title(ex+f' — fixed large moves, n={int(h.n.iloc[0])}');ax.set_ylabel('MAE, dollars/barrel');style(ax)
    fig.suptitle('Validation months with |actual change| >= $5/barrel, threshold unchanged')
    save('large_move_errors',fig)
    fixed=metrics[(metrics.phase=='validation')&(metrics.period=='pooled')&(metrics.scenario=='canonical')&(metrics.family=='xgb')]
    fig,axes=plt.subplots(2,2,figsize=(13,9),layout='constrained')
    for ex,row in zip(['A','B'],axes):
        for pool,ax in zip(['full','external_common'],row):
            h=fixed[fixed.experiment.eq(ex)&fixed.pool.eq(pool)].sort_values('mae')
            ax.barh(h.feature_set,h.mae,color='#0072B2');ax.invert_yaxis();ax.set_title(ex+' — '+pool+', fixed settings, n=84');ax.set_xlabel('Validation MAE, dollars/barrel');style(ax)
    fig.suptitle('Feature comparisons: full training Jan2000; common training Feb2006; same validation dates')
    save('feature_comparisons',fig)
    ab=pd.read_csv(RESULTS/'tables/group_removal.csv');h=ab[(ab.period=='pooled')&(ab.pool=='full')]
    fig,axes=plt.subplots(1,2,figsize=(12,5),layout='constrained')
    for ex,ax in zip(['A','B'],axes):
        g=h[h.experiment.eq(ex)].sort_values('mae_increase_after_removal');ax.barh(g.removed_group,g.mae_increase_after_removal,color='#0072B2');ax.axvline(0,color='#555555');ax.set_title(ex+' — selected XGBoost, n=84');ax.set_xlabel('Removed minus full MAE, dollars/barrel');style(ax)
    fig.suptitle('Validation group removal: positive means removal worsens error; conditional, not causal')
    save('group_removal',fig)
    fig,axes=plt.subplots(1,2,figsize=(13,6),layout='constrained')
    for ex,ax in zip(['A','B'],axes):
        h=ab[(ab.pool=='full')&(ab.period!='pooled')&(ab.experiment==ex)].pivot(index='removed_group',columns='period',values='mae_increase_after_removal')
        limit=max(.1,abs(h.to_numpy()).max());im=ax.imshow(h,cmap='RdBu_r',vmin=-limit,vmax=limit,aspect='auto');ax.set_xticks(range(len(h.columns)),h.columns);ax.set_yticks(range(len(h)),h.index);ax.set_title(ex+' — 12 months/year')
        for i in range(len(h)):
            for j in range(len(h.columns)):ax.text(j,i,f'{h.iloc[i,j]:+.1f}',ha='center',va='center',fontsize=9,color='white' if abs(h.iloc[i,j])>limit*.6 else 'black')
        fig.colorbar(im,ax=ax,label='Removed minus full MAE, dollars/barrel')
    fig.suptitle('Group effects by validation year; positive means removal hurts')
    save('group_by_year',fig)
    matrix=pd.read_csv(ROOT/'data/processed/features/monthly_model_matrix.csv',index_col='month');matrix.index=pd.PeriodIndex(matrix.index,freq='M').to_timestamp()
    fields=['crude_seasonal_pct','demand_total_yoy3_pct','selected_exporter_production_change_mbd','global_liquids_balance_mbd','world_ip_yoy3_pct','broad_dollar_month_change_pct','opec_spare_capacity_mbd','geopolitical_threats_log1p','geopolitical_acts_log1p']
    dictionary=pd.read_csv(RESULTS/'tables/engineered_feature_manifest.csv').set_index('feature')
    fig,axes=plt.subplots(3,3,figsize=(14,10),layout='constrained')
    for field,ax in zip(fields,axes.ravel()):
        s=matrix[field];ax.plot(s.index,s,color='#0072B2',lw=1);ax.set_title(field.replace('_',' ')+f'\nn={s.count()}/{len(s)}',fontsize=10);ax.set_ylabel(dictionary.loc[field,'unit']);style(ax,True)
        ax.set_xlim(matrix.index.min(),matrix.index.max())
        ax.axvspan(pd.Timestamp('2016-01-01'),pd.Timestamp('2023-01-01'),color='#56B4E9',alpha=.10);ax.axvspan(pd.Timestamp('2023-01-01'),s.index.max(),color='#E69F00',alpha=.10)
        ax.xaxis.set_major_locator(mdates.YearLocator(5))
    fig.suptitle('Representative features Jan2000–Jun2026; gaps stay missing; blue=validation, amber=exploratory test')
    save('feature_histories',fig)
    fig,axes=plt.subplots(2,1,figsize=(12,7),layout='constrained')
    for ex,ax in zip(['A','B'],axes):
        for role in ['original','selected']:
            g=get(ex,role);h=g.groupby('year').apply(lambda a:abs(a.signed_error).mean());ax.plot(h.index,h,label=role.capitalize()+' XGBoost',marker='o',color=COLORS[role])
        b=get(ex,'persistence').groupby('year').signed_error.apply(lambda a:abs(a).mean());ax.plot(b.index,b,label='Persistence',marker='o',color=COLORS['persistence']);ax.set_ylabel('MAE, dollars/barrel');ax.set_title(ex+' — n=12/year');style(ax);ax.legend(ncol=3)
    fig.suptitle('Validation consistency, 2016–2022; official monthly target')
    save('yearly_errors',fig)
    print('Saved validation diagnostics and 10 PNG/SVG figures.',flush=True)
