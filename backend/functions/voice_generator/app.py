import json
import os
import logging
import boto3
import sys

# Ensure backend path is in sys.path if not running in SAM
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(os.path.dirname(current_dir))
if parent_dir not in sys.path:
    sys.path.append(parent_dir)

from integrations.voice import PollyProvider, ElevenLabsProvider, SarvamProvider

logger = logging.getLogger()
logger.setLevel(logging.INFO)

s3 = boto3.client('s3')
AUDIO_BUCKET_NAME = os.environ.get('AUDIO_BUCKET_NAME')

def validate_language(message, lang_code):
    if not message or not message.strip():
        return False, "Empty message"
    
    if len(message.strip().split()) < 3:
        return False, "Message is too short/fragmented"

    devanagari_chars = sum(1 for c in message if '\u0900' <= c <= '\u097F')
    latin_chars = sum(1 for c in message if 'a' <= c.lower() <= 'z')

    if lang_code == 'hi-IN':
        if devanagari_chars < 10:
            return False, "Not enough Devanagari script for Hindi"
        if latin_chars > devanagari_chars:
            return False, "Excessive Latin characters in Hindi message"
            
    elif lang_code == 'en-IN':
        if devanagari_chars > 0:
            return False, "Devanagari script found in English message"
            
    elif lang_code == 'mr-IN':
        if devanagari_chars < 10:
            return False, "Not enough Devanagari script for Marathi"
        if latin_chars > devanagari_chars:
            return False, "Excessive Latin characters in Marathi message"
            
    return True, "Valid"

def get_provider_instance(provider_name):
    if provider_name == 'ELEVENLABS':
        return ElevenLabsProvider()
    elif provider_name == 'SARVAM':
        return SarvamProvider()
    else:
        return PollyProvider()

def lambda_handler(event, context):
    dispatch_result = event.get('dispatch_result', {})
    
    action = dispatch_result.get('recommendation', {}).get('action')
    if not action:
        action = dispatch_result.get('action')
        
    farmer = event.get('farmer', {})
    farmer_id = farmer.get('farmer_id')
    run_date_raw = event.get('run_date', '')
    run_date = run_date_raw[:10] if run_date_raw else 'unknown_date'
    
    if action not in ["SELL_TODAY", "CONSIDER_WAITING"]:
        logger.info(f"Action '{action}' does not require audio synthesis.")
        return dispatch_result

    voice_message = dispatch_result.get('recommendation', {}).get('voice_message')
    if not voice_message:
        logger.error("No voice_message provided for synthesis.")
        dispatch_result['delivery'] = {'status': 'FAILED', 'reason': 'No voice text provided'}
        return dispatch_result

    language = farmer.get('language', 'Hindi').strip().lower()
    if language == 'hindi':
        language_code = 'hi-IN'
    elif language == 'english':
        language_code = 'en-IN'
    elif language == 'marathi':
        language_code = 'mr-IN'
    else:
        logger.warning(f"Unsupported language '{language}', falling back to Hindi")
        language_code = 'hi-IN'
        
    is_valid, validation_reason = validate_language(voice_message, language_code)
    if not is_valid:
        logger.error(f"Language validation failed: {validation_reason}")
        dispatch_result['delivery'] = {'status': 'FAILED', 'reason': f"Language validation failed: {validation_reason}"}
        return dispatch_result

    provider_name = event.get('test_provider', 'POLLY').upper()
    voice_id = event.get('test_voice_id')

    # Instantiating provider
    provider = get_provider_instance(provider_name)

    success, audio_bytes, content_type, metadata = provider.generate_voice(voice_message, language_code, voice_id)

    # Fallback to Polly if it wasn't Polly and it failed
    if not success and provider_name != 'POLLY':
        logger.warning(f"Provider {provider_name} failed. Falling back to Polly.")
        fallback_provider = PollyProvider()
        # use generic voice_id for polly fallback
        success, audio_bytes, content_type, metadata = fallback_provider.generate_voice(voice_message, language_code)
        if success:
            metadata['provider'] = f"POLLY_FALLBACK_FROM_{provider_name}"

    if not success:
        dispatch_result['delivery'] = metadata
        return dispatch_result

    recommendation_id = dispatch_result.get('recommendation', {}).get('id', 'recommendation')
    s3_key = f"audio/{run_date}/{farmer_id}/{recommendation_id}.{content_type.split('/')[-1] if 'wav' in content_type else 'mp3'}"

    try:
        if AUDIO_BUCKET_NAME:
            logger.info(f"Writing audio to S3 bucket {AUDIO_BUCKET_NAME} at {s3_key}")
            s3.put_object(
                Bucket=AUDIO_BUCKET_NAME,
                Key=s3_key,
                Body=audio_bytes,
                ContentType=content_type
            )
        
        metadata.update({
            'channel': 'SIMULATED_DEMO',
            'audio_s3_key': s3_key,
            'status': 'GENERATED',
            'transcript': voice_message
        })
        dispatch_result['delivery'] = metadata
        
    except Exception as e:
        logger.error(f"Failed to store audio in S3: {str(e)}")
        dispatch_result['delivery'] = {
            'status': 'FAILED',
            'reason': str(e),
            'provider': provider_name
        }

    return dispatch_result

