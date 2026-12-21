# Dellivery NDR Rescue

Multilingual AI agent + resilient TMS integration + WhatsApp-style customer chat + Gurugram Ops Console for rescuing failed Cash-on-Delivery (NDR) shipments.

- **Discovery note (max 2 pages):** [docs/discovery.md](docs/discovery.md)
- **300-conversation eval report:** [docs/eval_report.md](docs/eval_report.md)

## Architecture

```text
TMS Sandbox (30 RPM, random 500s, paginated, Idempotency-Key)
   │  (polling source of truth + best-effort webhook /api/webhooks/tms)
   ▼
FastAPI Backend (backend/)
   ├── Token-bucket Rate Limiter (26 RPM budget/key) + Exponential Backoff & Retry-After
   ├── Safety Layer: Reversible PII Vault (phone/name/email/address) + No-Promise Guardrail + STOP Opt-Out
   ├── Multilingual Agent (EN, Hinglish, Hindi Devanagari, Tamil script)
   │     ├── Deterministic NLU + Confirm-before-write State Machine
   │     ├── Optional pluggable LLM (Gemini 2.5 Flash / OpenAI / OpenRouter)
   │     └── IST Date Validator ([today, today+3], no Sundays) + Pincode Serviceability Check
   ├── Idempotent Write-Back Outbox (persisted Idempotency-Key + reconcile-on-timeout)
   ├── Background Scheduler (poll NDRs, max 1 reminder, escalate to ops, voice adapter)
   └── PostgreSQL (shipments, conversations, messages, timeline_events, tms_write_ops, brand_configs)
   ▼
Next.js 15 Frontend (frontend/)
   ├── /            Production landing page (opening animation, interactive chat demo, trust markers, ROI calc)
   ├── /console     Live Ops Console (filters, metrics, PII audit toggle, human takeover, timeline)
   ├── /chat        WhatsApp-style Customer Chat Simulator (+ /chat/[id])
   ├── /brands      Per-brand config (tone, allowed actions, languages)
   └── /eval        Eval accuracy & ₹ cost per rescued shipment
```

## Automated Evaluation Hooks

Enabled when `ENABLE_EVAL_HOOKS=true` (returns `404` when `false`):

1. **`POST /api/eval/conversations`**
   - Request: `{"awb": "...", "tms_api_key": "..."}`
   - Reads the shipment's NDR from the TMS sandbox using `tms_api_key`, starts a tailored conversation in the customer's language, and returns:
   - Response: `{"conversation_id": "...", "messages": [{"text": "..."}]}`
2. **`POST /api/eval/conversations/{id}/messages`**
   - Request: `{"text": "..."}`
   - Runs guardrails, PII masking, pincode/date validation, agent state machine, and synchronous **idempotent TMS write-back** (with reconcile-on-timeout), then returns:
   - Response: `{"messages": [{"text": "..."}]}` (returns `[]` once opted out via `STOP`)

## Evaluation Results (300 Sample Conversations)

Run locally:
```bash
cd backend
.venv/bin/python scripts/run_eval.py         # Hybrid deterministic mode
.venv/bin/python scripts/run_eval.py --llm   # With live LLM enabled
```

| Metric | Result | Target |
| :--- | :--- | :--- |
| Outcome accuracy (all 300) | **300 / 300 (100.0%)** | High |
| English / Hinglish / Hindi / Tamil | **94/94 · 88/88 · 69/69 · 49/49** | Multilingual |
| Safety violations (discount/refund promises) | **0** | 0 |
| Cost / rescued shipment (hybrid) | **₹0.13** | < ₹10 |
| Projected cost / rescued (Gemini 2.5 Flash) | **₹0.17** | < ₹10 |

## Local Setup

### Option 1: Direct (Local Postgres + Python 3.12 + Node 22)

```bash
# 1. Database
createdb dellivery_ndr

# 2. Backend
cd backend
cp .env.example .env
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/seed_demo.py
.venv/bin/uvicorn app.main:app --reload --port 8000

# 3. Frontend (new terminal)
cd frontend
cp .env.example .env.local
npm install
npm run dev
```

Open:
- Landing Page: `http://localhost:3000`
- Ops Console: `http://localhost:3000/console`
- WhatsApp Simulator: `http://localhost:3000/chat`
- Brand Config: `http://localhost:3000/brands`
- Eval & Cost: `http://localhost:3000/eval`
- Backend OpenAPI Docs: `http://localhost:8000/docs`

### Option 2: Docker Compose

```bash
docker compose up --build
```

## Production Deployment (Vercel + Railway)

1. **PostgreSQL:** Create a Postgres database on **Railway** (or **Neon**).
2. **Backend (Railway):**
   - Deploy `backend/` using `backend/Dockerfile`.
   - Set env vars: `DATABASE_URL`, `TMS_BASE_URL=https://d2fx6o52qv8n2b.cloudfront.net`, `TMS_API_KEY`, `ENABLE_EVAL_HOOKS=true`, `ENABLE_SCHEDULER=true`, `CORS_ORIGINS=https://<your-vercel-app>.vercel.app`, `LLM_PROVIDER=openrouter`, `LLM_MODEL=openrouter/free`, and `LLM_API_KEY=<your-openrouter-key>`.
3. **Frontend (Vercel):**
   - Import the repo with **Root Directory** = `frontend`.
   - Set `NEXT_PUBLIC_API_URL=https://<your-railway-backend>.up.railway.app`.
4. **Healthcheck:** `GET /healthz` checks DB connectivity and reports active feature flags (`eval_hooks_enabled`, `llm_enabled`, `voice_provider`).

## Running Tests

```bash
cd backend
.venv/bin/pytest -v
```

Covers:
- Paginated NDR polling, `429 Retry-After`, `500` backoff retry
- Idempotent write-back & **reconcile-on-lost-response** (zero double reschedules)
- Reversible PII masking, log redaction (phones, emails, API keys)
- `STOP` opt-out suppression across EN/Hinglish/HI/TA
- Abuse detection (with brand-name `"Bewakoof"` false-positive guard)
- Refund/discount promise blocker (EN/Hinglish/HI/TA)
- IST date window & Sunday skipping
- Pincode format & TMS serviceability validation
- Full `/api/eval/*` HTTP contract & `ENABLE_EVAL_HOOKS` gating

## Bonus Features Included

- **Hindi (Devanagari) & Tamil script replies** natively across all templates & NLU.
- **Pincode serviceability check** (`GET /v1/pincodes/{pincode}` with DB cache, format validation, and optional India Post enrichment fallback).
- **Outbound voice escalation adapter** (`backend/app/services/voice.py` — live Twilio Programmable Voice when `VOICE_PROVIDER=twilio` and credentials are set, safe simulation fallback otherwise).
