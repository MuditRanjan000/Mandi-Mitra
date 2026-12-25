import unittest
import datetime

from core.models import (
    PriceObservation, FarmerContext, ApplicationAssumptions, 
    TransportAssumptions, SpoilageAssumptions, FreshnessAssumptions, 
    HarvestUrgencyAssumptions, NetValueResult, TrendSignalResult,
    DataStatus, HarvestUrgency, NoActionReason
)
from core.evidence import EvidenceBuilder
from core.sufficiency_gate import SufficiencyGate

class TestEvidenceAndGate(unittest.TestCase):
    def setUp(self):
        self.assumptions = ApplicationAssumptions(
            version="1.0-test",
            transport=TransportAssumptions(rate_per_km=5.0, basis="flat"),
            spoilage_by_crop={
                "tomato": SpoilageAssumptions(discount_per_day=10.0, basis="tomato_test")
            },
            freshness=FreshnessAssumptions(max_age_days_allowed=2, basis="freshness_test"),
            harvest_urgency=HarvestUrgencyAssumptions(high_threshold_days=5, low_threshold_days=2, basis="urgency_test")
        )
        self.context = FarmerContext(
            farmer_id="farmer1",
            crop="Tomato",
            distance_km=0.0, # distances handled in net value usually
            harvest_age_days=3.0 # MEDIUM urgency
        )
        self.run_date = datetime.date(2026, 9, 18)

    def _make_obs(self, market_key, price, age_days=0, status=DataStatus.OK):
        return PriceObservation(
            market_key=market_key, crop="Tomato", price_date=self.run_date - datetime.timedelta(days=age_days),
            modal_price_per_quintal=price, age_days=age_days, data_status=status
        )

    def _make_nv(self, market_key, dist, net):
        return NetValueResult(
            market_key=market_key, modal_price_per_quintal=net+dist*5, distance_km=dist,
            transport_cost_estimate=dist*5, transport_cost_basis="flat",
            spoilage_discount=0.0, spoilage_basis="tomato_test", net_price_estimate=net
        )

    def test_harvest_urgency(self):
        builder = EvidenceBuilder(self.context, self.assumptions)
        self.assertEqual(builder._compute_harvest_urgency(), HarvestUrgency.MEDIUM)
        
        self.context.harvest_age_days = 5.0
        self.assertEqual(builder._compute_harvest_urgency(), HarvestUrgency.HIGH)
        
        self.context.harvest_age_days = 1.0
        self.assertEqual(builder._compute_harvest_urgency(), HarvestUrgency.LOW)
        
        self.context.harvest_age_days = -1.0
        self.assertEqual(builder._compute_harvest_urgency(), HarvestUrgency.UNKNOWN)

    def test_evidence_builder_success(self):
        # 3 mandis. 
        # m1: closest (benchmark), lower price
        # m2: further, best net value
        # m3: missing trend (excluded)
        obs = [
            self._make_obs("m1", 2000),
            self._make_obs("m2", 3000),
            self._make_obs("m3", 1000)
        ]
        nvs = {
            "m1": self._make_nv("m1", 10.0, 1950.0),
            "m2": self._make_nv("m2", 50.0, 2750.0),
            "m3": self._make_nv("m3", 20.0, 900.0)
        }
        trends = {
            "m1": TrendSignalResult.RISING,
            "m2": TrendSignalResult.FALLING
        } # m3 missing
        
        builder = EvidenceBuilder(self.context, self.assumptions)
        evidence = builder.build(obs, nvs, trends, self.run_date)
        
        self.assertEqual(len(evidence.candidate_mandis), 2)
        self.assertEqual(evidence.best_candidate_mandi.market_key, "m2")
        self.assertEqual(evidence.nearby_benchmark.market_key, "m1")
        self.assertEqual(evidence.best_net_value_advantage, 800.0) # 2750 - 1950
        
        self.assertIn("m3", evidence.excluded_mandis)
        self.assertEqual(evidence.excluded_mandis["m3"], "TREND_UNAVAILABLE")
        
    def test_sufficiency_gate_sufficient(self):
        obs = [self._make_obs("m1", 2000), self._make_obs("m2", 3000)]
        nvs = {"m1": self._make_nv("m1", 10, 1950), "m2": self._make_nv("m2", 50, 2750)}
        trends = {"m1": TrendSignalResult.RISING, "m2": TrendSignalResult.FALLING}
        
        evidence = EvidenceBuilder(self.context, self.assumptions).build(obs, nvs, trends, self.run_date)
        gate = SufficiencyGate(self.assumptions)
        res = gate.evaluate(evidence)
        
        self.assertTrue(res.sufficient)
        self.assertEqual(len(res.reasons), 0)
        
    def test_sufficiency_gate_insufficient_history(self):
        obs = [self._make_obs("m1", 2000), self._make_obs("m2", 3000)]
        nvs = {"m1": self._make_nv("m1", 10, 1950), "m2": self._make_nv("m2", 50, 2750)}
        trends = {"m1": TrendSignalResult.INSUFFICIENT_HISTORY, "m2": TrendSignalResult.FALLING}
        
        evidence = EvidenceBuilder(self.context, self.assumptions).build(obs, nvs, trends, self.run_date)
        gate = SufficiencyGate(self.assumptions)
        res = gate.evaluate(evidence)
        
        self.assertFalse(res.sufficient)
        self.assertIn(NoActionReason.INSUFFICIENT_HISTORY, res.reasons)

    def test_sufficiency_gate_stale_data(self):
        obs = [self._make_obs("m1", 2000, age_days=3), self._make_obs("m2", 3000)] # m1 stale
        nvs = {"m1": self._make_nv("m1", 10, 1950), "m2": self._make_nv("m2", 50, 2750)}
        trends = {"m1": TrendSignalResult.RISING, "m2": TrendSignalResult.FALLING}
        
        evidence = EvidenceBuilder(self.context, self.assumptions).build(obs, nvs, trends, self.run_date)
        gate = SufficiencyGate(self.assumptions)
        res = gate.evaluate(evidence)
        
        self.assertFalse(res.sufficient)
        self.assertIn(NoActionReason.STALE_DATA, res.reasons)

    def test_sufficiency_gate_multiple_failures(self):
        # 1 mandi -> INSUFFICIENT_MANDIS
        # Also, this one mandi is stale -> STALE_DATA
        obs = [self._make_obs("m1", 2000, age_days=3)]
        nvs = {"m1": self._make_nv("m1", 10, 1950)}
        trends = {"m1": TrendSignalResult.INSUFFICIENT_HISTORY}
        
        evidence = EvidenceBuilder(self.context, self.assumptions).build(obs, nvs, trends, self.run_date)
        gate = SufficiencyGate(self.assumptions)
        res = gate.evaluate(evidence)
        
        self.assertFalse(res.sufficient)
        self.assertIn(NoActionReason.INSUFFICIENT_MANDIS, res.reasons)
        self.assertIn(NoActionReason.INSUFFICIENT_HISTORY, res.reasons)
        self.assertIn(NoActionReason.STALE_DATA, res.reasons)
