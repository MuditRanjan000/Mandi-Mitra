# MANDI MITRA V2 — HACKATHON-GRADE BLUEPRINT

### Verified before writing a single line of this document

| Claim | Status | Source / Note |
|---|---|---|
| First Commit runs Sept 17–20, 2026, online across India, judged from a submitted repo + ≤3-min YouTube video + writeup — **no live demo** | **FACT** | wemakedevs.org/aws/first-commit and /aws/rules, fetched live |
| "Your project has to use AWS, and your demo video has to show it. Naming AWS in the writeup alone is not enough." | **FACT** | wemakedevs.org/aws/rules |
| "Old projects do not count. Build something new once the clock starts." | **FACT** | wemakedevs.org/aws/rules — repo history is checked against event dates |
| Amazon Bedrock is generally available in `ap-south-1` (Mumbai) | **FACT** | AWS "What's New," May 2024 |
| Amazon Connect does not operate an India region; outbound calls to Indian numbers require an AWS Support "Special Phone Number Request" with a **2–6 week (up to 60 day)** turnaround, and local Indian CLI presentation is explicitly unsupported for outbound | **FACT** | AWS re:Post threads, AWS Connect outbound-calling-restrictions docs |
| Amazon Pinpoint is deprecated (end of support Oct 30, 2026); its SMS/voice/push APIs live on as **AWS End User Messaging** | **FACT** | AWS "Introducing AWS End User Messaging," AWS Pinpoint docs |
| Amazon Polly's Indian-language coverage is Hindi + Indian English (bilingual voices Kajal — neural — and Aditi/Raveena — standard). No confirmed Tamil, Marathi, Bengali, or other Indian regional-language voices | **FACT** | AWS Polly voice docs and "What's New" (2022) |
| data.gov.in's Agmarknet mandi-price dataset is a real, actively-used public API (resource ID `9ef84268-d588-465a-a308-a864a43d0070`), free with a self-serve API key | **FACT** | Multiple independent student/hackathon projects using this exact resource ID, data.gov.in listing |
| That specific Agmarknet resource occasionally shows reporting delays for individual mandis | **ASSUMPTION**, based on secondary sources (third-party trackers noting 1–2 day lag) — treat as a design input, not a guarantee | Not independently benchmarked by us |
| Exact AWS $ pricing at specific usage tiers | **NOT CLAIMED** — costs vary by region/usage; V2 describes cost *drivers*, not invented figures | — |

This table is why V2 no longer promises a live outbound phone call as the hackathon deliverable, drops Amazon Connect and Amazon Pinpoint from the MVP, and scopes voice output to Hindi/Indian English only. The core idea survives intact — it just no longer depends on something that, as of this week, AWS itself can't turn around in four days.

---

## 1. Executive Summary

Mandi Mitra is a scheduled, tool-using decision-support agent for small farmers selling perishable crops in India. Once a day, for each registered farmer, it pulls real mandi (market) prices from India's public Agmarknet dataset, computes an estimated net take-home value per nearby mandi using explicit, configurable, and clearly-labeled assumptions, checks whether the recent price trend and evidence quality justify saying anything at all, and — only when they do — produces a plain-language, vernacular explanation and a confidence-scored recommendation. Every recommendation carries a full evidence trail back to its raw inputs. Voice delivery (Amazon Polly) is real and working in the hackathon build; live outbound telephony to a farmer's actual phone is documented as a post-hackathon dependency with a verified, specific reason it isn't ready yet, and the demo shows the real generated audio through a simulated call rather than pretending otherwise.

## 2. Refined One-Line Pitch

A small, scheduled agent that watches real mandi prices for a farmer, and — only on the days the evidence actually supports it — says, in plain Hindi, "here's what the numbers suggest, and here's why."

## 3. Exact Problem Being Solved

A farmer growing a perishable crop (tomato, onion, etc.) has to sell within a narrow window and typically sells to the first buyer or nearest mandi reached, because comparing multiple mandis' prices — and knowing what those prices are actually worth after transport and spoilage risk — takes information access and time the farmer doesn't reliably have. Mandi Mitra doesn't solve the market; it closes a specific, narrow information gap at the moment a decision has to be made.

## 4. Target User

Small and marginal farmers of price-volatile perishable crops who sell through mandis rather than long-term contracts, most realistically reached through a trusted intermediary — a farmer-producer organisation (FPO), agricultural cooperative, or NGO field partner — who registers them, not a self-serve smartphone app they discover on their own.

## 5. Why Existing Solutions Don't Solve It

Agmarknet and eNAM already publish this price data publicly. The gap isn't data availability — it's that raw price tables require a smartphone, data, literacy, and daily initiative to check, and even then don't answer the real question ("what will I actually net, here, today, after getting it there?"). Nothing today converts this data into a specific, timely, low-literacy-friendly action.

## 6. What Makes Mandi Mitra Different

- No user-submitted content anywhere in the product — it runs on a schedule and decides on its own whether there's anything worth saying.
- It explicitly models — and shows its work on — the gap between sticker price and real take-home value.
- It has a designed silence: most days, for most farmers, the correct output is no message at all, and that's treated as a first-class outcome, not a bug.
- It keeps a hard line between what deterministic code computes and what the language model is allowed to say, and can prove it wasn't the LLM that invented a number.

## 7. Product Philosophy

**DATA → REASONING → ACTION**, not **USER → APP → CHATBOT**.

Nobody prompts this system. It observes public data on a schedule, reasons over evidence it can point to, and only acts (produces and, in production, delivers a recommendation) when the evidence clears an explicit bar. This shapes every architectural choice below.

## 8. Core User Journey

1. An FPO/NGO field partner registers a farmer once: crop, approximate location, 2–5 candidate mandis, language, rough harvest window.
2. Every morning, unprompted, the agent runs for that farmer.
3. Most mornings: nothing happens. The evidence didn't clear the bar, and that decision — with its reason — is logged.
4. On a morning it does clear the bar: a short, vernacular explanation and structured evidence are generated and stored; in the hackathon build, this is what the demo plays back. In a production deployment, this is what would be delivered as a call.
5. The farmer decides. The system never claims to decide for them.

## 9. MVP Feature Set

**Must Have**
- Real-data ingestion from the Agmarknet API for a farmer's crop across candidate mandis
- Deterministic, explicitly-labeled net-value estimation (price − transport-cost assumption − spoilage-discount assumption)
- Deterministic 7-day trend signal (not LLM-derived)
- Rule-based evidence-sufficiency gate (runs before any LLM call)
- Bedrock reasoning step that classifies into a constrained recommendation enum and writes a two-tier (farmer-facing / detailed) explanation, with a post-hoc check that it didn't invent a number
- Full evidence trail stored per run, per farmer
- Dispatch decision logic (confidence threshold + cooldown), including an explicit "no action" branch
- Amazon Polly audio generation of the farmer-facing explanation (Hindi / Indian English)

**Should Have**
- A minimal read-only evidence viewer (a static or lightly-dynamic page showing one farmer's latest evidence trail) — for judges, not farmers
- Partner-facing bulk farmer registration
- Cognito auth on that registration/viewer surface

**Optional**
- Multi-crop support beyond the 1–2 demo crops
- A second Indian language beyond Hindi, if a viable TTS path is confirmed in time

**Demo Only**
- A simulated "phone call" playback UI showing the real generated Polly audio — explicitly not a live PSTN call

**Post-Hackathon**
- Live outbound delivery via Amazon Connect and/or AWS End User Messaging, once the India telephony/DLT provisioning is actually in place
- Additional languages via a confirmed TTS path (possibly outside Polly)
- NGO dashboard with multi-partner accounts and outcome tracking

The project still tells its complete story with only the Must Haves built.

## 10. Recommendation Methodology

```
Raw Agmarknet fetch (Market Data Tool)
        │  tag data_status: OK / STALE / INSUFFICIENT
        ▼
Normalization
        │  drop malformed records, dedupe, validate required fields
        ▼
Deterministic net-value calculation
        │  price − transport_cost(distance, assumption table)
        │       − spoilage_discount(crop, days_since_harvest, assumption curve)
        │  every number tagged with which assumption produced it
        ▼
Deterministic 7-day trend signal
        │  simple statistical classification: RISING / FALLING / FLAT / INSUFFICIENT_HISTORY
        ▼
Rule-based sufficiency gate
        │  need ≥2 priced mandis AND ≥3 days of history, else STOP here → NO_ACTION, no Bedrock call
        ▼
Bedrock reasoning layer
        │  given ONLY the structured evidence object (not raw text)
        │  outputs: recommendation enum, confidence, short + detailed reason
        │  forbidden from introducing any figure not present in the evidence object
        ▼
Schema + grounding validation
        │  reject and retry once if JSON is malformed or references an unlisted number
        │  on repeated failure → NO_ACTION, logged as a reasoning failure, not guessed around
        ▼
Dispatch decision
        │  should_contact = confidence ≥ threshold AND cooldown has elapsed
        ▼
Voice generation (Polly) if should_contact
        ▼
Delivery (simulated for hackathon; live path is post-hackathon)
```

## 11. Recommendation Output Schema

```json
{
  "farmer_id": "string",
  "run_date": "YYYY-MM-DD",
  "crop": "string",
  "data_status": "OK | STALE | INSUFFICIENT",
  "evidence": {
    "candidate_mandis": [
      {
        "mandi_id": "string",
        "mandi_name": "string",
        "modal_price_per_quintal": 0,
        "price_date": "YYYY-MM-DD",
        "distance_km": 0,
        "excluded_reason": null
      }
    ],
    "net_value_estimates": [
      {
        "mandi_id": "string",
        "transport_cost_estimate": 0,
        "transport_cost_basis": "assumption:flat_rate_per_km_v1",
        "spoilage_discount_pct": 0,
        "spoilage_basis": "assumption:crop_decay_curve_v1",
        "net_price_estimate": 0
      }
    ],
    "best_mandi_id": "string",
    "nearby_benchmark_price": 0,
    "trend_7day": "RISING | FALLING | FLAT | INSUFFICIENT_HISTORY",
    "harvest_urgency": "LOW | MEDIUM | HIGH | UNKNOWN"
  },
  "recommendation": {
    "action": "SELL_TODAY | CONSIDER_WAITING | NO_STRONG_SIGNAL",
    "confidence": 0.0,
    "reason_short": "string — farmer-facing, plain language",
    "reason_detailed": "string — evidence-referencing, for the dashboard/judges"
  },
  "dispatch_decision": {
    "should_contact": false,
    "suppression_reason": "null | LOW_CONFIDENCE | COOLDOWN_ACTIVE | INSUFFICIENT_DATA | REASONING_FAILURE",
    "cooldown_until": null
  },
  "delivery": {
    "channel": "SIMULATED_DEMO | LIVE_CALL | NONE",
    "audio_s3_key": null,
    "status": "GENERATED | DELIVERED | FAILED | SKIPPED"
  },
  "disclaimers": [
    "This is decision support based on estimated costs and current market data, not a guarantee of profit or the objectively best outcome."
  ]
}
```

Note the enum deliberately avoids "this is the right day to sell" — it says `SELL_TODAY`, `CONSIDER_WAITING`, or `NO_STRONG_SIGNAL`, each paired with a confidence score and a disclaimer baked into the schema itself, not bolted on as an afterthought in prose.

## 12. Explainability / Evidence System

Every field in the schema above traces to one of three sources: a raw API value, a deterministic calculation with a named assumption basis, or a Bedrock explanation that is validated post-hoc to reference only numbers already present in the evidence object. The farmer hears `reason_short`. Judges (and, later, the farmer's FPO partner) can see `reason_detailed` plus the full evidence object — a genuine audit trail from raw data to spoken recommendation, not a black box.

## 13. Agent Architecture

Being precise about this matters, because it's a fair thing for judges to challenge.

**What is genuinely an agent:** the **Timing & Dispatch Agent** — the single component that observes the environment (today's evidence), maintains state across runs (the cooldown ledger, keyed by farmer), selects and invokes tools conditionally (it only calls Bedrock if the sufficiency gate passes), and decides on an action from a real option set that includes doing nothing. That loop — observe, maintain state, decide, sometimes act, sometimes deliberately don't — is what earns the word "agent."

**What is deliberately NOT called an agent:** the Market Data fetch, the net-value calculator, and the trend signal are plain deterministic functions/tools. They have no decision authority and no memory. Calling them "agents" would be the kind of inflation this review was meant to catch.

| Component | Tool it uses | Has decision authority? |
|---|---|---|
| Market Data Tool | Agmarknet API | No — pure fetch/normalize |
| Net-Value Calculator | Deterministic assumption tables | No — pure calculation |
| Trend Signal Tool | Deterministic statistics | No — pure calculation |
| **Timing & Dispatch Agent** | All of the above + Bedrock + DynamoDB cooldown state | **Yes** — decides act/wait/stay silent |

## 14. AWS Architecture

```
EventBridge (daily schedule)
        │
        ▼
Step Functions — Map state, one execution per active farmer
        │
        ├─▶ Lambda: Market Data Tool ──▶ Agmarknet API
        ├─▶ Lambda: Net-Value Calculator (deterministic)
        ├─▶ Lambda: Trend Signal Tool (deterministic)
        ├─▶ Lambda: Sufficiency Gate (deterministic; short-circuits to NO_ACTION)
        ├─▶ Lambda: Timing & Dispatch Agent ──▶ Amazon Bedrock (ap-south-1)
        │                                   ──▶ DynamoDB (cooldown read/write)
        ├─▶ Lambda: Voice Generator ──▶ Amazon Polly ──▶ S3 (audio)
        └─▶ DynamoDB: RecommendationLog (full evidence write)

(Should Have) Amplify-hosted evidence viewer, reading RecommendationLog
(Should Have) Cognito, gating the partner registration/viewer surface
```

Removed from V1: API Gateway (nothing external needs to call in for the Must-Have scope — an EventBridge-triggered internal pipeline doesn't need a public REST front door), Amazon Connect and Amazon Pinpoint (telephony risk, addressed in Section 18), Amazon Translate (Bedrock is asked to produce Hindi directly rather than translate a separate English draft, which is simpler and has one fewer place to introduce drift), OpenSearch (never load-bearing for this scope).

## 15. AWS Service Justification

**EventBridge** — What: fires the daily pipeline. Why: the workload is inherently once-a-day per farmer, not continuous; a cron-style trigger matches that shape exactly. Without it: you'd need a always-on process polling for "is it time yet," which is wasteful for a once-daily job.

**Step Functions** — What: orchestrates the multi-stage pipeline with a Map state for per-farmer isolation. Why: gives retries, error handling, and — critically — makes one farmer's data failure not block the batch, without hand-rolled control flow. Without it: a single Lambda chaining everything in code, with no visual audit trail and one bug taking down every farmer's run.

**Lambda** — What: hosts each pipeline stage. Why: each stage runs briefly, once a day, per farmer — the definition of a workload that shouldn't pay for idle compute. Without it: an always-on server for work that happens for seconds, once a day.

**DynamoDB** — What: stores the cooldown ledger and the full evidence log, keyed by farmer_id. Why: access pattern is simple, key-based lookups ("what did we last tell this farmer, and when") at spiky, once-daily-batch load — a strong fit for on-demand DynamoDB. Without it: a relational database provisioned for constant load that this workload never generates.

**Amazon Bedrock (ap-south-1)** — What: turns validated structured evidence into a vernacular, uncertainty-aware explanation and a constrained recommendation classification. Why: this is genuinely a language-generation and classification task, not a math task — and it's explicitly the *only* place in the pipeline an LLM is used, deliberately. Without it: no natural-language explanation, or a much weaker templated one.

**Amazon Polly** — What: synthesizes the farmer-facing explanation as speech (Hindi/Indian English, via the Kajal or Aditi bilingual voices). Why: the entire premise is voice delivery to a possibly-basic phone; Polly is the piece that makes that real rather than aspirational. Without it: no audio, and the differentiator collapses back into a text notification.

**S3** — What: stores generated audio files. Why: simple, cheap, durable object storage for files that are written once and read a few times. Without it: nowhere to put the audio Polly generates.

**(Should Have) Amplify Hosting + Cognito** — What: hosts a minimal partner registration/evidence-viewing surface, gated by login. Why: real go-to-market requires a trusted intermediary registering farmers, and someone needs to see the evidence trail besides the raw DynamoDB console. Without it: judges only see evidence via logs/CLI output, which still works for the hackathon but is less legible.

## 16. Database Design

**FarmerProfiles**
- PK: `farmer_id`
- Fields: `phone_number`, `crop`, `location` (district or lat/lon), `candidate_mandi_ids`, `language`, `harvest_start_date`, `registered_by`, `active`

**MandiPriceCache**
- PK: `mandi_id#crop`, SK: `price_date`
- Fields: `min_price`, `max_price`, `modal_price`, `fetched_at`, `source_status`
- Purpose: avoids re-fetching the same day's price repeatedly across farmers sharing a mandi/crop, and gives the trend tool its 7-day window without re-hitting the external API

**RecommendationLog**
- PK: `farmer_id`, SK: `run_date`
- Fields: the full evidence/recommendation/dispatch/delivery object from Section 11
- Doubles as the cooldown source: querying the latest entry where `should_contact = true` for a farmer tells the agent when it last actually spoke up — no separate cooldown table needed

**Access patterns covered:** point lookup of a farmer profile; range query of a mandi's last N days of prices; latest-N query of a farmer's recommendation history (for cooldown and for the evidence viewer); a daily scan (or, at larger scale, a GSI on `active=true` partitioned by region) to enumerate today's batch.

## 17. Failure & Safety Architecture

| Failure | Behavior |
|---|---|
| Agmarknet API unavailable/timeout | Fall back to last cached price in `MandiPriceCache`, flagged `STALE`; if too stale, that mandi is excluded from ranking |
| Malformed/missing price fields | Dropped during normalization; if too few valid records remain, `data_status = INSUFFICIENT` |
| One mandi missing today's price, others fine | That mandi excluded with a logged `excluded_reason`; ranking proceeds on the rest |
| Bedrock timeout/error | One retry; on repeated failure, `NO_ACTION` with `suppression_reason = REASONING_FAILURE` — never guessed around |
| Bedrock returns invalid JSON or references a number absent from the evidence object | Treated as a hallucination-guard failure — same fallback as above |
| Polly failure | Recommendation and evidence are still logged and viewable; `delivery.status = FAILED`, no audio, no call attempted |
| DynamoDB transient failure | Step Functions built-in retry/backoff; each per-farmer run is safe to retry since it's scoped to one farmer/date |
| Duplicate run for the same farmer/date | RecommendationLog keyed by `farmer_id#run_date` makes a second write idempotent/overwritable rather than a duplicate dispatch |
| One farmer's pipeline fails entirely | Step Functions Map state isolates it — the rest of the daily batch completes normally |

Guiding rule, stated once and enforced structurally rather than just in prose: **a bad recommendation is worse than no recommendation**, so every uncertain path above resolves to `NO_ACTION`, not a best-effort guess.

## 18. Voice Architecture

**Primary path (production, not hackathon-buildable this weekend):** Live outbound call via Amazon Connect or AWS End User Messaging Voice, speaking the Polly-generated explanation. Verified blocker: Amazon Connect does not support outbound calling to Indian numbers without an AWS Support "Special Phone Number Request," which carries a documented 2–6 week (up to 60-day) turnaround and unresolved local-CLI/TRAI compliance questions for outbound traffic — not something any team can clear inside a hackathon.

**Fallback path (hackathon deliverable):** Generate the real audio via Polly, store it in S3, and play it back in the demo video through a simulated phone-call UI (a ringing-phone shot, then the audio). The intelligence, the evidence, and the voice are all genuinely produced by the pipeline — only the transport (live PSTN call vs. played file) is simulated, and the demo says so rather than implying otherwise.

**Anti-spam:** a farmer is only contacted if `should_contact = true`, which requires confidence above threshold *and* the cooldown window (tracked via `RecommendationLog`) having elapsed since the last actual contact — not since the last run.

**Call conditions:** `SELL_TODAY` or `CONSIDER_WAITING` with sufficient confidence and passed cooldown. `NO_STRONG_SIGNAL`, any `NO_ACTION` suppression reason, or a fresh cooldown all result in silence.

**Failure handling:** covered in Section 17 — a failed Polly call still leaves a complete, viewable evidence record; nothing is dispatched on a failure.

## 19. Cost Architecture

No invented figures — actual AWS pricing depends on region and current rates, which we won't pretend to know precisely. What's stable is which components scale with usage and which don't:

- **Fixed/near-zero at rest:** Lambda, Step Functions, EventBridge, S3, and on-demand DynamoDB all cost close to nothing when idle, which matters because this workload runs in daily bursts, not continuously.
- **Scales with farmer count:** Lambda invocations, DynamoDB reads/writes, and — the two components actually worth watching — **Bedrock reasoning calls** and **Polly synthesis characters**, both of which are gated behind the sufficiency check so you're not paying to reason over evidence that was already insufficient.
- **At ~100 farmers:** one daily batch of ~100 lightweight pipeline runs; Bedrock/Polly usage only on the subset that clears the sufficiency gate and confidence threshold — a small fraction of runs, most days.
- **At ~1,000 farmers:** same shape, an order of magnitude more runs; `MandiPriceCache` starts meaningfully cutting duplicate Agmarknet calls for farmers sharing a mandi/crop, which is worth confirming is actually working at this scale, not just at 100.
- **At ~10,000 farmers:** this is where deliberate batching (grouping farmers by mandi/crop/region so a single price fetch serves many) and the `active=true` GSI (Section 16) stop being optional and become the design, and where a genuine cost review — including whatever any live telephony channel costs per contact — would need real numbers, not estimates.

The architecture doesn't assume unlimited scale is free; it's designed so the two genuinely variable costs (LLM calls, voice synthesis) are the ones already gated by the evidence-sufficiency logic, not the ones running unconditionally.

## 20. Hackathon Build Scope

The smallest version that still tells the complete story: EventBridge → Step Functions → the four deterministic Lambda stages → the Timing & Dispatch Agent (Bedrock + DynamoDB) → Polly → S3, seeded with 2 real crops and a handful of real mandi price histories, demoed via the simulated-call fallback with a brief, honest on-screen note about why it's simulated. No dashboard, no auth, no Amazon Connect attempt required to tell this story well — those are additions, not prerequisites.

## 21. 3-Day Build Plan

Ordered by risk, highest external dependency first — and since this hackathon's clock is already running as of this document, "Day 1" means "the next available block of time," not a fixed calendar day.

**Day 1 — Retire the highest-risk unknowns first**
- Register a data.gov.in API key (self-serve, fast) and confirm a real successful call against the Agmarknet resource for at least one crop/mandi
- Confirm Bedrock access in `ap-south-1` and run one real structured-evidence-in, JSON-out call end to end
- Confirm a Polly Hindi (Kajal) synthesis call produces real audio
- With all three confirmed working against real services (not mocks), the riskiest unknowns are closed on Day 1, not discovered on Day 3

**Day 2 — Build the pipeline**
- Market Data Tool, Net-Value Calculator, Trend Signal Tool, Sufficiency Gate — each as its own Lambda, each unit-tested against captured real API responses
- Timing & Dispatch Agent: Bedrock call with strict output schema, hallucination-guard validation, cooldown check against DynamoDB
- Wire all of it into a Step Functions Map-state state machine, triggered manually first, then by EventBridge

**Day 3 — Voice, evidence, and the demo**
- Polly generation wired to `should_contact = true` outputs
- Seed 2 real crops (tomato, onion recommended — genuinely volatile, so the trend signal has something to show) with real historical Agmarknet data pulled and cached
- Full dry run producing at least one real `SELL_TODAY` or `CONSIDER_WAITING` output with real audio
- (Should Have, if time remains) the minimal evidence viewer
- Record the demo per Section 23, push the repo, submit before the deadline on the hackathon's page

## 22. Testing Strategy

- **Unit:** exhaustive coverage of the Net-Value Calculator and Trend Signal Tool (fully deterministic, so exact expected outputs are possible and expected)
- **Integration:** the full Step Functions pipeline run against captured real Agmarknet fixtures (not synthetic data)
- **End-to-end:** at least one real, live run against the real Agmarknet API and real Bedrock/Polly calls before recording the demo — not simulated in the final rehearsal
- **Failure testing:** deliberately feed the pipeline a missing-price mandi, a stale-date response, and an API timeout, and confirm it resolves to the correct `NO_ACTION`/exclusion behavior in each case
- **Hallucination/invalid-output testing:** craft evidence objects designed to tempt Bedrock into citing a number that isn't present, and confirm the grounding check rejects it rather than passing it through
- **Data freshness testing:** feed a price record dated several days old and confirm `data_status = STALE` triggers correctly

## 23. Demo Strategy

Second-by-second, 3 minutes, video-only (per the hackathon's own rule that there's no live round):

**0:00–0:15 — The moment, not the mission statement.** A farmer looking at produce that has to move today. One sentence: they can't easily know if a mandi 30km away is paying meaningfully more, right now.

**0:15–0:35 — Real data, on screen.** Actual price figures pulled from the real Agmarknet API for the demo crop, across 2–3 real mandis, same day, visibly different.

**0:35–1:00 — The system working, unprompted.** A clean shot of the pipeline executing on its schedule — nobody is typing a question into anything.

**1:00–1:20 — The quiet moments, shown honestly.** One or two `NO_STRONG_SIGNAL` / cooldown outcomes flash by — the point being made explicitly: it doesn't talk every day, and that's deliberate.

**1:20–2:10 — The moment that lands.** The real generated Hindi audio plays over a simulated call UI, with an on-screen line making clear this is the real pipeline's real output, delivered live once telephony provisioning (documented, not hand-waved) is in place.

**2:10–2:40 — The evidence, briefly.** A quick on-screen look at the structured evidence object or the evidence viewer — the specific mandi, the labeled transport/spoilage assumptions, the trend, the confidence — proving the recommendation isn't a black box.

**2:40–3:00 — Close.** Architecture flash (EventBridge → Step Functions → Bedrock → Polly, Mumbai region), then back to the same farmer, now with a specific, sourced number instead of a guess.

Minimal source-code or dashboard screen time — the video's job is to show the system doing the thing, not the code that makes it do the thing.

## 24. Hardest Judge Questions

1. **Where exactly does the price data come from?** India's public Agmarknet dataset on data.gov.in, a specific verified resource ID, free self-serve API key.
2. **How reliable is the public API?** Generally reliable; secondary sources note occasional per-mandi reporting delays, which is exactly why the pipeline has an explicit `STALE`/`INSUFFICIENT` status rather than assuming freshness.
3. **What happens if data is delayed?** The affected mandi is excluded or the whole run resolves to `INSUFFICIENT_DATA` and stays silent — never a guess dressed up as a fact.
4. **How do you know the transport estimate is correct?** It doesn't claim to be correct — it's an explicitly labeled assumption from a configurable table, visible in the evidence trail, designed to be replaced by better data later.
5. **Why use an LLM at all if the math is deterministic?** Because the math isn't what the LLM does here — it turns validated structured evidence into a clear, vernacular, uncertainty-aware explanation and a constrained classification, which is a language task, not an arithmetic one.
6. **Why isn't this just a cron job?** Most of it is honestly just scheduled deterministic code — the one component that earns the word "agent" is the piece that maintains cross-run state and decides, including deciding not to act.
7. **What makes this an agent?** Section 13's definition: observes evidence, maintains state (cooldown), conditionally invokes a tool (Bedrock), and chooses from a real action set that includes silence.
8. **What happens when the recommendation is wrong?** It was never framed as a guarantee — it's decision support with a shown confidence score and disclaimer; being sometimes wrong is inherent to any market call, which is exactly why it's not sold as certainty.
9. **Why would a farmer trust a call from this system?** Realistically, they'd need to hear about it from an FPO/NGO they already trust, not a cold call from an unknown number — a real go-to-market dependency we're stating plainly, not glossing over.
10. **Why wouldn't WhatsApp be enough?** For smartphone owners with data, it could be — a reasonable future channel. The harder, underserved case this project targets is the farmer without a data plan or a smartphone, which voice-over-a-basic-call reaches and WhatsApp doesn't.
11. **What happens without internet on the farmer's end?** That's the point of voice delivery over a basic call — the internet dependency lives entirely on the backend, not the farmer's device.
12. **What happens if one mandi specifically has stale data?** It's excluded from that run's ranking with a logged reason; the others are still used.
13. **Why does this need AWS specifically?** Honestly, the orchestration pattern isn't AWS-exclusive — what is specifically useful here is Bedrock's managed model access in an India region, and serverless economics (EventBridge/Step Functions/Lambda scaling to zero) matching a workload that's genuinely bursty, once a day.
14. **Why Step Functions?** Per-farmer isolation via a Map state, plus built-in retry/error handling, instead of one Lambda hand-chaining every stage and one bug taking the whole batch down.
15. **Why DynamoDB?** Simple key-based access (farmer + date) at spiky, low, predictable load — a good match for on-demand capacity, not a relational database sized for constant traffic it'll never see.
16. **How expensive would this become at scale?** Section 19 — the two genuinely variable costs (Bedrock, Polly) are already gated behind the sufficiency/confidence logic, and batching becomes the explicit lever at higher farmer counts.
17. **What happens if telephony can't be provisioned?** This is the one we researched hardest: Amazon Connect can't currently place outbound calls to Indian numbers without a multi-week AWS Support approval, so the hackathon demo plays the real generated audio through a simulated call and documents live delivery as a specific, named post-hackathon dependency — not a hand-wave.
18. **How do you prevent spam?** Cooldown state keyed to the last actual contact (not the last run), plus a confidence threshold, plus a default outcome of silence.
19. **How do you prevent hallucinated recommendations?** Schema-validated output plus a grounding check that rejects any Bedrock output referencing a number not present in the evidence object, falling back to no action on repeated failure.
20. **How does the system handle insufficient evidence?** An explicit `INSUFFICIENT_DATA` state that short-circuits before Bedrock is ever called — the gate exists specifically so the LLM never reasons over data that isn't there.

## 25. Risks and Mitigations

| Risk | Mitigation |
|---|---|
| Live telephony not provisionable in time | Documented as a known, verified dependency; hackathon demo uses real audio over a simulated call, stated honestly |
| Agmarknet API reporting delays for a specific mandi | `STALE` status + exclusion logic, not silent use of old data |
| Bedrock inventing a figure | Grounding check against the evidence object; reject-and-fallback, not trust-and-hope |
| Over-promising farmer trust/adoption | Explicitly named as an intermediary-dependent go-to-market question in the judge Q&A, not asserted as solved |
| Scope creep back toward "12 services superficially" | Section 14/15 justify every retained service; nothing is added without a "what happens without it" answer |

## 26. Differentiation / Defensibility

The moat isn't the UI — it's the workflow: a system that knows when to stay quiet, a fully auditable evidence trail from raw price to spoken sentence, a hard architectural line between deterministic calculation and LLM-generated language, and a deliberate choice of the harder delivery channel (voice, zero-app, zero-data-plan) that most "for India" projects skip in favor of a web UI the team finds easier to build. Those are behavioral and architectural choices, not a coat of paint — genuinely harder to copy than a different frontend.

## 27. Post-Hackathon Roadmap

- Live delivery via Amazon Connect/AWS End User Messaging once the India provisioning path is actually cleared, with DLT-compliant sender registration where required
- A confirmed TTS path for languages beyond Hindi/Indian English (Polly doesn't currently cover most other Indian regional languages; worth investigating India's own Bhashini initiative or another TTS provider as a genuine follow-up, not assumed here)
- The NGO/FPO partner dashboard with real multi-partner accounts and outcome tracking
- Backtesting the recommendation methodology against multiple past seasons of real Agmarknet history before trusting it operationally
- Real farmer/partner pilot feedback feeding back into the transport-cost and spoilage-discount assumption tables

## 28. Final Recommended Tech Stack

Orchestration: Amazon EventBridge, AWS Step Functions (Map state)
Compute: AWS Lambda
Data: Amazon DynamoDB (on-demand)
AI: Amazon Bedrock (`ap-south-1`)
Voice: Amazon Polly (Hindi/Indian English neural + bilingual voices)
Storage: Amazon S3
(Should Have) AWS Amplify Hosting, Amazon Cognito
IaC: AWS SAM
External data: data.gov.in Agmarknet API

## 29. Final Folder Structure

```
mandi-mitra/
├── backend/
│   ├── functions/
│   │   ├── market-data-tool/
│   │   ├── net-value-calculator/
│   │   ├── trend-signal-tool/
│   │   ├── sufficiency-gate/
│   │   ├── timing-dispatch-agent/
│   │   └── voice-generator/
│   ├── statemachine/               # Step Functions Map-state definition
│   └── template.yaml               # SAM/IaC
├── frontend/                        # Should Have — evidence viewer + registration
│   ├── pages/
│   └── amplify.yml
├── docs/
│   ├── DATA_SOURCE.md               # Agmarknet resource ID, known limitations
│   ├── ASSUMPTIONS.md               # transport-cost & spoilage-discount tables, versioned
│   └── ARCHITECTURE.md
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── fixtures/                    # captured real Agmarknet responses
│   └── failure-cases/                # stale data, missing prices, malformed Bedrock output
└── README.md
```

## 30. FINAL ANTIGRAVITY MASTER PROMPT

```
You are acting as a senior full-stack engineer and AWS solutions architect building "Mandi Mitra" — a scheduled, tool-using decision-support agent for small farmers in India, deciding whether and where to sell perishable crops.

PROJECT CONTEXT:
This is a hackathon submission (AWS First Commit, WeMakeDevs) judged from a public repo, a ≤3-minute demo video that must SHOW AWS being used, and a short writeup. There is no live demo. The project must be built fresh during the event window — do not reuse or backdate any code.

CORE PHILOSOPHY: DATA → REASONING → ACTION, not USER → APP → CHATBOT. Nothing in this system is triggered by a user prompt. It runs on a schedule, reasons over evidence, and — critically — has a genuine "do nothing" outcome that is treated as a correct, expected result on most days, not a failure state.

VERIFIED CONSTRAINTS (do not design around these as if they weren't true):
- Amazon Connect cannot currently place outbound calls to Indian phone numbers without a multi-week AWS Support approval process. Do NOT attempt live outbound telephony in this build. Voice delivery must be implemented as: (a) real Amazon Polly audio generation, genuinely working, and (b) a clearly-labeled SIMULATED delivery path for the demo (e.g., playing the generated audio file through a mock call UI), with the live-call path documented in code comments and docs/ARCHITECTURE.md as a named post-hackathon dependency, not built.
- Amazon Polly's confirmed Indian-language coverage is Hindi and Indian English (bilingual voices "Kajal" [neural] and "Aditi"/"Raveena" [standard]). Do not assume or reference other Indian regional-language Polly voices without re-verifying first.
- Do not use Amazon Pinpoint (deprecated, end of support Oct 30, 2026). If any SMS/notification channel is needed, use AWS End User Messaging.
- Deploy Bedrock and other regional resources in ap-south-1 (Mumbai), which is confirmed GA for Bedrock.

EXACT REQUIREMENTS AND ARCHITECTURE:
Build exactly the pipeline described below — do not add services beyond this list without a documented reason:

1. AWS EventBridge — daily scheduled rule triggering the pipeline
2. AWS Step Functions — a state machine with a Map state, running one execution per active farmer, isolating per-farmer failures
3. AWS Lambda — one function per stage:
   a. MarketDataTool — calls the data.gov.in Agmarknet API (resource ID 9ef84268-d588-465a-a308-a864a43d0070) for a farmer's crop across their candidate mandis, normalizes and caches results in DynamoDB, tags data_status (OK/STALE/INSUFFICIENT)
   b. NetValueCalculator — PURELY DETERMINISTIC, no LLM call. Computes net_price_estimate = modal_price − transport_cost(distance, configurable table) − spoilage_discount(crop, days_since_harvest, configurable curve). Every output number must carry its basis (which assumption table/version produced it). Load assumption tables from a versioned config file, not hardcoded magic numbers.
   c. TrendSignalTool — PURELY DETERMINISTIC. Classifies the last 5-7 days of cached price history into RISING/FALLING/FLAT/INSUFFICIENT_HISTORY using simple statistics (e.g., percentage change or slope sign). No LLM.
   d. SufficiencyGate — PURELY DETERMINISTIC. If fewer than 2 priced mandis or fewer than 3 days of history are available, short-circuit the run to recommendation.action = NO_STRONG_SIGNAL / dispatch_decision.suppression_reason = INSUFFICIENT_DATA, and SKIP the Bedrock call entirely. This gate must run BEFORE any Bedrock invocation.
   e. TimingDispatchAgent — the one component with real decision authority. Reads the cooldown state from DynamoDB (the farmer's most recent RecommendationLog entry where should_contact = true). If the sufficiency gate passed, calls Amazon Bedrock with ONLY the structured evidence object (not raw text) as input, requesting strict JSON output matching the schema below. Validates the response: (i) is it valid JSON matching the schema, (ii) does every numeric value it references in reason_detailed actually appear in the input evidence object. On either validation failure, retry once with a stricter prompt; on repeated failure, fall back to NO_ACTION / suppression_reason = REASONING_FAILURE — never pass through unvalidated model output. Then applies the dispatch rule: should_contact = (confidence >= threshold) AND (cooldown has elapsed since last actual contact).
   f. VoiceGenerator — if should_contact is true, calls Amazon Polly with reason_short in the farmer's language (Hindi via Kajal/Aditi), stores the resulting audio in S3, logs an S3 key. This stage runs regardless of the (simulated) delivery channel, because the audio itself is the real deliverable being demonstrated.
4. Amazon DynamoDB — three tables exactly as specified below. Do not add a table without updating docs/ARCHITECTURE.md with its access pattern.
5. Amazon Bedrock (ap-south-1) — used ONLY inside TimingDispatchAgent, for evidence-grounded explanation generation and constrained classification. Never used for arithmetic, ranking, or any calculation NetValueCalculator or TrendSignalTool already does deterministically.
6. Amazon Polly — used ONLY inside VoiceGenerator.
7. Amazon S3 — stores generated audio files.
8. (Should Have, build only after 1-7 are working and tested) AWS Amplify Hosting + Amazon Cognito — a minimal partner-facing page for bulk farmer registration and a read-only evidence viewer for one farmer's RecommendationLog history.

DATABASE SCHEMA:
- FarmerProfiles: PK farmer_id. Fields: phone_number, crop, location, candidate_mandi_ids, language, harvest_start_date, registered_by, active.
- MandiPriceCache: PK mandi_id#crop, SK price_date. Fields: min_price, max_price, modal_price, fetched_at, source_status.
- RecommendationLog: PK farmer_id, SK run_date. Fields: the complete evidence/recommendation/dispatch_decision/delivery/disclaimers object (schema below). This table is also queried for the cooldown check — do not build a separate cooldown table.

RECOMMENDATION OUTPUT JSON SCHEMA (enforce this exactly, including the disclaimers field and the three-value action enum SELL_TODAY / CONSIDER_WAITING / NO_STRONG_SIGNAL — never a stronger claim than these):
[insert the exact JSON schema from Section 11 of the Mandi Mitra V2 blueprint here]

API CONTRACTS: This is an internally-orchestrated pipeline (EventBridge → Step Functions → Lambda). Do not build a public API Gateway front door for the Must-Have scope. If the Should-Have registration/viewer surface is built, it may use a Lambda Function URL or minimal API Gateway route behind Cognito — keep this separate from the core pipeline's IAM permissions.

FRONTEND REQUIREMENTS (Should Have only, build last): a partner registration form and a single-farmer evidence viewer, reading directly from RecommendationLog. No farmer-facing UI is required or expected — farmers are never users of any screen in this system.

AGENT BEHAVIOR: Only TimingDispatchAgent has decision authority. Document this distinction explicitly in code comments and in docs/ARCHITECTURE.md — do not label MarketDataTool, NetValueCalculator, or TrendSignalTool as "agents" anywhere in code, comments, or docs.

EXPLAINABILITY: Every field written to RecommendationLog must be traceable to either a raw API value, a named deterministic assumption, or a validated Bedrock output. Do not allow any field to be silently defaulted or fabricated.

ERROR HANDLING: Implement every failure behavior listed in Section 17 of the blueprint (API unavailable, malformed data, single-mandi staleness, Bedrock timeout/invalid output, Polly failure, DynamoDB transient failure, duplicate runs, partial batch failure). The default resolution for any unresolved uncertainty is NO_ACTION, never a best-effort guess. Write a failure-case test for each row in that table.

SECURITY: Least-privilege IAM roles per Lambda function (e.g., MarketDataTool should not have Bedrock invoke permissions; TimingDispatchAgent should not have direct Agmarknet API network access — enforce the pipeline's intended data flow through IAM, not just code discipline). If Cognito is built, no unauthenticated write access to FarmerProfiles.

COST CONTROLS: SufficiencyGate must run and be able to short-circuit BEFORE any Bedrock or Polly invocation, for every single run. Use DynamoDB on-demand capacity. Do not provision any always-on compute.

ENVIRONMENT VARIABLES: A documented .env.example covering the data.gov.in API key, AWS region, DynamoDB table names, S3 bucket name, and Bedrock model ID — no secrets committed to the repo.

IaC: AWS SAM template covering every resource above, deployable from a clean AWS account.

TESTS: Implement every item in Section 22 of the blueprint — unit tests for the two deterministic tools with exact expected outputs, integration test against captured real Agmarknet fixtures, at least one real end-to-end run (not mocked) before considering the build "done," explicit failure-injection tests, and a hallucination-guard test that deliberately tries to get Bedrock to cite an unlisted number and asserts it's rejected.

SEED/DEMO DATA: Seed 2 real crops (tomato and onion recommended) with real historical Agmarknet price data actually pulled from the live API during development — not fabricated. Include at least one seeded farmer scenario that produces a genuine SELL_TODAY or CONSIDER_WAITING result and at least one that correctly produces NO_STRONG_SIGNAL, so the demo can show both outcomes honestly.

DOCUMENTATION: README (setup including data.gov.in key registration, architecture, deployment), docs/DATA_SOURCE.md (the Agmarknet resource used and its known limitations), docs/ASSUMPTIONS.md (the versioned transport-cost and spoilage-discount tables, explicitly labeled as assumptions, not facts), docs/ARCHITECTURE.md (including the agent-vs-tool distinction and the verified telephony constraint and why it shaped the delivery design).

DEPLOYMENT: A single SAM deploy command provisioning everything from a clean account, staying within on-demand/free-tier-friendly limits.

VERIFICATION: After deployment, confirm — with real evidence, not assumed success — that: the EventBridge rule fires, the Step Functions execution completes for a seeded farmer, a real Agmarknet API call succeeds, a real Bedrock call returns valid schema-conforming JSON, a real Polly audio file lands in S3, and at least one seeded run correctly resolves to NO_STRONG_SIGNAL without ever calling Bedrock (proving the sufficiency gate actually gates).

IMPLEMENTATION RULE — MANDATORY:
Do not build everything at once. Work in this order, and after each stage: (1) implement it, (2) run its tests, (3) actually inspect the real output, (4) fix anything wrong, (5) verify it integrates with what came before, (6) only then move to the next stage.
Order: (1) IaC skeleton and DynamoDB tables, (2) MarketDataTool against the REAL Agmarknet API — confirm real data before proceeding, (3) NetValueCalculator with full deterministic test coverage, (4) TrendSignalTool with full deterministic test coverage, (5) SufficiencyGate with test cases for both pass and short-circuit, (6) TimingDispatchAgent's Bedrock integration — confirm a REAL Bedrock call and validate the hallucination guard before proceeding, (7) Step Functions Map-state wiring of stages 2-6, (8) EventBridge scheduling, (9) VoiceGenerator with a REAL Polly call producing REAL audio, (10) failure-case tests for every row in the Section 17 table, (11) [Should Have, if time remains] the partner frontend, (12) docs, (13) full deployment verification with real evidence at each checkpoint above.

Never fabricate a successful API response, AWS deployment result, Bedrock output, or Polly audio file to make a stage look "done." If a real external dependency is genuinely unavailable during development, implement and clearly test the fallback/failure path for it instead, and say so in the docs — do not simulate success.
```
