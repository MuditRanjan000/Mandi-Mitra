import os
import json
import urllib.request
import urllib.parse
from urllib.error import URLError, HTTPError
import datetime
from typing import List, Optional

from core.models import PriceObservation, MarketDataQuery, DataStatus

class AgmarknetClient:
    """
    Canonical client for Agmarknet (data.gov.in) Market Data.
    Handles HTTP requests, normalization, provenance, and deduplication.
    """
    BASE_URL = "https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070"
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.environ.get("AGMARKNET_API_KEY")
        if not self.api_key:
            raise ValueError("AGMARKNET_API_KEY not found in environment or arguments.")

    def fetch_prices(self, query: MarketDataQuery, limit: int = 100) -> List[PriceObservation]:
        """Fetches and normalizes market data."""
        params = {
            "api-key": self.api_key,
            "format": "json",
            "limit": limit
        }
        
        # Add filters
        if query.state:
            params["filters[state]"] = query.state
        if query.district:
            params["filters[district]"] = query.district
        if query.commodity:
            params["filters[commodity]"] = query.commodity
        if query.market:
            params["filters[market]"] = query.market
            
        encoded_params = urllib.parse.urlencode(params)
        url = f"{self.BASE_URL}?{encoded_params}"
        
        req = urllib.request.Request(url, headers={'User-Agent': 'MandiMitra/1.0'})
        
        try:
            with urllib.request.urlopen(req, timeout=10) as response:
                if response.status != 200:
                    raise RuntimeError(f"API returned HTTP {response.status}")
                raw_data = response.read().decode('utf-8')
                data = json.loads(raw_data)
        except HTTPError as e:
            raise RuntimeError(f"HTTP Error {e.code}: {e.reason}") from e
        except URLError as e:
            raise RuntimeError(f"URL Error: {e.reason}") from e
        except json.JSONDecodeError as e:
            raise RuntimeError(f"Failed to parse JSON response: {e}") from e
            
        if not isinstance(data, dict):
            raise RuntimeError("Unexpected response structure: root is not a dictionary.")
            
        if data.get("status") == "error":
            raise RuntimeError(f"API returned error: {data.get('message', 'Unknown')}")
            
        records = data.get("records", [])
        return self._normalize(records)
        
    def _normalize(self, records: List[dict]) -> List[PriceObservation]:
        """Normalizes and deduplicates raw API records."""
        observations = []
        seen_keys = set()
        
        now = datetime.datetime.now(datetime.timezone.utc)
        current_date = now.date()
        
        for r in records:
            # 1. Required field validation
            required_fields = ['state', 'market', 'commodity', 'arrival_date', 'modal_price']
            if any(r.get(f) is None for f in required_fields):
                continue
                
            # 2. Date parsing
            try:
                # Expected format DD/MM/YYYY
                day, month, year = map(int, r['arrival_date'].split('/'))
                price_date = datetime.date(year, month, day)
            except (ValueError, AttributeError):
                continue
                
            # 3. Numeric validation
            try:
                # Modal price is strictly required for Mandi Mitra's calculations
                modal_price = float(r['modal_price'])
                if modal_price <= 0:
                    continue  # Invalid modal price
            except (ValueError, TypeError):
                continue
                    
            # Min and max are optional, but if present, must be valid
            min_price = r.get('min_price')
            if min_price is not None and min_price != "":
                try:
                    min_price = float(min_price)
                    if min_price < 0:
                        min_price = None # Explicitly drop invalid min price instead of dropping the whole record
                except (ValueError, TypeError):
                    min_price = None
            else:
                min_price = None
                
            max_price = r.get('max_price')
            if max_price is not None and max_price != "":
                try:
                    max_price = float(max_price)
                    if max_price < 0:
                        max_price = None
                except (ValueError, TypeError):
                    max_price = None
            else:
                max_price = None
                
            # 4. Deduplication
            # Key: market + commodity + variety + date
            variety = r.get('variety', '')
            dedup_key = (r['market'], r['commodity'], variety, price_date)
            if dedup_key in seen_keys:
                continue
            seen_keys.add(dedup_key)
            
            # 5. Freshness
            age_days = (current_date - price_date).days
            data_status = DataStatus.OK if age_days <= 2 else DataStatus.STALE
            
            # Canonical market key
            market_key = f"{r['state']}_{r.get('district', '')}_{r['market']}".upper().replace(" ", "_")
            
            obs = PriceObservation(
                market_key=market_key,
                crop=r['commodity'],
                price_date=price_date,
                modal_price_per_quintal=modal_price,
                state=r['state'],
                district=r.get('district', ''),
                market=r['market'],
                variety=variety,
                grade=r.get('grade', ''),
                min_price_per_quintal=min_price,
                max_price_per_quintal=max_price,
                source="data.gov.in/agmarknet",
                fetched_at=now,
                age_days=age_days,
                data_status=data_status
            )
            observations.append(obs)
            
        return observations
