"""Meaningful local checks: integrity, provenance, gaps and native conversions."""
import hashlib
import io
import json
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
import pandas as pd
import requests
from src.collectors.common import Client,ROOT,pages
from src.cleaning.build import M3_PER_BARREL

class TransportTests(unittest.TestCase):
    def test_offset_pagination_and_facet_shape(self):
        class Fake:
            def get(self,url,params):
                offset=params['offset']
                return json.dumps({'response':{'total':'3','data':[1,2] if offset==0 else [3]}}).encode(),{}
        self.assertEqual([r for rows,_ in pages(Fake(),'unused',{},page_size=2) for r in rows],[1,2,3])
        class Facet:
            def get(self,url,params):
                return b'{"response":{"totalFacets":"1","facets":[{"id":"57","name":"crude"}]}}',{}
        self.assertEqual(list(pages(Facet(),'unused',{},facets=True))[0][0][0]['id'],'57')

    def test_truncation_rejected(self):
        class Fake:
            def get(self,url,params): return b'{"response":{"total":2,"data":[]}}',{}
        with self.assertRaises(ValueError): list(pages(Fake(),'unused',{}))

    def test_retry_timeout_and_safe_cache(self):
        class Response:
            status_code=200
            content=b'{"request":{"api_key":"synthetic-test-secret"},"data":[]}'
            headers={}
        with tempfile.TemporaryDirectory(dir=ROOT/'logs') as tmp:
            client=Client('transport_test')
            client.folder=Path(tmp)
            with patch.object(client.session,'get',side_effect=[requests.Timeout(),Response()]) as get, patch('src.collectors.common.time.sleep'):
                body,meta=client.get('https://example.test/',{'api_key':'synthetic-test-secret'})
                self.assertEqual(get.call_count,2)
                self.assertEqual(get.call_args.kwargs['timeout'],(10,60))
                self.assertNotIn('synthetic-test-secret',json.dumps(meta))
                self.assertEqual(body,Response.content)
            with patch.object(client.session,'get',side_effect=AssertionError('cache was not used')):
                again,againmeta=client.get('https://example.test/',{'api_key':'synthetic-test-secret'})
                self.assertEqual(again,body)
                self.assertEqual(againmeta['retrieved_at'],meta['retrieved_at'])
            # Verify retries are bounded and exception text cannot disclose a key.
            with patch.object(client.session,'get',side_effect=requests.Timeout()), patch('src.collectors.common.time.sleep'):
                with self.assertRaisesRegex(RuntimeError,'four attempts'):
                    client.get('https://example.test/other',{'api_key':'synthetic-test-secret'})

def verify_data():
    folder=ROOT/'data/processed'
    df=pd.read_csv(folder/'production_long.csv',keep_default_na=False)
    df['value']=pd.to_numeric(df.value)
    assert len(df)==10151 and df.series_id.nunique()==30
    assert not df.duplicated(['source','series_id','country_code','region_code','period']).any()
    assert df.publication_date.eq('').all(),'Do not invent original publication dates'
    assert df.observation_type.eq('production_estimate').all()
    assert df.unit.eq('thousand_barrels_per_day').all()
    assert df.value.notna().all() and df.value.ge(0).all()
    for raw_path,digest in df[['raw_path','raw_sha256']].drop_duplicates().itertuples(index=False,name=None):
        assert hashlib.sha256((ROOT/raw_path).read_bytes()).hexdigest()==digest
    for _,group in df.groupby('series_id'):
        expected=pd.period_range(group.period.min(),group.period.max(),freq='M')
        assert len(group)==len(expected)
    # Independent calculation from preserved native values, including leap-year months.
    for name,denominator in [('statcan_25100014',M3_PER_BARREL),('statcan_25100063',1)]:
        native=pd.read_csv(folder/(name+'.csv'))
        normalized=df.set_index(['series_id','period'])
        for _,row in native.iterrows():
            expected=row.value/denominator/pd.Timestamp(row.period).days_in_month/1000
            observed=normalized.loc[(row.series_id,row.period),'value']
            assert abs(expected-observed)<1e-8
    # Historical total crude equals heavy+light/medium+synthetic+bitumen to rounding tolerance.
    old=pd.read_csv(folder/'statcan_25100014.csv').pivot(index='period',columns='series_name',values='value')
    difference=old['Total crude production']-old[['Heavy crude oil','Light and medium crude oil','Synthetic crude oil','Crude bitumen']].sum(axis=1)
    assert difference.abs().max()<=201
    result={'observations':len(df),'series':int(df.series_id.nunique()),
            'raw_payloads_referenced':len(df.raw_path.unique()),'missing_periods':0,'missing_values':0,
            'checks':['unique keys','nonnegative values','monthly continuity','raw SHA256',
                      'native volume conversions including leap months','historical crude component reconciliation',
                      'blank original publication dates','estimates only; no forecasts/targets'],
            'limitations':['This check validates preserved national files; global API review is reported separately in global_quality_summary.json',
                           'CER current workbook not yet ingested','Canadian table methodology break retained']}
    (ROOT/'logs/verification.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))

if __name__=='__main__':
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(TransportTests)
    if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful(): raise SystemExit(1)
    verify_data()
