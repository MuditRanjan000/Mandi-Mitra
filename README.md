# Mandi Mitra — मंडी मित्र

Mandi Mitra is a GenAI-powered advisory service designed to help Indian farmers make data-driven decisions on where and when to sell their crops. By combining real-time Agmarknet data, transport costs, and spoilage estimates, it acts as an intelligent, voice-first broker.

## Development Status
**Stage 6 — Completed (AWS Step Functions Orchestration)**
- **Stage 1 (AWS SAM Skeleton):** Complete.
- **Stage 2 (Deterministic Tools):** Complete. 
- **Stage 3 (Real Agmarknet API):** Complete.
- **Stage 4 (Evidence & Sufficiency Gate):** Complete. 
- **Stage 5 (Amazon Bedrock Integration):** Complete. 
- **Stage 6 (Step Functions / Pipeline):** Complete.

*Note: Live AWS Bedrock testing and full pipeline execution is paused pending AWS credentials.*

## Architecture
See [ARCHITECTURE.md](docs/ARCHITECTURE.md) and [ORCHESTRATION.md](docs/ORCHESTRATION.md) for a detailed breakdown of the 3-Layer AWS architecture, Step Functions pipeline, and centralized domain logic. Note that while low-temperature inference is used for the LLM to reduce variability, Bedrock remains probabilistic. Determinism is enforced by the surrounding validation and EvidenceContract layers, not by the model itself.

## Setup & Local Development
1. Clone the repository.
2. Ensure you have Python 3.11+ installed.
3. To run the full unit test suite for the deterministic logic:
   ```bash
   export PYTHONPATH="${PWD}/backend"
   python -m unittest discover -s tests -p "test_*.py"
   ```
4. To validate the AWS SAM template locally:
   ```bash
   cd backend
   sam validate --region ap-south-1 --lint
   ```
