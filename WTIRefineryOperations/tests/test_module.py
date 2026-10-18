import io,json,os,unittest
from unittest.mock import patch
import pandas as pd
from src.collectors.store import ROOT,digest,Store
from src.collectors.archives import release_date
from src.collectors.api import fetch_series
from src.cleaning.normalize import numeric,conversion,parse_xls,available_before
from src.analysis.reports import derived
class Tests(unittest.TestCase):
 def test_numeric(self):
  self.assertEqual(numeric('1,234'),1234);self.assertIsNone(numeric('--'));self.assertEqual(numeric('0'),0)
  with self.assertRaises(ValueError):numeric('not a number')
 def test_units(self):
  self.assertEqual(conversion('Thousand Barrels Per Day','gross_inputs')[0],.001)
  self.assertEqual(conversion('Barrels per Stream Day','operable_capacity_stream')[0],.000001)
  with self.assertRaises(ValueError):conversion('barrels','gross_inputs')
 def frame(self,dates):
  return pd.DataFrame(dict(measurement_id='crude_inputs',geographic_id='US',frequency='weekly',capacity_basis='',vintage_class='latest_history',observation_date=dates,observation_period=dates,standardized_value=list(range(len(dates))),raw_sha256='synthetic'))
 def test_weekly_gap(self):
  d=derived(self.frame(['2020-01-03','2020-01-10','2020-01-24']))
  one=d[d.lag_observations==1];self.assertEqual(one.change_value.iloc[1],1);self.assertTrue(pd.isna(one.change_value.iloc[2]))
 def test_four_week_gap(self):
  d=derived(self.frame(['2020-01-03','2020-01-10','2020-01-17','2020-01-24','2020-01-31']))
  self.assertEqual(d[d.lag_observations==4].change_value.iloc[-1],4)
  d=derived(self.frame(['2020-01-03','2020-01-10','2020-01-24','2020-01-31','2020-02-07']))
  self.assertTrue(pd.isna(d[d.lag_observations==4].change_value.iloc[-1]))
 def test_unknown_release(self):self.assertFalse(available_before({},'2025-01-10'))
 def test_date_only_release(self):
  r={'report_release_at':'2025-01-08','release_timestamp_precision':'date'}
  self.assertFalse(available_before(r,'2025-01-08 23:59'));self.assertTrue(available_before(r,'2025-01-09 00:01'))
 def test_explicit_release(self):
  self.assertEqual(release_date('<b>Release Date:</b> January 8, 2025'),'2025-01-08')
  with self.assertRaises(ValueError):release_date('archive/2025_01_08 observation January 3, 2025')
 def test_xls_period_and_leap_conversion(self):
  a=pd.DataFrame([['header','x'],['Sourcekey','S'],['Date','Refinery Net Input of Crude Oil (Thousand Barrels)'],[pd.Timestamp('2020-02-15'),29000]])
  s={'sourcekey':'S','measurement':'crude_inputs','frequency':'monthly','series_id':'PET.S.M','geographic_id':'US','geographic_name':'U.S.','geographic_level':'national','definition':'synthetic','capacity_basis':''}
  e={'retrieved_at':'2026-01-01','sha256':'synthetic','raw_file':'tests/fixtures/synthetic'}
  with patch('pandas.ExcelFile'),patch('pandas.read_excel',return_value=a):d=parse_xls(b'',s,e)
  self.assertEqual(d.observation_period.iloc[0],'2020-02');self.assertEqual(d.standardized_value.iloc[0],1.)
  s['sourcekey']='wrong'
  with patch('pandas.ExcelFile'),patch('pandas.read_excel',return_value=a),self.assertRaises(ValueError):parse_xls(b'',s,e)
 def test_annual_asof(self):
  a=pd.DataFrame([['header','x'],['Sourcekey','S'],['Date','Operable (Barrels per Calendar Day)'],[pd.Timestamp('2025-06-30'),1000000]])
  s={'sourcekey':'S','measurement':'operable_capacity','frequency':'annual','series_id':'PET.S.A','geographic_id':'US','geographic_name':'U.S.','geographic_level':'national','definition':'synthetic','capacity_basis':'calendar_day'}
  e={'retrieved_at':'2026-01-01','sha256':'synthetic','raw_file':'tests/fixtures/synthetic'}
  with patch('pandas.ExcelFile'),patch('pandas.read_excel',return_value=a):d=parse_xls(b'',s,e)
  self.assertEqual(d.observation_date.iloc[0],'2025-01-01');self.assertEqual(d.standardized_value.iloc[0],1.)
 def test_api_pagination(self):
  pages=json.loads((ROOT/'tests/fixtures/api_pages.json').read_text(encoding='utf-8-sig'))['pages']
  class Fake:
   def get(self,*args):return json.dumps(pages.pop(0)).encode(),{}
  with patch.dict(os.environ,{'EIA_API_KEY':'synthetic'}):rows,_=fetch_series('synthetic','weekly',Fake())
  self.assertEqual(len(rows),3)
 def test_api_rejects_incomplete(self):
  class Fake:
   def get(self,*args):return b'{"response":{"total":"2","data":[]}}',{}
  with patch.dict(os.environ,{'EIA_API_KEY':'synthetic'}),self.assertRaises(ValueError):fetch_series('synthetic','weekly',Fake())
 def test_accounting_live(self):
  d=pd.read_csv(ROOT/'data/processed/reconciliation.csv');self.assertFalse(d.material.any())
  u=pd.read_csv(ROOT/'data/processed/utilization_consistency.csv');self.assertFalse(u[(u.observation_period>='2000')&(u.frequency=='weekly')].material.any())
if __name__=='__main__':unittest.main()
