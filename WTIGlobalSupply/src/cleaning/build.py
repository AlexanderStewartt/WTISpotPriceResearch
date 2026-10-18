"""Convert volume units, retain separate source/definition series, never splice."""
import pandas as pd
from src.collectors.common import ROOT

# One petroleum barrel = 42 US gallons, 1 US gallon = 0.003785411784 m3 exactly.
M3_PER_BARREL = 42 * 0.003785411784

def main():
    folder=ROOT/'data'/'processed'
    files=['eia_us.csv','statcan_25100014.csv','statcan_25100063.csv','cer.csv']
    frames=[]
    for name in files:
        df=pd.read_csv(folder/name,keep_default_na=False)
        df['value']=pd.to_numeric(df.value,errors='coerce')
        dates=pd.to_datetime(df.period)
        days=dates.dt.days_in_month
        metres=df.unit.eq('cubic_metres_per_month')
        barrels=df.unit.eq('barrels_per_month')
        df.loc[metres,'value']=df.loc[metres,'value']/M3_PER_BARREL/days[metres]/1000
        df.loc[barrels,'value']=df.loc[barrels,'value']/days[barrels]/1000
        df.loc[metres,'transformation']+='; divide by 0.158987294928 m3/barrel, days in month, 1000'
        df.loc[barrels,'transformation']+='; divide by days in month, 1000'
        df['unit']='thousand_barrels_per_day'
        frames.append(df)
    combined=pd.concat(frames,ignore_index=True)
    combined.to_csv(folder/'production_long.csv',index=False)
    combined[combined.period.ge('2000-01')].to_csv(folder/'production_long_2000_onward.csv',index=False)
    pd.concat([pd.read_csv(folder/(name[:-4]+'_coverage.csv')) for name in files]).to_csv(folder/'coverage.csv',index=False)
    print(f'Wrote {len(combined):,} source/definition observations; {combined.series_id.nunique()} series')

if __name__=='__main__': main()
