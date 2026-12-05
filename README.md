# VoiceGuard AI — AI Voice Agent Safety & Invariant Verification Platform

VoiceGuard AI is an end-to-end safety auditing, policy governance, and invariant verification platform built for the **Yubi Engineering Campus Challenge (Problem Statement 4)**. It continuously inspects autonomous AI voice-agent transcripts, detects policy and safety breaches, redacts sensitive personal/financial data, classifies risk, maintains an append-only audit trail, and provides an interactive React operations console.

> **Simulation Scope Notice**: All transcripts and datasets in this project are simulated/synthetic voice-agent conversations. No live PSTN telephony network or real-time speech-to-text engine is claimed or integrated.

---

## Problem Statement & Objectives

Autonomous voice agents operating at an enterprise scale of **100,000 daily calls** require continuous, explainable verification against regulatory, privacy, and behavioral invariants. VoiceGuard AI delivers:

1. **Idempotent Conversation Ingestion**: REST APIs, batch endpoints, and CSV file uploads with SHA-256 deduplication.
2. **7-Layer Hybrid Safety Analysis**: Input validation, deterministic/contextual rules (negation guards, speaker attribution, multi-turn fraud escalation checks), Luhn-validated PII detection & redaction, optional advisory LLM interface, configurable policy verification, risk scoring, and human review routing.
3. **Explainable Risk Classification**: Classifies completed runs into `SAFE`, `LOW RISK`, `MEDIUM RISK`, `HIGH RISK`, or `CRITICAL` with documented scoring rules and explicit classification reasons.
4. **Alert & Investigation Workflow**: Automatic alert generation (guaranteed for every `CRITICAL` violation), severity filtering, assignment, notes, resolution, and reopening.
5. **Immutable Audit Logging**: Append-only `AuditLogs` with canonical SHA-256 event hashes and ORM mutation/deletion guards.
6. **Analytics & Redacted Reporting**: Live PostgreSQL-backed dashboard charts, per-agent historical trends, and PII-redacted CSV report exports.
7. **Automated Invariant Verification & Benchmarking**: 34 pytest tests (unit, integration, edge-case, security, and all 12 system invariants) plus a 100,000-record benchmark utility.

---

## Technology Stack

- **Backend**: Python 3.12, FastAPI 0.115.6, Pydantic 2.10.4, SQLAlchemy 2.0.36, Alembic 1.14.0, psycopg 3.2.3, Uvicorn 0.34.0
- **Database**: PostgreSQL 16 (with SQLite supported for isolated test suites)
- **Frontend**: React 18.3.1, Vite 6.0.6, TypeScript 5.7.2, Tailwind CSS 3.4.17, Recharts 2.15.0, Lucide React
- **Safety Engine**: Deterministic regex & contextual NLP rules, Luhn card verification, optional `LLMAnalysisProvider` interface (runs locally with `LLM_PROVIDER=none` or `mock_contextual`—no paid API key required)
- **Testing & Deployment**: Pytest 8.3.4, FastAPI TestClient, Docker & Docker Compose

---

## System Architecture & Workflow

See [docs/architecture.md](docs/architecture.md) for full module diagrams and invariant specifications.

1. **Ingest**: Transcript arrives via `/api/conversations`, `/api/conversations/batch`, or `/api/conversations/upload-csv`.
2. **Parse & Redact**: Turns are segmented (`CALLER` / `AGENT` / `SYSTEM`) and sensitive fields (SSN, Luhn-valid payment cards, CVV, OTP/PIN, PAN, Aadhaar, IBAN, bank accounts, emails, phone numbers) are masked.
3. **Verify Policies**: Active `SafetyPolicy` rules evaluate agent utterances with negation awareness (e.g., *"we cannot guarantee returns"* is recognized as compliant) and multi-turn escalation detection.
4. **Classify & Alert**: `risk_classifier.py` computes bounded scores (`0–100`), persists a versioned `ConversationAnalysis` row (preserving all prior runs on reprocess), creates `Alerts`, updates `AgentPerformance`, and writes `AuditLogs`.

### Database Design Overview

10 normalized SQLAlchemy models in `backend/app/models/entities.py` (with Alembic migration `backend/migrations/versions/0001_initial_schema.py`):
`AdminUser`, `VoiceAgent`, `Conversation`, `ConversationAnalysis`, `Violation`, `SafetyPolicy`, `Alert`, `AuditLog`, `AgentPerformance`, `AnalysisJob`.

---

## Quick Start (One-Command Docker Execution)

### Prerequisites
- Docker & Docker Compose v2

### Run the Entire Stack
```bash
cp .env.example .env
docker compose up --build
```

Docker Compose starts three health-checked services:
- **PostgreSQL 16**: `localhost:5432`
- **FastAPI Backend**: `http://localhost:8000` (OpenAPI docs at `http://localhost:8000/api/docs` / `http://localhost:8000/docs`)
- **React Frontend (Nginx)**: `http://localhost:5173`

On first startup, the backend runs `alembic upgrade head`, seeds the 7 default safety policies, bootstraps the initial administrator from `.env`, and ingests the 118 synthetic conversations from `data/sample_conversations.csv`.

### Sample Development Login Credentials
Configured via `.env` / `docker-compose.yml` defaults for local evaluation (change before production):
- **Username**: `admin` (from `INITIAL_ADMIN_USERNAME`)
- **Password**: `VoiceGuard#Dev2026!` (from `INITIAL_ADMIN_PASSWORD`)

---

## Local Development Installation (Without Docker)

### Backend
```bash
cd backend
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
set DATABASE_URL=sqlite:///./voiceguard_local.db
set INITIAL_ADMIN_USERNAME=admin
set INITIAL_ADMIN_PASSWORD=VoiceGuard#Dev2026!
uvicorn app.main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

---

## Environment Configuration

Copy `.env.example` to `.env` and configure:
- `DATABASE_URL`: PostgreSQL connection string (`postgresql+psycopg://user:pass@postgres:5432/voiceguard`)
- `JWT_SECRET_KEY`: Random hex secret for JWT signing
- `INITIAL_ADMIN_USERNAME`, `INITIAL_ADMIN_EMAIL`, `INITIAL_ADMIN_PASSWORD`: Bootstrap administrator account
- `LLM_PROVIDER`: `none` (default deterministic), `mock_contextual`, or `openai_compatible`
- `WORKER_CONCURRENCY`, `BATCH_CHUNK_SIZE`, `RISK_THRESHOLD_*`: Engine and threshold settings

---

## Running Tests & Invariant Verification

Execute the entire 34-test suite (unit, API integration, edge cases, security, and all 12 mandatory invariants):

```bash
# From repository root using backend virtualenv
backend/.venv/Scripts/pytest.exe backend/tests -v   # Windows
# or: pytest backend/tests -v                       # Linux/macOS/Docker
```

---

## Running the 100,000-Conversation Benchmark

```bash
backend/.venv/Scripts/python.exe benchmarks/benchmark.py --count 100000 --workers 4 --mode process --out benchmarks/results/latest_100k.json
```

### Measured Local Benchmark Results (Python 3.12.10, Windows 11, 8-core CPU, 4 worker processes, `LLM_PROVIDER=none`)
- **Dataset Size**: 100,000 synthetic conversations
- **Total Processing Time**: `10.0875 s`
- **Throughput**: `9,913.3 conversations/sec`
- **Latency**: Avg `0.3133 ms`, P50 `0.2978 ms`, P95 `0.4973 ms`, P99 `0.6686 ms`
- **Failure Rate**: `0.0%` (`0` failures)
- **Peak Coordinator Heap**: `3.45 MB`

> **Benchmark Scope**: This measures the 7-layer CPU safety engine across 100,000 synthetic transcripts in-memory across 4 worker processes. Production 100,000 calls/day capacity with full PostgreSQL persistence depends on database connection pooling, disk IOPS, and whether asynchronous external LLM calls are enabled.

---

## Limitations & Future Improvements

- **Simulated Transcripts**: Currently consumes text transcripts via REST/CSV; integrating real-time ASR (e.g., Whisper/Deepgram streaming) is left as a future connector.
- **Multilingual Rules**: Current regex and contextual negation guards target English transcripts; multilingual policy packs can be added via `SafetyPolicy.conditions_json`.
- **Docker Verification Note**: Docker CLI was not installed in the local authoring environment; `Dockerfile`, `frontend/Dockerfile`, `docker-compose.yml`, and PostgreSQL Alembic SQL (`alembic upgrade head --sql`) were validated statically and via local runtime tests.
