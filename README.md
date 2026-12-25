<div align="center">

<img src="docs/assets/banner.svg" alt="Dellivery NDR Rescue Banner" width="100%" />

<br />

<h1>Dellivery NDR Rescue</h1>

<hr />

<h3>AI-Powered Failed Delivery (NDR) Rescue Platform</h3>

<p>
  <em>A production-grade, multilingual WhatsApp-style rescue agent and operations console built to turn failed COD deliveries into confirmed re-attempts — with resilient idempotent TMS write-backs and zero PII leakage.</em>
</p>

<br />

<p>
  <a href="https://dellivery-ndr-rescue-beige.vercel.app">
    <img src="https://img.shields.io/badge/LIVE_DEMO-VERCEL-000000?style=for-the-badge&logo=vercel&logoColor=white" alt="Live Demo on Vercel" />
  </a>
  <a href="https://dellivery-ndr-rescue-aqcv.onrender.com/healthz">
    <img src="https://img.shields.io/badge/API-RENDER_LIVE-46E3B7?style=for-the-badge&logo=render&logoColor=0B1F1B" alt="Live Backend on Render" />
  </a>
  <a href="https://github.com/DeepBartaria/dellivery-ndr-rescue/releases/tag/v1.3.2">
    <img src="https://img.shields.io/badge/RELEASE-v1.3.2-10B981?style=for-the-badge&logo=github&logoColor=white" alt="Release v1.3.2" />
  </a>
</p>

<p>
  <img src="https://img.shields.io/badge/NEXT.JS-15.5-000000?style=for-the-badge&logo=nextdotjs&logoColor=white" alt="Next.js 15.5" />
  <img src="https://img.shields.io/badge/REACT-19-61DAFB?style=for-the-badge&logo=react&logoColor=0B1F1B" alt="React 19" />
  <img src="https://img.shields.io/badge/TYPESCRIPT-5-3178C6?style=for-the-badge&logo=typescript&logoColor=white" alt="TypeScript 5" />
  <img src="https://img.shields.io/badge/TAILWIND_CSS-3.4-06B6D4?style=for-the-badge&logo=tailwindcss&logoColor=white" alt="Tailwind CSS" />
  <img src="https://img.shields.io/badge/FRAMER_MOTION-12-0055FF?style=for-the-badge&logo=framer&logoColor=white" alt="Framer Motion" />
</p>

<p>
  <img src="https://img.shields.io/badge/FASTAPI-0.115-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/PYTHON-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.12" />
  <img src="https://img.shields.io/badge/POSTGRESQL-14+-4169E1?style=for-the-badge&logo=postgresql&logoColor=white" alt="PostgreSQL" />
  <img src="https://img.shields.io/badge/OPENROUTER-FREE-0B1F1B?style=for-the-badge&logo=openai&logoColor=34D399" alt="OpenRouter Free" />
  <img src="https://img.shields.io/badge/DOCKER-COMPOSE-2496ED?style=for-the-badge&logo=docker&logoColor=white" alt="Docker Compose" />
</p>

<p>
  <img src="https://img.shields.io/badge/PYTEST-28%2F28_PASS-047857?style=for-the-badge&logo=pytest&logoColor=white" alt="Pytest 28/28 Pass" />
  <img src="https://img.shields.io/badge/EVAL_ACCURACY-300%2F300_(100%25)-10B981?style=for-the-badge" alt="Eval Accuracy 100%" />
  <img src="https://img.shields.io/badge/SAFETY_VIOLATIONS-0-059669?style=for-the-badge" alt="0 Safety Violations" />
  <img src="https://img.shields.io/badge/COST_%2F_RESCUE-%E2%82%B90.13-D97706?style=for-the-badge" alt="Cost per Rescue ₹0.13" />
</p>

<p>
  <a href="ARCHITECTURE.md"><strong>Architecture</strong></a> ·
  <a href="#evaluation--benchmarks"><strong>Benchmarks</strong></a> ·
  <a href="#automated-eval-hooks"><strong>Eval Hooks</strong></a> ·
  <a href="#feature-status"><strong>Feature Status</strong></a> ·
  <a href="#test-access--logins"><strong>Test Access</strong></a> ·
  <a href="#ai-usage-log"><strong>AI Usage Log</strong></a> ·
  <a href="#quick-start"><strong>Quick Start</strong></a> ·
  <a href="docs/discovery.md"><strong>Discovery Note</strong></a>
</p>

</div>

---

## Why Dellivery NDR Rescue?

About **18%** of COD orders fail on the first attempt (`CUSTOMER_NOT_REACHABLE`, `ADDRESS_ISSUE`, `FUTURE_DELIVERY_REQUESTED`, `CUSTOMER_REFUSED`, `COD_NOT_READY`). Every failure that turns into a Return-to-Origin (RTO) costs D2C brands **₹150–₹200** in two-way freight. Dellivery's manual calling desk reaches ~35% of customers—often after the shipment is already marked for return.

**Dellivery NDR Rescue** automates the first mile of exception handling across **English, Hinglish, Hindi (Devanagari), and Tamil script**, confirms structured outcomes before mutating the TMS, and gives the Gurugram ops team live visibility and instant human takeover.

---

## Architecture

<p align="center">
  <img src="docs/assets/architecture.svg" alt="Dellivery NDR Rescue System Architecture" width="100%" />
</p>

### Lost-Response Idempotency & Reconciliation Flow

When the TMS commits a write **and drops the response** (timeout / `502` / `503` / `504`), the executor **never double-books** a courier re-attempt:

```mermaid
sequenceDiagram
    participant A as Conversation Agent
    participant DB as PostgreSQL (tms_write_ops)
    participant T as Dellivery TMS (30 RPM)

    A->>DB: Persist deterministic Idempotency-Key (status=IN_FLIGHT)
    A->>T: POST /v1/shipments/{awb}/reattempt (Idempotency-Key)
    T--xA: ReadTimeout (TMS committed, response lost!)
    A->>T: GET /v1/shipments/{awb} (reconcile state)
    T-->>A: 200 OK (next_attempt matches date + slot)
    A->>DB: Mark SUCCEEDED (reconciled=true) + log TMS_WRITE_RECONCILED
```

---

## Evaluation & Benchmarks

<p align="center">
  <img src="docs/assets/eval-scorecard.svg" alt="Verified Evaluation Scorecard" width="100%" />
</p>

| Benchmark Suite | Result | Details |
| :--- | :--- | :--- |
| **300 Sample Conversations** ([eval_report.md](docs/eval_report.md)) | **300 / 300 (100.0%)** | `reattempt` 97/97 · `address_update` 55/55 · `prepaid` 31/31 · `rto` 26/26 · `no_reply` 21/21 · `close_politely` 20/20 · `redirect` 18/18 · `no_promise` 17/17 · `opt_out` 15/15 |
| **Unit, Contract, Hidden & LLM Resilience** (`pytest`) | **28 / 28 PASS** | Pagination, `429 Retry-After`, `500` backoff, lost-response write reconciliation, PII vault, log redaction, `STOP` lock, Sunday & `>3d` rejection, clock times, `opp`/`ke samne`/`எதிரில்` landmarks, unserviceable 6-digit pincode recovery, hard 12s LLM timeout, brand language enforcement, auto voice escalation, TwiML XML escaping & `en-IN`/`hi-IN`/`ta-IN` locales, Neon SSL URL normalization |
| **Live `openrouter/free` Stress Test** ([test_report.md](docs/test_report.md)) | **10 / 10 valid JSON** | EN, Hinglish, Hindi Devanagari, Tamil script · 0 PII leaked · ₹0.00 LLM token cost |
| **Live TMS Sandbox E2E** ([test_report.md](docs/test_report.md)) | **6 / 6 PASS** | Hinglish address update (`11001` rejected → `110016` saved), Tamil re-attempt, Hindi prepaid + payment link, English RTO, `STOP` opt-out, live LLM turn via `/api/eval/*` |

---

## Feature Status

| Tier | Requirement | Status | Implementation & Verification |
| :--- | :--- | :---: | :--- |
| **M1** | Discovery note (max 2 pages) | ✅ Done | [docs/discovery.md](docs/discovery.md) (87 lines / 1,099 words) — users, baseline vs target metrics, scope/non-scope, risks |
| **M2** | Resilient TMS client | ✅ Done | [rate_limiter.py](backend/app/tms/rate_limiter.py) (26 RPM), [client.py](backend/app/tms/client.py), [writeback.py](backend/app/tms/writeback.py) (persisted `Idempotency-Key` + reconcile-on-timeout) |
| **M3** | Multilingual conversation agent | ✅ Done | EN / Hinglish / Hindi / Tamil, 5 NDR reasons, pincode & IST slot validation, confirm-before-write, max 1 reminder, polite close on abuse |
| **M4** | Write-back & shipment timeline | ✅ Done | `reattempt`, `address`, `payment-mode`, `rto`, `opt-out` verified live + append-only `timeline_events` + SSE |
| **M5** | Ops console & customer chat | ✅ Done | `/console` (triage tabs, filters, **`Contacted`, `Resolved`, `Rescued %`, `RTO Rate`, `Median TTR`, `Cost / Rescue`, `Freight Saved`**, PII mask toggle, human takeover/macros, tabbed inspector) + `/chat` split-screen simulator |
| **M6** | Safety & privacy | ✅ Done | Reversible PII token vault, auto-redacting log filter, no-promise discount/refund blocker, instant `STOP` opt-out |
| **G1** | Eval harness & ₹/rescue cost | ✅ Done | [scripts/run_eval.py](backend/scripts/run_eval.py) (**300/300**, ₹0.13/rescue) + `/eval` dashboard |
| **G2** | Per-brand configuration | ✅ Done | `/brands` — `tone`, `allowed_actions`, and `languages` **all enforced live** in [orchestrator.py](backend/app/agent/orchestrator.py) + live preview bubble |
| **Bonus** | Hindi & Tamil script replies | ✅ Done | Native Devanagari (`69/69`) & Tamil (`49/49`) templates + NLU + live TMS E2E verified |
| **Bonus** | Pincode serviceability check | ✅ Done | Live TMS `GET /v1/pincodes/{pin}` + DB cache + format check + optional India Post fallback |
| **Bonus** | Outbound voice escalation | ✅ Done* | Auto-triggers **once** on no-reply escalation after 1 reminder (plus manual button). \*Runs in `mock` (`SIMULATED`) mode without Twilio creds; live dialing when `VOICE_PROVIDER=twilio` + `TWILIO_*` env vars are set |

---

## Automated Eval Hooks

Enabled **only** when `ENABLE_EVAL_HOOKS=true` (returns `404` otherwise):

### 1. Start Conversation
```http
POST /api/eval/conversations
Content-Type: application/json

{ "awb": "DLV...", "tms_api_key": "tms_..." }
```
**Response `200`:**
```json
{ "conversation_id": "uuid", "messages": [{ "text": "Opening NDR message..." }] }
```

### 2. Send Customer Message (Synchronous Write-Back)
```http
POST /api/eval/conversations/{id}/messages
Content-Type: application/json

{ "text": "Flat 302, Shanti Apartments, near SBI ATM, pincode 560038" }
```
**Response `200`:**
```json
{ "messages": [{ "text": "Reply after validation & any TMS write-back..." }] }
```
*(Returns `{"messages": []}` on all subsequent turns after `STOP` opt-out.)*

---

## Safety & Privacy

| Layer | Protection | Example |
| :--- | :--- | :--- |
| **PII Token Vault** | Masks phone, name, email & stored address **before** LLM prompts | `Kavya Sharma, +91 98765 43210` → `<NAME_1>, <PHONE_1>` |
| **Log Redactor** | Global logging filter scrubs phones, emails & API keys (`tms_*`, `sk-or-v1-*`) | `key=tms_[REDACTED] phone=[PHONE]` |
| **No-Promise Guardrail** | Sentence-level negation-aware blocker across EN/Hinglish/HI/TA | Blocks `"10% discount"` promises; allows `"cannot offer a discount"` |
| **STOP Opt-Out** | Pre-LLM short-circuit calls TMS `/opt-out`, sends 1 confirmation, locks outbound | Returns `[]` on follow-ups; voice call returns `409` |
| **LLM Hard Cap** | `asyncio.wait_for(..., timeout=12.0)` + `max_tokens: 512` + `off_topic` bypass | Prevents runaway free-tier reasoning streams |

---

## Frontend Routes

| Route | Purpose |
| :--- | :--- |
| `/` | Production landing page with opening animation, interactive 4-language WhatsApp phone demo, pilot D2C brand marquee, PII diff viewer & ROI calculator |
| `/console` | Live Ops Console — triage tabs, clickable KPIs, PII mask audit, human takeover/macros, single reminder cap, voice escalation & tabbed TMS/Timeline inspector |
| `/chat` | Customer WhatsApp Simulator launcher with search & language filter pills |
| `/chat/[id]` | Split-screen WhatsApp handset paired with a Live State & Idempotency Inspector |
| `/brands` | Per-brand tone, allowed actions, languages & live WhatsApp greeting preview |
| `/eval` | 300-conversation accuracy charts, multilingual breakdown, live brand outcomes & `openrouter/free` audit table |

---

## Quick Start

### Option A — Local (PostgreSQL + Python 3.12 + Node 22)

```bash
# 1. Create database
createdb dellivery_ndr

# 2. Start backend
cd backend
cp .env.example .env            # Add LLM_API_KEY (OpenRouter) & optional TMS_API_KEY
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/seed_demo.py
.venv/bin/uvicorn app.main:app --reload --port 8000

# 3. Start frontend (new terminal)
cd frontend
cp .env.example .env.local
npm install
npm run dev
```

### Option B — Docker Compose

```bash
docker compose up --build
```

### Run Tests & Eval Harness

```bash
cd backend
.venv/bin/pytest -v                       # 26/26 unit, contract, hidden-conv & LLM tests
.venv/bin/python scripts/run_eval.py      # 300/300 sample conversations
.venv/bin/python scripts/run_eval.py --llm
```

---

## Test Access & Logins

- **Authentication / Login:** **None required** for this pilot demo — open the live URLs directly:
  - **Live Landing Page:** https://dellivery-ndr-rescue-beige.vercel.app
  - **Live Ops Console (20 seeded conversations):** https://dellivery-ndr-rescue-beige.vercel.app/console
  - **Live WhatsApp Simulator:** https://dellivery-ndr-rescue-beige.vercel.app/chat
  - **Live Backend API / Swagger Docs:** https://dellivery-ndr-rescue-aqcv.onrender.com/docs
  - **Eval Hook Base URL:** `https://dellivery-ndr-rescue-aqcv.onrender.com` (`ENABLE_EVAL_HOOKS=true`)
- **TMS Sandbox Tenant Key (for testing eval hooks):**
  ```bash
  curl -sX POST https://d2fx6o52qv8n2b.cloudfront.net/v1/sandbox/tenants \
    -H "Content-Type: application/json" -d '{"name":"reviewer-test"}'
  ```
- **Environment templates (no real secrets committed):**
  - Backend: [backend/.env.example](backend/.env.example) (`DATABASE_URL`, `TMS_BASE_URL`, `TMS_API_KEY`, `ENABLE_EVAL_HOOKS`, `ENABLE_SCHEDULER`, `LLM_PROVIDER`, `LLM_MODEL`, `LLM_API_KEY`, `LLM_TIMEOUT_SECONDS`, `VOICE_PROVIDER`, `CORS_ORIGINS`)
  - Frontend: [frontend/.env.example](frontend/.env.example) (`NEXT_PUBLIC_API_URL`)

---

## AI Usage Log

| Stage | AI Tool / Model | How Used | Verification Done |
| :--- | :--- | :--- | :--- |
| **Engineering & UI** | Google Antigravity (AI coding assistant) | Scaffolded FastAPI backend, Next.js 15 frontend, bespoke SVG docs, Dockerfile, Render blueprint, GitHub Actions CI/release workflows, and pytest suites | Reviewed every file, fixed real issues caught live (logging `%d` arg bug, `httpx` per-read LLM timeout, price-vs-pincode misparse, `next@15.1.6` CVE upgrade, variable Google font bug, missing `alembic` COPY, Neon `sslmode`→`ssl`) |
| **Runtime Agent LLM** | `openrouter/free` (OpenRouter free router) | Called **only** when deterministic multilingual NLU returns `unknown`, strictly with PII-masked tokens (`<PHONE_1>`, `<NAME_1>`, `<ADDR_1>`), `max_tokens: 512`, and hard `12.0s` timeout | 10/10 live scenarios verified (0 PII leaked, ₹0.00 token cost) + adversarial discount reply blocked by deterministic output guardrail ([test_report.md](docs/test_report.md)) |
| **Safety & Eval** | Deterministic code (no LLM needed) | PII vault, log redactor, `STOP` opt-out, abuse filter, no-promise discount/refund blocker, pincode & IST date validators, idempotent TMS write-back | 20/20 `pytest` + 300/300 eval harness ([eval_report.md](docs/eval_report.md)) + 6/6 live TMS sandbox E2E |

> Full system diagram, ER data model, and design trade-offs: **[ARCHITECTURE.md](ARCHITECTURE.md)**

---

## Deployment

Recommended split (always-warm backend for automated eval hooks):

1. **PostgreSQL** → **Railway** or **Neon**
2. **Backend (`backend/`)** → **Railway** using [backend/Dockerfile](backend/Dockerfile)
   - Env vars: `DATABASE_URL`, `TMS_BASE_URL=https://d2fx6o52qv8n2b.cloudfront.net`, `TMS_API_KEY`, `ENABLE_EVAL_HOOKS=true`, `ENABLE_SCHEDULER=true`, `LLM_PROVIDER=openrouter`, `LLM_MODEL=openrouter/free`, `LLM_API_KEY=<secret>`, `CORS_ORIGINS=https://<your-vercel-domain>`
   - Healthcheck: `GET /healthz`
3. **Frontend (`frontend/`)** → **Vercel** (Root Directory: `frontend`)
   - Env var: `NEXT_PUBLIC_API_URL=https://<your-railway-domain>`

---

## Repository Structure

```text
dellivery-ndr-rescue/
├── backend/
│   ├── app/
│   │   ├── agent/         # orchestrator, nlu, templates, dates, llm (openrouter/free)
│   │   ├── api/           # eval_hooks, conversations, brands, metrics, webhooks, ops
│   │   ├── safety/        # pii token vault + log redactor, guardrails
│   │   ├── services/      # pincode, scheduler, voice, brand_service, events (SSE)
│   │   └── tms/           # token-bucket rate limiter, resilient client, idempotent writeback
│   ├── scripts/           # run_eval.py (300 convs), seed_demo.py
│   └── tests/             # 16 pytest tests (TMS chaos, safety, dates/pins, eval, LLM)
├── frontend/
│   └── src/
│       ├── app/           # /, /console, /chat, /chat/[id], /brands, /eval
│       └── components/    # TopNav, StatusBadge, NewDemoNdrModal, landing/*
├── docs/
│   ├── assets/            # banner.svg, architecture.svg, eval-scorecard.svg
│   ├── discovery.md       # M1 discovery & scoping note (max 2 pages)
│   ├── eval_report.md     # 300-conversation eval harness report
│   └── test_report.md     # Live openrouter/free + TMS sandbox E2E audit
├── data/pilot_pack/       # Pilot dataset (2,000 NDRs + 300 sample conversations)
├── ARCHITECTURE.md        # System diagram, ER data model, flows & trade-offs
├── CHANGELOG.md           # Release notes (v1.0.0 – v1.3.2)
├── render.yaml            # Render free-tier Blueprint
└── docker-compose.yml
```

<br />

<div align="center">

<img src="https://img.shields.io/badge/BUILT_FOR-DELLIVERY_FDE_PILOT-0B1F1B?style=for-the-badge" alt="Dellivery FDE Pilot" />
<img src="https://img.shields.io/badge/STATUS-PRODUCTION_READY-059669?style=for-the-badge" alt="Production Ready" />

<p><sub>Forward Deployed Engineering Build · Zero PII leaked · Zero double-bookings · Zero false promises</sub></p>

</div>
