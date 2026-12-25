import pytest
from unittest.mock import MagicMock, patch
from botocore.exceptions import ClientError
from backend.functions.voice_generator import app
from backend.integrations.voice.interface import VoiceProvider

class MockVoiceProvider(VoiceProvider):
    def __init__(self, succeed=True):
        self.succeed = succeed

    def generate_voice(self, text, language_code, voice_id=None):
        if self.succeed:
            return True, b'dummy_audio', 'audio/mpeg', {'provider': 'MOCK', 'status': 'GENERATED'}
        else:
            return False, b'', '', {'provider': 'MOCK', 'status': 'FAILED', 'error_message': 'Mock failed'}

@pytest.fixture
def mock_s3():
    with patch('backend.functions.voice_generator.app.s3') as mock:
        yield mock

def test_validate_language_hindi():
    valid_hindi = "यह एक परीक्षण संदेश है।"
    assert app.validate_language(valid_hindi, 'hi-IN')[0] == True
    
    invalid_hindi_too_much_english = "यह test message है with too much english words."
    assert app.validate_language(invalid_hindi_too_much_english, 'hi-IN')[0] == False
    
    invalid_hindi_short = "हाँ"
    assert app.validate_language(invalid_hindi_short, 'hi-IN')[0] == False

def test_validate_language_english():
    valid_eng = "This is a valid English message."
    assert app.validate_language(valid_eng, 'en-IN')[0] == True
    
    invalid_eng_with_hindi = "This message has हिंदी script."
    assert app.validate_language(invalid_eng_with_hindi, 'en-IN')[0] == False

def test_validate_language_marathi():
    valid_marathi = "हा एक वैध मराठी संदेश आहे."
    assert app.validate_language(valid_marathi, 'mr-IN')[0] == True

def test_lambda_handler_no_action_skip():
    event = {
        'dispatch_result': {
            'action': 'SKIPPED_INSUFFICIENT_EVIDENCE'
        }
    }
    result = app.lambda_handler(event, None)
    assert 'delivery' not in result

def test_lambda_handler_validation_failure():
    event = {
        'farmer': {'language': 'Hindi'},
        'dispatch_result': {
            'recommendation': {
                'action': 'SELL_TODAY',
                'voice_message': 'This is english but language is Hindi.'
            }
        }
    }
    result = app.lambda_handler(event, None)
    assert result['delivery']['status'] == 'FAILED'
    assert 'Language validation failed' in result['delivery']['reason']

def test_provider_fallback(monkeypatch, mock_s3):
    def mock_get_provider(name):
        return MockVoiceProvider(succeed=False)
    monkeypatch.setattr(app, 'get_provider_instance', mock_get_provider)
    
    class MockPollyProvider(VoiceProvider):
        def generate_voice(self, text, lang, voice=None):
            return True, b'polly_audio', 'audio/mpeg', {'provider': 'POLLY'}
    monkeypatch.setattr(app, 'PollyProvider', MockPollyProvider)
    
    event = {
        'farmer': {'language': 'English', 'farmer_id': 'f1'},
        'test_provider': 'ELEVENLABS',
        'dispatch_result': {
            'recommendation': {
                'action': 'SELL_TODAY',
                'voice_message': 'This is a valid voice message that is long enough.'
            }
        }
    }
    
    app.AUDIO_BUCKET_NAME = 'test-bucket'
    
    result = app.lambda_handler(event, None)
    
    # Should fallback to POLLY
    assert result['delivery']['status'] == 'GENERATED'
    assert 'POLLY_FALLBACK_FROM_ELEVENLABS' in result['delivery']['provider']

def test_primary_provider_success(monkeypatch, mock_s3):
    def mock_get_provider(name):
        return MockVoiceProvider(succeed=True)
    monkeypatch.setattr(app, 'get_provider_instance', mock_get_provider)
    
    event = {
        'farmer': {'language': 'Hindi', 'farmer_id': 'f1'},
        'test_provider': 'SARVAM',
        'dispatch_result': {
            'recommendation': {
                'action': 'SELL_TODAY',
                'voice_message': 'यह एक वैध हिंदी संदेश है जो पर्याप्त लंबा है।'
            }
        }
    }
    
    app.AUDIO_BUCKET_NAME = 'test-bucket'
    
    result = app.lambda_handler(event, None)
    
    assert result['delivery']['status'] == 'GENERATED'
    assert result['delivery']['provider'] == 'MOCK'
