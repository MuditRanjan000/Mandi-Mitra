# Mandi Mitra - Frontend Demo Experience

This document outlines the architecture and execution of the Stage 8 Mandi Mitra frontend demo, built using React + Vite.

## Architecture & Data Flow

To meet the strict security requirement of zero browser credentials and keeping the S3 bucket private, this frontend uses a **Verified Demo Snapshot**.

**LIVE BACKEND:**
`Agmarknet → Lambda → DynamoDB → Bedrock → Polly → private S3`

**DEMO FRONTEND:**
Verified AWS recommendation snapshot + verified AWS-generated Polly audio snapshot.

> [!IMPORTANT]
> The demo data is a static snapshot of verified AWS-generated results. This is intentional for a secure, credential-free public demonstration.

## Demo Snapshot Generation

The script `scripts/generate_demo_fixture.py` acts as a local build/maintenance tool. It executes the following flow:
1. Connects to `RecommendationLog` using the developer's local AWS credentials.
2. Selects actual, previously verified records:
   - Hindi sufficient-evidence recommendation (`hi-IN`).
   - English sufficient-evidence recommendation (`en-IN`).
   - Insufficient-evidence / no-action recommendation (`SKIPPED_INSUFFICIENT_EVIDENCE`).
3. Downloads the real Amazon Polly generated audio `.mp3` files from the private `AudioBucket`.
4. Saves the audio locally to `frontend/public/demo-audio/`.
5. Emits a sanitized JSON fixture `demo_fixture.json` into the React source tree containing local static paths for the frontend to consume.

### Security
- The script uses local credentials which are **never** committed, written to files, or copied to the frontend.
- `AudioBucket` remains completely private (`BlockPublicAccess`).
- The React build consumes static files and has **no** AWS SDK dependencies or exposed API keys.

## Frontend UI

The frontend uses Vite, React, and Vanilla CSS. It is explicitly designed for a **Consumer-First, Farmer-Centric** experience, optimized for mobile (390 x 844), low-literacy users, and voice-first interaction.

### The 3 Core Views:

1. **Onboarding / Language Selection:** A simple entry point focusing on language preference ("आप किस भाषा में जानकारी चाहते हैं?"). It leads with Hindi and provides an English fallback. It lists planned regional languages but clearly marks them as such to avoid overclaiming.
2. **Farmer View (Primary):** The core decision interface. It contains NO unnecessary English when a regional language is selected.
   - **Crop & Date**
   - **Action** (Color-coded, obvious action like 🟢 आज बेचने पर विचार करें)
   - **Location** (📍 मंडी)
   - **Voice Delivery:** A massive `🔊 सुनें` button that plays the Amazon Polly MP3.
   - **Why?**: A simplified breakdown of price trends and estimated value.
   - **No-Action State:** Displays plain language explanations ("आज सलाह नहीं दी जा सकती।") when market data is insufficient, hiding JSON and technical errors.
3. **Technical / Judge View:** Hidden behind a "Show Details" accordion. This exposes the internal `EvidenceContract`, confidence scores, JSON payloads, and system architecture for technical review.

## Regional Language Architecture

Mandi Mitra strictly separates **deterministic decision logic** from **presentation language**. The recommendation is generated as a language-neutral conceptual action (e.g., `SELL_TODAY`). The presentation layer and TTS adapter localize the output. 

*Currently verified languages:* Hindi, Indian English.
*Planned languages:* Marathi, Punjabi, Bengali, Tamil, Telugu, Gujarati, Kannada, Malayalam, Odia.

## Running the Frontend

To view the demo locally:

```bash
cd frontend
npm install
npm run dev
```

To build for deployment (e.g., Vercel, Netlify, or static S3 hosting):

```bash
cd frontend
npm run build
```
The output in `dist/` is entirely self-contained and safe for public deployment.
