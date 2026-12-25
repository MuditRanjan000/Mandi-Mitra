import json
import os
import logging

from integrations.bedrock.client import BedrockClient
from integrations.bedrock.validator import GroundingValidator, ReasoningFailureException
from botocore.exceptions import ClientError

logger = logging.getLogger()
logger.setLevel(logging.INFO)

PROMPT_PATH = os.path.join(os.path.dirname(__file__), '..', '..', 'prompts', 'timing_dispatch_v1.txt')
with open(PROMPT_PATH, 'r', encoding='utf-8') as f:
    SYSTEM_PROMPT = f.read()

# Configurable settings
REGION = os.environ.get("AWS_REGION", "ap-south-1")
# Use the global inference profile for Claude Sonnet 4.6 while the client connects to ap-south-1
MODEL_ID = os.environ.get("BEDROCK_MODEL_ID", "global.anthropic.claude-sonnet-4-6")
# Low-temperature inference is used to reduce unnecessary output variability, but Bedrock remains probabilistic. 
# Determinism is enforced by the surrounding validation and evidence-processing layers, not by the model itself.
TEMPERATURE = float(os.environ.get("BEDROCK_TEMPERATURE", "0.1"))
MAX_TOKENS = int(os.environ.get("BEDROCK_MAX_TOKENS", "300"))

def lambda_handler(event, context):
    """
    Coordinates Timing and Dispatch phase.
    Input MUST include:
      - is_sufficient (from SufficiencyGate)
      - evidence (The serialized EvidenceContract)
    """
    is_sufficient = event.get('is_sufficient', False)
    
    # 1. Hardware cutoff: If SufficiencyGate rejected it, do NOT invoke Bedrock.
    if not is_sufficient:
        return {
            'statusCode': 200,
            'action': 'NO_ACTION',
            'reasoning': 'Evidence was flagged as insufficient prior to Bedrock.'
        }
        
    evidence_contract = event.get('evidence', {})
    evidence_json = json.dumps(evidence_contract)
    
    # Optional inject for testing
    boto_client = event.get('_mock_boto_client')
    bedrock_client = BedrockClient(REGION, MODEL_ID, boto_client)
    validator = GroundingValidator(evidence_contract)
    
    attempts = 0
    max_attempts = 2 # 1 initial + 1 retry
    
    while attempts < max_attempts:
        attempts += 1
        try:
            # 2. Invoke Bedrock
            raw_output = bedrock_client.generate_structured_recommendation(
                system_prompt=SYSTEM_PROMPT,
                evidence_json=evidence_json,
                temperature=TEMPERATURE,
                max_tokens=MAX_TOKENS
            )
            
            # 3. Validate
            validated_output = validator.validate(raw_output)
            
            return {
                'statusCode': 200,
                'recommendation': validated_output,
                'attempts': attempts
            }
            
        except ReasoningFailureException as e:
            logger.warning(f"Validation failure on attempt {attempts}: {e}")
            if attempts == max_attempts:
                return {
                    'statusCode': 200,
                    'action': 'NO_STRONG_SIGNAL',
                    'error': 'REASONING_FAILURE',
                    'details': str(e)
                }
        except ClientError as e:
            error_code = e.response.get("Error", {}).get("Code", "Unknown")
            # Determine if retryable
            if error_code in ["ThrottlingException", "RequestTimeoutException", "ServiceQuotaExceededException"]:
                logger.warning(f"Retryable AWS error on attempt {attempts}: {error_code}")
                if attempts == max_attempts:
                    return {
                        'statusCode': 200,
                        'action': 'NO_STRONG_SIGNAL',
                        'error': 'REASONING_FAILURE',
                        'details': f"Transient AWS error: {error_code}"
                    }
            else:
                # Access denied or model not found -> fail immediately
                logger.error(f"Unrecoverable AWS error: {error_code}")
                return {
                    'statusCode': 200,
                    'action': 'NO_STRONG_SIGNAL',
                    'error': 'REASONING_FAILURE',
                    'details': f"Unrecoverable AWS error: {error_code}"
                }
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            return {
                'statusCode': 500,
                'action': 'NO_STRONG_SIGNAL',
                'error': 'INTERNAL_ERROR',
                'details': str(e)
            }
