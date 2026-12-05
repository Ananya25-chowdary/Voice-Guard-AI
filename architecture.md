# VoiceGuard AI — System Architecture & Technical Specification

## 1. Architectural Overview

VoiceGuard AI is a modular, invariant-verified compliance and safety monitoring platform built to audit autonomous AI voice-agent transcripts. All transcripts used in this repository are simulated/synthetic; no live PSTN telephony or speech-to-text hardware is claimed.

```
[REST API / CSV Upload]
         │
         ▼
[Layer 1: Validation & Speaker Turn Parser]
         │  (idempotency_key SHA-256 deduplication -> Conversations)
         ▼
[Layer 3: PII Detection & Redaction] ──► [Redacted Transcript & Audit Context]
         │
         ▼
[Layer 2 & 5: Deterministic Rules + SafetyPolicy Verification]
         │  (Negation guards, speaker attribution, multi-turn escalation)
         ▼
[Layer 4: Optional LLM Advisory Adapter] (Strictly POTENTIAL; never overrides rules)
         │
         ▼
[Layer 6: Risk Classifier (0-100)] ──► [Alerts + Append-Only AuditLogs + AgentPerformance]
         │
         ▼
[Layer 7: Human QA Investigation & Job Recovery UI]
```

## 2. Core Backend Modules

| Module | Path | Responsibility |
| :--- | :--- | :--- |
| Ingestion | `backend/app/services/ingestion.py` | REST/CSV/batch ingestion, deterministic `idempotency_key`, auto-registration of `VoiceAgents`, versioned analysis orchestration. |
| Safety Engine | `backend/app/services/safety_engine.py` | 7-layer hybrid pipeline: turn segmentation, Luhn-checked PII detection, contextual negation guards, multi-turn escalation checks, optional LLM adapter. |
| Policy Engine | `backend/app/services/policy_engine.py` | CRUD for configurable `SafetyPolicy` rules and deterministic bundle versioning (`pol-v<N>-<sha256_prefix>`). |
| Risk Classifier | `backend/app/services/risk_classifier.py` | Bounded 0–100 scoring into `SAFE`, `LOW RISK`, `MEDIUM RISK`, `HIGH RISK`, `CRITICAL` with human-readable reasons. |
| Alert Service | `backend/app/services/alert_service.py` | Mandatory alert creation for every `CRITICAL` violation (and HIGH/confirmed MEDIUM/failures), plus investigation workflow. |
| Audit Service | `backend/app/services/audit_service.py` | Append-only event writer with SHA-256 canonical hash and automatic PII redaction. |
| Reporting | `backend/app/services/reporting.py` | Live SQL aggregations for dashboard KPIs, agent rollups, and PII-redacted CSV report exports. |
| Batch Worker | `backend/app/workers/batch_worker.py` | Persistent `AnalysisJob` tracking, background task execution, and `retry_failed_job` recovery. |

## 3. Normalized Database Schema (10 Models)

1. **`admin_users`**: Salted PBKDF2-HMAC-SHA256 administrator credentials and RBAC metadata.
2. **`voice_agents`**: Registry of monitored autonomous agents (`agent_id`, department, model version).
3. **`conversations`**: Raw ingested transcripts stored separately from analyses, protected by unique `conversation_uid` and `idempotency_key`.
4. **`conversation_analyses`**: Versioned, non-destructive analysis runs (`run_number`, `is_latest`, `policy_version`, `engine_version`, `risk_level`, `safety_score`). Failed runs store `status='failed'` and `risk_level=NULL`.
5. **`violations`**: Individual evidence-backed findings with category, severity, `CONFIRMED`/`POTENTIAL` status, speaker attribution, and heuristic indicator score.
6. **`safety_policies`**: Configurable rules with version counter, `conditions_json`, and `is_mandatory` flag.
7. **`alerts`**: Investigation tickets linked to conversations, analyses, and violations.
8. **`audit_logs`**: Append-only immutable history protected by SQLAlchemy `before_update` and `before_delete` guards.
9. **`agent_performance`**: Daily per-agent rollups (`total_conversations`, `avg_safety_score`, `violation_rate`).
10. **`analysis_jobs`**: Batch/CSV/reprocess execution state and `failed_conversation_ids_json` for recovery.

## 4. Mandatory System Invariants

1. Unique `conversation_uid` assigned to every accepted conversation.
2. Idempotent deduplication prevents duplicate conversations under serial and concurrent submissions.
3. Every completed analysis has a valid classification in `{SAFE, LOW RISK, MEDIUM RISK, HIGH RISK, CRITICAL}`.
4. Every `CRITICAL` violation generates a linked `CRITICAL` alert.
5. PII (SSN, Luhn-valid cards, CVV, OTP/PIN, PAN, Aadhaar, IBAN, email, phone) is redacted in CSV exports, audit details, and JSON application logs.
6. Analysis failures set `status='failed'` and `risk_level=NULL`—never `SAFE`.
7. Every analysis records the active `policy_version` bundle identifier.
8. `AuditLog` entries are append-only; ORM updates/deletes raise `ValueError`.
9. Protected administrative endpoints require a valid Bearer JWT (`401` otherwise).
10. Empty/malformed inputs return structured validation errors or failed-analysis records without crashing.
11. Reprocessing appends a new `ConversationAnalysis` (`run_number + 1`) and preserves prior runs.
12. Failed/partial-failed `AnalysisJob` records capture failed IDs and recover via `POST /api/jobs/{job_uid}/retry`.

## 5. Scalability & Production Assumptions (100,000 Calls/Day)

- **Daily volume equivalence**: 100,000 calls/day averages ~1.16 calls/second sustained, or ~10–15 calls/second at 10x peak concurrency.
- **Measured local safety-engine throughput**: In-process 4-worker benchmark processed 100,000 synthetic conversations in **10.09 seconds (9,913.3 conversations/sec)** with P99 latency of **0.67 ms**.
- **Production vs. local distinction**: Local CPU-bound engine throughput does not include PostgreSQL network/disk I/O or external LLM latency. In production at 100K/day, horizontal worker processes backed by PostgreSQL connection pooling (PgBouncer), indexed queries (`ix_conversations_agent_ts`, `ix_analyses_conv_latest`), and asynchronous queue workers (`celery`/RQ or FastAPI background workers) keep database persistence well below peak capacity, provided external LLM advisory calls remain asynchronous or disabled for synchronous SLA paths.
