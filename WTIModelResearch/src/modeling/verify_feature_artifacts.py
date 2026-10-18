"""Reload every new saved fit and match its exact recorded monthly predictions."""
import json
import joblib
import numpy as np
import pandas as pd
from xgboost import XGBRegressor
from src.common import ROOT, timestamp
from src.features.engineered import OUT, RESULTS

def verify():
    matrix=pd.read_csv(OUT/'monthly_model_matrix.csv',index_col='month')
    original=pd.read_csv(ROOT/'data/processed/monthly_features_target.csv',index_col='month')
    monthly_old=matrix.copy()
    for col in ['wti_price','price_lag1','price_change','price_change_lag1','price_change_lag2']:
        monthly_old[col]=monthly_old[col].where(original[col].notna())
    predictions=pd.read_csv(RESULTS/'tables/predictions.csv')
    matched=0;maximum=0.
    for sidecar in (RESULTS/'models').glob('*.json'):
        a=json.loads(sidecar.read_text(encoding='utf-8'))
        p=predictions[(predictions.model_id==a['model_id'])&(predictions.phase==a['phase'])&(predictions.year==a['year'])].sort_values('month')
        assert len(p)==a['eval_n']
        data=original if a['scenario']=='old_target' else monthly_old if a['scenario']=='monthly_old_eligibility' else matrix
        x=data.loc[p.month,a['selected_features']]
        if a['family']=='xgb':
            model=XGBRegressor();model.load_model(sidecar.with_suffix('.ubj'))
        else:model=joblib.load(sidecar.with_suffix('.joblib'))
        values=model.predict(x)
        if a['experiment']=='B':values=values+data.loc[p.month,'price_lag1'].to_numpy()
        difference=float(abs(values-p.prediction.to_numpy()).max());maximum=max(maximum,difference)
        assert difference<1e-6,(a['model_id'],a['year'],difference)
        matched+=1
    result=dict(completed_at=timestamp(),new_saved_models_reloaded=matched,max_prediction_difference=maximum,tolerance=1e-6)
    (RESULTS/'artifact_prediction_check.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    return result

if __name__=='__main__':print(verify())
