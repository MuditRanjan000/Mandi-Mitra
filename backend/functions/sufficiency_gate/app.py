import json
import os
import datetime
from core.models import (
    ApplicationAssumptions, TransportAssumptions, SpoilageAssumptions, 
    FreshnessAssumptions, HarvestUrgencyAssumptions, 
    EvidenceContract, EvidenceMandiDetail, HarvestUrgency,
    TrendSignalResult, DataStatus
)
from core.sufficiency_gate import SufficiencyGate

# Load assumptions globally for container reuse
ASSUMPTIONS_PATH = os.path.join(os.path.dirname(__file__), '..', '..', 'core', 'assumptions.json')
with open(ASSUMPTIONS_PATH, 'r') as f:
    raw = json.load(f)

transport = TransportAssumptions(**raw['transport'])
spoilage_by_crop = {
    c: SpoilageAssumptions(**d)
    for c, d in raw['spoilage_by_crop'].items()
}
freshness = FreshnessAssumptions(**raw['freshness'])
harvest_urgency = HarvestUrgencyAssumptions(**raw['harvest_urgency'])
assumptions = ApplicationAssumptions(
    version=raw['version'], 
    transport=transport, 
    spoilage_by_crop=spoilage_by_crop,
    freshness=freshness,
    harvest_urgency=harvest_urgency
)

def lambda_handler(event, context):
    try:
        raw_evidence = event.get('evidence', {})
        
        # Reconstruct EvidenceContract
        details = []
        for d in raw_evidence.get('candidate_mandis', []):
            details.append(EvidenceMandiDetail(
                market_key=d['market_key'],
                modal_price=d['modal_price'],
                source=d['source'],
                price_date=datetime.datetime.fromisoformat(d['price_date']).date() if isinstance(d['price_date'], str) else d['price_date'],
                fetched_at=datetime.datetime.fromisoformat(d['fetched_at']) if d.get('fetched_at') else None,
                data_status=DataStatus(d['data_status']),
                age_days=d['age_days'],
                distance_km=d['distance_km'],
                transport_cost_estimate=d['transport_cost_estimate'],
                spoilage_discount_estimate=d['spoilage_discount_estimate'],
                assumption_version=d.get('assumption_version', ''),
                net_price_estimate=d['net_price_estimate'],
                trend=TrendSignalResult(d['trend']) if d.get('trend') else None
            ))
            
        def parse_mandi(d):
            if not d: return None
            return EvidenceMandiDetail(
                market_key=d['market_key'],
                modal_price=d['modal_price'],
                source=d['source'],
                price_date=datetime.datetime.fromisoformat(d['price_date']).date() if isinstance(d['price_date'], str) else d['price_date'],
                fetched_at=datetime.datetime.fromisoformat(d['fetched_at']) if d.get('fetched_at') else None,
                data_status=DataStatus(d['data_status']),
                age_days=d['age_days'],
                distance_km=d['distance_km'],
                transport_cost_estimate=d['transport_cost_estimate'],
                spoilage_discount_estimate=d['spoilage_discount_estimate'],
                assumption_version=d.get('assumption_version', ''),
                net_price_estimate=d['net_price_estimate'],
                trend=TrendSignalResult(d['trend']) if d.get('trend') else None
            )
            
        evidence = EvidenceContract(
            farmer_id=raw_evidence['farmer_id'],
            crop=raw_evidence['crop'],
            run_date=datetime.datetime.fromisoformat(raw_evidence['run_date']).date() if isinstance(raw_evidence['run_date'], str) else raw_evidence['run_date'],
            harvest_urgency=HarvestUrgency(raw_evidence['harvest_urgency']),
            candidate_mandis=details,
            best_candidate_mandi=parse_mandi(raw_evidence.get('best_candidate_mandi')),
            nearby_benchmark=parse_mandi(raw_evidence.get('nearby_benchmark')),
            best_net_value_advantage=raw_evidence.get('best_net_value_advantage'),
            excluded_mandis=raw_evidence.get('excluded_mandis', {})
        )
        
        # Evaluate Sufficiency
        gate = SufficiencyGate(assumptions)
        gate_result = gate.evaluate(evidence)
        
        import dataclasses
        class EnumEncoder(json.JSONEncoder):
            def default(self, obj):
                from enum import Enum
                if isinstance(obj, Enum):
                    return obj.value
                return super().default(obj)
                
        gate_result_dict = dataclasses.asdict(gate_result)
        gate_result_serialized = json.loads(json.dumps(gate_result_dict, cls=EnumEncoder))
        
        return {
            'statusCode': 200,
            'gate_result': gate_result_serialized,
            'is_sufficient': gate_result_serialized['sufficient']
        }
        
    except Exception as e:
        return {
            'statusCode': 400,
            'error': str(e)
        }
