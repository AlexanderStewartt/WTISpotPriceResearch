import unittest
import pandas as pd
from best_effort_packets import resolve,reference_value,project


def packet(q,n='1.1',u='mb/d',v='outlook_demand_global_oil',kind='level',notes='',target='2024'):
    return dict(packet_id='test',publication_date='2024-01-15',source_url='https://www.eia.gov/test',packet=dict(
        signal_variable=v,quantity_kind=kind,direction='increase',quantity=dict(number_text=n,units_text=u),
        target_period_text=target,period_basis='annual_average',mapping_notes=notes,evidence=[dict(quote=q)]))


class BestEffortTests(unittest.TestCase):
    def test_growth_not_total(self):
        a=resolve(packet('Global oil demand is expected to increase by 1.1 mb/d in 2024.'))
        self.assertEqual((a['variable'],a['kind'],a['amount']),('demand_global_oil','change',1.1))

    def test_exact_level(self):
        a=resolve(packet('World oil demand will average 103 mb/d in 2024.','103'))
        self.assertEqual((a['variable'],a['kind']),('demand_global_oil','level'))

    def test_missing_number_recovered_only_if_unique_supported_forecast(self):
        a=resolve(packet('World oil demand will average 103 mb/d in 2024.','not_stated'))
        self.assertEqual((a['amount'],a['kind']),(103.,'level'))

    def test_domestic_shorthand(self):
        a=resolve(packet('EIA forecasts domestic crude oil production to average 13.2 million b/d in 2024.','13.2','million b/d','outlook_supply_USA'))
        self.assertEqual((a['scope'],a['variable']),('USA','supply_USA'))

    def test_oecd_is_separate(self):
        a=resolve(packet('OECD oil demand will grow by 285 kb/d in 2024.','285','kb/d'))
        self.assertEqual(a['scope'],'oecd');self.assertIsNone(a['variable'])

    def test_region_not_country_total(self):
        a=resolve(packet('US crude production in the Permian Basin is expected to rise to 2.4 mb/d in 2024.','2.4',v='outlook_supply_USA'))
        self.assertEqual(a['scope'],'permian');self.assertIsNone(a['variable'])

    def test_iran_not_iraq(self):
        a=resolve(packet('Iran will raise crude production by 600 kb/d in 2024.','600','kb/d','outlook_supply_IRQ'))
        self.assertEqual(a['scope'],'IRN');self.assertIsNone(a['variable'])

    def test_capacity_not_production(self):
        a=resolve(packet('Saudi crude oil production capacity will reach 12 mb/d in 2024.','12',v='outlook_supply_SAU'))
        self.assertEqual(a['measure'],'production_capacity');self.assertIsNone(a['variable'])

    def test_refinery_demand_not_global_demand(self):
        a=resolve(packet('Global refinery crude demand will rise to 76.4 mb/d in 2024.','76.4'))
        self.assertEqual(a['measure'],'refinery_crude_inputs');self.assertIsNone(a['variable'])

    def test_gasoline_stocks_get_matching_series(self):
        a=resolve(packet('EIA forecasts US gasoline inventories to total 232 million barrels in 2024.','232','million barrels','outlook_stocks_us_commercial'))
        self.assertEqual(a['variable'],'stocks_us_gasoline')

    def test_opec_call_is_not_spare_capacity(self):
        a=resolve(packet('The forecast call on OPEC crude will reach 32.4 mb/d in 2024.','32.4',v='outlook_opec_spare_capacity_mbd'))
        self.assertEqual(a['measure'],'call_on_opec_crude');self.assertIsNone(a['variable'])

    def test_policy_extension_not_another_production_drop(self):
        a=resolve(packet('Saudi Arabia will extend its voluntary production cut of 1 mb/d until December 2024.','1',v='outlook_supply_SAU'))
        self.assertEqual(a['kind'],'policy');self.assertIsNone(a['variable'])

    def test_revision_not_observed_delta(self):
        a=resolve(packet('Global oil demand growth forecast was revised down by 0.1 mb/d in 2024.','0.1'))
        self.assertEqual(a['kind'],'revision');self.assertIsNone(a['variable'])

    def test_growth_slowing_still_positive(self):
        a=resolve(packet('Global oil demand growth will slow to 1.2 mb/d in 2024.','1.2'))
        self.assertEqual((a['kind'],a['direction']),('change',1))

    def test_increase_to_average_is_level(self):
        a=resolve(packet('US crude production will increase to an average of 13.2 mb/d in 2024.','13.2',v='outlook_supply_USA'))
        self.assertEqual(a['kind'],'level')

    def test_percent_change_not_volume(self):
        a=resolve(packet('Global oil demand is expected to expand at 2% in 2024.','2','%'))
        self.assertEqual((a['kind'],a['mode']),('change','relative_percent'))

    def test_causal_product_does_not_change_target(self):
        a=resolve(packet('Global oil demand will increase by 1.1 mb/d in 2024, driven by gasoline consumption.'))
        self.assertEqual(a['measure'],'oil_demand')

    def test_growth_share_is_not_growth_rate(self):
        a=resolve(packet('Supply from producers outside the alliance is expected to rise by 1.7 mb/d in 2024 with the US accounting for 60% of the growth.','60','%',v='outlook_supply_USA',kind='change'))
        self.assertEqual(a['measure'],'growth_share');self.assertIsNone(a['variable'])
        self.assertEqual(a['kind'],'level');self.assertEqual(a['unit'],'percent')

    def test_non_alliance_supply_not_us_supply(self):
        a=resolve(packet('Supply from producers outside the alliance is expected to rise by 1.7 mb/d in 2024 with the US accounting for 60% of the growth.','1.7',v='outlook_supply_USA',kind='change'))
        self.assertEqual(a['scope'],'non_opec_plus');self.assertIsNone(a['variable'])

    def test_year_ago_comparison(self):
        p=packet('For 2Q24, global oil demand is expected to be 23.1 mb/d below year-ago levels.','23.1',kind='change',target='2Q24')
        p['packet']['period_basis']='quarterly_average';p['packet']['direction']='decrease'
        a=resolve(p);self.assertEqual(a['baseline_rule'],'previous_year_same_period')

    def test_future_realized_values_not_used_for_approximate_baseline(self):
        idx=pd.period_range('2023-01','2024-12',freq='M')
        obs=pd.DataFrame({'demand_global_oil':[100.]*12+[102.]+[999.]*11},index=idx)
        e=dict(variable='demand_global_oil',baseline_rule='year:2024',pub='2024-01',start='2025-01',end='2025-12')
        value,note=reference_value(e,pd.Period('2024-01','M'),pd.Period('2025-01','M'),obs,obs.ffill())
        self.assertEqual(value,102.);self.assertIn('estimated_missing_months=11/12',note)

    def test_one_off_change_does_not_compound(self):
        idx=pd.period_range('2024-01','2024-04',freq='M');obs=pd.DataFrame({'demand_global_oil':[100.,101.,102.,103.]},index=idx)
        e=dict(variable='demand_global_oil',kind='change',amount=1.,mode='absolute',direction=1,
               baseline_rule='publication_baseline_for_one_off_change',pub='2024-01',start='2024-02',end='2024-04',endpoint_month=None)
        self.assertEqual(project(e,idx[0],idx[1],obs,obs.ffill())[0],101.)
        self.assertEqual(project(e,idx[1],idx[2],obs,obs.ffill())[0],101.)


if __name__=='__main__':unittest.main()
