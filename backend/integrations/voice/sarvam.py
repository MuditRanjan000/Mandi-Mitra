import os
import json
import urllib.request
import logging
import base64
from typing import Tuple, Dict, Any, Optional
from .interface import VoiceProvider

logger = logging.getLogger(__name__)

class SarvamProvider(VoiceProvider):
    def __init__(self):
        self.api_key = os.environ.get('SARVAM_API_KEY')
        
    def generate_voice(self, text: str, language_code: str, voice_id: Optional[str] = None) -> Tuple[bool, bytes, str, Dict[str, Any]]:
        if not self.api_key:
            return False, b'', '', {'status': 'FAILED', 'error_message': 'Sarvam API key missing'}

        if not voice_id:
            voice_id = 'shubh'  # Default for Hindi, or Meera
            
        model_id = 'bulbul:v3'
        
        metadata = {
            'provider': 'SARVAM',
            'language': language_code,
            'voice_id': voice_id,
            'model': model_id,
            'audio_format': 'audio/wav' # Typically Sarvam returns WAV by default
        }

        url = 'https://api.sarvam.ai/text-to-speech'
        headers = {
            'api-subscription-key': self.api_key,
            'Content-Type': 'application/json'
        }
        
        data = {
            "inputs": [text],
            "target_language_code": language_code,
            "speaker": voice_id,
            "pitch": 0,
            "pace": 1.0,
            "loudness": 1.5,
            "speech_sample_rate": 24000,
            "enable_preprocessing": True,
            "model": model_id
        }
        
        req = urllib.request.Request(url, data=json.dumps(data).encode('utf-8'), headers=headers, method='POST')
        
        try:
            logger.info(f"Synthesizing audio using Sarvam {voice_id} ({language_code})")
            with urllib.request.urlopen(req) as response:
                if response.status == 200:
                    result = json.loads(response.read().decode('utf-8'))
                    if 'audios' in result and len(result['audios']) > 0:
                        audio_base64 = result['audios'][0]
                        audio_bytes = base64.b64decode(audio_base64)
                        return True, audio_bytes, 'audio/wav', metadata
                    else:
                        raise Exception("No audios in response")
                else:
                    raise Exception(f"HTTP {response.status}: {response.read().decode()}")
                    
        except Exception as e:
            error_msg = str(e)
            if hasattr(e, 'read'):
                try:
                    error_msg = e.read().decode()
                except:
                    pass
            logger.error(f"Sarvam synthesis failed: {error_msg}")
            metadata['error_message'] = error_msg
            metadata['status'] = 'FAILED'
            return False, b'', '', metadata
