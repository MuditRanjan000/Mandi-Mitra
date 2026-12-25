# Mandi Mitra 🌿
> मंडी का भाव समझिए। बेचने का सही समय जानिए।
> Know the market. Know when to sell.

Mandi Mitra is a **Consumer-First, Voice-Enabled** decision support system designed specifically for smallholder farmers in India. It abstracts complex market data, price trends, and LLM reasoning into a single, highly accessible screen that farmers can understand in seconds.

The core principle is simple: **FARMER-FIRST**. The technology exists underneath the experience.

## ✨ The Farmer Experience
- **Language-First**: Onboarding asks the farmer for their preferred language (Hindi or English).
- **Voice-First**: A prominent "सुनें" (Listen) button delivers a conversational, locally understandable voice recommendation via Amazon Polly.
- **Low-Literacy Design**: Large text, clear icons, and short sentences.
- **No Unnecessary English**: When a regional language is selected, the primary interface contains no English jargon. Technical details are kept strictly secondary.

## 🎙️ Current Verified Languages
- **Hindi** (Text + AWS Polly Voice)
- **Indian English** (Text + AWS Polly Voice)

## 🌐 Regional Language Architecture (Planned)
The system is built on a scalable architecture designed to support India's diverse linguistic landscape. The deterministic decision engine generates language-neutral recommendations, which are then localized by a presentation layer.

*Planned regional language support:* Marathi, Punjabi, Bengali, Tamil, Telugu, Gujarati, Kannada, Malayalam, Odia.

## AWS Architecture
Mandi Mitra uses a 3-layer orchestration pipeline built on serverless AWS technologies:

**EventBridge** (Daily Trigger) → **Step Functions** (Orchestration) → **Lambda** (Domain Logic) → **Bedrock** (AI) → **Polly** (Voice) → **DynamoDB/S3** (Storage)

## Why Evidence-Grounded?
Large Language Models (LLMs) are probabilistic and prone to hallucination, which is dangerous for financial advice. Mandi Mitra enforces determinism:
- **Deterministic Pre-Processing**: Calculates transport net value and short-term trends using exact math.
- **Sufficiency Gate**: Ensures LLMs are ONLY invoked if hard data thresholds (e.g. recent market data, clear trends) are met. If evidence is insufficient, it safely defaults to **no-action** and 0 Bedrock/Polly calls are made.

## AI and Voice Stack
- **Amazon Bedrock:**
  - `TimingDispatchAgentFunction`: `anthropic.claude-sonnet-4-6` (Converse API, native JSON Schema structured output, least-privilege IAM).
  - `PhoneApiFunction`: `zai.glm-4.7-flash` (configured separately in the phone API handler).
- **Amazon Polly:** Natively synthesized Hindi (`hi-IN`) and English (`en-IN`) speech using the `Kajal` neural voice.
- **Audio Storage:** Stored securely in a private Amazon S3 bucket (`AudioBucket`).

## Frontend Demo Experience
The React+Vite frontend provides a credential-free public demonstration of the system.
> **Important Note:** The frontend **uses sample data** (`frontend/src/data/demo_fixture.json`, a saved AWS demo snapshot) and does **not** make live AWS API calls.
- It is **not** a live real-time AWS dashboard.
- The phone-call delivery is simulated (pre-generated audio playback), not live PSTN.

**Primary Live Demo (AWS Amplify):** https://main.d315ctni99woo6.amplifyapp.com
**Backup Demo (Vercel):** https://frontend-juw3p9c98-muditranjan000s-projects.vercel.app

## Local Setup & Development

**Backend Tests (Unit & Regression)**
```bash
export PYTHONPATH="${PWD}/backend"
python -m pytest tests/unit/ -v
```

**Frontend Demo (Local View)**
```bash
cd frontend
npm install
npm run dev
```

## Known Limitations
- The frontend **uses sample data** (`demo_fixture.json`), not a live backend connection.
- The **daily schedule (EventBridge rule) is off** (`Enabled: False` in `backend/template.yaml`) to prevent unintended recurring AWS costs.
- Voice delivery is simulated through web audio playback rather than an integrated PSTN phone call.
