"""Focused regression tests; all artificial examples stay in temporary fixtures."""
import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import pandas as pd
from src.cleaning.steo import numeric,period,timing,membership_fingerprint,revisions,available_before,extract
from src.collectors.steo import discover,replay

class STEOTests(unittest.TestCase):
    def test_typography_withheld_forecasts_and_duplicate_conflict(self):
        import openpyxl
        from openpyxl.styles import Font
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);w=openpyxl.Workbook();w.remove(w.active)
            dates=w.create_sheet('Dates');dates.append(['DATEX','months',202401,202402])
            for name in ['3atab','3btab','3ctab','4atab']:
                s=w.create_sheet(name);s['B1']='Production (million barrels per day)'
            s=w['4atab'];s.append(['COPRPUS','Domestic production',12,13]);s['C2'].font=Font(bold=True);s['D2'].font=Font(italic=True)
            w['3ctab'].append(['copr_sa','Saudi Arabia','-','-'])
            w.save(root/'fixture.xlsx')
            release={'release_id':'fixture','issue_period':'2024-01','release_date':'2024-01-09','release_date_review_flag':'','notice_url':''}
            ref={'workbook':{'raw_path':'fixture.xlsx','sha256':'fixture','retrieved_at':'2026-10-10T00:00:00+00:00','download_url':'fixture'}}
            with patch('src.cleaning.steo.ROOT',root):rows,_=extract(release,ref)
            f=pd.DataFrame(rows)
            self.assertEqual(f[f.source_series_id.eq('STEO:coprpus:M')].observation_type.tolist(),['classification_unresolved','agency_supply_forecast'])
            self.assertTrue(f[f.entity_id.eq('SAU')].observation_type.eq('unpublished_forecast_slot').all())
            self.assertTrue(f[f.entity_id.eq('SAU')].value_mbd.isna().all())
            dates.append([None,'Historical',0,0]);w.save(root/'fixture.xlsx')
            with patch('src.cleaning.steo.ROOT',root):rows,_=extract(release,ref)
            self.assertTrue(all(x['observation_type']=='agency_supply_forecast' for x in rows if x['entity_id']=='USA'))
            dates.delete_rows(2)
            for sheet,value in [('3atab',5),('3btab',6)]:w[sheet].append(['papr_ca','Canada',value,value])
            w.save(root/'fixture.xlsx')
            with patch('src.cleaning.steo.ROOT',root):
                with self.assertRaises(ValueError):extract(release,ref)
            # The same explicit monthly table headers work without a Dates tab.
            w.remove(w['Dates']);w.remove(w['3btab']);w['3atab'].delete_rows(2)
            for s in ['3atab','3ctab','4atab']:
                w[s].insert_rows(2,3);w[s]['C3']=2024;w[s]['C4']='Jan';w[s]['D4']='Feb'
            w.save(root/'fixture.xlsx')
            with patch('src.cleaning.steo.ROOT',root):rows,info=extract(release,ref)
            self.assertEqual(info['parse_status'],'table_native_year_month_headers_bold_italic')
            self.assertEqual(sorted(set(x['target_period'] for x in rows)),['2024-01','2024-02'])
    def test_missing_not_zero(self):
        self.assertTrue(pd.isna(numeric('-')))
        self.assertEqual(numeric(0),0)
        with self.assertRaises(ValueError):numeric('unexpected')
        with self.assertRaises(ValueError):numeric(-1)
    def test_month_headers(self):
        self.assertEqual(period(202401),'2024-01')
        self.assertIsNone(period(202413));self.assertIsNone(period(202401.5))
    def test_explicit_archive_date_and_star_label(self):
        body=b'<table><tr><td>January 2024</td><td>01/09/2024</td><td><a href="archives/jan24.pdf">jan24.pdf *</a></td></tr></table>'
        meta={'raw_path':'fixture','sha256':'fixture','retrieved_at':'2026-01-01'}
        row=discover(body,meta)[0]
        self.assertEqual(row['release_date'],'2024-01-09');self.assertEqual(row['release_time'],'')
        with self.assertRaises(ValueError):discover(body.replace(b'01/09/2024',b'unknown'),meta)
    def test_membership_exact_names_and_continuations(self):
        s='OPEC = Organization: Equatorial Guinea, Congo (Brazzaville), and Iran. Notes: test'
        self.assertEqual(membership_fingerprint(s,'OPEC'),'COG,GNQ,IRN')
        self.assertEqual(membership_fingerprint('no evidence','OPEC'),'membership_not_established')
    def test_reposting_ignores_live_header(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);body=b'<header>Released: October 6, 2026</header><div><h1>Short-Term Energy Outlook Notice</h1>Released: March 18, 2020. Reposted on March 18, 2020.</div>'
            (root/'notice.html').write_bytes(body)
            r={'release_date':'2020-03-11','release_date_review_flag':'','notice_url':'official'}
            with patch('src.cleaning.steo.ROOT',root):
                out=timing(r,{'raw_path':'notice.html','sha256':hashlib.sha256(body).hexdigest()})
            self.assertEqual(out['availability_date'],'2020-03-18');self.assertEqual(out['release_date'],'2020-03-11')
            self.assertEqual(timing(r,None)['availability_date'],'')
    def test_daily_cutoff_and_unknown(self):
        f=pd.DataFrame({'availability_date':['2024-02-05','2024-02-06','',None]})
        self.assertEqual(len(available_before(f,'2024-02-06 16:00')),1)
    def test_revisions_block_gaps_definitions_and_unknown_membership(self):
        def frame(months,regimes):
            rows=[]
            for i,(m,d) in enumerate(zip(months,regimes)):
                rows.append(dict(source_series_id='STEO:test:M',entity_id='USA',target_period='2025-01',frequency='monthly',product_definition='crude',release_id=m,issue_period=m,release_date=m+'-09',availability_date=m+'-09',value_mbd=10+i,definition_regime=d,raw_path='fixture',raw_sha256='fixture',unit='million_barrels_per_day'))
            return pd.DataFrame(rows)
        for months,regimes in [(['2024-01','2024-03'],['same','same']),(['2024-01','2024-02'],['old','new']),(['2024-01','2024-02'],['membership_not_established']*2)]:
            result=revisions(frame(months,regimes),None)
            self.assertTrue(result.revision_mbd.isna().all())
        result=revisions(frame(['2024-01','2024-02'],['same']*2),None)
        self.assertEqual(result.revision_mbd.iloc[0],1)
        missing=frame(['2024-01','2024-02'],['same']*2);missing.loc[1,'availability_date']=float('nan')
        self.assertTrue(revisions(missing,None).revision_mbd.isna().all())
    def test_offline_raw_tampering_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);(root/'bad').write_bytes(b'changed')
            import json
            run={'archive_reference':{'raw_path':'bad','sha256':'invalid'},'artifacts':[]}
            (root/'run.json').write_text(json.dumps(run))
            with patch('src.collectors.steo.ROOT',root),patch('src.collectors.steo.OUT',root):
                with self.assertRaises(ValueError):replay()

if __name__=='__main__':unittest.main()
