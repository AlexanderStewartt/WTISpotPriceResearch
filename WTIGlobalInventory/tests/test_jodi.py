import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from src.collectors.jodi import ROOT, manifests, verify, fetch
from src.cleaning.jodi import metadata, read_selected, country_stocks, validate_stocks, inventory_changes


class JodiTests(unittest.TestCase):
    def fixture(self, periods, values, breaks=None):
        n = len(periods)
        return pd.DataFrame(dict(series_id=['JODI-OIL.IN.CRUDEOIL.CLOSTLV.KBBL.M'] * n,
                                 observation_month=periods, inventory_million_barrels=values,
                                 methodology_change_flag=breaks or [''] * n,
                                 source_assessment_code=['1'] * n))

    def test_missing_month_and_missing_value(self):
        df = self.fixture(['2020-01','2020-02','2020-04','2020-05','2020-06'], [10,12,15,None,20])
        changed = inventory_changes(df)
        self.assertEqual(changed.consecutive_change_million_barrels.iloc[1], 2)
        self.assertTrue(changed.consecutive_change_million_barrels.iloc[2:].isna().all())

    def test_calendar_months_and_break(self):
        df = self.fixture(['2019-12','2020-01','2020-02','2020-03'], [10,9,8,7], ['', '', 'break', ''])
        changed = inventory_changes(df)
        self.assertEqual(changed.consecutive_change_million_barrels.iloc[1], -1)
        self.assertTrue(pd.isna(changed.consecutive_change_million_barrels.iloc[2]))
        self.assertEqual(changed.consecutive_change_million_barrels.iloc[3], -1)

    def test_negative_levels_not_used_for_changes(self):
        df = self.fixture(['2020-01','2020-02','2020-03','2020-04'], [1,-1,2,3])
        changed = inventory_changes(df)
        self.assertTrue(changed.consecutive_change_million_barrels.iloc[:3].isna().all())
        self.assertEqual(changed.consecutive_change_million_barrels.iloc[3], 1)

    def test_india_break_is_source_based(self):
        units, stocks, audit = self.live_pilot()
        from src.cleaning.jodi import BREAKS
        self.assertEqual(BREAKS['IN']['2020-05'], 'expanded_PSU_stock_coverage')
        self.assertIn('incomplete private coverage', stocks.loc[stocks.country_id.eq('IN'), 'stock_scope'].iloc[0])

    def test_source_definition_exceptions(self):
        _, stocks, _ = self.live_pilot()
        self.assertTrue(stocks.loc[stocks.country_id.eq('AT'), 'product_definition'].str.contains('includes NGL').all())
        self.assertTrue(stocks.loc[stocks.country_id.eq('HU'), 'stock_scope'].str.contains('exclude holdings in pipelines').all())

    def live_pilot(self):
        ms = manifests()
        m = next(m for m in reversed(ms) if m['url'].endswith('/primary/2025.csv'))
        country = next(m for m in reversed(ms) if m['kind'] == 'country_notes')
        names, notes = metadata(country)
        units, audit = read_selected(m, ['CRUDEOIL'])
        return units, country_stocks(units, names, {}, 'test_snapshot'), audit

    def test_live_codes_conversion_and_missingness(self):
        units, stocks, audit = self.live_pilot()
        validate_stocks(stocks)
        jp = stocks[stocks.country_id.eq('JP') & stocks.observation_month.eq('2025-01')].iloc[0]
        self.assertAlmostEqual(jp.inventory_million_barrels, float(jp.original_value) / 1000)
        self.assertEqual(jp.release_precision, 'unknown')
        self.assertTrue(stocks[stocks.country_id.eq('CN')].inventory_million_barrels.isna().all())
        self.assertTrue(stocks[stocks.country_id.eq('CN')].missingness_flag.ne('').all())
        self.assertTrue(units[units.UNIT_MEASURE.eq('KBD')].numeric_value.isna().all())
        self.assertEqual(audit['months'], 12)

    def test_duplicate_and_rate_unit_rejected(self):
        _, stocks, _ = self.live_pilot()
        with self.assertRaises(ValueError): validate_stocks(pd.concat([stocks, stocks.iloc[:1]]))
        bad = stocks.copy(); bad.loc[0, 'original_units'] = 'KBD'
        with self.assertRaises(ValueError): validate_stocks(bad)

    def test_raw_integrity_and_url_safety(self):
        m = dict(manifests()[0]); m['sha256'] = '0' * 64
        with self.assertRaises(ValueError): verify(m)
        for url in ['https://example.com/data.csv', 'https://www.jodidata.org/data.csv?api_key=fixture']:
            with self.assertRaises(ValueError): fetch(url, 'fixture')

    def test_cache_no_network(self):
        m = manifests()[0]
        with patch('requests.Session.get', side_effect=AssertionError('Unexpected network')):
            cached = fetch(m['url'], m['kind'])
        self.assertEqual(cached['sha256'], m['sha256'])

    def test_unexpected_numeric_token_rejected(self):
        m = next(m for m in manifests() if m['url'].endswith('/primary/2025.csv'))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'bad.csv'
            path.write_text('REF_AREA,TIME_PERIOD,ENERGY_PRODUCT,FLOW_BREAKDOWN,UNIT_MEASURE,OBS_VALUE,ASSESSMENT_CODE\nJP,2025-01,CRUDEOIL,CLOSTLV,KBBL,garbage,1\n')
            with patch('src.cleaning.jodi.verify', return_value=path):
                with self.assertRaises(ValueError): read_selected(m, ['CRUDEOIL'])

    def test_us_outputs_unchanged(self):
        baseline = json.loads((ROOT / 'notes/us_preservation_baseline.json').read_text())
        for relative, checksum in baseline.items():
            self.assertEqual(hashlib.sha256((ROOT / relative).read_bytes()).hexdigest(), checksum, relative)

    def test_complete_offline_rebuild(self):
        from src.jodi_pipeline import rebuild
        # One full run proves that international reconstruction has no hidden network dependency.
        with patch('requests.Session.get', side_effect=AssertionError('Network forbidden')):
            result = rebuild()
        self.assertEqual(result['annual_files'], 50)
        self.assertEqual(result['errors'], [])

    def test_missing_annual_file_rejected(self):
        from src.jodi_pipeline import rebuild
        from src.collectors.jodi import RAW
        path = sorted((RAW / 'runs').glob('*_full.json'))[-1]
        run = json.loads(path.read_text(encoding='utf-8'))
        removed = run['files'].pop()
        run['expected_urls'].remove(removed['url'])
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / 'incomplete.json'
            target.write_text(json.dumps(run), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'Missing official annual'):
                rebuild(target)


if __name__ == '__main__': unittest.main()
