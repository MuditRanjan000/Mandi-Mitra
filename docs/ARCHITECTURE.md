# Mandi Mitra Architecture

Mandi Mitra V2 runs on a scheduled AWS Serverless pipeline.

## Core Services
- **EventBridge**: Triggers the daily pipeline.
- **Step Functions**: Orchestrates the Map state (one execution per farmer).
- **Lambda**: Individual stages of the pipeline:
  - `MarketDataTool`: Calls Agmarknet API.
  - `NetValueCalculator`: Deterministic calculator for net values.
  - `TrendSignalTool`: Deterministic trend calculator.
  - `SufficiencyGate`: Short-circuits run if data is insufficient.
  - `TimingDispatchAgent`: The single decision-making agent calling Bedrock.
  - `VoiceGenerator`: Calls Polly and saves to S3.
- **DynamoDB**:
  - `FarmerProfiles`: PK `farmer_id`
  - `MandiPriceCache`: PK `mandi_id#crop`, SK `price_date`
  - `RecommendationLog`: PK `farmer_id`, SK `run_date`
- **Amazon Bedrock (ap-south-1)**: Used by TimingDispatchAgent for generating the final recommendation in plain language, strictly bounded by the evidence.
- **Amazon Polly**: Synthesizes Hindi voice.
- **Amazon S3**: Stores audio files.

## Agent Distinction
- **Timing & Dispatch Agent**: Has decision authority (acts on evidence and cooldown). It is the only component referred to as an agent.
- MarketDataTool, NetValueCalculator, TrendSignalTool, SufficiencyGate: PURELY DETERMINISTIC tools. They are NOT agents.
