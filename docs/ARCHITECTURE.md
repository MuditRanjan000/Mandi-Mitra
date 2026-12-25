# Mandi Mitra Architecture

Mandi Mitra is a serverless application built on AWS, orchestrated via AWS Step Functions, with a strictly separated deterministic domain core.

## 3-Layer Logical Architecture
1. **AWS Adapter Layer:** AWS Step Functions orchestrate the pipeline and Lambda handlers (`app.py`) process incoming JSON events into strictly typed models.
2. **Domain Core Layer (`backend/core/`):** The pure Python deterministic business logic. Contains no AWS dependencies, executes extremely fast, and has 100% unit test coverage.
3. **Data/Integration Layer:** DynamoDB caching, S3 audio, and external AI calls (Bedrock/Polly).

---

## The Deterministic Domain (`backend/core/`)

To prevent logic duplication and ensure mathematical rigor, all calculations are centralized here. 

```mermaid
graph TD
    subgraph Market Data
        Agmarknet[Agmarknet data.gov.in] -->|HTTP| MarketDataTool[MarketDataTool Lambda]
        MarketDataTool -->|MarketDataQuery| AgmarknetClient[core/AgmarknetClient]
        AgmarknetClient -->|PriceObservations| MarketDataTool
    end

    subgraph Deterministic Core
        Input[PriceObservations] --> Trend[TrendSignalTool]
        Trend -->|TrendSignalResult| NVC[NetValueCalculator]
        NVC -->|NetValueResult| Builder[EvidenceBuilder]
        Builder -->|EvidenceContract| Gate[SufficiencyGate]
    end

    subgraph Reasoning Layer
        Gate -->|is_sufficient| TDA[TimingDispatchAgent]
        TDA -->|Strict JSON Schema| Bedrock[Bedrock: zai.glm-4.7-flash]
        Bedrock --> Validator[RecommendationValidator]
        Validator -->|Validated Recommendation| Action[Action/No Action]
    end
    
    subgraph Localization & Delivery
        Action -->|Language-Neutral Decision| Localizer[Presentation Localizer]
        Localizer -->|Hindi / Indian English| Polly[Amazon Polly]
        Localizer -->|Planned: Marathi, etc.| RegionalTTS[Regional TTS Adapter]
    end
    
    MarketDataTool --> Input
```

Note: While low-temperature inference is used for the LLM to reduce variability, Bedrock remains probabilistic. Determinism is enforced by the surrounding validation and evidence-processing layers (e.g., `RecommendationValidator`), not by the model itself.

### Regional Language Architecture (Planned)
The decision logic is completely separated from the presentation language. The deterministic engine calculates net value and trends, and the `TimingDispatchAgent` generates language-neutral conceptual reasons (e.g., `SELL_TODAY`).
- Currently, **Hindi** and **Indian English** presentation layers are verified using **Amazon Polly**.
- For regional languages (Marathi, Punjabi, Bengali, etc.), a **Regional TTS Adapter** will be introduced post-hackathon to route synthesized speech to specialized external providers, without duplicating the underlying business logic.

### `NetValueCalculator`
The canonical location for net realizable value estimates.
- **Methodology:** `net_estimate = modal_price - (distance_km * transport_rate) - (harvest_age_days * spoilage_discount)`.
- **Reasoning:** We use a simple flat-rate transport assumption and linear decay spoilage model. It is transparent and easy to reproduce. No LLMs are used here because financial estimation must be perfectly deterministic.

### `TrendSignalTool`
The canonical location for recent price history classification.
- **Methodology:** We filter out zero/negative prices, sort by date, and require a minimum of 3 valid distinct observations. We perform a Simple Linear Regression over elapsed days to extract a `slope`. We divide the slope by the mean price to get a `percentage change per day`. If the percentage change is `> 0.5%`, it's `RISING`. If `< -0.5%`, it's `FALLING`. Otherwise, it's `FLAT`.
- **Reasoning:** By using regression rather than just comparing the first and last day, the trend is robust against a single day's noisy data point. No ML or LLM is used because we need an explainable, deterministic statistical rule.

---

## AWS Infrastructure Skeleton (SAM)

The backend is deployed via AWS SAM (`template.yaml`).

### Storage
- **`FarmerProfiles` (DynamoDB):** Stores the farmer's ID, default crop, distance to mandis.
- **`MandiPriceCache` (DynamoDB):** Caches Agmarknet price responses by `mandi_id#crop` and `price_date` to prevent API throttling and reduce latency.
- **`RecommendationLog` (DynamoDB):** Audit log of daily recommendations per farmer.
- **`AudioBucket` (S3):** Stores synthesized voice mp3s for mobile client retrieval.

### Functions & The Shared Core
To support the `backend/core` package, all Lambda functions set their `CodeUri` to the root `backend/` directory, and specify their handlers via Python dot-notation (e.g., `functions.net_value_calculator.app.lambda_handler`). This ensures SAM packages the entire domain logic into the deployment artifact for every Lambda automatically.

### Orchestration
**`PipelineStateMachine` (Step Functions):** Runs on an EventBridge schedule. Executes a `Map` state over all active farmers, parallelizing the invocation of the 6 core tools in the correct logical sequence.
