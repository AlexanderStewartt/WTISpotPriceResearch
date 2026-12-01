import unittest
import tempfile
import json
from pathlib import Path
from unittest.mock import patch
import pandas as pd
from build_monthly_projections import quantity,parse_span
from linear_endpoints import discover_endpoint,linear_value


def discover(quote,amount='106',target='July 2020',variable='demand_global_oil',units='mb/d',pub='2020-01-15',**fields):
    packet=dict(quantity=dict(number_text=amount,units_text=units),quantity_kind='level',
                evidence=[dict(quote=quote)],target_period_text=target,period_basis='end_period')
    packet.update(fields)
    record=dict(packet_id='test',publication_date=pub,source_url='https://www.eia.gov/todayinenergy/detail.php?id=1',packet=packet)
    return discover_endpoint(record,dict(base_factor=variable,base_unit='million barrels/day'),quantity,parse_span)


class LinearEndpointTests(unittest.TestCase):
    def test_two_projected_months(self):
        jan=pd.Period('2020-01',freq='M');jul=jan+6
        self.assertEqual(linear_value(100,jan,jan+1,jul,106)[0],101)
        self.assertEqual(linear_value(100,jan,jan+2,jul,106)[0],102)

    def test_reanchor_keeps_fixed_endpoint(self):
        feb=pd.Period('2020-02',freq='M');jul=feb+5
        self.assertAlmostEqual(linear_value(102,feb,feb+1,jul,106)[0],102.8)

    def test_decline(self):
        jan=pd.Period('2020-01',freq='M')
        self.assertEqual(linear_value(106,jan,jan+2,jan+6,100)[0],104)

    def test_hit_endpoint_and_hold_for_overshoot(self):
        jun=pd.Period('2020-06',freq='M')
        self.assertEqual(linear_value(104,jun,jun+1,jun+1,106)[0],106)
        self.assertEqual(linear_value(104,jun,jun+2,jun+1,106)[0],106)
        with self.assertRaises(ValueError):linear_value(104,jun+1,jun+2,jun+1,106)

    def test_effective_start(self):
        jan=pd.Period('2020-01',freq='M')
        self.assertEqual(linear_value(100,jan,jan+1,jan+6,106,start=jan+3)[0],100)

    def test_exact_endpoint(self):
        d=discover('Global oil demand will reach 106 mb/d by July 2020.')
        self.assertEqual((d['status'],d['endpoint_month'],d['endpoint_value']),('eligible','2020-07',106))

    def test_increment_endpoint(self):
        d=discover('Global oil demand will increase by 6 mb/d by July 2020.',amount='6')
        self.assertEqual((d['status'],d['endpoint_kind'],d['baseline_rule']),('eligible','change','publication_month_baseline_assumed'))

    def test_quoted_absolute_endpoint_preferred(self):
        d=discover('Global oil demand will increase by 6 mb/d by July 2020 to 106 mb/d.',amount='6')
        self.assertEqual((d['status'],d['endpoint_kind'],d['endpoint_value']),('eligible','level',106))

    def test_annual_average_not_ramped(self):
        d=discover('Global oil demand is forecast to average 106 mb/d by 2020.',target='2020')
        self.assertNotEqual(d['status'],'eligible')

    def test_expiry_not_ramped(self):
        d=discover('Saudi crude oil production will maintain a cut of 1 mb/d until July 2020.',amount='1',variable='supply_SAU')
        self.assertNotEqual(d['status'],'eligible')

    def test_capacity_not_production(self):
        d=discover('Saudi crude oil production capacity will reach 12 mb/d by July 2020.',amount='12',variable='supply_SAU')
        self.assertEqual(d['reason'],'capacity_is_not_production')

    def test_refinery_crude_demand_not_total(self):
        d=discover('Global refinery crude demand will rise to 76.4 mb/d in July 2020.',amount='76.4')
        self.assertEqual(d['reason'],'refinery_demand_is_not_total_oil_demand')

    def test_date_belongs_to_other_quantity(self):
        d=discover('Global oil demand returns by the end of 2022, rising 5.4 mb/d in 2021.',amount='5.4',target='2021')
        self.assertNotEqual(d['status'],'eligible')

    def test_two_endpoints_same_sentence(self):
        quote='EIA forecasts monthly domestic crude oil production will reach 11.3 million b/d by the end of 2021 and 11.9 million b/d by the end of 2022.'
        for amount,year in [('11.3','2021'),('11.9','2022')]:
            d=discover(quote,amount=amount,target='end of '+year,variable='supply_USA',units='million b/d',pub='2021-02-17')
            self.assertEqual((d['status'],d['endpoint_month']),('eligible',year+'-12'))

    def test_year_deadline_is_documented_assumption(self):
        d=discover('Global oil demand will reach 106 mb/d by 2023.',target='by 2023')
        self.assertEqual((d['endpoint_month'],d['date_assumption']),('2023-12','year_only_deadline_assumed_december'))

    def test_decade_endpoint_requires_explicit_year(self):
        d=discover('Global oil demand is forecast to increase by 2.5 mb/d between 2024 and 2030, reaching a plateau of around 105.5 mb/d by the end of the decade.',amount='2.5',target='2024 to 2030',pub='2025-06-17')
        self.assertEqual((d['status'],d['endpoint_month'],d['endpoint_value']),('eligible','2030-12',105.5))

    def test_full_build_change_endpoint_fixed_without_future_observations(self):
        import build_monthly_projections as builder
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);months=pd.period_range('2020-01','2020-08',freq='M').astype(str)
            pd.DataFrame(dict(month=months,supply_USA=[10.]*8,wti_price=[70.]*8)).to_csv(root/'monthly_model_matrix.csv',index=False)
            # Deliberately different future realized values must never enter January's path.
            pd.DataFrame(dict(month=months,global_liquids_consumption_raw=[100.,102.,104.,105.,105.,105.,170.,170.])).to_csv(root/'all_source_context_and_features.csv',index=False)
            packet=dict(packet_id='synthetic',publication_date='2020-01-15',source_url='https://example.test',
                        packet=dict(signal_variable='outlook_demand_global_oil',quantity_kind='level',direction='increase',
                                    quantity=dict(number_text='6',units_text='mb/d'),period_basis='end_period',target_period_text='July 2020',
                                    evidence=[dict(quote='Global oil demand will increase by 6 mb/d by July 2020.')]))
            (root/'packets.jsonl').write_text(json.dumps(packet)+'\n',encoding='utf-8')
            (root/'mapping.json').write_text('{}',encoding='utf-8')
            with patch.object(builder,'PACKETS',root/'packets.jsonl'),patch.object(builder,'MAPPING',root/'mapping.json'):
                builder.build(root,root/'out',linear_endpoints=True)
            a=pd.read_csv(root/'out/three_month_packet_adjusted.csv').set_index('asof_month')
            self.assertEqual(a.at['2020-01','demand_global_oil__h1'],101.)
            self.assertEqual(a.at['2020-01','demand_global_oil__h2'],102.)
            self.assertAlmostEqual(a.at['2020-02','demand_global_oil__h1'],102.8)
            self.assertEqual(a.at['2020-06','demand_global_oil__h1'],106.)
            self.assertEqual(a.at['2020-06','demand_global_oil__h2'],106.)
            self.assertEqual(a.at['2020-07','demand_global_oil__h0'],170.)
            self.assertEqual(a.at['2020-07','demand_global_oil__h1'],170.)


if __name__=='__main__':unittest.main()
