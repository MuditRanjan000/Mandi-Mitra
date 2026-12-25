import urllib.request
import json
import os

# Extremely rudimentary .env loader for the test script
env_path = os.path.join(os.path.dirname(__file__), '..', '.env')
api_key = None
if os.path.exists(env_path):
    with open(env_path, 'r') as f:
        for line in f:
            if line.startswith('AGMARKNET_API_KEY='):
                api_key = line.strip().split('=', 1)[1]

if not api_key:
    print("Error: AGMARKNET_API_KEY not found in .env")
    exit(1)

# The official UUID for Daily Mandi Prices
# We'll fetch 3 records of Tomato to get a good sample
url = f"https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070?api-key={api_key}&format=json&limit=3&filters[commodity]=Tomato"

print(f"Fetching from: https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070?api-key=[REDACTED]&format=json&limit=3&filters[commodity]=Tomato")

req = urllib.request.Request(url, headers={'User-Agent': 'MandiMitra/1.0'})
try:
    with urllib.request.urlopen(req, timeout=10) as response:
        data = json.loads(response.read().decode('utf-8'))
        
        # Save raw sanitized fixture
        fixture_path = os.path.join(os.path.dirname(__file__), 'fixtures', 'agmarknet_fixture.json')
        os.makedirs(os.path.dirname(fixture_path), exist_ok=True)
        
        with open(fixture_path, 'w') as f:
            json.dump(data, f, indent=2)
            
        print("Success! Fixture saved.")
        print(f"Keys in envelope: {list(data.keys())}")
        if data.get('records'):
            print(f"First record keys: {list(data['records'][0].keys())}")
            print(f"First record data: {data['records'][0]}")
except Exception as e:
    print(f"Failed: {e}")
