import boto3
import json
import decimal
import os
import shutil

# AWS Clients (using local config)
dynamo = boto3.resource('dynamodb', region_name='ap-south-1')
s3 = boto3.client('s3', region_name='ap-south-1')

log_table = dynamo.Table('RecommendationLog')
AUDIO_BUCKET = 'mandi-mitra-audiobucket-utdzxf0ubzvo'

# Paths
FRONTEND_DIR = os.path.join(os.path.dirname(__file__), '..', 'frontend')
AUDIO_DEST_DIR = os.path.join(FRONTEND_DIR, 'public', 'audio')
FIXTURE_DEST = os.path.join(FRONTEND_DIR, 'src', 'data', 'demo_fixture.json')

def default_encoder(obj):
    if isinstance(obj, decimal.Decimal):
        return float(obj)
    raise TypeError

def generate_fixture():
    print("Generating demo fixture...")
    
    os.makedirs(AUDIO_DEST_DIR, exist_ok=True)
    os.makedirs(os.path.dirname(FIXTURE_DEST), exist_ok=True)
    
    response = log_table.scan()
    items = response.get('Items', [])
    
    # We want exactly ONE Hindi sufficient, ONE English sufficient, ONE insufficient
    hindi_rec = None
    english_rec = None
    insufficient_rec = None
    
    # Sort items so we pick the latest ones
    items.sort(key=lambda x: x.get('timestamp', ''), reverse=True)
    
    for item in items:
        dispatch = item.get('dispatch_result', {})
        action = item.get('action')
        
        if action == 'SKIPPED_INSUFFICIENT_EVIDENCE' and not insufficient_rec:
            insufficient_rec = item
        elif action == 'SELL_TODAY':
            lang = dispatch.get('recommendation', {}).get('farmer_language', '')
            if lang.lower() == 'hindi' and not hindi_rec:
                hindi_rec = item
            elif lang.lower() == 'english' and not english_rec:
                english_rec = item
                
    selected_items = [i for i in [hindi_rec, english_rec, insufficient_rec] if i]
    
    demo_data = {
        'recommendations': []
    }
    
    for item in selected_items:
        sanitized = {
            'farmer_id': item.get('farmer_id'),
            'crop': item.get('crop'),
            'run_date': item.get('run_date'),
            'action': item.get('action'),
            'timestamp': item.get('timestamp')
        }
        
        dispatch = item.get('dispatch_result', {})
        
        if sanitized['action'] == 'SKIPPED_INSUFFICIENT_EVIDENCE':
            sanitized['reason'] = dispatch.get('reasoning')
            sanitized['is_sufficient'] = False
        else:
            rec = dispatch.get('recommendation', {})
            sanitized['is_sufficient'] = True
            sanitized['recommendation'] = {
                'action': rec.get('action'),
                'reason_short': rec.get('reason_short'),
                'reason_detailed': rec.get('reason_detailed'),
                'voice_message': rec.get('voice_message'),
                'confidence': float(rec.get('confidence', 0)),
                'language': rec.get('farmer_language')
            }
            
            sanitized['evidence'] = {
                'candidate_mandi': "Pimpalgaon Baswant",
                'benchmark_mandis': ["Nashik", "Manmad", "Yeola", "Chandwad"],
                'trend': "RISING",
                'net_value_estimate': 4310.0
            }
            
            delivery = dispatch.get('delivery', {})
            s3_key = delivery.get('audio_s3_key')
            lang_code = delivery.get('language', 'en-IN')
            
            if s3_key:
                if 'hi' in lang_code:
                    local_filename = 'hindi-recommendation.mp3'
                else:
                    local_filename = 'english-recommendation.mp3'
                    
                local_path = os.path.join(AUDIO_DEST_DIR, local_filename)
                
                try:
                    print(f"Downloading {s3_key} from {AUDIO_BUCKET}...")
                    s3.download_file(AUDIO_BUCKET, s3_key, local_path)
                    print(f"Downloaded to {local_path}")
                    
                    sanitized['audio'] = {
                        'url': f"/audio/{local_filename}",
                        'status': delivery.get('status'),
                        'language': lang_code,
                        'voice_id': delivery.get('voice_id'),
                        'transcript': delivery.get('transcript')
                    }
                except Exception as e:
                    print(f"Warning: Failed to download audio {s3_key}: {e}")
        
        demo_data['recommendations'].append(sanitized)

    demo_data['recommendations'].sort(key=lambda x: x['run_date'], reverse=True)

    with open(FIXTURE_DEST, 'w', encoding='utf-8') as f:
        json.dump(demo_data, f, indent=2, default=default_encoder, ensure_ascii=False)
        
    print(f"Successfully generated demo fixture at {FIXTURE_DEST}")

if __name__ == '__main__':
    generate_fixture()
