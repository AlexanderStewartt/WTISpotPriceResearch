import numpy as np
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge
from xgboost import XGBRegressor
from src.common import config

def eligible_features(train,candidates):
    e=config('experiment')
    selected=[c for c in candidates if train[c].notna().mean()>=e['coverage_min'] and train[c].count()>=e['minimum_numeric_train_months']]
    if not selected: raise ValueError('No features pass training coverage rule')
    if 'wti_price' in selected or 'price_change' in selected: raise ValueError('Current target cannot be predictor')
    return selected

def make_model(family,params):
    e=config('experiment')
    if family=='xgb': return XGBRegressor(**e['xgb_common'],**params,random_state=e['seed'])
    if family=='ridge':
        return Pipeline([('impute',SimpleImputer(strategy='median')),('scale',StandardScaler()),('model',Ridge(alpha=params['alpha']))])
    raise ValueError(family)

def fit_predict(train,test,features,experiment,family,params):
    if train.index.max()>=test.index.min(): raise ValueError('Nonchronological fit')
    if experiment=='A' and any(x.startswith('price_') or x=='wti_price' for x in features): raise ValueError('Price-derived A predictor')
    if any(x in ['wti_price','price_change'] for x in features): raise ValueError('Current target leakage')
    selected=eligible_features(train,features)
    target='wti_price' if experiment=='A' else 'price_change'
    model=make_model(family,params)
    model.fit(train[selected],train[target])
    prediction=model.predict(test[selected])
    if experiment=='B': prediction=prediction+test.price_lag1.to_numpy()
    return prediction,model,selected
