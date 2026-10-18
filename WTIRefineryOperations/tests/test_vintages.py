import csv,io,unittest
import pandas as pd
from src.collectors.vintages import parse_weekly,parse_monthly,page_release,available_reports

class VintageTests(unittest.TestCase):
    def report(self,kind='WPSR'):
        return dict(report_type=kind,report_id='synthetic',report_vintage_id='synthetic:hash',report_release_at='2025-01-08' if kind=='WPSR' else '2025-01-31',release_date_evidence='synthetic explicit date',release_evidence_raw_file='tests/fixtures/synthetic',release_evidence_sha256='synthetic')
    def entry(self):return dict(retrieved_at='2026-01-01T00:00:00Z',raw_file='tests/fixtures/synthetic',sha256='synthetic',url='https://example.invalid/synthetic')
    def encoded(self,rows):
        f=io.StringIO();csv.writer(f).writerows(rows);return f.getvalue().encode('cp1252')
    def weekly(self):
        rows=[['STUB_1','STUB_2','1/3/25','12/27/24','Difference','1/5/24','Percent Change','1/6/23','Percent Change','1/3/25','1/5/24','Percent Change']]
        for label in ['Crude Oil Inputs','Gross Inputs','Operable Capacity','Percent Utilization']:
            for j in range(6):rows.append(['Refiner Inputs and Utilization',label if j==0 else f'Region (PADD {j})',100,90,999,80,999,70,999,888,888,999])
        return rows
    def test_weekly_levels_exclude_changes_averages(self):
        d=parse_weekly(self.encoded(self.weekly()),self.report(),self.entry())
        self.assertEqual(len(d),96);self.assertEqual(d.period_role.eq('current').sum(),24)
        self.assertEqual(set(d.original_value),{'100','90','80','70'})
    def test_weekly_geography_layout_guard(self):
        rows=self.weekly();rows[3][1]='Region (PADD 4)'
        with self.assertRaises(ValueError):parse_weekly(self.encoded(rows),self.report(),self.entry())
    def test_missing_weekly_preserved(self):
        rows=self.weekly();rows[1][2]='\u2014'
        d=parse_weekly(self.encoded(rows),self.report(),self.entry());self.assertEqual(d.missingness_flag.sum(),1)
    def test_explicit_released_date(self):
        self.assertEqual(page_release('<b>Released:</b> August 30, 2011')[0],'2011-08-30')
        with self.assertRaises(ValueError):page_release('archive/2025_01_08 data ending January 3, 2025')
    def test_next_release_not_report_release(self):
        # A next-release schedule must never establish actual report availability.
        with self.assertRaises(ValueError):page_release('Next Release Date: January 8, 2025')
    def test_monthly_scope_units(self):
        hdr=['STUB_1','STUB_2','East Coast','Appalachian','Total','Indiana','Minnesota','Oklahoma','Total','Texas','Texas Gulf','Louisiana','Arkansas','New Mexico','Total','PAD District 4 - Rocky Mountain','PAD District 5 - West Coast','U.S. Total']
        rows=[hdr,['Crude Oil','']+['29000']*16]
        rows += [['Atmospheric Crude Oil Distillation',label]+[value]*16 for label,value in [('Gross Input (daily average)','100'),('Operable Capacity (daily average)','110'),('Operable Utilization Rate (percent)','90.9')]]
        r=self.report('PSM');r['report_release_at']='2020-04-30'
        d=parse_monthly(self.encoded(rows),r,self.entry(),'With Data for February 2020','Refinery Net Input')
        self.assertEqual(len(d),24);self.assertTrue(d[d.measurement_id=='crude_inputs'].standardized_value.eq(1).all())
        with self.assertRaises(ValueError):parse_monthly(self.encoded(rows),r,self.entry(),'no period','Refinery Net Input')
    def test_availability_unknown_and_date_only(self):
        d=pd.DataFrame({'report_release_at':['2025-01-08','2025-01-09',''],'release_timestamp_precision':['date','date','unknown']})
        self.assertEqual(len(available_reports(d,'2025-01-08 23:59')),0)
        self.assertEqual(len(available_reports(d,'2025-01-09 00:00')),1)
        self.assertEqual(len(available_reports(d,'2025-01-09T00:00:00Z')),0)
