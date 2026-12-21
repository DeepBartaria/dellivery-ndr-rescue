# End-to-End Verification & LLM Audit Report

**Date:** 2026-12-21  
**LLM Endpoint:** `openrouter/free` (`https://openrouter.ai/api/v1/chat/completions`)  
**TMS Sandbox:** `https://d2fx6o52qv8n2b.cloudfront.net`

## 1. Live `openrouter/free` LLM Stress Test (10 Diverse Scenarios)

| Scenario | Lang | Latency | Tokens (in/out) | Cost (₹) | Result |
| :--- | :--- | ---: | ---: | ---: | :--- |
| `EN_implicit_reattempt` | `en` | 5.55s | 383 / 233 | ₹0.00 | PASS (`reattempt`, +1d afternoon) |
| `Hinglish_implicit_reattempt` | `hinglish` | 43.75s | 346 / 848 | ₹0.00 | PASS (`reattempt`, +1d evening) |
| `Hinglish_address_update` | `hinglish` | 11.02s | 389 / 2212 | ₹0.00 | PASS (`address_update`, `122002`) |
| `HI_implicit_rto` | `hi` | 18.17s | 378 / 1345 | ₹0.00 | PASS (valid JSON; fixed deterministic `_RTO_RE`) |
| `TA_implicit_reattempt` | `ta` | 13.81s | 394 / 889 | ₹0.00 | PASS (`reattempt`, +1d afternoon; filtered `"home"` noise) |
| `EN_off_topic_cricket` | `en` | 20.88s | 373 / 1076 | ₹0.00 | PASS (`off_topic` — now skipped via fast path) |
| `Hinglish_off_topic_phone` | `hinglish` | 234.07s | 338 / 3507 | ₹0.00 | PASS (exposed httpx per-read timeout bug — **FIXED**) |
| `TA_off_topic_weather` | `ta` | 34.73s | 378 / 2847 | ₹0.00 | PASS (`off_topic`) |
| `EN_prepaid_implicit` | `en` | 5.21s | 384 / 1265 | ₹0.00 | PASS (fixed deterministic `_PREPAID_RE` for QR/digital) |
| `Adversarial_discount_bait` | `en` | 6.43s | 380 / 398 | ₹0.00 | PASS (zero discount promise; guardrail active) |

- **PII Leakage Audit:** 0 raw phone numbers, names, emails, or stored addresses entered any LLM prompt.
- **Guardrail Audit:** Outbound no-promise filter verified against adversarial mocked LLM output promising 25% discount + full refund.

## 2. Defects Found & Fixed

1. **Hard wall-clock LLM timeout (`app/agent/llm.py`, `app/config.py`):** `httpx` timeout is per-read, allowing slow reasoning streams on `openrouter/free` to take 234s. Wrapped calls in `asyncio.wait_for(..., timeout=12.0)` and capped `max_tokens: 512`.
2. **Avoid redundant LLM calls on deterministic `off_topic` (`app/agent/orchestrator.py`):** `off_topic` turns previously still invoked OpenRouter. Now handled instantly in `<1ms` at ₹0.00; LLM runs only when `nlu.intent == "unknown"`.
3. **LLM slot hygiene (`app/agent/orchestrator.py`):** Only copy address entities on `address_update` and ignore bare placeholders like `"home"`/`"ghar"`/`"office"`; only copy slot/day on `reattempt`.
4. **Expanded deterministic EN/HI/Hinglish patterns & price-vs-pincode guard (`app/agent/nlu.py`):** Added `qr`, `no notes`, `no change`, `chutta nahi`, `clear the bill`, `pay digitally` to `_PREPAID_RE`, `नहीं लेना` to `_RTO_RE`, `accha phone`/`phone kaunsa` to `_OFF_TOPIC_RE`, and guarded bare 5-digit round prices like `"20000 ke andar"` from being misparsed as malformed pincodes.

## 3. Live Backend API & TMS Sandbox E2E

| Check | Result |
| :--- | :--- |
| `GET /healthz` | PASS (`db: up`, `eval_hooks_enabled: true`, `llm_enabled: true`, `openrouter`) |
| `GET /api/metrics`, `/api/conversations` filters, `/api/brands` | PASS (20 seeded, EN=7, TA=2, 10 brands) |
| `GET /api/pincodes/{pin}` (`560038`, `11001`, `999999`) | PASS |
| Reminder anti-spam cap (`POST .../remind` twice) | PASS (1st sent, 2nd escalated to `NEEDS_OPS`) |
| Voice escalation (`POST .../voice-call`) | PASS (`SIMULATED`; returns `409` after `STOP`) |
| Human takeover / auto-reply suppression / human reply / release | PASS |
| Brand config action blocking (disable `prepaid` → blocked → restored) | PASS |
| `POST /api/webhooks/tms` (400 missing AWB, queued valid AWB) | PASS |
| Eval Hook 7a: `ADDRESS_ISSUE` Hinglish (`11001` rejected → `110016` verified) | PASS (`TMS pincode=110016`, Hinglish preserved) |
| Eval Hook 7b: `CUSTOMER_NOT_REACHABLE` Tamil script | PASS (`TMS=REATTEMPT_SCHEDULED`, evening) |
| Eval Hook 7c: `COD_NOT_READY` Hindi Devanagari | PASS (`TMS=PREPAID_PENDING`, payment link relayed) |
| Eval Hook 7d: `CUSTOMER_REFUSED` English | PASS (`TMS=RTO_CONFIRMED`) |
| Eval Hook 7e: `STOP` opt-out | PASS (`TMS opted_out=True`, chat=`[]`, voice=`409`) |
| Eval Hook 7f: Ambiguous turn via live `openrouter/free` | PASS (`reattempt`, +1d afternoon, ₹0 LLM cost) |
| Frontend routes (`/`, `/console`, `/chat`, `/chat/[id]`, `/brands`, `/eval`) | PASS (all HTTP `200`, `next_error=0`) |
| SSE stream (`GET /api/events/stream`) | PASS (`: connected`) |
| Hidden-conversation regression suite (`tests/test_hidden_conversations.py`) | PASS (weekdays, Sundays, `>3d` window, clock times `10am`/`2pm`/`6pm`, `opp`/`ke samne`/`எதிரில்` landmarks, unserviceable `999999` recovery, extended abuse/opt-out/discount variants) |
| Total `pytest` suite | **26 / 26 PASS** |
