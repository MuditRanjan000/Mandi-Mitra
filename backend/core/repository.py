import os
import boto3
import datetime
from decimal import Decimal
from typing import List, Optional
from core.models import PriceObservation, DataStatus

class MarketPriceRepository:
    """
    Repository for persisting and retrieving market prices from MandiPriceCache DynamoDB table.
    """
    def __init__(self, table_name: Optional[str] = None):
        self.table_name = table_name or os.environ.get("MANDI_PRICE_CACHE_TABLE", "MandiPriceCache")
        self.dynamodb = boto3.resource('dynamodb')
        self.table = self.dynamodb.Table(self.table_name)
        
    def _to_decimal(self, value):
        if value is None:
            return None
        if isinstance(value, float):
            return Decimal(str(value))
        return value

    def save_observations(self, observations: List[PriceObservation]):
        """Persist current observations to the cache."""
        if not observations:
            return
            
        with self.table.batch_writer() as batch:
            for obs in observations:
                item = {
                    "market_key#crop": f"{obs.market_key}#{obs.crop}",
                    "price_date": obs.price_date.isoformat(),
                    "market_key": obs.market_key,
                    "crop": obs.crop,
                    "modal_price_per_quintal": self._to_decimal(obs.modal_price_per_quintal),
                    "state": obs.state,
                    "district": obs.district,
                    "market": obs.market,
                    "variety": obs.variety,
                    "grade": obs.grade,
                    "source": obs.source,
                    "fetched_at": obs.fetched_at.isoformat() if obs.fetched_at else None,
                    "data_status": obs.data_status.value
                }
                
                if obs.min_price_per_quintal is not None:
                    item["min_price_per_quintal"] = self._to_decimal(obs.min_price_per_quintal)
                if obs.max_price_per_quintal is not None:
                    item["max_price_per_quintal"] = self._to_decimal(obs.max_price_per_quintal)
                    
                batch.put_item(Item=item)

    def get_historical_window(self, market_key: str, crop: str, start_date: datetime.date, end_date: datetime.date) -> List[PriceObservation]:
        """Retrieve observations for a given market/crop over a date range."""
        from boto3.dynamodb.conditions import Key
        
        response = self.table.query(
            KeyConditionExpression=Key('market_key#crop').eq(f"{market_key}#{crop}") & 
                                   Key('price_date').between(start_date.isoformat(), end_date.isoformat())
        )
        
        items = response.get('Items', [])
        observations = []
        
        now = datetime.datetime.now(datetime.timezone.utc)
        current_date = now.date()
        
        for item in items:
            price_date = datetime.date.fromisoformat(item['price_date'])
            age_days = (current_date - price_date).days
            
            # Recalculate status based on current age, though it was cached
            data_status = DataStatus.OK if age_days <= 2 else DataStatus.STALE
            
            obs = PriceObservation(
                market_key=item['market_key'],
                crop=item['crop'],
                price_date=price_date,
                modal_price_per_quintal=float(item['modal_price_per_quintal']),
                state=item.get('state', ''),
                district=item.get('district', ''),
                market=item.get('market', ''),
                variety=item.get('variety', ''),
                grade=item.get('grade', ''),
                min_price_per_quintal=float(item['min_price_per_quintal']) if 'min_price_per_quintal' in item else None,
                max_price_per_quintal=float(item['max_price_per_quintal']) if 'max_price_per_quintal' in item else None,
                source=item.get('source', 'Agmarknet'),
                fetched_at=datetime.datetime.fromisoformat(item['fetched_at']) if item.get('fetched_at') else None,
                age_days=age_days,
                data_status=data_status
            )
            observations.append(obs)
            
        return observations
