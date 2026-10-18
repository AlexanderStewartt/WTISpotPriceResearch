import unittest
from unittest.mock import patch
import pandas as pd
from src.analysis.validation import changes, validate
from src.cleaning.inventory import record, parse_history, parse_archive
from src.collectors.eia import manifests, ROOT, verify
from src.pipeline import config, rebuild

class InventoryTests(unittest.TestCase):
    def test_unit_conversion(self):
        spec=config()['weekly'][0]
        m=dict(retrieved_at='2026-10-10T00:00:00+00:00',raw_file='fixture',sha256='0'*64)
        a=record(spec,'2025-01-03','414642','thousand barrels',m,'fixture')
        b=record(spec,'2025-01-03','414.642','million barrels',m,'fixture')
        self.assertEqual(a['inventory_million_barrels'],b['inventory_million_barrels'])
        self.assertEqual(a['release_precision'],'unknown')

    def test_gap_and_missing_changes(self):
        df=pd.DataFrame(dict(series_id=['s']*7,observation_period=['2025-01-03','2025-01-10','2025-01-24','2025-01-31','2025-02-07','2025-02-14','2025-02-21'],inventory_million_barrels=[10,12,15,None,18,19,20]))
        d=changes(df)
        self.assertEqual(d.consecutive_change_million_barrels.iloc[1],2)
        self.assertTrue(pd.isna(d.consecutive_change_million_barrels.iloc[2]))
        self.assertTrue(d.four_week_change_million_barrels.isna().all())

    def test_four_week_sign(self):
        df=pd.DataFrame(dict(series_id=['s']*5,observation_period=pd.date_range('2025-01-03',periods=5,freq='7D').strftime('%Y-%m-%d'),inventory_million_barrels=[10,9,8,7,6]))
        self.assertEqual(changes(df).four_week_change_million_barrels.iloc[-1],-4)

    def test_live_history_and_duplicates(self):
        m=next(m for m in manifests() if m['kind']=='history')
        df=pd.DataFrame(parse_history(config()['weekly'][0],m))
        validate(df)
        with self.assertRaises(ValueError): validate(pd.concat([df,df.iloc[:1]]))

    def test_wrong_metadata(self):
        m=next(m for m in manifests() if m['kind']=='history')
        with self.assertRaises(ValueError): parse_history(config()['weekly'][1],m)

    def test_integrity_rejection(self):
        m=dict(manifests()[0]); m['sha256']='0'*64
        with self.assertRaises(ValueError): verify(m)

    def test_live_archive_release_evidence(self):
        m=next(m for m in manifests() if m['kind']=='archive_stock')
        page=next(p for p in manifests() if p['kind']=='archive_page' and p['url'].startswith(m['url'].split('csv/')[0]))
        rows=parse_archive(config()['weekly'],m,page)
        self.assertEqual(len(rows),5)
        self.assertEqual(rows[0]['release_date'],'2025-01-02')
        self.assertEqual(rows[0]['observation_period'],'2024-12-27')
        self.assertEqual(rows[0]['release_datetime'],'')

    def test_offline_rebuild(self):
        with patch('requests.get',side_effect=AssertionError('Network forbidden in offline rebuild')):
            rebuild()

if __name__=='__main__': unittest.main()
