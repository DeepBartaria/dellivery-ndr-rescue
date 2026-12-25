# Changelog

All notable changes to **Dellivery NDR Rescue** are documented in this file.

## [v1.3.2] — 2026-12-25
- Escaped TwiML `<Say>` XML in [voice.py](backend/app/services/voice.py) (prevents malformed XML errors on brands/AWBs containing `&`, `<`, or `>`) and added Indian locale tags (`en-IN`, `hi-IN`, `ta-IN`).
- Added unit tests in `backend/tests/test_voice_twiml.py` (**28/28 `pytest` passing**).

---

## [v1.3.1] — 2026-12-22
- Documented observed live TMS sandbox findings (intermittent `500` on `/v1/pincodes/999999`, `409 OPTED_OUT` handling, `payment_link` relay) in [docs/discovery.md](docs/discovery.md).

---

## [v1.3.0] — 2026-12-21

**Live Frontend (Vercel):** https://dellivery-ndr-rescue-beige.vercel.app  
**Live Backend / Eval Hooks (Render):** https://dellivery-ndr-rescue-aqcv.onrender.com  
**Healthcheck:** https://dellivery-ndr-rescue-aqcv.onrender.com/healthz

### Added
- **[ARCHITECTURE.md](ARCHITECTURE.md):** System diagram, complete Mermaid ER data model (7 tables), runtime flows, lost-response reconciliation sequence, and architectural trade-offs.
- **README upgrades:** Test access/no-login guide, `.env.example` reference, updated feature status matrix, and transparent AI Usage Log.
- **Hidden-conversation regression suite** (`backend/tests/test_hidden_conversations.py`) and gap-closure tests (`backend/tests/test_gaps_closed.py`).
- **Auto-release workflow** (`.github/workflows/release.yml`) to auto-publish green `Latest` GitHub Releases on `v*` tags.

### Fixed & Hardened
- **M5:** Added explicit **`Resolved`** KPI card to the Ops Console strip (7 responsive cards).
- **G2:** Enforced per-brand `languages` in `orchestrator.py` with fallback to `default_language` and `BRAND_LANGUAGE_FALLBACK` timeline event.
- **Bonus:** `send_single_reminder()` now automatically triggers outbound voice escalation **once** when a no-reply customer escalates to `NEEDS_OPS`.
- **Unseen conversations:** Added weekday/Sunday detection (`ravivar`, `रविवार`, `ஞாயிறு`), `>3 day` out-of-window rejection (`next week`, `in 5 days`, `agle hafte`), clock-time parsing (`10 am`, `post lunch`, `6 pm`, `after 5`), expanded landmarks (`opp`, `opposite`, `behind`, `beside`, `ke samne`, `के सामने`, `எதிரில்`), and broader `STOP`/abuse/discount variants.

### Verification
- **26 / 26 `pytest` passed** (`3.70s`)
- **300 / 300 (100.0%)** eval harness · **0 safety violations** · **₹0.13 / rescue**
- Live Render `/healthz` (`db: up`, `eval_hooks_enabled: true`, `llm_provider: openrouter`) & live Vercel `/`, `/console` all **HTTP `200`**

---

## [v1.2.0] — 2026-12-21
- Added `.github/workflows/release.yml` to auto-publish latest GitHub Releases on `v*` tag pushes.

---

## [v1.1.0] — 2026-12-21

**Live Frontend (Vercel):** https://dellivery-ndr-rescue-beige.vercel.app  
**Live Backend / Eval Hooks (Render):** https://dellivery-ndr-rescue-aqcv.onrender.com  
**Database:** Neon Serverless PostgreSQL (20 seeded conversations, 10 brands)

### Added
- Render Blueprint ([render.yaml](render.yaml)) for zero-cost 24/7 Docker hosting.
- 10-minute keep-alive GitHub Actions workflow ([.github/workflows/keep-alive.yml](.github/workflows/keep-alive.yml)) to keep Render and Neon warm.
- Automatic Neon `asyncpg` SSL URL normalization (`sslmode=require` → `ssl=require`, strips `channel_binding`) with unit tests (`backend/tests/test_config.py`).

### Fixed
- Removed unused `alembic` COPY lines from `backend/Dockerfile` for clean Render Docker builds.
- Dropped explicit static `weight` arrays on variable Google fonts (`Bricolage_Grotesque`, `JetBrains_Mono`) in `frontend/src/app/layout.tsx` for `next@15.5.31` compatibility on Vercel.
- Wired Vercel Production `NEXT_PUBLIC_API_URL` directly to the live Render backend and verified CORS headers + all routes HTTP `200`.

### Verification
- **18 / 18 `pytest` passed**
- **300 / 300 (100.0%)** on `backend/scripts/run_eval.py` · **0 safety violations** · **₹0.13 / rescue**
- Live Render `/healthz` (`db: up`, `eval_hooks_enabled: true`, `llm_provider: openrouter`) + live Vercel `/`, `/console`, `/chat`, `/brands`, `/eval` all HTTP `200`

---

## [v1.0.0] — 2026-12-21

**Live Frontend (Vercel):** https://dellivery-ndr-rescue-beige.vercel.app

### Added
- **Discovery & Scoping ([docs/discovery.md](docs/discovery.md)):** Users, baseline vs. 4-week pilot metrics (RTO 31% → <24%, re-attempt >70%, median TTR <2h, <₹10/rescue), scope/non-scope, and risks.
- **Resilient TMS Client (`backend/app/tms/`):** Per-key async token-bucket rate limiter (26 RPM buffer below 30 RPM cap), `Retry-After` on `429`, exponential backoff with jitter on `5xx`, pagination, `Idempotency-Key` outbox persisted in PostgreSQL, and **reconcile-on-timeout** (`GET /v1/shipments/{awb}`).
- **Multilingual NDR Agent (`backend/app/agent/`):** Supports **English, Hinglish, Hindi (Devanagari), and Tamil script** across all 5 NDR reason codes, IST delivery date validation (`[today, today+3]`, excluding Sundays), pincode serviceability check with cache, confirm-before-write state machine, max 1 reminder cap, polite abuse closure, and `openrouter/free` hybrid LLM assist (₹0.00 token cost).
- **Safety & Privacy (`backend/app/safety/`):** Reversible PII token vault (phone, name, email, stored address), automatic log redaction filter (`tms_*`, `sk-or-v1-*`), sentence-level no-promise refund/discount blocker, and strict `STOP` opt-out suppression.
- **Automated Evaluation Hooks (`backend/app/api/eval_hooks.py`):** Exact contracts for `POST /api/eval/conversations` and `POST /api/eval/conversations/{id}/messages` gated by `ENABLE_EVAL_HOOKS`.
- **Ops Console & WhatsApp Simulator (`frontend/`):**
  - Production landing page (`/`) with opening animation, interactive 4-language WhatsApp phone demo, pilot D2C brand marquee, PII diff viewer, and interactive ROI calculator.
  - Live Ops Console (`/console`) with triage tabs, clickable KPIs, SSE updates, PII mask toggle, human takeover/macros, voice call escalation, and tabbed TMS/Timeline inspector with `Idempotency-Key` copy.
  - Split-screen WhatsApp Customer Simulator (`/chat` & `/chat/[id]`).
  - Per-brand configuration (`/brands`) with live greeting preview.
  - Eval & Cost dashboard (`/eval`).
- **Bonus Features:** Native Hindi Devanagari & Tamil script replies, live pincode serviceability check (+ optional India Post fallback), and outbound voice escalation adapter (`Twilio` + simulation fallback).
- **Visual Documentation:** Custom SVG hero banner, architecture diagram, eval scorecard, and `for-the-badge` README.

### Fixed & Hardened
- Enforced hard wall-clock LLM timeout (`asyncio.wait_for`, 12s) and `max_tokens: 512` after live `openrouter/free` stress testing caught a 234s reasoning stream.
- Bypassed redundant LLM calls on deterministic `off_topic` messages (`<1ms`, ₹0.00).
- Prevented bare 5-digit round prices (e.g., `"20000 ke andar"`) from being misparsed as malformed pincodes.
- Filtered bare LLM `line1` noise (`"home"`, `"ghar"`, `"office"`) and scoped extracted fields strictly by intent.
- Fixed numeric `%d` argument formatting inside the PII-redacting log filter.
- Preserved Hinglish across short neutral pincode corrections (`"Sorry, 110016 hai"`).
- Upgraded `next` from `15.1.6` to patched `15.5.31` (`CVE-2025-66478`) for Vercel production deployment.

### Verification
- **300 / 300 (100.0%)** on `backend/scripts/run_eval.py` · **0 safety violations** · **₹0.13 / rescue**
- **16 / 16 `pytest` passed**
- **10 / 10 live `openrouter/free` scenarios** returned valid JSON with 0 PII leaked
- **6 / 6 live TMS sandbox E2E flows** verified directly in TMS state & timeline
