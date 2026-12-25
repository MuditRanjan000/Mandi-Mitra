import json
import logging
from typing import Dict, Any, Optional

import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)

class BedrockClient:
    """
    Thin client for invoking the Amazon Bedrock Converse API with native
    structured JSON Schema output.
    Contains no domain logic.
    """
    def __init__(self, region_name: str, model_id: str, boto_client=None):
        self.region_name = region_name
        self.model_id = model_id
        # Allow injecting a mock client for testing
        self.client = boto_client or boto3.client('bedrock-runtime', region_name=self.region_name)

    def generate_structured_recommendation(
        self, 
        system_prompt: str, 
        evidence_json: str,
        temperature: float = 0.1,
        max_tokens: int = 500
    ) -> Dict[str, Any]:
        """
        Invokes Converse API using outputConfig.textFormat to force JSON Schema output.
        """
        
        # Native JSON Schema constraint for the model output
        output_schema = {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": ["SELL_TODAY", "CONSIDER_WAITING", "NO_STRONG_SIGNAL"]
                },
                "confidence": {
                    "type": "number"
                },
                "reason_short": {
                    "type": "string",
                    "description": "Short explanation for the farmer in their preferred language."
                },
                "reason_detailed": {
                    "type": "string",
                    "description": "Detailed explanation for partners with explicit logic."
                },
                "voice_message": {
                    "type": "string",
                    "description": "Natural spoken message directly addressed to the farmer in their preferred language. DO NOT use technical jargon."
                },
                "farmer_language": {
                    "type": "string",
                    "enum": ["Hindi", "English"]
                },
                "evidence_references": {
                    "type": "array",
                    "items": {
                        "type": "string"
                    },
                    "description": "Keys from the EvidenceContract that support this recommendation."
                }
            },
            "required": [
                "action", "confidence", "reason_short", 
                "reason_detailed", "voice_message", "farmer_language", "evidence_references"
            ],
            "additionalProperties": False
        }

        try:
            response = self.client.converse(
                modelId=self.model_id,
                system=[{"text": system_prompt}],
                messages=[
                    {
                        "role": "user",
                        "content": [{"text": evidence_json}]
                    }
                ],
                inferenceConfig={
                    "temperature": temperature,
                    "maxTokens": max_tokens
                },
                # Enforce JSON Schema generation natively without tool calling
                outputConfig={
                    "textFormat": {
                        "type": "json_schema",
                        "structure": {
                            "jsonSchema": {
                                "name": "RecommendationSchema",
                                "description": "Structured recommendation output format",
                                "schema": json.dumps(output_schema)
                            }
                        }
                    }
                }
            )
            
            output_message = response['output']['message']
            for content_block in output_message['content']:
                if 'text' in content_block:
                    # Model returns the JSON string in the text block
                    return json.loads(content_block['text'])

            raise RuntimeError("Model did not return a valid structured payload.")

        except ClientError as e:
            error_code = e.response.get("Error", {}).get("Code", "Unknown")
            logger.error(f"Bedrock API error: {error_code} - {str(e)}")
            raise
