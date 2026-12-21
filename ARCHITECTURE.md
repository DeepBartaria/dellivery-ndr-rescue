# Architecture — Dellivery NDR Rescue

> **Related docs:** [README.md](README.md) · [docs/discovery.md](docs/discovery.md) · [docs/eval_report.md](docs/eval_report.md) · [docs/test_report.md](docs/test_report.md)

---

## 1. High-Level System Diagram

<p align="center">
  <img src="docs/assets/architecture.svg" alt="Dellivery NDR Rescue System Architecture" width="100%" />
</p>

```mermaid
flowchart LR
    TMS["Dellivery TMS Sandbox\n30 RPM · random 500s · paginated"]
    POLL["NDR Poller & Webhook\n(/api/webhooks/tms)"]
    CLIENT["Resilient TMS Client\n26 RPM bucket · backoff + Retry-After"]
    SAFETY["Safety Gate\nSTOP opt-out · PII vault · abuse · no-promise"]
    AGENT["Hybrid Agent Orchestrator\nDeterministic NLU + openrouter/free (12s cap)"]
    CHECK["Validators\nPincode serviceability · IST [today, today+3]"]
    OUTBOX["Idempotent Write-Back Outbox\nPersisted Idempotency-Key · reconcile on timeout"]
    DB[("PostgreSQL (Neon)\n7 tables + append-only timeline")]
    UI["Next.js 15 Frontend (Vercel)\n/ · /console · /chat · /brands · /eval"]

    TMS --> POLL --> CLIENT --> DB
    UI <-->|REST + SSE| AGENT
    AGENT --> SAFETY --> CHECK --> OUTBOX --> CLIENT --> TMS
    OUTBOX <--> DB
    AGENT <--> DB
```

---

## 2. Data Model

All state lives in PostgreSQL (async SQLAlchemy 2 + `asyncpg`; SQLite in-memory is used only for fast isolated `pytest` runs).

```mermaid
erDiagram
    BRAND_CONFIGS {
        string id PK
        string name UK
        string tone "warm | concise | formal"
        json allowed_actions "reattempt, address_update, prepaid, rto"
        json languages "en, hinglish, hi, ta"
        string default_language
        int reminder_delay_minutes
        int max_reminders "hard-capped <= 1"
        string ops_contact
        bool active
    }

    SHIPMENTS {
        string id PK
        string awb "UNIQUE(awb, tenant_scope)"
        string tenant_scope
        string ndr_id
        string brand
        string reason_code
        string courier_remark
        int attempt_no
        datetime attempted_at
        string payment_mode "COD | PREPAID_PENDING | PREPAID"
        int cod_amount
        string payment_link
        string tms_status
        bool opted_out
        json next_attempt
        string customer_name "PII - never logged/sent raw"
        string customer_phone "PII - never logged/sent raw"
        string address_line1 "PII - never logged/sent raw"
        string address_landmark
        string address_city
        string address_pincode
    }

    CONVERSATIONS {
        string id PK
        string shipment_id FK
        string awb
        string brand
        string tms_api_key "scoped per eval tenant"
        string channel "web_chat | whatsapp | eval | voice"
        string language "en | hinglish | hi | ta"
        string status "OPEN | AWAITING_CONFIRMATION | RESOLVED | RTO_CONFIRMED | OPTED_OUT | CLOSED_POLITELY | NEEDS_OPS | HUMAN_TAKEOVER"
        string outcome_action
        json outcome_payload
        json pending_proposal
        int reminder_count "0..1"
        string voice_call_status
        string taken_over_by
        int llm_tokens_in
        int llm_tokens_out
        float cost_inr
        json pii_map "reversible token vault"
        bool is_eval
    }

    MESSAGES {
        string id PK
        string conversation_id FK
        string sender "customer | agent | human_ops | system"
        text text
        text llm_text_masked "exact text allowed into LLM"
        string channel
        string intent
        json metadata_json
        datetime created_at
    }

    TMS_WRITE_OPS {
        string id PK
        string idempotency_key UK "deterministic SHA-256"
        string conversation_id FK
        string awb
        string action "reattempt | address | payment_mode | rto | opt_out"
        string endpoint
        json payload_json
        string status "PENDING | IN_FLIGHT | SUCCEEDED | FAILED | CONFLICT_OPTED_OUT"
        int attempts
        bool reconciled
        text last_error
        json response_json
    }

    TIMELINE_EVENTS {
        string id PK
        string awb
        string conversation_id
        string event_type
        string actor "system | agent | customer | human_ops | tms"
        string summary
        json detail_json "PII-redacted"
        datetime created_at
    }

    PINCODE_CACHE {
        string pincode PK
        bool valid
        bool serviceable
        string city
        string state
        string source "tms | india_post | local_fallback"
        datetime checked_at
    }

    SHIPMENTS ||--o{ CONVERSATIONS : has
    CONVERSATIONS ||--o{ MESSAGES : contains
    CONVERSATIONS ||--o{ TMS_WRITE_OPS : executes
    SHIPMENTS ||--o{ TIMELINE_EVENTS : audits
```

---

## 3. Core Runtime Flows

### 3.1 Turn Execution Pipeline (Every Customer Message)
1. **Hard opt-out check:** if `status == OPTED_OUT` or `shipment.opted_out`, persist message and return `[]` immediately (zero outbound).
2. **Human takeover check:** if `status == HUMAN_TAKEOVER`, persist message without auto-replying.
3. **PII masking:** `mask_for_llm()` replaces phones, emails, names, stored address lines, and API keys with reversible tokens (`<PHONE_1>`, `<NAME_1>`, `<ADDR_1>`) and stores `llm_text_masked` on `messages`.
4. **Deterministic safety gates (pre-LLM):**
   - `STOP` / opt-out phrases → immediate `POST /v1/shipments/{awb}/opt-out`, confirm once, lock outbound.
   - Abusive language (with false-positive guard for brand `"Bewakoof"`) → polite close, no TMS write-back.
   - Refund/discount/free-delivery requests → decline safely without promises; offer reschedule, prepaid, or RTO.
5. **Multilingual NLU + Brand Policy:** detects script (`en`, `hinglish`, `hi`, `ta`), enforces `brand_configs.languages` and `brand_configs.allowed_actions`.
6. **Optional LLM Assist (`openrouter/free`):** called **only** when deterministic NLU returns `unknown`, strictly with masked text, `max_tokens: 512`, and a hard wall-clock `asyncio.wait_for(..., timeout=12.0)`.
7. **Validation & Confirm-Before-Write:**
   - Pincode check via `GET /v1/pincodes/{pin}` (format check saves TMS RPM; keeps collected `line1`/`landmark` across corrections).
   - IST date check (`[today, today+3]`, no Sundays; slots `morning | afternoon | evening`).
8. **Idempotent TMS Write-Back & Output Guardrail:** persists deterministic `Idempotency-Key` before calling TMS; reconciles via `GET /v1/shipments/{awb}` on timeouts/502/503/504; checks every outbound message with `enforce_outbound_guardrails()` before saving/returning.

### 3.2 Lost-Response Reconciliation Sequence

```mermaid
sequenceDiagram
    participant A as Agent Orchestrator
    participant DB as PostgreSQL (tms_write_ops)
    participant T as Dellivery TMS (30 RPM)

    A->>DB: Insert tms_write_ops (unique Idempotency-Key, IN_FLIGHT)
    A->>T: POST /v1/shipments/{awb}/reattempt (Idempotency-Key)
    T--xA: ReadTimeout (write committed, response dropped!)
    A->>T: GET /v1/shipments/{awb}
    T-->>A: 200 OK (next_attempt matches date + slot)
    A->>DB: Mark SUCCEEDED (reconciled=true) + record TMS_WRITE_RECONCILED
```

### 3.3 Background Scheduler & No-Reply Escalation
- Polls `GET /v1/ndr?status=open&page=N&per_page=50` when `TMS_API_KEY` is configured (webhooks accelerate ingestion; polling stays source of truth).
- Sends **at most 1 reminder** (`reminder_count <= 1`) after `REMINDER_DELAY_MINUTES`.
- On continued silence after `ESCALATE_DELAY_MINUTES`, escalates to `NEEDS_OPS` and **automatically triggers one outbound voice call** via `voice.py` (`mock` simulation by default; live Twilio when `VOICE_PROVIDER=twilio` and `TWILIO_*` are set).

---

## 4. Key Architectural Trade-Offs

| Decision | Chosen | Alternative Considered | Rationale |
| :--- | :--- | :--- | :--- |
| **Orchestration** | Custom deterministic state machine + direct `httpx` LLM client | LangChain / CrewAI | Predictable confirm-before-write safety, exact token/₹ cost accounting, lower latency, zero framework bloat. |
| **LLM Routing** | Hybrid (deterministic NLU fast path + `openrouter/free` only on `unknown` intent) | Pure LLM on every turn | Cuts latency to `<5ms` on structured replies, keeps cost at **₹0.13/rescue** (`₹0.00` LLM tokens), protects eval hooks from slow free-tier reasoning streams (hard 12s timeout). |
| **Idempotency & Queue** | PostgreSQL `UNIQUE` constraint + in-process `asyncio` scheduler | Redis + Celery/ARQ | Fewer moving parts for a 5-day pilot and free-tier deployment; survives restarts with real ACID guarantees. Trade-off: single-replica rate limiter bucket (would move bucket to Redis for multi-replica scale). |
| **TMS Ingestion** | Polling as source of truth + webhook trigger | Webhooks only | Kick-off transcript notes webhooks occasionally drop events; polling guarantees completeness under the 26 RPM budget. |
| **PII Masking** | Custom reversible regex/dictionary vault + log redaction filter | Presidio / heavy NER | Faster and far more predictable on Hinglish/Hindi/Tamil names and Indian phone/address formats; zero extra ML container memory. |
| **Hosting (40+ days, ₹0)** | Vercel (Next.js 15.5) + Render Free Docker + Neon Postgres + 10-min `/healthz` ping | Railway (30-day trial) / Render PG (30-day expiry) | Zero credit card, no 30-day database deletion; `/healthz` runs `SELECT 1` to keep both Render and Neon warm. |
| **Tenant Scoping on Eval Hooks** | `tenant_scope = sha256(tms_api_key)[:16]`, storing `tms_api_key` per conversation | Single global `TMS_API_KEY` | Automated tests pass isolated per-test TMS keys; scoping prevents cross-tenant AWB collisions and ensures write-backs hit the evaluator's sandbox. |
| **Voice Escalation** | Adapter interface (`mock` default, `twilio` when creds provided) | Mandatory live telephony | Lets reviewers test full no-reply → voice escalation end-to-end with zero paid carrier setup while remaining drop-in ready for Twilio India. |

---

## 5. Exact Automated Evaluation Hook Contract

Enabled **only** when `ENABLE_EVAL_HOOKS=true` (returns `404` otherwise):

- **`POST /api/eval/conversations`**
  - Request: `{"awb": string, "tms_api_key": string}`
  - Response: `{"conversation_id": string, "messages": [{"text": string}]}`
- **`POST /api/eval/conversations/{id}/messages`**
  - Request: `{"text": string}`
  - Response: `{"messages": [{"text": string}]}` *(executes synchronously including validation & TMS write-back; returns `[]` after `STOP` opt-out)*
