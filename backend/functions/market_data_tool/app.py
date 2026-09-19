import json
import logging
from core.agmarknet_api import AgmarknetClient
from core.models import MarketDataQuery

logger = logging.getLogger()
logger.setLevel(logging.INFO)

def lambda_handler(event, context):
    """
    AWS Lambda adapter for MarketDataTool.
    Parses incoming event, uses canonical AgmarknetClient to fetch/normalize data,
    and returns structured observations.
    """
    try:
        state = event.get('state')
        district = event.get('district')
        commodity = event.get('commodity')
        market = event.get('market')
        
        # Logging standard metadata without PII/secrets
        logger.info(f"Querying Market Data: state={state}, district={district}, commodity={commodity}, market={market}")
        
        query = MarketDataQuery(
            state=state,
            district=district,
            commodity=commodity,
            market=market
        )
        
        client = AgmarknetClient()
        current_observations = client.fetch_prices(query)
        logger.info(f"Retrieved {len(current_observations)} current observations.")
        
        from core.repository import MarketPriceRepository
        import datetime
        
        repo = MarketPriceRepository()
        repo.save_observations(current_observations)
        logger.info(f"Saved current observations to cache.")
        
        # Now fetch history for each unique market_key
        all_observations = list(current_observations)
        
        unique_market_keys = {obs.market_key for obs in current_observations}
        
        end_date = datetime.datetime.now(datetime.timezone.utc).date()
        start_date = end_date - datetime.timedelta(days=7)
        
        for market_key in unique_market_keys:
            history = repo.get_historical_window(market_key, commodity, start_date, end_date)
            # Filter out observations that we already fetched today to avoid duplicates
            current_dates = {obs.price_date for obs in current_observations if obs.market_key == market_key}
            history_filtered = [h for h in history if h.price_date not in current_dates]
            all_observations.extend(history_filtered)
            
        logger.info(f"Returning {len(all_observations)} total observations (current + history).")
        
        # Serialize the dataclasses back to dicts for Lambda response
        response_body = []
        for obs in all_observations:
            response_body.append({
                "market_key": obs.market_key,
                "state": obs.state,
                "district": obs.district,
                "market": obs.market,
                "commodity": obs.crop,
                "variety": obs.variety,
                "grade": obs.grade,
                "price_date": obs.price_date.isoformat(),
                "min_price": obs.min_price_per_quintal,
                "max_price": obs.max_price_per_quintal,
                "modal_price": obs.modal_price_per_quintal,
                "source": obs.source,
                "fetched_at": obs.fetched_at.isoformat() if obs.fetched_at else None,
                "age_days": obs.age_days,
                "data_status": obs.data_status.value
            })
            
        return {
            'statusCode': 200,
            'observations': response_body
        }
        
    except ValueError as ve:
        logger.error(f"Validation Error: {ve}")
        return {
            'statusCode': 400,
            'error': str(ve)
        }
    except Exception as e:
        logger.error(f"Internal Error: {type(e).__name__} - {e}")
        return {
            'statusCode': 500,
            'error': "Failed to fetch market data"
        }
