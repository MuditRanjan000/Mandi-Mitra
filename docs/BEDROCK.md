# Amazon Bedrock Reasoning Integration

This document outlines the Bedrock integration architecture for Mandi Mitra, handling the final reasoning layer that interprets validated evidence and issues a farmer-facing recommendation.

## Selected Model
- **Provider**: Zhipu AI
- **Model Name**: GLM 4.7 Flash
- **Model ID**: `zai.glm-4.7-flash`
- **Runtime Region**: `ap-south-1` (Mumbai)

**Why this model?**
The GLM 4.7 Flash model was selected after comprehensive benchmarking because it reliably supports the Bedrock Converse API with Structured JSON Schema output (`outputConfig.textFormat`), provides robust reasoning for constrained decision tasks, and offers excellent multilingual generation (Hindi and English). It is highly cost-effective and low-latency.

## API & Structured Output
The integration exclusively uses the **Amazon Bedrock Converse API**. 
Instead of relying on prompt engineering or manual tool-calling to enforce a JSON response, we use native `outputConfig.textFormat` with `json_schema`. This physically constrains token generation at the decoding level, ensuring the response perfectly maps to our output contract.
Low-temperature inference (`0.1`) is used to reduce unnecessary output variability, but Bedrock remains probabilistic. **Determinism is enforced by the surrounding validation and evidence-processing layers, not by the model itself.**

## Input Contract
The model receives the **EvidenceContract** (serialized as JSON).
It does NOT receive:
- Raw Agmarknet HTML/JSON
- Unvalidated text
- Farmer secrets

## Output Schema
```json
{
  "action": "SELL_TODAY | CONSIDER_WAITING | NO_STRONG_SIGNAL",
  "confidence": "number (0.0 to 1.0)",
  "reason_short": "string",
  "reason_detailed": "string",
  "farmer_language": "string (Hindi | English)",
  "evidence_references": ["string (Valid keys from EvidenceContract)"]
}
```
*Note: The model's confidence value is a reported heuristic signal of its own certainty, NOT a mathematically calibrated statistical probability.*

## Grounding & Validation
Native structured output guarantees *schema compliance*, but not *factual accuracy*. We implement a strict validator:
1. **Schema Integrity**: Enforces ENUM actions and confidence bounds.
2. **Evidence References**: Ensures referenced fields exist in the canonical EvidenceContract.
3. **Numeric Grounding**: Scans `reason_short` and `reason_detailed` for any numbers (normalizing formatting like commas and currencies). If an invented price or unsupported percentage is found, validation fails.

## Retry & Failure Policy
- **1 Retry Max**: For transient Bedrock errors (Throttling, Timeout) or Grounding Validation Failures.
- **Immediate Failure**: For Access Denied, configuration errors, or insufficient evidence.
- **Fallback**: On final failure, deterministic `NO_STRONG_SIGNAL` + `REASONING_FAILURE`.

## Cost Controls
- Bedrock is NEVER invoked if the `SufficiencyGate` marks evidence as insufficient.
- No conversational memory / multi-turn chat.
- Token generation is strictly bounded to prevent verbosity.

## IAM / Security
The IAM policy for the Lambda function is strictly scoped with least-privilege:
It grants `bedrock:InvokeModel` solely for the `arn:aws:bedrock:ap-south-1::foundation-model/zai.glm-4.7-flash` model resource. No broad `bedrock:*` access or wildcard models are granted.

## Status
**IMPLEMENTATION VERIFIED ON AWS**
Live AWS backend testing and E2E evaluation completely verify this architecture.
