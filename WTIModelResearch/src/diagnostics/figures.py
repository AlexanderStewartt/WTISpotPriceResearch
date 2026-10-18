"""Validation-focused PNG/SVG figures with explicit signs and unclipped axes."""
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.ticker import AutoMinorLocator
from src.diagnostics.io import OUT

COLORS={'actual':'#202020','xgb':'#0072B2','ridge':'#009E73','persistence':'#D55E00','training_mean':'#CC79A7','price_only':'#777777'}
LABELS={'xgb':'XGBoost','ridge':'Ridge','persistence':'Persistence','training_mean':'Training mean'}
GROUPS={'supply':'Supply','us_demand':'U.S. demand','us_inventory':'U.S. inventories','refinery':'Refineries','calendar':'Seasonality','international_demand':'Intl. demand','international_inventory':'Intl. stocks','international_all':'All international'}

def read(name):return pd.read_csv(OUT/'tables'/name)
def save(fig,name):
    fig.savefig(OUT/'charts'/f'{name}.png',dpi=160)
    fig.savefig(OUT/'charts'/f'{name}.svg')
    plt.close(fig)
def grid(ax,time=False):
    ax.minorticks_on();ax.grid(which='major',alpha=.30);ax.grid(which='minor',alpha=.12);ax.set_axisbelow(True)
    if time:
        ax.xaxis.set_major_locator(mdates.YearLocator());ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y'))
        ax.xaxis.set_minor_locator(mdates.MonthLocator(bymonth=[4,7,10]))
    ax.yaxis.set_minor_locator(AutoMinorLocator())
def refits(ax):
    for year in range(2017,2023):ax.axvline(pd.Timestamp(f'{year}-01-01'),color='#888888',linewidth=.6,linestyle=':',alpha=.55)
def core(p,ex,family):return p[p.model_id.eq(f'{ex}_core_{family}')].sort_values('month')
def monthly_plot(ax,month,value,**kwargs):
    s=pd.Series(np.asarray(value),index=pd.PeriodIndex(month,freq='M')).sort_index()
    s=s.reindex(pd.period_range(s.index.min(),s.index.max(),freq='M'))
    ax.plot(s.index.to_timestamp(),s,**kwargs) # NaN gaps explicitly break lines
def equality(ax,actual,predicted):
    lo=min(float(np.min(actual)),float(np.min(predicted)));hi=max(float(np.max(actual)),float(np.max(predicted)))
    margin=max((hi-lo)*.06,1);lo-=margin;hi+=margin
    ax.plot([lo,hi],[lo,hi],color='#444444',linestyle='--',linewidth=1,label='Equality')
    ax.set_xlim(lo,hi);ax.set_ylim(lo,hi);ax.set_aspect('equal',adjustable='box');grid(ax)
def heatmap(fig,ax,matrix,title,colorbar,limit=None):
    values=matrix.to_numpy(dtype=float)
    limit=max(float(np.nanmax(np.abs(values))),.01) if limit is None else limit
    im=ax.imshow(values,cmap='RdBu_r',vmin=-limit,vmax=limit,aspect='auto')
    ax.set_xticks(range(len(matrix.columns)),[str(x) for x in matrix.columns]);ax.set_yticks(range(len(matrix.index)),[str(x) for x in matrix.index]);ax.set_title(title)
    fig.colorbar(im,ax=ax,shrink=.8,label=colorbar)
    return im

def make_figures():
    plt.rcParams.update({'font.size':10,'axes.titlesize':11,'figure.dpi':160,'svg.fonttype':'none'})
    p=read('saved_validation_predictions_audited.csv')
    fig,axes=plt.subplots(2,1,figsize=(13,8),sharex=True,sharey=True,layout='constrained')
    for ex,ax in zip(['A','B'],axes):
        g=core(p,ex,'xgb');monthly_plot(ax,g.month,g.actual,color=COLORS['actual'],linewidth=1.8,label='Actual')
        for family in ['xgb','ridge']:
            h=core(p,ex,family);monthly_plot(ax,h.month,h.prediction,color=COLORS[family],label=LABELS[family],linewidth=1.3)
        for name in (['persistence','training_mean'] if ex=='A' else ['persistence']):
            h=p[p.model_id.eq(f'{ex}_baseline_{name}')].sort_values('month');monthly_plot(ax,h.month,h.prediction,color=COLORS[name],label=LABELS[name],linewidth=1,linestyle='--')
        grid(ax,True);refits(ax);ax.set(title=f'Experiment {ex} — core models, 84 validation months',ylabel='WTI spot, dollars/barrel');ax.legend(ncols=5,loc='upper left',fontsize=8)
    fig.suptitle('Hindsight / oracle — chronological validation price paths, 2016–2022\nDotted vertical lines mark annual model refits')
    save(fig,'validation_price_paths')
    fig,axes=plt.subplots(2,2,figsize=(11,10),layout='constrained')
    for i,ex in enumerate(['A','B']):
        for j,family in enumerate(['xgb','ridge']):
            ax=axes[i,j];g=core(p,ex,family)
            ax.scatter(g.actual,g.prediction,color=COLORS[family],s=28,alpha=.8)
            equality(ax,g.actual,g.prediction);ax.set(title=f'{ex} / {LABELS[family]}, n={len(g)}',xlabel='Actual price, dollars/barrel',ylabel='Estimated price, dollars/barrel');ax.legend(fontsize=8)
    fig.suptitle('Hindsight / oracle — validation price scatter, 2016–2022\nCore models; equality line shows exact price estimates')
    save(fig,'validation_price_scatter')
    fig=plt.figure(figsize=(13,8),layout='constrained');gs=fig.add_gridspec(2,2,height_ratios=[1.1,1])
    axes=[fig.add_subplot(gs[0,:]),fig.add_subplot(gs[1,0]),fig.add_subplot(gs[1,1])]
    g=core(p,'B','xgb');monthly_plot(axes[0],g.month,g.actual_change,color=COLORS['actual'],label='Actual change',linewidth=1.6)
    for family in ['xgb','ridge']:
        h=core(p,'B',family);monthly_plot(axes[0],h.month,h.predicted_change,color=COLORS[family],label=LABELS[family])
    axes[0].axhline(0,color=COLORS['persistence'],label='Persistence = zero change',linestyle='--',linewidth=.9);grid(axes[0],True);refits(axes[0]);axes[0].set(title='B — changes over 84 validation months',ylabel='Monthly change, dollars/barrel');axes[0].legend(ncols=4,fontsize=8)
    for ax,family in zip(axes[1:],['xgb','ridge']):
        h=core(p,'B',family);ax.scatter(h.actual_change,h.predicted_change,color=COLORS[family],s=25,alpha=.8)
        equality(ax,h.actual_change,h.predicted_change);ax.set(title=f'B / {LABELS[family]} change scatter, n=84',xlabel='Actual change, dollars/barrel',ylabel='Predicted change, dollars/barrel')
    fig.suptitle('Hindsight / oracle — Experiment B validation changes, 2016–2022')
    save(fig,'validation_change_paths_scatter')
    ranges=read('compression.csv');ranges=ranges[ranges.phase.eq('validation')&ranges.feature_set.eq('core')]
    fig,axes=plt.subplots(1,2,figsize=(12,4.5),layout='constrained')
    for ax,response in zip(axes,['price','change']):
        h=ranges[ranges.response.eq(response)];x=np.arange(len(h))
        ax.bar(x-.17,h.std_ratio,width=.34,label='Predicted / actual SD',color='#56B4E9');ax.bar(x+.17,h.range_ratio,width=.34,label='Predicted / actual range',color='#E69F00')
        ax.axhline(1,color='black',linestyle='--',linewidth=.9);ax.set_xticks(x,[r.experiment+' / '+LABELS[r.family] for r in h.itertuples()]);ax.set(title=response.title()+f' compression (n=84 each)',ylabel='Ratio; 1 means equal spread');grid(ax);ax.legend(fontsize=8)
    fig.suptitle('Hindsight / oracle — validation prediction spread, 2016–2022')
    save(fig,'prediction_spread')
    fig,axes=plt.subplots(2,1,figsize=(13,8),sharex=True,layout='constrained')
    for ex,ax in zip(['A','B'],axes):
        for family in ['xgb','ridge']:
            h=core(p,ex,family);monthly_plot(ax,h.month,h.signed_error,color=COLORS[family],label=LABELS[family])
        h=p[p.model_id.eq(f'{ex}_baseline_persistence')].sort_values('month');monthly_plot(ax,h.month,h.signed_error,color=COLORS['persistence'],label='Persistence',alpha=.7,linewidth=1)
        ax.axhline(0,color='black',linewidth=.7);grid(ax,True);refits(ax);ax.set(title=f'Experiment {ex}, n=84 per model',ylabel='Actual − predicted, dollars/barrel');ax.legend(ncols=3,fontsize=8)
    fig.suptitle('Hindsight / oracle — validation signed errors, 2016–2022\nPositive = underprediction; negative = overprediction')
    save(fig,'signed_errors')
    rolling=read('rolling_errors.csv')
    fig,axes=plt.subplots(2,2,figsize=(13,7),sharex=True,layout='constrained')
    for i,ex in enumerate(['A','B']):
        for j,metric in enumerate(['trailing_bias','trailing_mae']):
            ax=axes[i,j]
            for family in ['xgb','ridge']:
                h=rolling[rolling.model_id.eq(f'{ex}_core_{family}')];monthly_plot(ax,h.month,h[metric],color=COLORS[family],label=LABELS[family])
            grid(ax,True);refits(ax);ax.set(title=f'{ex} — six-calendar-month '+('signed mean' if j==0 else 'MAE'),ylabel='Dollars/barrel');ax.axhline(0,color='black',linewidth=.6);ax.legend(fontsize=8)
    fig.suptitle('Hindsight / oracle — trailing validation error summaries, 2016–2022\nWindows may cross annual refits; all six calendar months must be present')
    save(fig,'trailing_errors')
    fig,axes=plt.subplots(2,2,figsize=(14,7),layout='constrained')
    for i,ex in enumerate(['A','B']):
        limit=max(core(p,ex,f).signed_error.abs().max() for f in ['xgb','ridge'])
        for j,family in enumerate(['xgb','ridge']):
            h=core(p,ex,family).copy();h['calendar_month']=pd.to_datetime(h.month).dt.month
            matrix=h.pivot(index='year',columns='calendar_month',values='signed_error');matrix.columns=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']
            heatmap(fig,axes[i,j],matrix,f'{ex} / {LABELS[family]} (84 months)','Actual − predicted, $/barrel',limit)
    fig.suptitle('Hindsight / oracle — validation signed-error heatmaps, 2016–2022\nRed = underprediction; blue = overprediction; common scale within each experiment')
    save(fig,'signed_error_heatmaps')
    acf=read('error_autocorrelation.csv')
    fig,axes=plt.subplots(1,2,figsize=(12,4.5),sharey=True,layout='constrained')
    for ex,ax in zip(['A','B'],axes):
        for family in ['xgb','ridge']:
            mid=f'{ex}_core_{family}'
            for policy,style in [('within_refit_year','-'),('including_refit_boundaries','--')]:
                h=acf[acf.model_id.eq(mid)&acf.boundary_policy.eq(policy)]
                ax.plot(h.lag,h.error_correlation,color=COLORS[family],linestyle=style,marker='o' if style=='-' else None,label=LABELS[family]+(' within year' if style=='-' else ' across refits'))
        ax.axhline(0,color='black',linewidth=.7);grid(ax);ax.set(title=f'Experiment {ex}',xlabel='Lag, calendar months',ylim=(-1,1),ylabel='Pearson error-pair correlation');ax.legend(fontsize=8)
    fig.suptitle('Hindsight / oracle — validation error dependence, 2016–2022\nPrimary within-year pair counts: 77, 70, 63, 56, 49, 42; descriptive, no significance bands')
    save(fig,'error_autocorrelation')
    diff=read('monthly_baseline_differences.csv');diff=diff[diff.feature_set.eq('core')&diff.baseline_id.str.endswith('baseline_persistence')]
    fig,axes=plt.subplots(2,2,figsize=(13,8),sharex=True,layout='constrained')
    for i,ex in enumerate(['A','B']):
        for j,metric in enumerate(['absolute_error_difference','cumulative_difference']):
            for family in ['xgb','ridge']:
                h=diff[diff.model_id.eq(f'{ex}_core_{family}')];monthly_plot(axes[i,j],h.month,h[metric],color=COLORS[family],label=LABELS[family])
            ax=axes[i,j];grid(ax,True);ax.axhline(0,color='black',linewidth=.8);refits(ax)
            ax.set(title=f'{ex} — '+('monthly absolute-error difference' if j==0 else 'cumulative absolute-error difference'),ylabel='Model − persistence, dollars/barrel'+(' summed' if j else ''));ax.legend(fontsize=8)
    fig.suptitle('Hindsight / oracle — validation performance against persistence, 2016–2022\nPositive = model worse; negative = model better; identical 84-month samples')
    save(fig,'baseline_error_differences')
    compare=read('baseline_comparisons.csv')
    compare=compare[compare.feature_set.eq('core')&compare.baseline_id.str.endswith('baseline_persistence')&compare.section.eq('year')]
    fig,axes=plt.subplots(1,2,figsize=(13,4),layout='constrained')
    for ex,ax in zip(['A','B'],axes):
        h=compare[compare.experiment.eq(ex)].copy();h['model']=h.family.map(LABELS)
        matrix=h.pivot(index='model',columns='condition',values='mean_absolute_error_difference')
        heatmap(fig,ax,matrix,f'Experiment {ex}; 12 months/year','MAE(model) − MAE(persistence), $/barrel')
        for i in range(len(matrix.index)):
            for j in range(len(matrix.columns)):ax.text(j,i,f'{matrix.iloc[i,j]:+.2f}',ha='center',va='center',fontsize=8,bbox=dict(facecolor='white',alpha=.65,edgecolor='none',pad=1))
    fig.suptitle('Hindsight / oracle — yearly validation performance, 2016–2022\nPositive/red = worse than persistence')
    save(fig,'yearly_baseline_comparison')
    regime=read('regime_bias.csv');regime=regime[regime.phase.eq('validation')&regime.feature_set.eq('core')]
    fig,axes=plt.subplots(1,2,figsize=(13,5),layout='constrained')
    for ex,ax in zip(['A','B'],axes):
        key='price_bin' if ex=='A' else 'change_bin';h=regime[regime.experiment.eq(ex)&regime.binning.eq(key)]
        labels=['low <=40','middle 40–70','high >70'] if ex=='A' else ['large fall <=-5','small fall','small rise','large rise >=5']
        for j,family in enumerate(['xgb','ridge']):
            x=h[h.family.eq(family)].set_index('condition').reindex(labels)
            ax.bar(np.arange(len(labels))+(j-.5)*.35,x.bias,width=.35,color=COLORS[family],label=LABELS[family])
        counts=h[h.family.eq('xgb')].set_index('condition').n
        ax.set_xticks(range(len(labels)),[lab+f'\nn={int(counts.get(lab,0))}' for lab in labels],fontsize=8)
        ax.set(title=f'{ex} — fixed '+('price' if ex=='A' else 'change')+' bins',ylabel='Mean actual − predicted, dollars/barrel');ax.axhline(0,color='black',linewidth=.7);grid(ax);ax.legend(fontsize=8)
    fig.suptitle('Hindsight / oracle — validation bias by fixed conditions, 2016–2022')
    save(fig,'regime_bias')
    worst=read('worst_months.csv')
    fig,axes=plt.subplots(1,2,figsize=(14,6),layout='constrained')
    for ex,ax in zip(['A','B'],axes):
        h=worst[worst.experiment.eq(ex)].sort_values('maximum_core_absolute_error')
        positions=np.arange(len(h))
        for j,family in enumerate(['xgb','ridge']):ax.barh(positions+(j-.5)*.32,h[f'core_{family}_error_actual_minus_predicted'],height=.32,color=COLORS[family],label=LABELS[family])
        ax.set_yticks(positions,[r.month+f' | actual '+(f'${r.actual_price:.1f}' if ex=='A' else f'Δ${r.actual_change:+.1f}') for r in h.itertuples()],fontsize=8)
        ax.axvline(0,color='black',linewidth=.8);grid(ax);ax.set(title=f'{ex}: ten unique worst core-model months',xlabel='Actual − predicted, dollars/barrel');ax.legend(fontsize=8)
    fig.suptitle('Hindsight / oracle — annotated validation failures, 2016–2022\nRanked by maximum absolute core-model error; external event attribution untested')
    save(fig,'worst_months_annotated')
    complexity=read('complexity_summary.csv');training=read('training_vs_validation.csv')
    fig,axes=plt.subplots(2,2,figsize=(13,7),sharex=True,layout='constrained')
    for i,ex in enumerate(['A','B']):
        for j,family in enumerate(['xgb','ridge']):
            h=training[training.experiment.eq(ex)&training.feature_set.eq('core')&training.family.eq(family)].sort_values('year')
            ax=axes[i,j];ax.plot(h.year,h.train_mae,'o--',color=COLORS[family],alpha=.6,label='Training MAE');ax.plot(h.year,h.validation_mae,'o-',color=COLORS[family],label='Validation MAE, n=12/year')
            grid(ax);ax.set(title=f'{ex} / {LABELS[family]}, original core settings',ylabel='MAE, dollars/barrel');ax.legend(fontsize=8)
    fig.suptitle('Hindsight / oracle — original-model training and validation gaps, 2016–2022\nMatched dollar-error metrics; training residuals are descriptive only')
    save(fig,'original_training_validation')
    fig,axes=plt.subplots(2,2,figsize=(12,8),layout='constrained')
    order=['simpler','existing','less_restrictive']
    for i,ex in enumerate(['A','B']):
        for j,fs in enumerate(['core','international']):
            ax=axes[i,j];h=complexity[complexity.experiment.eq(ex)&complexity.feature_set.eq(fs)].set_index('variant').reindex(order)
            ax.plot(range(3),h.mean_train_mae,'o--',color='#999999',label='Training MAE (descriptive)');ax.plot(range(3),h.mae,'o-',color=COLORS['xgb'],label='Validation MAE, n=84')
            ax.set_xticks(range(3),['Simpler','Existing','Less restrictive']);ax.set(title=f'{ex} / '+fs,ylabel='MAE, dollars/barrel');grid(ax);ax.legend(fontsize=8)
    fig.suptitle('Hindsight / oracle — predefined XGBoost complexity diagnostic, 2016–2022\nTraining averages repeat observations across expanding annual fits; no candidate final evaluation')
    save(fig,'complexity_training_validation')
    curve=read('learning_curve_summary.csv')
    fig,axes=plt.subplots(1,2,figsize=(12,5),layout='constrained')
    for ex,ax in zip(['A','B'],axes):
        for family in ['xgb','ridge']:
            h=curve[curve.experiment.eq(ex)&curve.family.eq(family)].set_index('window').reindex(['120','180','expanding'])
            ax.plot(range(3),h.mae,'o-',color=COLORS[family],label=LABELS[family]+' validation')
            ax.plot(range(3),h.mean_train_mae,'o--',color=COLORS[family],alpha=.5,label=LABELS[family]+' training')
        ax.set_xticks(range(3),['Last 120 calendar months','Last 180 calendar months','Expanding']);ax.tick_params(axis='x',labelsize=8);grid(ax);ax.set(title=f'Experiment {ex}, core settings fixed',ylabel='MAE, dollars/barrel');ax.legend(fontsize=8)
    fig.suptitle('Hindsight / oracle — chronological training-window diagnostic\nIdentical 60 evaluation months, 2018–2022; screening/preprocessing refitted within each window')
    save(fig,'chronological_learning_curves')
    group=read('group_removal.csv');pooled=group[group.period.eq('pooled')]
    fig,axes=plt.subplots(1,2,figsize=(13,5),layout='constrained')
    for ex,ax in zip(['A','B'],axes):
        h=pooled[pooled.experiment.eq(ex)].sort_values('mae_increase_after_removal');y=np.arange(len(h))
        ax.barh(y,h.mae_increase_after_removal,color=COLORS['xgb'],label='MAE increase after removal')
        ax.plot(h.rmse_increase_after_removal,y,'o',color='#CC79A7',label='RMSE increase after removal')
        ax.set_yticks(y,[GROUPS[g] for g in h.removed_group]);ax.axvline(0,color='black',linewidth=.8);grid(ax);ax.set(title=f'{ex}, expanded XGBoost, n=84',xlabel='Removed − full error, dollars/barrel');ax.legend(fontsize=8)
    fig.suptitle('Hindsight / oracle — validation group-removal value, 2016–2022\nPositive = removal worsened error; conditional model behavior, not causation')
    save(fig,'group_removal_performance')
    fig,axes=plt.subplots(1,2,figsize=(14,5),layout='constrained')
    for ex,ax in zip(['A','B'],axes):
        h=group[(group.experiment==ex)&~group.period.eq('pooled')];matrix=h.pivot(index='removed_group',columns='period',values='mae_increase_after_removal');matrix.index=[GROUPS[g] for g in matrix.index]
        heatmap(fig,ax,matrix,f'{ex}, expanded XGBoost; n=12/year','MAE(removed) − MAE(full), $/barrel')
    fig.suptitle('Hindsight / oracle — group value varies by validation year, 2016–2022\nRed = removal worse; blue = removal better; fixed full-model settings')
    save(fig,'group_by_year')
    corr=pd.read_csv(OUT/'tables/correlation_initial_training_A.csv',index_col='feature')
    fundamentals=pd.read_csv(OUT.parent/'tables/feature_manifest.csv')
    names=fundamentals[fundamentals.feature_set.eq('core')].feature.tolist();corr=corr.loc[names,names]
    def short(x):
        return x.replace('supply_','prod ').replace('demand_us_','demand ').replace('refinery_us_','ref ').replace('stocks_us_commercial','US crude stock').replace('stocks_cushing','Cushing').replace('finished_motor_gasoline','gasoline').replace('kerosene_type_jet_fuel','jet').replace('distillate_fuel_oil','distillate').replace('crude_inputs_refiner_blender','crude ref/blend').replace('operable_capacity','operable cap').replace('_',' ')
    fig,ax=plt.subplots(figsize=(13,12),layout='constrained');im=ax.imshow(corr,cmap='RdBu_r',vmin=-1,vmax=1)
    ax.set_xticks(range(len(names)),[short(x) for x in names],rotation=65,ha='right',fontsize=7);ax.set_yticks(range(len(names)),[short(x) for x in names],fontsize=7)
    fig.colorbar(im,ax=ax,shrink=.7,label='Pairwise Pearson correlation; minimum 24 paired observations')
    ax.set_title('Hindsight / oracle — core feature correlations, initial A training only\n2000–2015, 168 eligible price months; pair counts saved separately',pad=15)
    save(fig,'initial_training_correlations')
    # Final period explicitly separated, original predictions only; no new candidates plotted.
    final=read('saved_final_predictions_descriptive.csv')
    fig,axes=plt.subplots(2,1,figsize=(13,7),sharex=True,layout='constrained')
    for ex,ax in zip(['A','B'],axes):
        g=core(final,ex,'xgb');monthly_plot(ax,g.month,g.actual,color=COLORS['actual'],label='Actual',linewidth=1.7)
        for family in ['xgb','ridge']:
            h=core(final,ex,family);monthly_plot(ax,h.month,h.prediction,color=COLORS[family],label=LABELS[family])
        grid(ax,True);ax.set(title=f'{ex}: saved original core models only, n=42',ylabel='WTI spot, dollars/barrel');ax.legend(ncols=3,fontsize=8)
    fig.suptitle('Hindsight / oracle — final-test paths, 2023–June 2026\nDescriptive only; no final data used for diagnostic candidates or next-experiment choice')
    save(fig,'original_final_descriptive')
    inventory=[dict(stem=p.stem,png=str(p.relative_to(OUT)),svg=str(p.with_suffix('.svg').relative_to(OUT))) for p in sorted((OUT/'charts').glob('*.png'))]
    (OUT/'figure_inventory.json').write_text(json.dumps(inventory,indent=2),encoding='utf-8')
