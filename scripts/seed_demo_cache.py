import os
import sys
import boto3
import json
import datetime
import urllib.request
import urllib.parse
from decimal import Decimal

# Add backend to path to allow importing core modules
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'backend'))

from core.agmarknet_api import AgmarknetClient
from core.models import MarketDataQuery
from core.repository import MarketPriceRepository

def fetch_and_seed(api_key: str):
    """
    Fetches real data from Agmarknet API and seeds the DynamoDB cache.
    Useful for demo/hackathon environments.
    """
    if not api_key:
        print("Error: AGMARKNET_API_KEY environment variable is required.")
        sys.exit(1)
        
    print("Initializing clients...")
    client = AgmarknetClient(api_key=api_key)
    repo = MarketPriceRepository()
    
    # We will fetch a broad set of observations. 
    # Since this is a demo, let's fetch the latest 500 records.
    print("Fetching up to 500 recent records from Agmarknet...")
    try:
        # A broad query without filters gets recent records across markets
        query = MarketDataQuery()
        observations = client.fetch_prices(query, limit=500)
        
        if not observations:
            print("No observations found to seed.")
            return
            
        print(f"Successfully normalized {len(observations)} observations.")
        
        print("Seeding to DynamoDB (MandiPriceCache)...")
        repo.save_observations(observations)
        
        print(f"Successfully seeded {len(observations)} records into the cache.")
        
    except Exception as e:
        print(f"Error during seeding: {e}")
        sys.exit(1)

if __name__ == "__main__":
    api_key = os.environ.get("AGMARKNET_API_KEY")
    fetch_and_seed(api_key)
