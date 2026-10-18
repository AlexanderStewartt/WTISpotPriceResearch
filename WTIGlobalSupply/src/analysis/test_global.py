"""Synthetic tests only; fixtures are never written as live production outputs."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import pandas as pd
from src.collectors import eia_global
from src.cleaning import global_panel
from src.analysis.global_charts import render

def fixture():
    config=eia_global.load_config()
    config['page_size']=2
    facets=[{'id':'USA','name':'United States'},{'id':'CAN','name':'Canada'},
            {'id':'WORL','name':'World'},{'id':'OECD','name':'OECD'},
            {'id':'ZZZ','name':'Unmapped extraction entity'}]
    inventory=eia_global.entities(facets,config)
    data=[]
    values={'2000-01':{'USA':'10000','CAN':'2000','WORL':'12000','OECD':'12000','ZZZ':'1'},
            '2000-02':{'USA':'11000','WORL':'13500','OECD':'13500','ZZZ':'1'},
            '2000-03':{'USA':'12000','CAN':None,'WORL':'15000','OECD':'15000','ZZZ':'1'}}
    for month,countries in values.items():
        for id,value in countries.items():
            data.append({'period':month,'countryRegionId':id,'productId':'57',
                         'activityId':'1','unit':'TBPD','value':value})
    data.sort(key=lambda d:(d['period'],d['countryRegionId']))
    meta={'retrieved_at':'2026-10-10T12:00:00+00:00','raw_path':'fixture.json','sha256':'fixture-checksum'}
    records=[(row,meta) for row in data]
    run={'config':config,'reported_total':len(records),'page_count':7,
         'completed_at':'2026-10-10T12:00:00+00:00'}
    return config,facets,inventory,data,records,run

class GlobalTests(unittest.TestCase):
    def test_panel_gaps_units_aggregate_exclusion_and_flags(self):
        config,_,inventory,_,records,run=fixture()
        observations=global_panel.normalize(records,inventory,config)
        panel,coverage=global_panel.country_panel(observations,inventory,config)
        self.assertEqual(set(panel.country_id),{'USA','CAN'})
        self.assertEqual(len(panel),6)
        usa=panel[panel.iso3.eq('USA')]
        self.assertEqual(usa.production_mbd.tolist(),[10,11,12])
        can=panel[panel.iso3.eq('CAN')]
        self.assertEqual(can.status.tolist(),['observed','internal_missing_month','source_missing_value'])
        self.assertTrue(can.iloc[1].retrieved_at=='')
        self.assertEqual(len(coverage[coverage.priority & coverage.source_rows.fillna(0).eq(0)]),18)
        self.assertTrue(panel.publication_date.eq('').all())
        reconciliation=global_panel.reconcile(panel,observations,coverage,config)
        self.assertEqual(reconciliation.collected_country_sum_mbd.tolist(),[12,11,12])
        self.assertEqual(reconciliation.unclassified_entities.tolist(),[1,1,1])
        self.assertTrue(reconciliation.sum_label.str.startswith('collected-country').all())
        self.assertEqual(reconciliation.country_sum_minus_world_mbd.tolist(),[0,-2.5,-3])
        self.assertEqual(len(global_panel.unusual_changes(panel,config)),2)
        global_panel.validate(panel,observations,run)

    def test_dates_and_numeric_missing_never_invented(self):
        config,_,inventory,_,records,_=fixture()
        row=records[0][0].copy()
        row['releaseDate']='2026-09-29'
        row['value']='NA'
        result=global_panel.normalize([(row,records[0][1])],inventory,config)
        self.assertTrue(pd.isna(result.production_mbd.iloc[0]))
        self.assertEqual(result.publication_date.iloc[0],'')
        self.assertEqual(result.observation_release_date.iloc[0],'2026-09-29')
        with self.assertRaises(ValueError): global_panel.numeric('unexpected')
        with self.assertRaises(ValueError): global_panel.numeric('-1')

    def test_units_duplicate_pages_and_sorting_rejected(self):
        config,_,_,data,_,_=fixture()
        with self.assertRaises(ValueError): eia_global.check_data([data[0],data[0]],config)
        with self.assertRaises(ValueError): eia_global.check_data(list(reversed(data)),config)
        changed=dict(data[0],unit='MBPD')
        with self.assertRaises(ValueError): eia_global.check_data([changed],config)
        changed=dict(data[0],activityId='2')
        with self.assertRaises(ValueError): eia_global.check_data([changed],config)

    def test_wrong_definition_metadata_stops_before_data(self):
        config,_,_,_,_,_=fixture()
        class WrongMetadata:
            def get(self,url,params):
                if '/data/' in url: raise AssertionError('Data requested before metadata confirmed')
                if '/facet/' not in url:
                    response={'frequency':[{'id':'monthly'}],'data':{'value':{}},
                              'facets':[{'id':x} for x in ['productId','activityId','unit','countryRegionId']]}
                else:
                    facet=url.split('/facet/')[1].strip('/')
                    values={'productId':[{'id':'57','name':'Total petroleum liquids'}],
                            'activityId':[{'id':'1','name':'Production'}],
                            'unit':[{'id':'TBPD','name':'Thousand barrels per day'}],
                            'countryRegionId':[{'id':'USA','name':'United States'}]}[facet]
                    response={'totalFacets':str(len(values)),'facets':values}
                return json.dumps({'response':response}).encode(),{}
        with self.assertRaisesRegex(ValueError,'did not confirm'):
            eia_global.verify_metadata(WrongMetadata(),config,'synthetic-key')

    def test_full_collector_metadata_preflight_pagination_replay(self):
        config,facets,_,data,_,_=fixture()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'data/processed').mkdir(parents=True)
            (root/'data/raw/eia_global').mkdir(parents=True)
            calls=[]
            class FakeClient:
                def __init__(self,*args): pass
                def get(self,url,params,suffix='.json'):
                    calls.append((url,{k:v for k,v in params.items() if 'key' not in k}))
                    if url==config['api_root']:
                        response={'frequency':[{'id':'monthly'}],'data':{'value':{}},
                                  'facets':[{'id':x} for x in ['productId','activityId','unit','countryRegionId']]}
                    elif '/facet/' in url:
                        name=url.split('/facet/')[1].strip('/')
                        sets={'productId':[{'id':'57','name':'Crude oil including lease condensate'}],
                              'activityId':[{'id':'1','name':'Production'}],
                              'unit':[{'id':'TBPD','name':'Thousand barrels per day'}],
                              'countryRegionId':facets}
                        values=sets[name]
                        offset=params.get('offset',0)
                        response={'totalFacets':str(len(values)),
                                  'facets':values[offset:offset+params.get('length',5000)]}
                    else:
                        selected=data
                        if 'facets[countryRegionId][0]' in params:
                            selected=[d for d in data if d['countryRegionId'] in ['USA','CAN']]
                        offset=params.get('offset',0)
                        response={'total':str(len(selected)),'frequency':'monthly',
                                  'data':selected[offset:offset+params.get('length',5000)]}
                    payload={'response':response,'request':{'params':dict(params)}}
                    body=json.dumps(payload).encode()
                    digest=hashlib.sha256(body).hexdigest()
                    path=root/'data/raw/eia_global'/(digest+'.json')
                    path.write_bytes(body)
                    return body,{'retrieved_at':'2026-10-10T12:00:00+00:00','sha256':digest,
                                 'raw_path':path.relative_to(root).as_posix(),
                                 'params':{k:v for k,v in params.items() if 'key' not in k},'url':url}
            with patch.object(eia_global,'ROOT',root),patch.object(eia_global,'Client',FakeClient),\
                 patch.object(eia_global,'key',return_value='synthetic-secret'),patch.object(eia_global,'load_config',return_value=config):
                records,inventory,run=eia_global.collect()
                self.assertEqual(run['reported_total'],14)
                self.assertEqual(run['page_count'],7)
                self.assertNotIn('synthetic-secret',json.dumps(run))
                replayed,replay_inventory,replay_run=eia_global.replay()
                self.assertEqual(len(replayed),len(records))
                self.assertEqual(replay_inventory.stable_id.tolist(),inventory.stable_id.tolist())
                self.assertFalse(any('facets[countryRegionId][0]' in params for _,params in calls[-7:]))
                artifacts,summary=global_panel.build(records,inventory,run,out=root/'data/processed')
                self.assertEqual(summary['country_source_observations'],5)
                self.assertEqual(summary['country_nonmissing_observations'],4)
                self.assertEqual(summary['unclassified_source_rows'],3)
                meta=run['pages'][0]
                (root/meta['raw_path']).write_bytes(b'tampered')
                with self.assertRaises(ValueError): eia_global.replay()

    def test_fixture_charts_render(self):
        config,_,inventory,_,records,run=fixture()
        qa=Path(__file__).resolve().parents[2]/'logs/global_fixture_qa'
        with tempfile.TemporaryDirectory() as tmp:
            artifacts,summary=global_panel.build(records,inventory,run,out=Path(tmp))
            render(artifacts,config,folder=qa,fixture=True)
            for name in ['global_major_producers','global_production_changes','global_world_coverage']:
                self.assertTrue((qa/(name+'.png')).stat().st_size>1000)
                self.assertTrue((qa/(name+'.svg')).stat().st_size>1000)

if __name__=='__main__': unittest.main(verbosity=2)
