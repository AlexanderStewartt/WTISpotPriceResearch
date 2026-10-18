"""Focused regression checks for reviewed geography and U.S. selector fixes."""
import tempfile
import json
import hashlib
import unittest
from pathlib import Path
from unittest.mock import patch
import pandas as pd
from src.collectors import eia,eia_global
from src.cleaning import global_panel as g

class QualityTests(unittest.TestCase):
    def test_replay_reclassifies_without_mutating_saved_run_or_query(self):
        c=eia_global.load_config();old=dict(c,entity_overrides={})
        rows=[{'period':'2000-01','countryRegionId':id,'productId':'57','activityId':'1','unit':'TBPD','value':1} for id in ['USA','WP27']]
        body=json.dumps({'response':{'total':'2','data':rows}}).encode()
        digest=hashlib.sha256(body).hexdigest()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'data/processed').mkdir(parents=True)
            (root/'raw.json').write_bytes(body)
            inv=eia_global.entities([{'id':'USA','name':'United States'},{'id':'WP27','name':'United States'}],old)
            saved={'config':old,'entity_inventory':inv.to_dict('records'),'reported_total':2,'pages':[{'raw_path':'raw.json','sha256':digest,'rows':2,'retrieved_at':'fixture'}]}
            path=root/'data/processed/eia_global_run.json';path.write_text(json.dumps(saved))
            original=path.read_bytes()
            with patch.object(eia_global,'ROOT',root),patch.object(eia_global,'load_config',return_value=c):
                records,reviewed,run=eia_global.replay()
            self.assertEqual(reviewed.set_index('eia_entity_id').loc['WP27','entity_type'],'duplicate_country_alias')
            self.assertEqual(run['config']['start'],old['start'])
            self.assertEqual(path.read_bytes(),original)
            self.assertEqual((root/'raw.json').read_bytes(),body)

    def test_predecessor_successors_lifetime_and_alias(self):
        c=eia_global.load_config();c['start']='2005-12'
        facets=[{'id':i,'name':n} for i,n in [('SCG','Former Serbia and Montenegro'),('SRB','Serbia'),('MNE','Montenegro'),('WP27','United States'),('USA','United States'),('WORL','World')]]
        inventory=eia_global.entities(facets,c)
        meta={'retrieved_at':'2026-10-10T00:00:00Z','raw_path':'fixture','sha256':'fixture'}
        values={'2005-12':{'SCG':20,'SRB':None,'MNE':None,'USA':5000,'WP27':5000,'WORL':5020},'2006-01':{'SCG':None,'SRB':20,'MNE':0,'USA':5000,'WP27':5000,'WORL':5020}}
        records=[]
        for month,v in values.items():
            for id,value in v.items():
                flag=3 if value is None else None
                records.append(({'countryRegionId':id,'period':month,'value':value,'unit':'TBPD','dataFlagId':flag,'countryRegionTypeId':'r' if id in ['WP27','WORL'] else 'c'},meta))
        obs=g.normalize(records,inventory,c);p,cov=g.country_panel(obs,inventory,c)
        self.assertEqual(set(p.country_id),{'EIA:SCG','SRB','MNE','USA'})
        self.assertEqual(p.groupby('period').production_mbd.sum().round(5).tolist(),[5.02,5.02])
        self.assertEqual(p.status.eq('outside_entity_lifetime').sum(),3)
        self.assertTrue(p.loc[p.status.eq('outside_entity_lifetime'),'raw_path'].eq('fixture').all())
        self.assertEqual(obs[obs.eia_entity_id.eq('WP27')].entity_type.unique().tolist(),['duplicate_country_alias'])

    def test_official_region_and_lifetime_numeric_contradictions_rejected(self):
        c=eia_global.load_config();inv=eia_global.entities([{'id':'USA','name':'United States'}],c)
        row={'countryRegionId':'USA','period':'2000-01','value':1,'unit':'TBPD','countryRegionTypeId':'r'}
        meta={'retrieved_at':'fixture','raw_path':'fixture','sha256':'fixture'}
        with self.assertRaisesRegex(ValueError,'region'):g.normalize([(row,meta)],inv,c)
        row['countryRegionTypeId']='c';row['dataFlagId']=3
        with self.assertRaisesRegex(ValueError,'lifetime'):g.normalize([(row,meta)],inv,c)

    def test_domestic_us_api_uses_official_nus_filter(self):
        def fake_pages(client,url,params):
            self.assertEqual(params['facets[duoarea][]'],'NUS')
            self.assertEqual(params['facets[series][]'],'MCRFPUS2')
            yield ([{'period':'2000-01','value':'5784','units':'MBBL/D'}],{'retrieved_at':'2026-10-10T00:00:00Z','raw_path':'fixture','sha256':'fixture'})
        with patch.object(eia,'key',return_value='synthetic'),patch.object(eia,'pages',fake_pages),patch.object(eia,'save',side_effect=lambda rows,name:rows):
            rows=eia.api_us(None)
            self.assertEqual(float(rows[0]['value']),5784)

if __name__=='__main__':unittest.main(verbosity=2)
