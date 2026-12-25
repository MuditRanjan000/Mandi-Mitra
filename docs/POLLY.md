# Amazon Polly Integration (Stage 7) & Voice Abstraction

This document describes the voice generation architecture for Mandi Mitra, which uses a unified `VoiceProvider` abstraction to generate localized speech and store it in Amazon S3. For full details on the voice architecture, see `VOICE.md`.

## Architecture

```
TimingDispatchAgent
       │ (returns dispatch_result with SELL_TODAY/CONSIDER_WAITING)
       ▼
VoiceGenerator (Lambda)
       │ (reads language, determines provider via VoiceProvider interface)
       │ (providers: Polly, ElevenLabs, Sarvam)
       ├── SUCCESS: writes audio to S3, returns delivery={status: GENERATED}
       │
       └── FAILURE: catches TTS/S3 error (with Polly fallback), returns delivery={status: FAILED}
       ▼
RecommendationLogger
       │ (persists full evidence + delivery metadata)
```

## Supported Languages and Voice Selection

Mandi Mitra supports localized recommendation audio. The voice mapping is based on the farmer's registered language.

- **Hindi**: Maps to `hi-IN` (Providers: Polly, Sarvam, ElevenLabs)
- **English**: Maps to `en-IN` (Providers: Polly, Sarvam, ElevenLabs)
- **Marathi**: Maps to `mr-IN` (Providers: Sarvam)

By default, Amazon Polly uses the **Kajal** voice with the **neural** engine for Indian languages. The unified abstraction allows routing to Sarvam (`bulbul:v3`) or ElevenLabs for superior naturalness and code-mixed support.

## S3 Storage and Security Model

Audio files are stored in `AudioBucket` using deterministic keys to ensure idempotency:
`audio/{run_date}/{farmer_id}/recommendation.mp3`

### Security Model
- **Private Bucket**: `BlockPublicAccess` is strictly enabled (ACLs blocked, Bucket Policies blocked). The bucket is NOT public for the demo.
- **Encryption**: Server-Side Encryption (SSE-S3 AES256) is enabled by default.
- **Frontend Access**: The future frontend application should access audio via AWS temporary credentials or presigned URLs, NOT by making the bucket public.

## Failure and No-Action Behavior

**Insufficient Evidence / No Action**:
If `SufficiencyGate` fails (insufficient evidence) or `TimingDispatchAgent` decides `NO_STRONG_SIGNAL`, the Polly invocation is **skipped entirely** (`invocation count = 0`).

**Polly Failure Handling**:
If Amazon Polly is throttled or S3 fails to write, the `VoiceGenerator` catches the exception. It modifies the payload to include `delivery.status = FAILED` and passes it forward. The `RecommendationLogger` still logs the farmer's recommendation, ensuring the pipeline never loses a recommendation due to a transient TTS failure.

## Cost Considerations

Voice synthesis only scales with *actionable* recommendations, not total active farmers. By enforcing `SufficiencyGate` before voice synthesis, we guarantee AWS Polly is only charged for recommendations that clear the high confidence bar.

## Actual Verified AWS Behavior
- `polly:SynthesizeSpeech` action requires `Resource: '*'` in IAM (this is an AWS service-level requirement for this API).
- S3 bucket read/write operates under least privilege mapped to `AudioBucket` only.
