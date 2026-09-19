# Mandi Mitra Assumptions (Stage 2)

This document serves as the human-readable explanation of the numeric assumptions and parameters used by the deterministic business logic in Mandi Mitra.

The exact machine-readable values are maintained in: `backend/core/assumptions.json`

## Versioning
- **Current Version:** `1.0.0-demo`
- **Status:** PROVISIONAL / DEMO
- **Disclaimer:** The numeric assumptions below are placeholder values designed solely for the hackathon MVP to prove the calculation architecture works deterministically. They are NOT scientifically validated constraints.

---

## 1. Transport Cost Assumptions

We use a simple, deterministic distance-based model to estimate the cost for a farmer to transport their crop to a mandi.

### `demo_flat_rate_per_km_v1`
- **Rate:** `5.0` (INR)
- **Unit:** Cost per Kilometer (per quintal basis assumption)
- **Explanation:** This assumes a flat rate cost of 5 INR per km traveled. It ignores the fixed base-cost of hiring a vehicle and non-linear distance scaling, keeping the math transparent and easily reproducible for the hackathon demo.

---

## 2. Spoilage Decay Assumptions

We use a linear daily discount model. Because the system does not have physical access to the farmer's crop to measure exact spoilage, it uses the `harvest_age_days` (time since the crop was picked) as a proxy for value lost to decay.

### `demo_tomato_decay_linear_v1`
- **Discount Rate:** `15.0` (INR)
- **Unit:** Value lost per quintal, per day since harvest.
- **Explanation:** Tomatoes are highly perishable. This model assumes an aggressive, linear decay in market value of 15 INR for every single day the crop sits after being harvested. 

### `demo_potato_decay_linear_v1`
- **Discount Rate:** `2.0` (INR)
- **Unit:** Value lost per quintal, per day since harvest.
- **Explanation:** Potatoes are much hardier than tomatoes. The decay model assumes a very slight discount (2 INR per day) reflecting minor moisture loss or quality degradation over a short timeframe.

### `demo_onion_decay_linear_v1`
- **Discount Rate:** `3.0` (INR)
- **Unit:** Value lost per quintal, per day since harvest.
- **Explanation:** Onions store well if cured, but we assume a slight linear discount (3 INR per day) to penalize older stock in a daily-market setting.

---

## Modifying Assumptions
To adjust these values or add new crops, edit `backend/core/assumptions.json`. The `NetValueCalculator` dynamically loads and resolves these values at execution time.
