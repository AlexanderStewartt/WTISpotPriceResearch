import unittest
from src.collectors.jodi_pilot import parse,number
from src.collectors.store import ROOT

class JodiTests(unittest.TestCase):
    def fixture(self):return (ROOT/'tests/fixtures/jodi_intake_sample.csv').read_bytes()
    def entry(self):return dict(retrieved_at='2026-01-01T00:00:00Z',sha256='synthetic',raw_file='tests/fixtures/jodi_intake_sample.csv',url='https://example.invalid/synthetic')
    def test_volume_units_leap_month_and_mass_separation(self):
        d=parse(self.fixture(),self.entry());self.assertEqual(len(d),5)
        jp=d[(d.REF_AREA=='JP')&(d.TIME_PERIOD=='2020-02')].set_index('UNIT_MEASURE')
        self.assertEqual(jp.loc['KBD','standardized_value'],1)
        self.assertEqual(jp.loc['KBBL','standardized_value'],1)
        self.assertEqual(jp.loc['KTONS','standardized_value'],100)
        self.assertEqual(jp.loc['KTONS','standardized_units'],'thousand metric tons/month')
        self.assertTrue(d.report_release_at.eq('').all());self.assertTrue(d.FLOW_BREAKDOWN.eq('REFINOBS').all())
    def test_tokens_and_country_definition(self):
        for token in ['N/A','-','..','x']:self.assertIsNone(number(token))
        self.assertEqual(number('0'),0)
        with self.assertRaises(ValueError):number('unexpected')
        d=parse(self.fixture(),self.entry());self.assertEqual(d.missingness_flag.sum(),1)
        self.assertIn('supply_balance_derived',d[d.REF_AREA=='CN'].country_definition_flag.iloc[0])
    def test_unknown_units_duplicate_rejection(self):
        with self.assertRaises(ValueError):parse(self.fixture().replace(b'KTONS',b'UNKNOWN'),self.entry())
        with self.assertRaises(ValueError):parse(self.fixture()+b'JP,2020-02,CRUDEOIL,REFINOBS,KBD,1000,1\n',self.entry())
