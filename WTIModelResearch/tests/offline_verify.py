"""Run complete pipeline with network and sibling CSV reads prohibited; compare outputs."""
import json
import sys
from unittest.mock import patch
import pandas as pd
from src.common import ROOT,sha,timestamp,write_json
from src.run import main

before={p:sha(ROOT/p) for p in ['results/tables/predictions.csv','results/tables/metrics.csv','data/processed/monthly_features_target.csv']}
original_read=pd.read_csv
def local_csv(path,*args,**kwargs):
    from pathlib import Path
    resolved=Path(path).resolve()
    if not resolved.is_relative_to(ROOT): raise AssertionError('Offline run read a sibling workspace')
    return original_read(path,*args,**kwargs)
sys.argv=['src.run','--offline']
with patch('urllib.request.urlopen',side_effect=AssertionError('Offline network access')),patch('pandas.read_csv',side_effect=local_csv):
    main()
after={p:sha(ROOT/p) for p in before}
matches=before==after
write_json('results/reproduction_check.json',dict(checked_at=timestamp(),network_prohibited=True,sibling_csv_reads_prohibited=True,before=before,after=after,identical=matches))
if not matches: raise AssertionError('Offline deterministic outputs differ')
print('Offline full-pipeline verification passed; prediction/metric/feature bytes identical.')
