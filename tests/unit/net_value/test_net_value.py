import unittest
import datetime
from core.models import PriceObservation, FarmerContext, ApplicationAssumptions, TransportAssumptions, SpoilageAssumptions, FreshnessAssumptions, HarvestUrgencyAssumptions
from core.net_value import calculate_net_value

class TestNetValueCalculator(unittest.TestCase):
    def setUp(self):
        self.assumptions = ApplicationAssumptions(
            version="1.0-test",
            transport=TransportAssumptions(rate_per_km=5.0, basis="test_transport"),
            spoilage_by_crop={
                "tomato": SpoilageAssumptions(discount_per_day=15.0, basis="test_tomato_decay")
            },
            freshness=FreshnessAssumptions(max_age_days_allowed=2, basis="freshness_test"),
            harvest_urgency=HarvestUrgencyAssumptions(high_threshold_days=5, low_threshold_days=2, basis="urgency_test")
        )
        self.base_price = PriceObservation(
            market_key="mandi_1",
            crop="tomato",
            price_date=datetime.date(2026, 9, 18),
            modal_price_per_quintal=2000.0
        )
        self.base_context = FarmerContext(
            farmer_id="f1",
            crop="tomato",
            distance_km=10.0,
            harvest_age_days=2.0
        )

    def test_short_distance(self):
        result = calculate_net_value(self.base_price, self.base_context, self.assumptions)
        
        # 10 km * 5.0 = 50.0 transport
        # 2 days * 15.0 = 30.0 spoilage
        # 2000 - 50 - 30 = 1920
        self.assertEqual(result.transport_cost_estimate, 50.0)
        self.assertEqual(result.spoilage_discount, 30.0)
        self.assertEqual(result.net_price_estimate, 1920.0)
        self.assertEqual(result.spoilage_basis, "test_tomato_decay")

    def test_zero_transport_distance(self):
        ctx = FarmerContext(farmer_id="f1", crop="tomato", distance_km=0.0, harvest_age_days=2.0)
        result = calculate_net_value(self.base_price, ctx, self.assumptions)
        self.assertEqual(result.transport_cost_estimate, 0.0)
        self.assertEqual(result.net_price_estimate, 1970.0)

    def test_long_distance(self):
        ctx = FarmerContext(farmer_id="f1", crop="tomato", distance_km=200.0, harvest_age_days=2.0)
        result = calculate_net_value(self.base_price, ctx, self.assumptions)
        self.assertEqual(result.transport_cost_estimate, 1000.0)
        self.assertEqual(result.net_price_estimate, 970.0)

    def test_missing_crop_assumption(self):
        ctx = FarmerContext(farmer_id="f1", crop="wheat", distance_km=10.0, harvest_age_days=5.0)
        price = PriceObservation(market_key="m1", crop="wheat", price_date=datetime.date(2026, 9, 18), modal_price_per_quintal=2500.0)
        result = calculate_net_value(price, ctx, self.assumptions)
        self.assertEqual(result.spoilage_discount, 0.0)
        self.assertEqual(result.spoilage_basis, "no_spoilage_assumption_for_crop")
        self.assertEqual(result.net_price_estimate, 2450.0)

    def test_invalid_negative_price(self):
        price = PriceObservation(market_key="m1", crop="tomato", price_date=datetime.date(2026, 9, 18), modal_price_per_quintal=-100.0)
        with self.assertRaises(ValueError):
            calculate_net_value(price, self.base_context, self.assumptions)

    def test_invalid_distance(self):
        ctx = FarmerContext(farmer_id="f1", crop="tomato", distance_km=-5.0, harvest_age_days=2.0)
        with self.assertRaises(ValueError):
            calculate_net_value(self.base_price, ctx, self.assumptions)
            
    def test_invalid_harvest_age(self):
        ctx = FarmerContext(farmer_id="f1", crop="tomato", distance_km=10.0, harvest_age_days=-1.0)
        with self.assertRaises(ValueError):
            calculate_net_value(self.base_price, ctx, self.assumptions)

if __name__ == '__main__':
    unittest.main()
