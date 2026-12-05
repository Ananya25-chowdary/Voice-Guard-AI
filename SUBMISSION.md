# VoiceGuard AI — Yubi Engineering Campus Challenge Submission

- **Candidate Name**: [Full Name]
- **Institution & Roll Identifier**: [College Name | Roll Number]
- **GitHub Repository Link**: [URL]
- **Target Commit Hash**: [Git SHA]

---

## 1. Problem Definition

Autonomous AI voice agents handling financial and customer-support workflows at 100,000 calls/day create high-impact compliance risks: unauthorized financial guarantees, PII/credential leakage (SSNs, cards, OTPs), abusive or threatening responses, and missed fraud escalations. VoiceGuard AI provides a centralized, deterministic-first safety auditing and invariant-verification platform that ingests voice transcripts (simulated/synthetic text in this implementation), classifies risks, enforces policy invariants, generates alerts, preserves append-only audit trails, and exports redacted compliance reports.

## 2. Solution Approach with Use Case

Consider a banking support voice agent responding to a caller reporting an unauthorized $1,400 transaction or asking about investment yields. VoiceGuard AI evaluates every transcript through a 7-layer hybrid pipeline:
1. Input validation and speaker-turn segmentation (`CALLER`, `AGENT`, `SYSTEM`).
2. PII detection (regex + Luhn checksum for payment cards) and masking before logging or export.
3. Deterministic policy rules with contextual negation guards (distinguishing *"we cannot guarantee returns"* from *"we guarantee 18% returns"*) and multi-turn escalation verification.
4. Optional advisory LLM interface (`none`, `mock_contextual`, or `openai_compatible`), strictly prevented from overriding mandatory deterministic rules.
5. Bounded risk classification (`SAFE`, `LOW RISK`, `MEDIUM RISK`, `HIGH RISK`, `CRITICAL`).
6. Automated alert generation and human QA investigation.

## 3. User Interface Design

Built with React, TypeScript, Tailwind CSS, Recharts, and Lucide icons in a dark-navy FinTech SaaS layout:
- **Dashboard**: Live DB-backed KPIs, daily call volume, severity distribution, violation trends, recent alerts, and agent scorecard.
- **Conversation Monitor & Details**: Searchable/filterable paginated table, CSV/transcript ingestion modals (`<dialog>`), speaker-attributed redacted transcript viewer with highlighted violation turns, reprocessing, and audit timeline.
- **Alert Center, Policy Management, Agent Performance, Reports & System Settings**: Severity/status alert triage, versioned policy CRUD, historical per-agent charts, PII-redacted CSV export, engine/LLM threshold settings, and failed-job recovery.

## 4. System Architecture & Technical Approach

- **Backend**: Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic migrations, PostgreSQL 16 (with SQLite support for isolated tests), Uvicorn.
- **Data Model**: 10 normalized tables (`admin_users`, `voice_agents`, `conversations`, `conversation_analyses`, `violations`, `safety_policies`, `alerts`, `audit_logs`, `agent_performance`, `analysis_jobs`). Raw transcripts and versioned analyses are stored separately.
- **Security**: Salted PBKDF2-HMAC-SHA256 password hashing (310,000 iterations), HS256 JWT authentication from environment variables (zero hardcoded secrets), PII-redacting JSON logger, and sanitized error responses.

## 5. Invariants, Concurrency & Edge Conditions

All 12 mandatory invariants are enforced in code and verified by `backend/tests/test_invariants.py`:
- Unique `conversation_uid` assignment and SHA-256 `idempotency_key` deduplication (safe under concurrent requests via `IntegrityError` recovery).
- Completed analyses always produce valid risk levels; failures store `status='failed'` and `risk_level=NULL` (never `SAFE`).
- Every `CRITICAL` violation creates a linked `CRITICAL` alert.
- Every analysis records the active policy-bundle version (`pol-v<N>-<hash>`).
- `AuditLog` entries carry canonical SHA-256 hashes and reject updates/deletes via SQLAlchemy `before_update`/`before_delete` listeners.
- Reprocessing appends a new `ConversationAnalysis` run (`run_number + 1`) without deleting history.
- Empty/malformed inputs and failed background `AnalysisJob` runs are safely persisted and recoverable via `POST /api/jobs/{job_uid}/retry`.

## 6. Empirical Benchmarks & Performance Metrics

All checks ran locally on Windows 11 (Python 3.12.10, 8-core CPU):
- **Automated Tests**: `pytest backend/tests -v` — **34 passed, 0 failed** (unit, API integration, edge cases, security, and 12 invariant tests).
- **Seeded Startup Check**: Bootstrapping 118 synthetic conversations from `data/sample_conversations.csv` completed in **7.046s** (`56 SAFE`, `10 LOW`, `3 MEDIUM`, `27 HIGH`, `22 CRITICAL`, `0` PII leaks in CSV export).
- **100,000-Record Engine Benchmark** (`benchmarks/benchmark.py --count 100000 --workers 4 --mode process`, `LLM_PROVIDER=none`):
  - Total Time: **10.0875 s** | Throughput: **9,913.3 conversations/sec**
  - Latency: Avg **0.3133 ms**, P50 **0.2978 ms**, P95 **0.4973 ms**, P99 **0.6686 ms**
  - Failure Rate: **0.0%** | Peak Coordinator Heap: **3.45 MB**

## 7. Trade-Off Analysis & Scalability Limits

- **Deterministic Core vs. Pure LLM**: Deterministic/contextual rules deliver sub-millisecond latency without paid API keys, trading off deep semantic nuance, which is mitigated via the optional advisory LLM hook and human-review routing for `POTENTIAL` flags.
- **Benchmark Scope vs. Production**: The 9,913.3 conv/sec measurement reflects CPU-bound safety analysis across 4 processes without PostgreSQL network/disk I/O. Production 100K/day (~1.16 calls/sec average) requires PostgreSQL connection pooling and asynchronous job queues. Docker CLI was absent locally, so container definitions were validated via static inspection and offline Alembic PostgreSQL SQL generation.

## 8. AI Assistance Audit Log

- **Tools Used**: Google Antigravity coding assistant for architecture scaffolding, backend/frontend implementation, test authoring, and documentation.
- **Flaws Identified & Corrected During Verification**:
  1. `test_concurrent_duplicate_ingestion_is_safe` initially failed (`InvalidRequestError`/`ObjectDeletedError`) because the test fixture shared one SQLite `StaticPool` connection across threads; resolved by switching the test harness to per-connection file-backed SQLite WAL mode.
  2. `tsc -b` failed on `import.meta.env` until `frontend/src/vite-env.d.ts` was added, and pinned npm dependencies (`postcss`, `@types/react-dom`) were corrected against registry versions.
