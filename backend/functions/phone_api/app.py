import json
import os
import logging
import datetime
import boto3
from decimal import Decimal
from typing import Dict, Any

from core.agmarknet_api import AgmarknetClient
from core.models import (
    MarketDataQuery, FarmerContext, ApplicationAssumptions,
    TransportAssumptions, SpoilageAssumptions, FreshnessAssumptions,
    HarvestUrgencyAssumptions, DataStatus
)
from core.repository import MarketPriceRepository
from core.net_value import calculate_net_value
from core.trend_signal import calculate_trend
from core.evidence import EvidenceBuilder
from core.sufficiency_gate import SufficiencyGate

from integrations.bedrock.client import BedrockClient
from integrations.bedrock.validator import GroundingValidator, ReasoningFailureException

logger = logging.getLogger()
logger.setLevel(logging.INFO)

dynamodb = boto3.resource('dynamodb')

ssm = boto3.client('ssm', region_name=os.environ.get("AWS_REGION", "ap-south-1"))

API_SECRET = None

def get_api_secret():
    global API_SECRET
    if API_SECRET is None:
        try:
            response = ssm.get_parameter(
                Name='mandi-mitra-exotel-api-key',
                WithDecryption=True
            )
            API_SECRET = response['Parameter']['Value']
        except Exception as e:
            logger.error(f"Failed to fetch API secret from SSM: {e}")
            API_SECRET = ""
    return API_SECRET

REGION = os.environ.get("AWS_REGION", "ap-south-1")
MODEL_ID = os.environ.get("BEDROCK_MODEL_ID", "zai.glm-4.7-flash")

# Load assumptions globally
ASSUMPTIONS_PATH = os.path.join(os.path.dirname(__file__), '..', '..', 'core', 'assumptions.json')
with open(ASSUMPTIONS_PATH, 'r') as f:
    raw = json.load(f)

assumptions = ApplicationAssumptions(
    version=raw['version'], 
    transport=TransportAssumptions(**raw['transport']), 
    spoilage_by_crop={c: SpoilageAssumptions(**d) for c, d in raw['spoilage_by_crop'].items()},
    freshness=FreshnessAssumptions(**raw['freshness']),
    harvest_urgency=HarvestUrgencyAssumptions(**raw['harvest_urgency'])
)

PROMPT_PATH = os.path.join(os.path.dirname(__file__), '..', '..', 'prompts', 'voice_timing_dispatch_v1.txt')
if os.path.exists(PROMPT_PATH):
    with open(PROMPT_PATH, 'r', encoding='utf-8') as f:
        SYSTEM_PROMPT = f.read()
else:
    # Fallback to standard prompt if voice prompt is missing
    FALLBACK_PROMPT = os.path.join(os.path.dirname(__file__), '..', '..', 'prompts', 'timing_dispatch_v1.txt')
    with open(FALLBACK_PROMPT, 'r', encoding='utf-8') as f:
        SYSTEM_PROMPT = f.read()

def fetch_farmer_profile(farmer_id: str) -> Dict[str, Any]:
    table_name = os.environ.get("FARMER_PROFILES_TABLE", "FarmerProfiles")
    try:
        table = dynamodb.Table(table_name)
        response = table.get_item(Key={'farmer_id': farmer_id})
        return response.get('Item')
    except Exception as e:
        logger.error(f"Error fetching farmer profile: {e}")
        return None

def lambda_handler(event, context):
    try:
        # 1. Authentication
        headers = event.get('headers', {})
        # API Gateway lowercases headers
        auth_header = headers.get('x-mandi-mitra-key') or headers.get('X-Mandi-Mitra-Key')
        
        api_secret = get_api_secret()
        if not api_secret:
            logger.error("EXOTEL_API_SECRET missing in SSM.")
            return _error_response(500, "Internal Server Error", "API misconfigured.")

        if auth_header != api_secret:
            return _error_response(401, "Unauthorized", "Invalid or missing authentication.")

        # 2. Parse Request
        body = event.get('body', '{}')
        if isinstance(body, str):
            try:
                payload = json.loads(body)
            except json.JSONDecodeError:
                return _error_response(400, "Bad Request", "Malformed JSON payload.")
        else:
            payload = body

        crop = payload.get('crop')
        state = payload.get('state')
        district = payload.get('district')
        question = payload.get('question')
        language = payload.get('language', 'hi')
        farmer_id = payload.get('farmer_id')
        
        req_distance_km = payload.get('distance_km')
        req_harvest_age_days = payload.get('harvest_age_days')

        missing_fields = []
        if not crop: missing_fields.append("crop")
        if not state: missing_fields.append("state")
        if not district: missing_fields.append("district")
        if not question: missing_fields.append("question")

        if missing_fields:
            return _needs_information("मैं आपकी मदद करना चाहता हूँ, कृपया जानकारी पूरी दें।", missing_fields)

        # 3. Resolve Farmer Context without inventing facts
        distance_km = None
        harvest_age_days = None

        if farmer_id:
            profile = fetch_farmer_profile(farmer_id)
            if profile:
                distance_km = profile.get('distance_km')
                harvest_age_days = profile.get('harvest_age_days')

        if req_distance_km is not None:
            distance_km = float(req_distance_km)
        if req_harvest_age_days is not None:
            harvest_age_days = float(req_harvest_age_days)

        context_missing = []
        if distance_km is None: context_missing.append("distance_km")
        if harvest_age_days is None: context_missing.append("harvest_age_days")

        if context_missing:
            # Deterministic missing facts response - no fabrication.
            return _needs_information("मुझे आपको सही सलाह देने के लिए कुछ और जानकारी चाहिए। मंडी कितनी दूर है और फसल कटे हुए कितने दिन हुए हैं?", context_missing)

        farmer_ctx = FarmerContext(
            farmer_id=farmer_id or "ephemeral_caller",
            crop=crop,
            distance_km=distance_km,
            harvest_age_days=harvest_age_days
        )

        # 4. Fetch Market Data
        query = MarketDataQuery(state=state, district=district, commodity=crop)
        agmarknet = AgmarknetClient()
        current_obs = agmarknet.fetch_prices(query)
        
        repo = MarketPriceRepository()
        if current_obs:
            repo.save_observations(current_obs)

        unique_keys = {o.market_key for o in current_obs}
        end_date = datetime.datetime.now(datetime.timezone.utc).date()
        start_date = end_date - datetime.timedelta(days=7)
        
        all_obs = list(current_obs)
        for mk in unique_keys:
            history = repo.get_historical_window(mk, crop, start_date, end_date)
            current_dates = {o.price_date for o in current_obs if o.market_key == mk}
            all_obs.extend([h for h in history if h.price_date not in current_dates])

        if not all_obs:
            return _safe_response("माफ़ करें, अभी मेरे पास इस मंडी और फसल का ताज़ा भाव नहीं है।", "NO_ACTION", "INSUFFICIENT_EVIDENCE")

        # 5. Calculations
        net_values = {}
        for obs in current_obs:
            nv = calculate_net_value(obs, farmer_ctx, assumptions)
            net_values[obs.market_key] = nv

        trends = {}
        for mk in unique_keys:
            mk_obs = [o for o in all_obs if o.market_key == mk]
            trends[mk] = calculate_trend(mk_obs, min_observations=3)

        # 6. Evidence & Sufficiency Gate
        builder = EvidenceBuilder(farmer_ctx, assumptions)
        evidence = builder.build(all_obs, net_values, trends, end_date)

        gate = SufficiencyGate(assumptions)
        gate_result = gate.evaluate(evidence)

        if not gate_result.sufficient:
            return _safe_response("अभी पर्याप्त बाजार जानकारी नहीं मिली है, इसलिए मैं आपको पक्की सलाह नहीं दे सकता।", "NO_ACTION", "INSUFFICIENT_EVIDENCE")

        # 7. LLM Reasoning via GroundingValidator
        import dataclasses
        class EnumEncoder(json.JSONEncoder):
            def default(self, obj):
                from enum import Enum
                if isinstance(obj, Enum):
                    return obj.value
                if isinstance(obj, (datetime.date, datetime.datetime)):
                    return obj.isoformat()
                return super().default(obj)

        evidence_json = json.dumps(dataclasses.asdict(evidence), cls=EnumEncoder)
        
        bedrock = BedrockClient(REGION, MODEL_ID)
        validator = GroundingValidator(json.loads(evidence_json))
        
        try:
            # We pass the user's question as part of the context or prompt if supported.
            # We append it to the system prompt or evidence. For this implementation, we inject it into the prompt dynamically.
            prompt = SYSTEM_PROMPT.replace("{{FARMER_QUESTION}}", question).replace("{{LANGUAGE}}", language)
            
            raw_output = bedrock.generate_structured_recommendation(
                system_prompt=prompt,
                evidence_json=evidence_json,
                temperature=0.1,
                max_tokens=1000
            )
            validated_output = validator.validate(raw_output)
            
            # Map voice_message to answer_text for the voice endpoint
            answer_text = validated_output.get("voice_message", "यह जानकारी आपके लिए फायदेमंद हो सकती है।")
            
            return {
                "statusCode": 200,
                "body": json.dumps({
                    "ok": True,
                    "status": "SUFFICIENT",
                    "answer_text": answer_text,
                    "language": language,
                    "action": validated_output.get("action", "UNKNOWN")
                }, ensure_ascii=False)
            }
            
        except ReasoningFailureException as e:
            logger.error(f"Grounding validation failed: {e}")
            return _safe_response("मुझे जो जानकारी मिली है, मैं उसकी पूरी तरह से पुष्टि नहीं कर पा रहा हूँ, इसलिए मैं कोई सलाह नहीं दे रहा।", "NO_ACTION", "GROUNDING_FAILURE")
        except Exception as e:
            logger.error(f"LLM failure: {e}")
            return _safe_response("माफ़ करें, मैं अभी आपको सही जानकारी नहीं दे पा रहा हूँ।", "NO_ACTION", "ERROR")

    except Exception as e:
        logger.error(f"Unexpected internal error: {e}")
        return _error_response(500, "Internal Server Error", "An unexpected error occurred.")


def _error_response(status_code: int, error: str, details: str):
    return {
        "statusCode": status_code,
        "body": json.dumps({
            "ok": False,
            "status": "ERROR",
            "error": error,
            "details": details
        })
    }

def _needs_information(answer_text: str, missing_fields: list):
    return {
        "statusCode": 200,
        "body": json.dumps({
            "ok": True,
            "status": "NEEDS_INFORMATION",
            "answer_text": answer_text,
            "missing_fields": missing_fields
        }, ensure_ascii=False)
    }

def _safe_response(answer_text: str, action: str, status: str):
    return {
        "statusCode": 200,
        "body": json.dumps({
            "ok": True,
            "status": status,
            "answer_text": answer_text,
            "language": "hi",
            "action": action
        }, ensure_ascii=False)
    }
