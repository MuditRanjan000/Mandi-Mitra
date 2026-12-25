import json
import pytest
from unittest.mock import patch, MagicMock

import os
os.environ['EXOTEL_API_SECRET'] = 'test-secret'
os.environ['AWS_REGION'] = 'ap-south-1'
os.environ['BEDROCK_MODEL_ID'] = 'test-model'

from backend.functions.phone_api import app

@pytest.fixture
def mock_dynamodb():
    with patch('backend.functions.phone_api.app.dynamodb') as mock:
        yield mock

@pytest.fixture(autouse=True)
def mock_get_api_secret():
    with patch('backend.functions.phone_api.app.get_api_secret') as mock_secret:
        mock_secret.return_value = 'test-secret'
        yield mock_secret

@pytest.fixture
def valid_request():
    return {
        'headers': {
            'X-Mandi-Mitra-Key': 'test-secret'
        },
        'body': json.dumps({
            'crop': 'onion',
            'state': 'Maharashtra',
            'district': 'Nashik',
            'question': 'क्या भाव है?',
            'language': 'hi',
            'distance_km': 25,
            'harvest_age_days': 0
        })
    }

def test_missing_auth(valid_request):
    valid_request['headers'] = {}
    res = app.lambda_handler(valid_request, None)
    assert res['statusCode'] == 401
    body = json.loads(res['body'])
    assert not body['ok']

def test_invalid_auth(valid_request):
    valid_request['headers']['X-Mandi-Mitra-Key'] = 'wrong'
    res = app.lambda_handler(valid_request, None)
    assert res['statusCode'] == 401

def test_missing_required_fields(valid_request):
    valid_request['body'] = json.dumps({
        'crop': 'onion',
        'question': 'क्या भाव है?',
        'distance_km': 25,
        'harvest_age_days': 0
    })
    res = app.lambda_handler(valid_request, None)
    assert res['statusCode'] == 200
    body = json.loads(res['body'])
    assert body['ok']
    assert body['status'] == 'NEEDS_INFORMATION'
    assert 'state' in body['missing_fields']
    assert 'district' in body['missing_fields']

def test_missing_farmer_context(valid_request):
    valid_request['body'] = json.dumps({
        'crop': 'onion',
        'state': 'Maharashtra',
        'district': 'Nashik',
        'question': 'क्या भाव है?',
        'language': 'hi'
    })
    res = app.lambda_handler(valid_request, None)
    assert res['statusCode'] == 200
    body = json.loads(res['body'])
    assert body['ok']
    assert body['status'] == 'NEEDS_INFORMATION'
    assert 'distance_km' in body['missing_fields']
    assert 'harvest_age_days' in body['missing_fields']

@patch('backend.functions.phone_api.app.fetch_farmer_profile')
def test_missing_farmer_context_resolved_by_profile(mock_fetch, valid_request):
    mock_fetch.return_value = {
        'farmer_id': 'f1',
        'distance_km': 30,
        'harvest_age_days': 2
    }
    
    valid_request['body'] = json.dumps({
        'farmer_id': 'f1',
        'crop': 'onion',
        'state': 'Maharashtra',
        'district': 'Nashik',
        'question': 'क्या भाव है?',
        'language': 'hi'
    })
    
    # We will mock the rest of the pipeline to just test it passes the context check
    with patch('backend.functions.phone_api.app.AgmarknetClient') as mock_agmarknet:
        mock_agmarknet.return_value.fetch_prices.return_value = []
        res = app.lambda_handler(valid_request, None)
        assert res['statusCode'] == 200
        body = json.loads(res['body'])
        # Should pass needs_information and fail at INSUFFICIENT_EVIDENCE
        assert body['status'] == 'INSUFFICIENT_EVIDENCE'

@patch('backend.functions.phone_api.app.AgmarknetClient')
@patch('backend.functions.phone_api.app.MarketPriceRepository')
@patch('backend.functions.phone_api.app.SufficiencyGate')
@patch('backend.functions.phone_api.app.BedrockClient')
@patch('backend.functions.phone_api.app.GroundingValidator')
def test_successful_recommendation(mock_validator, mock_bedrock, mock_gate, mock_repo, mock_agmarknet, valid_request):
    from backend.core.models import PriceObservation, DataStatus
    import datetime
    
    obs = PriceObservation(
        market_key='MH_NASHIK_PIMPALGAON',
        crop='onion',
        price_date=datetime.date.today(),
        modal_price_per_quintal=2000.0,
        state='Maharashtra',
        district='Nashik',
        market='Pimpalgaon',
        source='Mock',
        data_status=DataStatus.OK
    )
    
    mock_agmarknet.return_value.fetch_prices.return_value = [obs]
    mock_repo.return_value.get_historical_window.return_value = []
    
    mock_gate_result = MagicMock()
    mock_gate_result.sufficient = True
    mock_gate.return_value.evaluate.return_value = mock_gate_result
    
    mock_bedrock.return_value.generate_structured_recommendation.return_value = {"mock": "raw"}
    mock_validator.return_value.validate.return_value = {
        "action": "SELL_TODAY",
        "voice_message": "\u092a\u093f\u0902\u092a\u0932\u0917\u093e\u0902\u0935 \u092e\u0947\u0902 \u092a\u094d\u092f\u093e\u091c \u092c\u0947\u091a\u0947\u0902\u0964",
        "mandi": "Pimpalgaon"
    }
    
    res = app.lambda_handler(valid_request, None)
    assert res['statusCode'] == 200
    body = json.loads(res['body'])
    assert body['ok']
    assert body['status'] == 'SUFFICIENT'
    assert body['answer_text'] == "पिंपलगांव में प्याज बेचें।"
    assert body['action'] == 'SELL_TODAY'

