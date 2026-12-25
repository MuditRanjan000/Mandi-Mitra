# Pipeline Orchestration

## Overview
Mandi Mitra uses **AWS Step Functions** and **Amazon EventBridge** to orchestrate its serverless microservices architecture into a cohesive, deterministic, and autonomous pipeline. The orchestration executes on a daily schedule, transforming raw market data into actionable, localized SMS advisories for farmers.

## Schedule & Triggering
The pipeline is invoked automatically by an **Amazon EventBridge Schedule**:
*   **Cron Expression**: `cron(30 0 * * ? *)` (Translates to 06:00 IST daily)
*   **Target**: The `PipelineStateMachine` (AWS Step Functions).
*   **Purpose**: To run before farmers begin their market day, ensuring advisories reflect the most recently available market close data from the previous day.

## Orchestration Flow

The pipeline processes data through a predefined Sequence (and Map) of AWS Lambda functions. All dependencies are injected via standard JSON contracts between states.

### 1. Enumerate Active Farmers
*   **Lambda**: `FarmerDirectory` (Placeholder for future iteration, currently mocked by `test_pipeline_contracts.py` logic equivalent or single dummy event triggering the Map state).
*   **Action**: Supplies a list of registered farmers.
*   The State Machine uses a `Map` state (`ProcessFarmers`) to execute the pipeline concurrently for every farmer in the system.

### 2. Retrieve Market Data & Cache
*   **Lambda**: `MarketDataTool`
*   **Input**: `Farmer`
*   **Action**: Derives the candidate mandis based on the farmer's geography and crop. Checks the `MandiPriceCache` DynamoDB table and falls back to live queries from `AgmarknetClient` to get recent prices (today and a rolling history).
*   **Output**: Canonical list of `PriceObservation` elements.

### 3. Analytics (Net Value & Trend)
*   **State**: `CalculateAnalytics` (Parallel or Sequential)
    *   **Lambda**: `NetValueCalculator` 
        *   **Action**: Calculates standard transport costs and spoilage deductions to find estimated net return per mandi.
    *   **Lambda**: `TrendSignalTool`
        *   **Action**: Evaluates the historical time series of prices for each mandi to determine directional trend (`RISING`, `FALLING`, `FLAT`).

### 4. Evidence Assembly & Deduplication
*   **Lambda**: `BuildEvidence`
*   **Action**: Reconciles the output of both analytic tools, merging the `latest_obs_map` with net estimates and trends. Deduplicates observations so only the single latest closing price for each canonical `market_key` is represented.
*   **Output**: `EvidenceContract` containing `best_candidate_mandi` and `nearby_benchmark`.

### 5. Sufficiency Gate
*   **Lambda**: `SufficiencyGate`
*   **Input**: `EvidenceContract`
*   **Action**: Validates the minimum requirements of evidence:
    *   `minimum_mandis` (>= 2)
    *   `best_candidate_available` & `benchmark_available`
    *   `minimum_history` (history trends exist)
    *   `required_evidence_fresh` (max age < threshold)
*   **Output**: `is_sufficient` (Boolean) and list of rejection reasons.

### 6. Pipeline Fork (Choice State)
*   **Choice**: `CheckSufficiency`
    *   **If `is_sufficient == true`**: Transitions to `TimingDispatchAgent`.
    *   **If `is_sufficient == false`**: Transitions to `NoAction` (Pass state), skipping LLM invocation completely to save costs and avoid hallucination.

### 7. Advisory Generation & Grounding
*   **Lambda**: `TimingDispatchAgent`
*   **Input**: `EvidenceContract` (Strict JSON payload).
*   **Action**: Invokes the **Anthropic Claude Sonnet 4.6** LLM via AWS Bedrock (`global.anthropic.claude-sonnet-4-6` in `ap-south-1`). Uses the Converse API's Native JSON Structured output. Validates LLM reasoning via internal `GroundingValidator`.
*   **Output**: Structured Advisory containing recommendation and SMS text.

## Canonical Identity
Throughout the orchestrated states, the pipeline relies on a unified identity schema for markets:
`market_key = normalized(state + district + market)`
This prevents duplicate entries in the cache and ensures exact joins during `BuildEvidence`.

## Error Handling
*   **State Machine Catch Blocks**: Each Lambda step catches standard timeouts or unhandled errors. If a step fails with a critical error or returns a 400 statusCode, it halts processing for that specific farmer without impacting the concurrent execution for other farmers in the Map state.
*   **Fallback Behaviors**: As architected in the Stage 1 guidelines, failures default to silent skips (No Action) rather than sending erroneous or ungrounded advisories to farmers.
