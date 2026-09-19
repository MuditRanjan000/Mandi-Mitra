import json
import os
from datetime import datetime
from core.models import PriceObservation, FarmerContext, ApplicationAssumptions, TransportAssumptions, SpoilageAssumptions, FreshnessAssumptions, HarvestUrgencyAssumptions
from core.net_value import calculate_net_value

# Load assumptions globally for container reuse
ASSUMPTIONS_PATH = os.path.join(os.path.dirname(__file__), '..', '..', 'core', 'assumptions.json')
with open(ASSUMPTIONS_PATH, 'r') as f:
    raw = json.load(f)

transport = TransportAssumptions(rate_per_km=raw['transport']['rate_per_km'], basis=raw['transport']['basis'])
spoilage_by_crop = {
    c: SpoilageAssumptions(discount_per_day=d['discount_per_day'], basis=d['basis'])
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
    """
    AWS Lambda adapter for NetValueCalculator.
    Parses JSON inputs, calls canonical domain logic, and returns structured dict.
    """
    try:
        observations_data = event['market_data']['observations']
        farmer_data = event['farmer']
        
        ctx = FarmerContext(
            farmer_id=farmer_data['farmer_id'],
            crop=farmer_data['crop'],
            distance_km=float(farmer_data['distance_km']),
            harvest_age_days=float(farmer_data['harvest_age_days'])
        )
        
        # Group by market_key and find latest observation
        latest_prices = {}
        for price_data in observations_data:
            market_key = price_data['market_key']
            price_date = datetime.strptime(price_data['price_date'], "%Y-%m-%d").date()
            
            if market_key not in latest_prices or price_date > latest_prices[market_key]['price_date']:
                latest_prices[market_key] = {
                    'data': price_data,
                    'price_date': price_date
                }
                
        net_values = {}
        for market_key, latest in latest_prices.items():
            p_data = latest['data']
            price = PriceObservation(
                market_key=p_data['market_key'],
                crop=p_data['commodity'],
                price_date=latest['price_date'],
                modal_price_per_quintal=float(p_data['modal_price'])
            )
            
            result = calculate_net_value(price, ctx, assumptions)
            net_values[market_key] = {
                'market_key': result.market_key,
                'modal_price_per_quintal': result.modal_price_per_quintal,
                'distance_km': result.distance_km,
                'transport_cost_estimate': result.transport_cost_estimate,
                'transport_cost_basis': result.transport_cost_basis,
                'spoilage_discount': result.spoilage_discount,
                'spoilage_basis': result.spoilage_basis,
                'net_price_estimate': result.net_price_estimate
            }
        
        return {
            'statusCode': 200,
            'net_values': net_values
        }
    except Exception as e:
        return {
            'statusCode': 400,
            'error': str(e)
        }
