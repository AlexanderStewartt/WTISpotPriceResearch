import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.ticker import AutoMinorLocator
import pandas as pd
from src.collectors.common import ROOT

def style(ax):
    ax.xaxis.set_major_locator(mdates.YearLocator(5))
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y'))
    ax.xaxis.set_minor_locator(mdates.YearLocator(1))
    ax.yaxis.set_minor_locator(AutoMinorLocator(2))
    ax.grid(which='major',color='#b6c1cc',linewidth=.7)
    ax.grid(which='minor',color='#e2e7ec',linewidth=.45)
    ax.set_axisbelow(True)
    ax.set_ylabel('Thousand barrels per day')
    ax.spines[['top','right']].set_visible(False)

def main():
    df=pd.read_csv(ROOT/'data/processed/production_long_2000_onward.csv')
    df['date']=pd.to_datetime(df.period)
    fig,axes=plt.subplots(3,1,figsize=(12,12),sharex=True,layout='constrained')
    groups=[('U.S. — EIA crude oil including lease condensate',
             [('PET.MCRFPUS2.M','EIA U.S.','#245c87')]),
            ('Canada — crude-only histories; methodology break, no splice',
             [('25100014:v17948','StatCan historical','#245c87'),
              ('25100063:v107757045','StatCan newer methodology','#ba6428')]),
            ('Canada — CER crude and equivalent; separate definition',
             [('CER:Canada:total:bpd:M','CER national total','#347353')])]
    for ax,(title,series) in zip(axes,groups):
        for sid,label,color in series:
            part=df[df.series_id.eq(sid)].sort_values('date')
            ax.plot(part.date,part.value,label=label,color=color,lw=1.7)
        style(ax)
        ax.set_title(title,loc='left',fontsize=12)
        ax.legend(loc='upper left',frameon=False)
    axes[1].axvline(pd.Timestamp('2016-01-01'),color='#777',ls='--',lw=.9)
    axes[-1].set_xlabel('Observation month')
    fig.suptitle('Historical oil production | 2000 onward',fontsize=17)
    fig.supxlabel('Current source vintages • Different definitions shown in separate panels • No interpolation',fontsize=10)
    folder=ROOT/'charts'
    fig.savefig(folder/'us_canada_production.png',dpi=180)
    fig.savefig(folder/'us_canada_production.svg')
    plt.close(fig)
    print('Saved PNG and SVG with major/minor gridlines')

if __name__=='__main__': main()
