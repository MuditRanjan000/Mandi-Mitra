from typing import List, Dict, Optional, Tuple
import datetime

from core.models import (
    PriceObservation, FarmerContext, ApplicationAssumptions, 
    NetValueResult, TrendSignalResult, EvidenceMandiDetail, 
    EvidenceContract, HarvestUrgency, DataStatus, NoActionReason
)

class EvidenceBuilder:
    def __init__(self, context: FarmerContext, assumptions: ApplicationAssumptions):
        self.context = context
        self.assumptions = assumptions
        
    def _compute_harvest_urgency(self) -> HarvestUrgency:
        age = self.context.harvest_age_days
        if age < 0:
            return HarvestUrgency.UNKNOWN
            
        cfg = self.assumptions.harvest_urgency
        if age >= cfg.high_threshold_days:
            return HarvestUrgency.HIGH
        elif age >= cfg.low_threshold_days:
            return HarvestUrgency.MEDIUM
        else:
            return HarvestUrgency.LOW
            
    def build(
        self,
        observations: List[PriceObservation],
        net_values: Dict[str, NetValueResult],
        trends: Dict[str, TrendSignalResult],
        run_date: datetime.date
    ) -> EvidenceContract:
        
        candidate_mandis = []
        excluded_mandis = {}
        
        urgency = self._compute_harvest_urgency()
        
        # Group observations by mandi
        for obs in observations:
            market_key = obs.market_key
            
            if obs.data_status != DataStatus.OK and obs.data_status != DataStatus.STALE:
                excluded_mandis[market_key] = "INVALID_EVIDENCE"
                continue
                
            nv = net_values.get(market_key)
            if not nv:
                excluded_mandis[market_key] = "CALCULATION_UNAVAILABLE"
                continue
                
            trend = trends.get(market_key)
            if not trend:
                # If there's no trend dictionary entry at all, it's missing input.
                # If it's INSUFFICIENT_HISTORY, it's captured in the trend itself.
                excluded_mandis[market_key] = "TREND_UNAVAILABLE"
                continue
                
            detail = EvidenceMandiDetail(
                market_key=market_key,
                modal_price=obs.modal_price_per_quintal,
                source=obs.source,
                price_date=obs.price_date,
                fetched_at=obs.fetched_at,
                data_status=obs.data_status,
                age_days=obs.age_days,
                
                distance_km=nv.distance_km,
                transport_cost_estimate=nv.transport_cost_estimate,
                spoilage_discount_estimate=nv.spoilage_discount,
                assumption_version=self.assumptions.version,
                
                net_price_estimate=nv.net_price_estimate,
                trend=trend
            )
            candidate_mandis.append(detail)
            
        best_candidate = None
        benchmark = None
        best_advantage = None
        
        if candidate_mandis:
            # Best candidate is the one with highest net price estimate
            best_candidate = max(candidate_mandis, key=lambda m: m.net_price_estimate)
            
            # Benchmark is the NEAREST valid candidate mandi (lowest distance_km)
            benchmark = min(candidate_mandis, key=lambda m: m.distance_km)
            
            if best_candidate and benchmark:
                best_advantage = round(best_candidate.net_price_estimate - benchmark.net_price_estimate, 2)
                
        return EvidenceContract(
            farmer_id=self.context.farmer_id,
            crop=self.context.crop,
            run_date=run_date,
            harvest_urgency=urgency,
            candidate_mandis=candidate_mandis,
            best_candidate_mandi=best_candidate,
            nearby_benchmark=benchmark,
            best_net_value_advantage=best_advantage,
            excluded_mandis=excluded_mandis
        )
