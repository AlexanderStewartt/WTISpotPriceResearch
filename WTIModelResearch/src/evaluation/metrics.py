import numpy as np
from src.common import config

def direction(x):
    tol=config('experiment')['tie_tolerance_dollars']
    return np.where(np.abs(x)<=tol,0,np.sign(x))

def metrics(actual,prediction,previous=None):
    a,p=np.asarray(actual),np.asarray(prediction)
    if not np.isfinite(a).all() or not np.isfinite(p).all(): raise ValueError('Nonfinite evaluated price')
    out=dict(n=len(a),mae=float(np.mean(np.abs(p-a))),rmse=float(np.sqrt(np.mean((p-a)**2))))
    if previous is not None:
        out['direction_accuracy']=float(np.mean(direction(a-previous)==direction(p-previous)))
    return out
