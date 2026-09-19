# Data Source: Agmarknet (Data.gov.in)

This document describes the primary real-world data source for Mandi Mitra, retrieved from the Open Government Data (OGD) Platform India (`data.gov.in`).

## Official Source Details
- **Title:** Current Daily Price of Various Commodities from Various Markets (Mandi)
- **Source:** Directorate of Marketing and Inspection (DMI), Ministry of Agriculture and Farmers Welfare
- **API Endpoint:** `https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070`
- **Resource Identifier (UUID):** `9ef84268-d588-465a-a308-a864a43d0070`
- **Authentication:** `api-key` query parameter required (register on data.gov.in).

## Response Schema (Verified)
The JSON response contains an envelope with metadata (`status`, `total`, `limit`, etc.) and a `records` array.
Each record includes:
- `state`: String
- `district`: String
- `market`: String (This serves as the source market identifier/name)
- `commodity`: String
- `variety`: String
- `grade`: String
- `arrival_date`: String (Format: `DD/MM/YYYY`)
- `min_price`: Numeric/String
- `max_price`: Numeric/String
- `modal_price`: Numeric/String

## Filtering & Pagination
- **Filters:** We use explicit query parameters in the form `filters[field_name]=value`. Common filters: `state`, `district`, `commodity`, `market`.
- **Pagination:** Controlled via `limit` and `offset` query parameters.

## Freshness and Provenance
Mandi Mitra preserves the original data provenance.
- The `arrival_date` from the API is strictly parsed.
- A `fetched_at` timestamp is attached locally.
- **Freshness Policy:** If `arrival_date` is more than 2 days older than the current system time, the data is marked as `DataStatus.STALE`. Otherwise, it is `DataStatus.OK`. The application can decide to reject or warn on STALE data.

## Known Limitations
- The API is subject to standard government portal rate-limiting. Caching is mandatory in production.
- Occasional missing records or unexpected nulls can occur; the canonical client strictly validates and ignores invalid numerical entries (e.g. negative prices).
- The `market` name string is currently used as the canonical `mandi_id` within the observation. A future mapping table may be needed if Agmarknet changes spelling conventions.
