import json
import datetime
from core.models import PriceObservation
from core.trend_signal import calculate_trend

def lambda_handler(event, context):
    """
    AWS Lambda adapter for TrendSignalTool.
    Parses JSON inputs, calls canonical domain logic, and returns structured string.
    """
    try:
        observations_data = event['market_data']['observations']
        
        # Group by market_key
        grouped_prices = {}
        for p in observations_data:
            market_key = p['market_key']
            if market_key not in grouped_prices:
                grouped_prices[market_key] = []
                
            grouped_prices[market_key].append(
                PriceObservation(
                    market_key=market_key,
                    crop=p['commodity'],
                    price_date=datetime.datetime.strptime(p['price_date'], "%Y-%m-%d").date(),
                    modal_price_per_quintal=float(p['modal_price'])
                )
            )
            
        trends = {}
        for market_key, prices in grouped_prices.items():
            result = calculate_trend(prices)
            trends[market_key] = result.value
        
        return {
            'statusCode': 200,
            'trends': trends
        }
    except Exception as e:
        return {
            'statusCode': 400,
            'error': str(e)
        }
