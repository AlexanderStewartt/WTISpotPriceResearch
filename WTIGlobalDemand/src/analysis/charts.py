"""Offline figures; gaps are reindexed so lines do not bridge missing observations."""
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.ticker import AutoMinorLocator
from src.collectors.common import ROOT
def plot_series(ax,g,label):
    g=g.sort_values('period')
    dates=pd.to_datetime(g.period,format='mixed')
    freq='W-FRI' if g.frequency.iloc[0]=='W' else 'MS'
    s=pd.Series(g.standardized_value.to_numpy(),index=dates)
    s=s.reindex(pd.date_range(dates.min(),dates.max(),freq=freq))
    ax.plot(s.index,s.values,label=label,linewidth=1.15)
def style(ax,title,unit):
    ax.set_title(title); ax.set_ylabel(unit); ax.xaxis.set_major_locator(mdates.YearLocator(5)); ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y')); ax.xaxis.set_minor_locator(mdates.YearLocator()); ax.yaxis.set_minor_locator(AutoMinorLocator()); ax.grid(which='major',alpha=.4); ax.grid(which='minor',alpha=.15); ax.legend(fontsize=8); ax.margins(x=.01)
def main():
    folder=ROOT/'charts'; folder.mkdir(exist_ok=True)
    plt.rcParams.update({'font.size':10,'figure.dpi':140})
    d=pd.read_csv(ROOT/'data/processed/us/eia_latest.csv',keep_default_na=False); d.standardized_value=pd.to_numeric(d.standardized_value,errors='coerce')
    fig,axes=plt.subplots(2,1,figsize=(11,8))
    for ax,freq in zip(axes,['M','W']):
        for name,g in d[d.frequency.eq(freq)&d.period.ge('2000')].groupby('measurement'):
            label='total incl. direct crude use (MTTUPUS2)' if name=='total_petroleum' and freq=='M' else name.replace('_',' ')
            plot_series(ax,g,label)
        style(ax,('Monthly' if freq=='M' else 'Weekly')+' U.S. products supplied — consumption proxies','million barrels/day')
    fig.tight_layout(); fig.savefig(folder/'us_core_proxies.png'); plt.close(fig)
    d=pd.read_csv(ROOT/'data/processed/international/jodi_latest.csv',usecols=['series_id','geography_id','geography_name','period','frequency','standardized_value'],keep_default_na=False,na_values={'standardized_value':['']})
    cov=pd.read_csv(ROOT/'notes/jodi_coverage.csv',keep_default_na=False); candidates=set(cov.loc[cov.initial_candidate & cov.series_id.eq('TOTPRODS.TOTDEMO.KBD'),'geography_id'])
    fig,ax=plt.subplots(figsize=(11,5))
    for geo in ['US','CN','IN','JP','KR','DE','FR','GB','IT','CA']:
        g=d[d.series_id.eq('TOTPRODS.TOTDEMO.KBD')&d.geography_id.eq(geo)]
        if not g.empty and geo in candidates: plot_series(ax,g,g.geography_name.iloc[0])
    style(ax,'Selected JODI total oil products demand — source/country definitions differ','million barrels/day'); fig.tight_layout(); fig.savefig(folder/'international_selected.png'); plt.close(fig)
    fig,axes=plt.subplots(2,1,figsize=(11,8))
    d=pd.read_csv(ROOT/'data/processed/activity/fhwa_latest.csv')
    for sid,g in d.groupby('series_id'): plot_series(axes[0],g,'Unadjusted' if sid=='VMT' else 'Published seasonally adjusted')
    style(axes[0],'U.S. vehicle miles traveled — activity indicator','billion vehicle miles/month')
    d=pd.read_csv(ROOT/'data/processed/activity/bts_latest.csv')
    for name,g in d.groupby('measurement'): plot_series(axes[1],g,name.replace('airline_fuel_consumption_','').title())
    style(axes[1],'Reporting U.S. carriers — all-service airline fuel quantities','million barrels/day (42 US gal/bbl)')
    fig.tight_layout(); fig.savefig(folder/'activity_and_airline_fuel.png'); plt.close(fig)
if __name__=='__main__': main()
