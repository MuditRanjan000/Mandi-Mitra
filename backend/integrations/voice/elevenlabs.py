import os
import json
import urllib.request
import logging
from typing import Tuple, Dict, Any, Optional
from .interface import VoiceProvider

logger = logging.getLogger(__name__)

class ElevenLabsProvider(VoiceProvider):
    def __init__(self):
        # Prefer secret from env for the hackathon/demo, or fetch from Secrets Manager in production
        self.api_key = os.environ.get('ELEVENLABS_API_KEY')
        
    def generate_voice(self, text: str, language_code: str, voice_id: Optional[str] = None) -> Tuple[bool, bytes, str, Dict[str, Any]]:
        if not self.api_key:
            return False, b'', '', {'status': 'FAILED', 'error_message': 'ElevenLabs API key missing'}

        # Fallback generic voice if not provided
        if not voice_id:
            voice_id = 'EXAVITQu4vr4xnSDxMaL'  # Sarah

        model_id = 'eleven_v3' # Requested Eleven v3
        
        metadata = {
            'provider': 'ELEVENLABS',
            'language': language_code,
            'voice_id': voice_id,
            'model': model_id,
            'audio_format': 'audio/mpeg'
        }

        url = f'https://api.elevenlabs.io/v1/text-to-speech/{voice_id}'
        headers = {
            'Accept': 'audio/mpeg',
            'Content-Type': 'application/json',
            'xi-api-key': self.api_key
        }
        
        data = {
            "text": text,
            "model_id": model_id,
            "voice_settings": {
                "stability": 0.5,
                "similarity_boost": 0.75
            }
        }
        
        req = urllib.request.Request(url, data=json.dumps(data).encode('utf-8'), headers=headers, method='POST')
        
        try:
            logger.info(f"Synthesizing audio using ElevenLabs {voice_id} ({language_code})")
            with urllib.request.urlopen(req) as response:
                if response.status == 200:
                    audio_bytes = response.read()
                    return True, audio_bytes, 'audio/mpeg', metadata
                else:
                    raise Exception(f"HTTP {response.status}: {response.read().decode()}")
                    
        except Exception as e:
            logger.error(f"ElevenLabs synthesis failed: {e}")
            metadata['error_message'] = str(e)
            metadata['status'] = 'FAILED'
            return False, b'', '', metadata
