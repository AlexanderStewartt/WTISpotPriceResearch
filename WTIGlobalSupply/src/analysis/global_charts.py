import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.ticker import AutoMinorLocator
import pandas as pd
from src.collectors.common import ROOT

def style(ax, dates=True):
    if dates:
        ax.xaxis.set_major_locator(mdates.YearLocator(5))
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y'))
        ax.xaxis.set_minor_locator(mdates.YearLocator())
    ax.yaxis.set_minor_locator(AutoMinorLocator(2))
    ax.grid(which='major',color='#b6c1cc',linewidth=.7)
    ax.grid(which='minor',color='#e2e7ec',linewidth=.4)
    ax.set_axisbelow(True)
    ax.spines[['top','right']].set_visible(False)

def export(fig,folder,name,fixture):
    if fixture:
        fig.text(.5,.5,'SYNTHETIC TEST DATA',ha='center',va='center',fontsize=30,alpha=.25,rotation=30)
    fig.savefig(folder/(name+'.png'),dpi=160)
    fig.savefig(folder/(name+'.svg'))
    plt.close(fig)

def render(artifacts,config,folder=None,fixture=False):
    folder=folder or ROOT/'charts'
    folder.mkdir(parents=True,exist_ok=True)
    panel=artifacts['global_country_month'].copy()
    panel['date']=pd.to_datetime(panel.period)
    priority=config['priority_iso3']
    fig,axes=plt.subplots(5,4,figsize=(16,17),layout='constrained',sharex=True)
    import pycountry
    for ax,iso3 in zip(axes.flat,priority):
        part=panel[panel.iso3.eq(iso3)].sort_values('period')
        name=part.country_name.iloc[0] if len(part) else pycountry.countries.get(alpha_3=iso3).name
        if len(part): ax.plot(part.date,part.production_mbd,color='#245c87',lw=1.15,marker='.',markersize=1.8)
        else: ax.text(.5,.5,'No matching country series',ha='center',va='center',transform=ax.transAxes,fontsize=9)
        ax.set_title(name,fontsize=10,loc='left')
        style(ax)
    for ax in axes[-1]: ax.set_xlabel('Observation month')
    for ax in axes[:,0]: ax.set_ylabel('Million barrels/day')
    fig.suptitle('EIA historical crude oil including lease condensate | Priority country coverage',fontsize=16)
    fig.supxlabel('Collection priorities, not an influence ranking • Missing values remain gaps • Latest retrieved vintage',fontsize=10)
    export(fig,folder,'global_major_producers',fixture)

    latest=panel.period.max()
    frame=panel.sort_values(['country_id','period']).copy()
    frame['change_mbd']=frame.groupby('country_id').production_mbd.diff()
    present=frame[frame.period.eq(latest) & frame.change_mbd.notna()]
    top=present.loc[present.change_mbd.abs().nlargest(15).index].sort_values('change_mbd')
    fig,ax=plt.subplots(figsize=(12,max(3,.4*len(top)+2)),layout='constrained')
    if len(top):
        ax.barh(top.country_name,top.change_mbd,height=.65,color=['#b96435' if v<0 else '#347353' for v in top.change_mbd])
        ax.set_ylim(-.8,len(top)-.2)
    else: ax.text(.5,.5,'No consecutive observations for latest month',ha='center',transform=ax.transAxes)
    ax.axvline(0,color='#666',lw=.8)
    ax.xaxis.set_minor_locator(AutoMinorLocator(2))
    ax.grid(axis='x',which='major',color='#b6c1cc',lw=.7)
    ax.grid(axis='x',which='minor',color='#e2e7ec',lw=.4)
    ax.set_axisbelow(True)
    ax.set_xlabel('Change from prior month (million barrels/day)')
    ax.set_title(f'Largest absolute country production changes | {latest}',loc='left')
    fig.supxlabel('Only consecutive nonmissing months • Screening flags do not remove observations',fontsize=10)
    export(fig,folder,'global_production_changes',fixture)

    world=artifacts['global_world_reconciliation'].copy()
    world['date']=pd.to_datetime(world.period)
    fig,axes=plt.subplots(3,1,figsize=(13,11),sharex=True,layout='constrained')
    if world.eia_world_mbd.notna().any():
        axes[0].plot(world.date,world.eia_world_mbd,label='EIA published world total (matching definition)',color='#245c87')
    axes[0].plot(world.date,world.collected_country_sum_mbd,label='Collected-country sum (coverage may be incomplete)',color='#b96435',ls='--')
    axes[0].set_ylabel('Million barrels/day')
    axes[0].legend(frameon=False,fontsize=9)
    axes[0].set_title('Matching EIA world total and collected countries',loc='left')
    axes[1].plot(world.date,world.country_sum_minus_world_mbd,color='#70558e')
    axes[1].axhline(0,color='#666',lw=.8)
    axes[1].set_ylabel('Country sum − world\n(million barrels/day)')
    axes[2].plot(world.date,world.active_geographies_missing_values,label='Active geographies missing values',color='#b96435')
    axes[2].plot(world.date,world.unclassified_entities,label='Unclassified entities',color='#70558e')
    axes[2].set_ylabel('Entities')
    axes[2].legend(frameon=False,fontsize=9)
    for ax in axes: style(ax)
    axes[-1].set_xlabel('Observation month')
    fig.suptitle('Global production reference and coverage reconciliation',fontsize=16)
    fig.supxlabel('World/group totals never added to country observations • No missing-value interpolation',fontsize=10)
    export(fig,folder,'global_world_coverage',fixture)
