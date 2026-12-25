import os
import re
import boto3
import logging
from typing import Tuple, Dict, Any, Optional
from .interface import VoiceProvider

logger = logging.getLogger(__name__)

def text_to_ssml(text: str) -> str:
    sentences = re.split(r'(?<=[.!?।])\s+', text.strip())
    sentences = [s for s in sentences if s.strip()]
    
    if not sentences:
        return "<speak></speak>"
        
    ssml_parts = ["<speak>", '<prosody rate="95%">']
    
    for i, sentence in enumerate(sentences):
        safe_sentence = sentence.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
        ssml_parts.append(safe_sentence)
        if i < len(sentences) - 1:
            if i % 2 == 0:
                ssml_parts.append('<break time="200ms"/>')
            else:
                ssml_parts.append('<break time="180ms"/>')
                
    ssml_parts.append('</prosody>')
    ssml_parts.append('</speak>')
    
    return "".join(ssml_parts)

class PollyProvider(VoiceProvider):
    def __init__(self):
        region = os.environ.get("AWS_REGION", "ap-south-1")
        self.polly = boto3.client('polly', region_name=region)

    def generate_voice(self, text: str, language_code: str, voice_id: Optional[str] = None) -> Tuple[bool, bytes, str, Dict[str, Any]]:
        # Default voice ID mapping for Polly
        if not voice_id:
            voice_id = 'Kajal' # Default for both Hindi and Indian English in AWS Polly

        engine = 'neural'
        
        metadata = {
            'provider': 'POLLY',
            'language': language_code,
            'voice_id': voice_id,
            'engine': engine,
            'audio_format': 'audio/mpeg'
        }

        try:
            ssml_text = text_to_ssml(text)
            logger.info(f"Synthesizing audio using Polly {voice_id} ({language_code})")
            
            response = self.polly.synthesize_speech(
                Text=ssml_text,
                TextType='ssml',
                OutputFormat='mp3',
                VoiceId=voice_id,
                Engine=engine,
                LanguageCode=language_code
            )
            
            audio_stream = response.get('AudioStream')
            if not audio_stream:
                raise ValueError("Polly returned an empty AudioStream")
                
            audio_bytes = audio_stream.read()
            return True, audio_bytes, 'audio/mpeg', metadata
            
        except Exception as e:
            logger.error(f"Polly synthesis failed: {e}")
            metadata['error_message'] = str(e)
            metadata['status'] = 'FAILED'
            return False, b'', '', metadata
