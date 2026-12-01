import unittest
import pandas as pd
from build_monthly_projections import quantity, implied_value
from packet_quantity_semantics import audit_packet


def interpret(quote, amount='1.1', units='mb/d', kind='level', variable='demand_global_oil', target='2024'):
    base_unit = 'million barrels/day' if variable!='refinery_us_utilization' else 'percent'
    record = dict(packet_id='test', packet=dict(quantity_kind=kind, direction='decrease',
                  quantity=dict(number_text=amount,units_text=units), evidence=[dict(quote=quote)],
                  period_basis='annual_average',target_period_text=target))
    return audit_packet(record,dict(base_factor=variable,base_unit=base_unit),quantity)


class QuantityMeaningTests(unittest.TestCase):
    def test_growth_is_added_once_not_total(self):
        a=interpret('Global oil demand is set to rise by 1.1 mb/d in 2024.')
        self.assertEqual((a['status'],a['interpreted_kind'],a['interpreted_direction']),('supported','change','increase'))
        self.assertEqual(a['baseline_rule'],'previous_year_same_period')
        e=dict(kind='change',amount=1.1,direction=a['interpreted_direction'],mode='absolute',baseline=100.)
        self.assertEqual(implied_value(e,95)[0],101.1)

    def test_total_replaces(self):
        a=interpret('World oil demand is forecast to average 101.3 mb/d in 2024.','101.3',kind='change')
        self.assertEqual(a['interpreted_kind'],'level')
        self.assertEqual(implied_value(dict(kind='level',amount=101.3),95)[0],101.3)

    def test_increase_to_an_average_is_a_level(self):
        a=interpret('EIA forecasts U.S. crude oil production will continue to increase in 2020 to an average of 13.2 million bbl/d and to 13.6 million bbl/d in 2021.','13.2',units='million bbl/d',variable='supply_USA',target='2020')
        self.assertEqual(a['interpreted_kind'],'level')

    def test_crude_and_liquids_is_not_crude(self):
        a=interpret('EIA expects overall U.S. crude oil and liquids production to average 19.9 million b/d, with crude oil production alone forecast to average 12.4 million b/d.','19.9',units='million b/d',variable='supply_USA')
        self.assertEqual(a['status'],'excluded')

    def test_slowing_positive_growth_does_not_reduce_total(self):
        a=interpret('Global oil demand growth is forecast to slow to 1.2 mb/d in 2024.','1.2')
        self.assertEqual((a['interpreted_kind'],a['interpreted_direction']),('change','increase'))

    def test_positive_amount_of_decline_has_negative_sign(self):
        a=interpret('World oil demand will fall by 9.3 mb/d in 2024.','9.3')
        self.assertEqual(a['interpreted_direction'],'decrease')

    def test_fall_to_is_level(self):
        a=interpret('Global oil demand will fall to 90 mb/d in 2024.','90')
        self.assertEqual(a['interpreted_kind'],'level')

    def test_percent_growth(self):
        a=interpret('Global oil demand will grow by 2% in 2024.','2','%')
        self.assertEqual(a['interpreted_kind'],'change')
        self.assertEqual(implied_value(dict(kind='change',amount=2,direction='increase',mode='relative_percent',baseline=100),98)[0],102)

    def test_regional_demand_not_global(self):
        a=interpret('OECD demand is expected to increase by 285 kb/d in 2024.','285','kb/d',kind='change')
        self.assertEqual(a['status'],'excluded')

    def test_regional_production_not_country_total(self):
        a=interpret('US crude oil production in the Permian Basin is expected to increase to 2.4 million barrels per day in 2024.','2.4',variable='supply_USA')
        self.assertEqual(a['status'],'excluded')

    def test_supply_cut_not_balance(self):
        a=interpret('Global oil supply is set to plunge by 12 mb/d in 2024.','12',variable='global_liquids_balance_mbd')
        self.assertEqual(a['status'],'excluded')

    def test_revision_of_growth_not_total_delta(self):
        for quote in ['Global oil demand growth was revised down by 0.1 mb/d in 2024.',
                      'Global oil demand growth will decline by 0.1 mb/d in 2024.']:
            self.assertEqual(interpret(quote,'0.1')['status'],'excluded')

    def test_old_forecast_not_new_level(self):
        a=interpret('Global oil demand growth was revised from 1.2 mb/d to 1.3 mb/d in 2024.','1.2')
        self.assertEqual(a['status'],'excluded')
        b=interpret('Global oil demand growth was revised from 1.2 mb/d to 1.3 mb/d in 2024.','1.3')
        self.assertEqual((b['interpreted_kind'],b['interpreted_direction']),('change','increase'))

    def test_wrong_year(self):
        a=interpret('World oil demand growth will be 1.1 mb/d in 2023 and 1.2 mb/d in 2024.','1.1',target='2024')
        self.assertEqual(a['status'],'excluded')

    def test_utilization_units_are_not_volumes(self):
        a=interpret('US refinery utilization will rise by 500 kb/d in 2024.','500','kb/d',variable='refinery_us_utilization')
        self.assertEqual(a['status'],'excluded')


if __name__=='__main__':
    unittest.main()
