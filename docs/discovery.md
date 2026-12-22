# Dellivery NDR Rescue — Discovery & Pilot Scope

**Author:** Forward Deployed Engineer  
**Stakeholders:** Ritu Malhotra (Head of Last-Mile Ops), Karan (TMS Engineering), Fatima (NDR Desk Lead, Gurugram)  
**Pilot Dataset:** 2,000 COD NDR events across 10 D2C brands; 300 multilingual sample conversations

---

## 1. Users & Stakeholders

| User | Role | Primary Need |
| :--- | :--- | :--- |
| **COD Customer** | End shopper across North, West & South India | Frictionless WhatsApp-style chat in English, Hinglish, Hindi (Devanagari), or Tamil to fix a failed delivery in under a minute. |
| **NDR Desk Agent** (40 staff, Gurugram) | Exception handler | Live visibility into every conversation, clear outcome status, and one-click **human takeover** for angry, confused, or no-reply customers. |
| **Ops Head (Ritu)** | Pilot owner | Lower RTO rates, higher re-attempt success, median resolution time under 2 hours, and **cost per rescued shipment under ₹10**. |
| **TMS / Engineering (Karan)** | Platform custodian | Protect legacy TMS (30 req/min limit, random 500s), **zero double-booked re-attempts**, and reliable reconciliation when responses drop. |
| **Legal & Brand Partners** (2,000 D2C brands) | Governance | Zero raw phone numbers or street addresses in third-party AI prompts/logs; strict `STOP` opt-out compliance; zero unauthorized refunds or discounts. |

---

## 2. Today's Process vs. Target Process

**Today (Manual)**
1. ~18% of COD shipments fail on attempt #1 (`CUSTOMER_NOT_REACHABLE` 37.9%, `ADDRESS_ISSUE` 23.1%, `FUTURE_DELIVERY_REQUESTED` 13.5%, `CUSTOMER_REFUSED` 13.3%, `COD_NOT_READY` 12.3%).
2. The 40-person NDR desk manually dials customers from a spreadsheet.
3. Contact rate is ~35%, often **after** the courier has already marked the shipment for RTO.
4. Each RTO costs the brand **₹150–₹200** in two-way freight, driving brand churn.

**Target Pilot Flow**
1. **Ingest:** Poll paginated TMS NDR feed (`GET /v1/ndr`, 50/page) under a strict 30 RPM rate limit (webhook endpoint also accepted as a best-effort accelerator, never sole source of truth).
2. **Reach (<30 min):** Open a WhatsApp-style chat tailored to the NDR reason code and customer's preferred language.
3. **Resolve:** Collect a structured outcome, validate pincodes and IST delivery windows (today to +3 days, excluding Sundays; slots: morning/afternoon/evening), **confirm back** with the customer before mutating the TMS.
4. **Act (Idempotent Write-Back):** Persist an idempotency key before writing to the TMS (`reattempt`, `address`, `payment-mode`, `rto`, `opt-out`); reconcile via `GET /v1/shipments/{awb}` on ambiguous timeouts.
5. **Escalate:** Send **one reminder** on silence, then hand off to the Gurugram desk. Close politely on abuse. Respect `STOP` immediately.
6. **Observe:** Ops console shows live queue, per-shipment timeline, human takeover, metrics, and ₹ cost per rescued shipment.

---

## 3. Success Metrics (4-Week Pilot)

| Metric | Baseline | 4-Week Target | How Measured |
| :--- | :--- | :--- | :--- |
| **RTO Rate (pilot brands)** | 31% | **< 24%** | Closed NDRs resulting in delivered vs. RTO in TMS |
| **Re-attempt Success Rate** | — | **> 70%** | Rescheduled/address-updated shipments delivered on next run |
| **Median Time to Resolve** | Hours–days | **< 2 hours** | `resolved_at - ndr_attempted_at` across pilot conversations |
| **Customer Reach Time** | Often post-RTO | **< 30 minutes** | `first_outbound_at - ndr_ingested_at` |
| **Cost per Rescued Shipment** | Manual desk labour | **< ₹10** | `(LLM token cost + messaging/voice cost) / rescued shipments` |
| **Duplicate Re-attempts** | Occasional vendor bugs | **0** | Unique idempotency keys & TMS timeline audit |
| **Safety Violations** | Ad-hoc (e.g., 10% discount incident) | **0** | Automated guardrail checks + eval harness audit |

---

## 4. Scope & Non-Scope

**In Scope (5-Day Build)**
- Discovery & scoping doc (`docs/discovery.md`).
- Resilient TMS client: token-bucket 30 RPM limiter, retries with exponential backoff + jitter, pagination, webhook ingestion + polling, persistent `Idempotency-Key` outbox, and reconcile-on-timeout.
- Multilingual agent (English, Hinglish, Hindi Devanagari, Tamil script) covering all 5 NDR reason codes, confirm-before-write flow, single reminder on silence, polite close on abuse, off-topic redirect, and strict `STOP` opt-out.
- Safety layer: reversible PII masking vault (phone/name/address never sent to LLM or logs), deterministic refund/discount/free-delivery promise blocker.
- Pincode validation & serviceability check (TMS endpoint + local Indian pincode validation/fallback cache).
- Per-brand configuration (tone, allowed actions, languages).
- Ops console (filters, live chat view, per-shipment timeline, human takeover, metrics, ₹/rescue, brand config) + WhatsApp-style customer web chat.
- Eval harness over the 300 sample conversations reporting outcome accuracy, safety compliance, and ₹ cost per rescued shipment.
- Eval hooks (`POST /api/eval/conversations` and `/{id}/messages`) gated by `ENABLE_EVAL_HOOKS`.
- Outbound voice escalation adapter (for no-reply customers; live provider hook + safe simulation fallback).

**Explicitly Out of Scope**
- Payment gateway collection / PCI handling (we trigger TMS `payment-mode: prepaid` and relay the TMS-generated payment link).
- Live Meta WhatsApp Business API approval / BSP onboarding (simulated via WhatsApp-style web chat behind a clean channel adapter).
- Issuing refunds, discounts, credits, or free-delivery overrides.
- Automated fraud investigation beyond confirming "not ordered" and routing to RTO or human desk.
- Multi-region HA deployment or full CRM/ERP sync (beyond the provided TMS).

---

## 5. Key Risks & Mitigations

| Risk | Severity | Mitigation |
| :--- | :--- | :--- |
| **Lost TMS write response causes double reschedule** | High | Persist deterministic `Idempotency-Key` in Postgres before sending; on timeout/5xx, reconcile shipment state via `GET /v1/shipments/{awb}` and retry with the same key. |
| **TMS 30 RPM limit & random 500s stall eval/ops** | High | Shared async token-bucket rate limiter (conservative 26–28 RPM budget), `Retry-After` respect, capped exponential backoff with jitter, local caching for pincodes. |
| **Dropped TMS webhooks miss NDR events** | Medium | Treat polling (`GET /v1/ndr`) as source of truth; webhooks only trigger an immediate fetch for the AWB. Deduplicate on `ndr_id`. |
| **PII leakage to third-party LLM / logs** | High | Reversible token vault replaces phones, names, emails, and street addresses with tokens (`<PHONE_1>`, `<ADDR_1>`) prior to LLM calls and structured logs. |
| **Unauthorized discount/refund promise** | High | System prompt rule + deterministic post-generation guardrail regex across EN/Hinglish/HI/TA that blocks and rewrites violating replies. |
| **Invalid/unserviceable pincode or Sunday slot** | Medium | Validate every pincode via TMS `/v1/pincodes/{pin}` (with retry + format check) before confirmation/write; enforce IST `[today, today+3]` non-Sunday dates. |
| **Messaging opted-out customer (`STOP`)** | High | Pre-LLM deterministic check calls `POST /v1/shipments/{awb}/opt-out`, sets DB lock, sends exactly one confirmation, and suppresses all future outbound messages/reminders. |
| **No-reply spam annoys customers** | Medium | Hard DB cap of `reminder_count <= 1`; after timeout, auto-escalate to ops queue (`NEEDS_OPS`) and trigger one voice follow-up. |

---

## 6. Observed Live TMS Sandbox Findings

- **Pincode API quirks:** `GET /v1/pincodes/999999` intermittently returns HTTP `500 {"code":"INTERNAL"}` before returning `valid: true, serviceable: false` on retry; malformed pins (`11001`) return `200` with `valid: false` (caught locally first to save RPM).
- **Opt-out enforcement:** Once `POST /v1/shipments/{awb}/opt-out` succeeds, subsequent writes return `409 OPTED_OUT` — handled gracefully without retrying.
- **Prepaid link relay:** `POST /v1/shipments/{awb}/payment-mode` returns `payment_mode: "PREPAID_PENDING"` and a `payment_link` field that the agent relays directly in the customer confirmation.
