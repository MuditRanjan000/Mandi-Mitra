import json
import os
import datetime
from core.models import (
    PriceObservation, FarmerContext, ApplicationAssumptions, 
    TransportAssumptions, SpoilageAssumptions, FreshnessAssumptions, 
    HarvestUrgencyAssumptions, NetValueResult, TrendSignalResult
)
from core.evidence import EvidenceBuilder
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
        # Event should contain the aggregated results from previous states
        raw_context = event.get('farmer_context')
        raw_observations = event.get('price_observations', [])
        raw_net_values = event.get('net_values', {})
        raw_trends = event.get('trends', {})
        run_date_str = event.get('run_date', datetime.date.today().isoformat())
        
        run_date = datetime.datetime.strptime(run_date_str[:10], "%Y-%m-%d").date()
        
        ctx = FarmerContext(
            farmer_id=raw_context['farmer_id'],
            crop=raw_context['crop'],
            distance_km=float(raw_context['distance_km']),
            harvest_age_days=float(raw_context['harvest_age_days'])
        )
        
        # Group observations by market_key and find latest observation
        latest_obs_map = {}
        for o in raw_observations:
            market_key = o['market_key']
            price_date = datetime.datetime.strptime(o['price_date'], "%Y-%m-%d").date()
            if market_key not in latest_obs_map or price_date > latest_obs_map[market_key]['date']:
                latest_obs_map[market_key] = {'data': o, 'date': price_date}
                
        observations = []
        for latest in latest_obs_map.values():
            o = latest['data']
            obs = PriceObservation(
                market_key=o['market_key'],
                crop=o.get('crop', o.get('commodity', '')),
                price_date=datetime.datetime.strptime(o['price_date'], "%Y-%m-%d").date(),
                modal_price_per_quintal=float(o.get('modal_price_per_quintal', o.get('modal_price', 0))),
                state=o.get('state', ''),
                district=o.get('district', ''),
                market=o.get('market', ''),
                variety=o.get('variety', ''),
                grade=o.get('grade', ''),
                min_price_per_quintal=float(o['min_price_per_quintal']) if o.get('min_price_per_quintal') else None,
                max_price_per_quintal=float(o['max_price_per_quintal']) if o.get('max_price_per_quintal') else None,
                source=o.get('source', 'Agmarknet'),
                fetched_at=datetime.datetime.fromisoformat(o['fetched_at']) if o.get('fetched_at') else None,
                age_days=int(o['age_days']) if o.get('age_days') is not None else None,
                data_status=o.get('data_status', 'OK')
            )
            from core.models import DataStatus
            obs.data_status = DataStatus(obs.data_status) if isinstance(obs.data_status, str) else obs.data_status
            observations.append(obs)
            
        net_values = {}
        for market_key, nv in raw_net_values.items():
            net_values[market_key] = NetValueResult(**nv)
            
        trends = {}
        for market_key, t in raw_trends.items():
            trends[market_key] = TrendSignalResult(t)
            
        # Build Evidence
        builder = EvidenceBuilder(ctx, assumptions)
        evidence = builder.build(observations, net_values, trends, run_date)
        
        # Serialize result
        import dataclasses
        
        class EnumEncoder(json.JSONEncoder):
            def default(self, obj):
                from enum import Enum
                if isinstance(obj, Enum):
                    return obj.value
                if isinstance(obj, (datetime.date, datetime.datetime)):
                    return obj.isoformat()
                return super().default(obj)
                
        evidence_dict = dataclasses.asdict(evidence)
        evidence_serialized = json.loads(json.dumps(evidence_dict, cls=EnumEncoder))
        
        return {
            'statusCode': 200,
            'evidence': evidence_serialized
        }
        
    except Exception as e:
        return {
            'statusCode': 400,
            'error': str(e)
        }
