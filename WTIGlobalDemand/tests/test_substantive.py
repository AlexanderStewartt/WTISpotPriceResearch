import unittest
import tempfile,hashlib
from unittest.mock import patch
from pathlib import Path
import pandas as pd
from src.cleaning.units import numeric,rate
from src.analysis.derived import derive
from src.run import prepare
from src.collectors.eia import verify_title
from src.analysis.validate import validate
class Risks(unittest.TestCase):
    def test_full_total_definition(self):
        verify_title('U.S. Product Supplied of Crude Oil and Petroleum Products','total_petroleum','M')
        with self.assertRaises(ValueError): verify_title('U.S. Product Supplied of Finished Petroleum Products','total_petroleum','M')
    def test_missing_is_not_zero(self):
        d=pd.read_csv(Path(__file__).parent/'fixtures/status_codes.csv',keep_default_na=False)
        for r in d.itertuples(index=False):
            n,status=numeric(r.token)
            if r.expected=='numeric_zero': self.assertEqual(n,0); self.assertEqual(status,'')
            else: self.assertIsNone(n); self.assertEqual(status,r.expected)
        with self.assertRaises(ValueError): numeric('unexpected')
    def test_actual_month_lengths_and_mass(self):
        self.assertAlmostEqual(rate(29000,'KBBL','2024-02'),1)
        self.assertAlmostEqual(rate(28000,'KBBL','2023-02'),1)
        self.assertAlmostEqual(rate(42e6*29,'gallons','2024-02'),1)
        self.assertAlmostEqual(rate(158.987294928*29,'KL','2024-02'),1)
        self.assertIsNone(rate(1000,'KTONS','2024-02'))
    def test_source_specific_null_semantics(self):
        self.assertEqual(numeric('N/A',source='jodi'),(None,'data_not_applicable'))
        self.assertEqual(numeric('x',source='jodi'),(None,'unit_not_applicable'))
        self.assertEqual(numeric('..',source='jodi'),(None,'conversion_factor_not_available'))
    def test_no_inferred_release(self):
        d=prepare(pd.DataFrame([dict(sha256='a'*64,original_value=1,retrieved_at='2026-10-10T00:00:00Z')]))
        self.assertEqual(d.release_date.iloc[0],''); self.assertEqual(d.release_precision.iloc[0],'unknown')
    def test_spacing_zero_and_break(self):
        rows=[]
        for p,v in [('2023-01',0),('2024-01',5),('2024-03',10)]:
            rows.append(dict(source='test',series_id='x',geography_id='US',period=p,frequency='M',definition='test',standardized_unit='million_barrels/day',standardized_value=v,vintage_id='synthetic',raw_file='fixture',sha256='x',methodology_change_flag=False))
        d=derive(pd.DataFrame(rows)).set_index('period')
        self.assertTrue(pd.isna(d.loc['2024-03','adjacent_change']))
        self.assertTrue(pd.isna(d.loc['2024-01','yoy_growth']))
        self.assertEqual(d.loc['2024-01','yoy_change'],5)
    def test_four_weeks_require_complete_window(self):
        rows=[dict(source='test',series_id='x',geography_id='US',period=p,frequency='W',definition='test',standardized_unit='x',standardized_value=v,vintage_id='synthetic',raw_file='fixture',sha256='x',methodology_change_flag=False) for p,v in [('2024-01-05',1),('2024-01-12',2),('2024-01-19',3),('2024-01-26',4),('2024-02-09',6)]]
        d=derive(pd.DataFrame(rows)).set_index('period')
        self.assertEqual(d.loc['2024-01-26','trailing_four_week_average'],2.5)
        self.assertTrue(pd.isna(d.loc['2024-02-09','trailing_four_week_average']))
    def test_break_suppresses_year_comparison(self):
        rows=[dict(source='test',series_id='x',geography_id='US',period=p,frequency='M',definition='test',standardized_unit='x',standardized_value=v,vintage_id='synthetic',raw_file='fixture',sha256='x',methodology_change_flag=br) for p,v,br in [('2023-01',1,False),('2023-06',2,True),('2024-01',3,False)]]
        d=derive(pd.DataFrame(rows)).set_index('period')
        self.assertTrue(pd.isna(d.loc['2024-01','yoy_change']))
    def test_integrity_duplicates_and_unit_failures(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp); (root/'fixture').write_bytes(b'synthetic')
            row=dict(source='eia',series_id='synthetic',geography_id='US',period='2024-01',frequency='M',definition='fixture',measurement_type='products_supplied_proxy',vintage_id='fixture',original_value=1000,original_unit='thousand_barrels/day',standardized_value=1,standardized_unit='million_barrels/day',raw_file='fixture',sha256=hashlib.sha256(b'synthetic').hexdigest(),retrieved_at='2026-10-10T00:00:00Z')
            d=pd.DataFrame([row])
            with patch('src.analysis.validate.ROOT',root):
                validate(d)
                with self.assertRaises(ValueError): validate(pd.concat([d,d]))
                wrong=d.copy(); wrong['standardized_value']=1000
                with self.assertRaises(ValueError): validate(wrong)
                (root/'fixture').write_bytes(b'tampered')
                with self.assertRaises(ValueError): validate(d)
if __name__=='__main__': unittest.main()
