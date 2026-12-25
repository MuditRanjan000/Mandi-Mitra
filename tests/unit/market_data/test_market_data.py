import unittest
from unittest.mock import patch, MagicMock
import json
import datetime
from urllib.error import HTTPError, URLError
from core.agmarknet_api import AgmarknetClient
from core.models import MarketDataQuery, DataStatus

class TestAgmarknetClient(unittest.TestCase):
    def setUp(self):
        # Prevent actual network calls, provide a default dummy api key
        self.client = AgmarknetClient(api_key="dummy_key")
        
        # A valid standard record
        self.valid_record = {
            "state": "Odisha",
            "district": "Mayurbhanja",
            "market": "Baripada APMC",
            "commodity": "Tomato",
            "variety": "Local",
            "grade": "Medium",
            "arrival_date": datetime.datetime.now().strftime("%d/%m/%Y"),
            "min_price": 3500,
            "max_price": 4000,
            "modal_price": 3800
        }

    def _mock_response(self, records=None, status="ok", status_code=200):
        if records is None:
            records = [self.valid_record]
        
        mock_resp = MagicMock()
        mock_resp.status = status_code
        mock_resp.read.return_value = json.dumps({"status": status, "records": records}).encode('utf-8')
        # Allow use as a context manager (with urlopen as response)
        mock_resp.__enter__.return_value = mock_resp
        return mock_resp

    @patch('urllib.request.urlopen')
    def test_successful_parsing(self, mock_urlopen):
        # 1. Successful response parsing
        mock_urlopen.return_value = self._mock_response()
        
        obs = self.client.fetch_prices(MarketDataQuery())
        self.assertEqual(len(obs), 1)
        self.assertEqual(obs[0].market_key, "ODISHA_MAYURBHANJA_BARIPADA_APMC")
        self.assertEqual(obs[0].modal_price_per_quintal, 3800.0)
        self.assertEqual(obs[0].data_status, DataStatus.OK)
        self.assertEqual(obs[0].source, "data.gov.in/agmarknet")

    @patch('urllib.request.urlopen')
    def test_missing_required_field(self, mock_urlopen):
        # 2. Required field missing
        rec = self.valid_record.copy()
        del rec['modal_price'] # Missing modal price
        mock_urlopen.return_value = self._mock_response([rec])
        
        obs = self.client.fetch_prices(MarketDataQuery())
        self.assertEqual(len(obs), 0)

    @patch('urllib.request.urlopen')
    def test_null_field(self, mock_urlopen):
        # 3. Null field
        rec = self.valid_record.copy()
        rec['market'] = None # market cannot be null
        mock_urlopen.return_value = self._mock_response([rec])
        
        obs = self.client.fetch_prices(MarketDataQuery())
        self.assertEqual(len(obs), 0)

    @patch('urllib.request.urlopen')
    def test_missing_optional_prices(self, mock_urlopen):
        # 3b. Missing min/max prices should become None, but not zero.
        rec = self.valid_record.copy()
        del rec['min_price']
        del rec['max_price']
        mock_urlopen.return_value = self._mock_response([rec])
        
        obs = self.client.fetch_prices(MarketDataQuery())
        self.assertEqual(len(obs), 1)
        self.assertIsNone(obs[0].min_price_per_quintal)
        self.assertIsNone(obs[0].max_price_per_quintal)
        self.assertEqual(obs[0].modal_price_per_quintal, 3800.0)

    @patch('urllib.request.urlopen')
    def test_invalid_optional_prices(self, mock_urlopen):
        # 3c. Invalid min/max prices (e.g. negative or non-numeric) should become None, record kept.
        rec = self.valid_record.copy()
        rec['min_price'] = -100
        rec['max_price'] = "NOT_NUMERIC"
        mock_urlopen.return_value = self._mock_response([rec])
        
        obs = self.client.fetch_prices(MarketDataQuery())
        self.assertEqual(len(obs), 1)
        self.assertIsNone(obs[0].min_price_per_quintal)
        self.assertIsNone(obs[0].max_price_per_quintal)
        self.assertEqual(obs[0].modal_price_per_quintal, 3800.0)

    @patch('urllib.request.urlopen')
    def test_invalid_numeric_field(self, mock_urlopen):
        # 4. Invalid numeric field
        rec = self.valid_record.copy()
        rec['modal_price'] = "NOT_A_NUMBER"
        mock_urlopen.return_value = self._mock_response([rec])
        
        obs = self.client.fetch_prices(MarketDataQuery())
        self.assertEqual(len(obs), 0)

    @patch('urllib.request.urlopen')
    def test_negative_price(self, mock_urlopen):
        # 5. Negative price
        rec = self.valid_record.copy()
        rec['modal_price'] = -100
        mock_urlopen.return_value = self._mock_response([rec])
        
        obs = self.client.fetch_prices(MarketDataQuery())
        self.assertEqual(len(obs), 0)

    @patch('urllib.request.urlopen')
    def test_invalid_date(self, mock_urlopen):
        # 6. Invalid date
        rec = self.valid_record.copy()
        rec['arrival_date'] = "2026-09-18" # Wrong format, expected DD/MM/YYYY
        mock_urlopen.return_value = self._mock_response([rec])
        
        obs = self.client.fetch_prices(MarketDataQuery())
        self.assertEqual(len(obs), 0)

    @patch('urllib.request.urlopen')
    def test_empty_response(self, mock_urlopen):
        # 7. Empty response
        mock_urlopen.return_value = self._mock_response([])
        obs = self.client.fetch_prices(MarketDataQuery())
        self.assertEqual(len(obs), 0)

    @patch('urllib.request.urlopen')
    def test_malformed_json(self, mock_urlopen):
        # 8. Malformed JSON
        mock_resp = MagicMock()
        mock_resp.status = 200
        mock_resp.read.return_value = b"{ invalid json "
        mock_resp.__enter__.return_value = mock_resp
        mock_urlopen.return_value = mock_resp
        
        with self.assertRaises(RuntimeError) as context:
            self.client.fetch_prices(MarketDataQuery())
        self.assertIn("Failed to parse JSON response", str(context.exception))

    @patch('urllib.request.urlopen')
    def test_unexpected_response_structure(self, mock_urlopen):
        # 9. Unexpected response structure (list instead of dict)
        mock_resp = MagicMock()
        mock_resp.status = 200
        mock_resp.read.return_value = b"[1, 2, 3]"
        mock_resp.__enter__.return_value = mock_resp
        mock_urlopen.return_value = mock_resp
        
        with self.assertRaises(RuntimeError) as context:
            self.client.fetch_prices(MarketDataQuery())
        self.assertIn("Unexpected response structure", str(context.exception))

    @patch('urllib.request.urlopen')
    def test_duplicate_records(self, mock_urlopen):
        # 10. Duplicate records
        mock_urlopen.return_value = self._mock_response([self.valid_record, self.valid_record])
        obs = self.client.fetch_prices(MarketDataQuery())
        self.assertEqual(len(obs), 1) # Should deduplicate

    @patch('urllib.request.urlopen')
    def test_stale_data(self, mock_urlopen):
        # 11. Stale data
        rec = self.valid_record.copy()
        # Create a date from 5 days ago
        old_date = (datetime.datetime.now() - datetime.timedelta(days=5)).strftime("%d/%m/%Y")
        rec['arrival_date'] = old_date
        mock_urlopen.return_value = self._mock_response([rec])
        
        obs = self.client.fetch_prices(MarketDataQuery())
        self.assertEqual(len(obs), 1)
        self.assertEqual(obs[0].data_status, DataStatus.STALE)

    @patch('urllib.request.urlopen')
    def test_multiple_markets(self, mock_urlopen):
        # 12. Multiple markets
        rec1 = self.valid_record.copy()
        rec2 = self.valid_record.copy()
        rec2['market'] = "Bhubaneswar APMC"
        mock_urlopen.return_value = self._mock_response([rec1, rec2])
        
        obs = self.client.fetch_prices(MarketDataQuery())
        self.assertEqual(len(obs), 2)
        markets = {o.market for o in obs}
        self.assertEqual(markets, {"Baripada APMC", "Bhubaneswar APMC"})

    @patch('urllib.request.urlopen')
    def test_multiple_commodities(self, mock_urlopen):
        # 13. Multiple commodities
        rec1 = self.valid_record.copy()
        rec2 = self.valid_record.copy()
        rec2['commodity'] = "Potato"
        mock_urlopen.return_value = self._mock_response([rec1, rec2])
        
        obs = self.client.fetch_prices(MarketDataQuery())
        self.assertEqual(len(obs), 2)
        commodities = {o.crop for o in obs}
        self.assertEqual(commodities, {"Tomato", "Potato"})

    @patch('urllib.request.urlopen')
    def test_pagination_params(self, mock_urlopen):
        # 14. Pagination (Check if URL contains correct limit)
        mock_urlopen.return_value = self._mock_response()
        self.client.fetch_prices(MarketDataQuery(), limit=50)
        
        # Verify that urlopen was called with a URL containing limit=50
        called_req = mock_urlopen.call_args[0][0]
        self.assertIn("limit=50", called_req.full_url)

    @patch('urllib.request.urlopen')
    def test_api_timeout(self, mock_urlopen):
        # 15. API Timeout
        mock_urlopen.side_effect = URLError("timeout")
        with self.assertRaises(RuntimeError) as context:
            self.client.fetch_prices(MarketDataQuery())
        self.assertIn("URL Error", str(context.exception))

    @patch('urllib.request.urlopen')
    def test_http_error(self, mock_urlopen):
        # 16. HTTP error (e.g. 500)
        mock_urlopen.side_effect = HTTPError("url", 500, "Internal Server Error", {}, None)
        with self.assertRaises(RuntimeError) as context:
            self.client.fetch_prices(MarketDataQuery())
        self.assertIn("HTTP Error 500", str(context.exception))

    @patch('urllib.request.urlopen')
    def test_authentication_error(self, mock_urlopen):
        # 17. Authentication error (Agmarknet returns status error when key is invalid sometimes, or 401)
        mock_urlopen.return_value = self._mock_response(status="error", records=[])
        # Manually alter the mock to simulate Agmarknet's exact API key error payload
        mock_resp = MagicMock()
        mock_resp.status = 200
        mock_resp.read.return_value = json.dumps({"status": "error", "message": "Invalid API Key"}).encode('utf-8')
        mock_resp.__enter__.return_value = mock_resp
        mock_urlopen.return_value = mock_resp
        
        with self.assertRaises(RuntimeError) as context:
            self.client.fetch_prices(MarketDataQuery())
        self.assertIn("API returned error: Invalid API Key", str(context.exception))

    @patch('urllib.request.urlopen')
    def test_rate_limit(self, mock_urlopen):
        # 18. Rate limit (429)
        mock_urlopen.side_effect = HTTPError("url", 429, "Too Many Requests", {}, None)
        with self.assertRaises(RuntimeError) as context:
            self.client.fetch_prices(MarketDataQuery())
        self.assertIn("HTTP Error 429", str(context.exception))

    def test_missing_api_key(self):
        # 19. Missing API key (Should fail initialization)
        with patch.dict('os.environ', {}, clear=True):
            with self.assertRaises(ValueError) as context:
                AgmarknetClient(api_key=None)
            self.assertIn("AGMARKNET_API_KEY not found", str(context.exception))

    @patch('urllib.request.urlopen')
    def test_no_matching_records(self, mock_urlopen):
        # 20. No matching records (API returns empty records list but status ok)
        mock_urlopen.return_value = self._mock_response(records=[])
        obs = self.client.fetch_prices(MarketDataQuery())
        self.assertEqual(len(obs), 0)

if __name__ == '__main__':
    unittest.main()
