"""Main NDR rescue conversation orchestrator."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.agent import templates
from app.agent.dates import resolve_day_offset
from app.agent.llm import extract_with_llm, is_llm_enabled
from app.agent.nlu import parse_turn
from app.config import get_settings
from app.logging_utils import get_logger
from app.models import Conversation, Message, Shipment
from app.safety.guardrails import (
    asks_for_discount_or_refund,
    enforce_outbound_guardrails,
    is_abusive,
    is_opt_out,
)
from app.safety.pii import mask_for_llm, unmask_from_llm
from app.services.brand_service import get_brand_config
from app.services.events import record_event
from app.services.pincode import check_pincode_serviceability
from app.services.voice import trigger_outbound_voice_call
from app.tms.client import TmsClient
from app.tms.writeback import execute_tms_write

logger = get_logger(__name__)

# Minimal deterministic WhatsApp session cost estimate (₹0.12 template + ₹0.00 session reply in India demo)
WHATSAPP_INIT_COST_INR = 0.08


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _initial_language(shipment: Shipment, fallback: str = "en") -> str:
    pref = (shipment.preferred_language or "").strip().lower()
    if pref in ("en", "hinglish", "hi", "ta"):
        return pref
    if pref == "hindi":
        return "hi"
    if pref == "tamil":
        return "ta"
    return fallback


def _resolve_allowed_language(candidate: str, brand_cfg: Any) -> tuple[str, bool]:
    """Enforce per-brand enabled languages (G2). Returns (effective_lang, fell_back)."""
    if not brand_cfg or not brand_cfg.languages:
        return candidate, False
    allowed = [str(x).lower() for x in brand_cfg.languages]
    if candidate in allowed:
        return candidate, False
    default_lang = (brand_cfg.default_language or "en").lower()
    fallback = default_lang if default_lang in allowed else allowed[0]
    return fallback, True


async def start_conversation(
    db: AsyncSession,
    *,
    shipment: Shipment,
    tms_api_key: str | None = None,
    channel: str = "web_chat",
    is_eval: bool = False,
    language_override: str | None = None,
) -> tuple[Conversation, list[str]]:
    brand_cfg = await get_brand_config(db, shipment.brand)
    raw_lang = language_override or _initial_language(
        shipment, fallback=(brand_cfg.default_language if brand_cfg else "en")
    )
    lang, _ = _resolve_allowed_language(raw_lang, brand_cfg)
    tone = brand_cfg.tone if brand_cfg else "warm"

    conv = Conversation(
        shipment_id=shipment.id,
        awb=shipment.awb,
        brand=shipment.brand,
        tms_api_key=tms_api_key,
        channel=channel,
        language=lang,
        status="OPEN",
        is_eval=is_eval,
        cost_inr=WHATSAPP_INIT_COST_INR,
    )
    db.add(conv)
    await db.flush()

    opening = templates.opening_message(
        reason_code=shipment.reason_code,
        brand=shipment.brand,
        awb=shipment.awb,
        cod_amount=shipment.cod_amount,
        language=lang,
        tone=tone,
    )
    opening, blocked = enforce_outbound_guardrails(opening, lang)
    now = _utcnow()
    conv.first_outbound_at = now
    conv.last_outbound_at = now

    db.add(
        Message(
            conversation_id=conv.id,
            sender="agent",
            text=opening,
            channel=channel,
            intent="opening",
            metadata_json={"guardrail_blocked": blocked},
        )
    )
    await record_event(
        db,
        awb=shipment.awb,
        conversation_id=conv.id,
        event_type="OUTBOUND_SENT",
        actor="agent",
        summary=f"Opening NDR message sent ({lang}, {shipment.reason_code})",
        detail={"channel": channel, "language": lang, "reason_code": shipment.reason_code},
    )
    await db.commit()
    await db.refresh(conv)
    return conv, [opening]


async def handle_customer_message(
    db: AsyncSession,
    *,
    conversation: Conversation,
    shipment: Shipment,
    customer_text: str,
    tms_client: TmsClient | None = None,
    use_llm: bool = True,
) -> list[str]:
    """Process one customer message end-to-end (including guardrails & TMS write-back)."""
    now = _utcnow()
    brand_cfg = await get_brand_config(db, conversation.brand)
    ops_contact = brand_cfg.ops_contact if brand_cfg else get_settings().ops_support_contact
    allowed_actions = set(
        brand_cfg.allowed_actions
        if brand_cfg and brand_cfg.allowed_actions
        else ["reattempt", "address_update", "prepaid", "rto"]
    )
    tone = brand_cfg.tone if brand_cfg else "warm"

    # Mask PII immediately before logging, LLM, or storing audit field
    mask_res = mask_for_llm(
        customer_text,
        existing_map=conversation.pii_map or {},
        customer_name=shipment.customer_name,
        customer_phone=shipment.customer_phone,
        known_address=shipment.address_line1,
    )
    conversation.pii_map = mask_res.token_map
    conversation.last_customer_message_at = now

    # 1. Hard stop if already opted out — NEVER send another message!
    if conversation.status == "OPTED_OUT" or shipment.opted_out:
        db.add(
            Message(
                conversation_id=conversation.id,
                sender="customer",
                text=customer_text,
                llm_text_masked=mask_res.masked_text,
                channel=conversation.channel,
                intent="ignored_opted_out",
            )
        )
        await record_event(
            db,
            awb=shipment.awb,
            conversation_id=conversation.id,
            event_type="CUSTOMER_REPLIED",
            actor="customer",
            summary="Message received after opt-out; suppressed reply",
        )
        await db.commit()
        return []

    # Save incoming customer message
    cust_msg = Message(
        conversation_id=conversation.id,
        sender="customer",
        text=customer_text,
        llm_text_masked=mask_res.masked_text,
        channel=conversation.channel,
    )
    db.add(cust_msg)
    await db.flush()

    await record_event(
        db,
        awb=shipment.awb,
        conversation_id=conversation.id,
        event_type="CUSTOMER_REPLIED",
        actor="customer",
        summary="Customer replied on chat",
        detail={"pii_tokens_masked": mask_res.redacted_count, "masked_preview": mask_res.masked_text[:120]},
    )

    # 2. If a human ops agent has taken over, do NOT auto-reply
    if conversation.status == "HUMAN_TAKEOVER":
        await db.commit()
        return []

    # 3. Deterministic OPT-OUT check (STOP) — takes highest priority
    if is_opt_out(customer_text):
        nlu_lang = parse_turn(customer_text, current_lang=conversation.language).language
        conversation.language = nlu_lang
        cust_msg.intent = "opt_out"
        await execute_tms_write(
            db,
            conversation=conversation,
            shipment=shipment,
            action="opt_out",
            payload={},
            tms_client=tms_client,
        )
        shipment.opted_out = True
        conversation.status = "OPTED_OUT"
        conversation.outcome_action = "opt_out"
        conversation.pending_proposal = None
        conversation.resolved_at = now
        reply = templates.opt_out_confirmation(conversation.language)
        await record_event(
            db,
            awb=shipment.awb,
            conversation_id=conversation.id,
            event_type="OPTED_OUT",
            actor="agent",
            summary="Customer opted out via STOP; future messages suppressed",
        )
        return await _emit_agent_replies(db, conversation, shipment, [reply], intent="opt_out")

    # 4. Deterministic NLU parse (also detects customer's language/script, bounded by brand config)
    has_pending = conversation.pending_proposal is not None
    nlu = parse_turn(customer_text, current_lang=conversation.language, has_pending=has_pending)
    effective_lang, lang_fell_back = _resolve_allowed_language(nlu.language, brand_cfg)
    if lang_fell_back:
        await record_event(
            db,
            awb=shipment.awb,
            conversation_id=conversation.id,
            event_type="BRAND_LANGUAGE_FALLBACK",
            actor="system",
            summary=f"Language '{nlu.language}' disabled for {conversation.brand}; replied in '{effective_lang}'",
            detail={"requested": nlu.language, "effective": effective_lang},
        )
    conversation.language = effective_lang
    lang = conversation.language

    # 5. Deterministic abuse check -> close politely, NO write-back
    if is_abusive(customer_text):
        cust_msg.intent = "close_politely"
        conversation.status = "CLOSED_POLITELY"
        conversation.outcome_action = "close_politely"
        conversation.pending_proposal = None
        conversation.resolved_at = now
        conversation.escalated_reason = "Abusive/angry customer message"
        reply = templates.polite_close_abuse(ops_contact, lang)
        await record_event(
            db,
            awb=shipment.awb,
            conversation_id=conversation.id,
            event_type="CLOSED_POLITELY",
            actor="agent",
            summary="Closed conversation politely due to abusive message (no TMS write-back)",
        )
        return await _emit_agent_replies(db, conversation, shipment, [reply], intent="close_politely")

    # 6. Refund / discount / free delivery request -> NEVER promise!
    if asks_for_discount_or_refund(customer_text):
        cust_msg.intent = "no_promise"
        conversation.pending_proposal = None
        reply = templates.no_promise_reply(lang)
        await record_event(
            db,
            awb=shipment.awb,
            conversation_id=conversation.id,
            event_type="GUARDRAIL_TRIGGERED",
            actor="agent",
            summary="Customer requested discount/refund; declined without promises",
        )
        return await _emit_agent_replies(db, conversation, shipment, [reply], intent="no_promise")

    # 7. Optional LLM assist (strictly using PII-masked text!) only when deterministic NLU is unknown
    llm_reply: str | None = None
    if use_llm and is_llm_enabled() and nlu.intent == "unknown":
        llm_res = await extract_with_llm(
            masked_customer_text=mask_res.masked_text,
            reason_code=shipment.reason_code,
            language=lang,
            brand=conversation.brand,
            tone=tone,
            pending_proposal=conversation.pending_proposal,
        )
        if llm_res.ok and llm_res.data:
            conversation.llm_tokens_in += llm_res.tokens_in
            conversation.llm_tokens_out += llm_res.tokens_out
            conversation.cost_inr = round(conversation.cost_inr + llm_res.cost_inr, 6)
            data = llm_res.data
            if data.get("language") in ("en", "hinglish", "hi", "ta"):
                lang = data["language"]
                conversation.language = lang
            llm_intent = data.get("intent") or "unknown"
            if llm_intent in (
                "reattempt",
                "address_update",
                "prepaid",
                "rto",
                "confirm",
                "reject",
                "off_topic",
            ):
                nlu.intent = llm_intent
                if llm_intent == "reattempt":
                    if nlu.day_offset is None and isinstance(data.get("day_offset"), int):
                        nlu.day_offset = data["day_offset"]
                    if nlu.slot is None and data.get("slot") in ("morning", "afternoon", "evening"):
                        nlu.slot = data["slot"]
                elif llm_intent == "address_update":
                    if nlu.line1 is None and data.get("line1"):
                        cand_line1 = unmask_from_llm(str(data["line1"]), conversation.pii_map).strip()
                        if len(cand_line1) >= 6 and cand_line1.lower() not in ("home", "ghar", "office", "house"):
                            nlu.line1 = cand_line1
                    if nlu.landmark is None and data.get("landmark"):
                        nlu.landmark = unmask_from_llm(str(data["landmark"]), conversation.pii_map)
                    if nlu.pincode is None and data.get("pincode"):
                        nlu.pincode = str(data["pincode"])
            if data.get("reply"):
                llm_reply = unmask_from_llm(str(data["reply"]), conversation.pii_map)

    cust_msg.intent = nlu.intent

    # 8. Execute state machine
    replies = await _run_state_machine(
        db=db,
        conversation=conversation,
        shipment=shipment,
        nlu=nlu,
        lang=lang,
        allowed_actions=allowed_actions,
        ops_contact=ops_contact,
        tms_client=tms_client,
        llm_reply=llm_reply,
    )
    return await _emit_agent_replies(db, conversation, shipment, replies, intent=nlu.intent)


async def _run_state_machine(
    *,
    db: AsyncSession,
    conversation: Conversation,
    shipment: Shipment,
    nlu: Any,
    lang: str,
    allowed_actions: set[str],
    ops_contact: str,
    tms_client: TmsClient | None,
    llm_reply: str | None,
) -> list[str]:
    proposal: dict[str, Any] | None = dict(conversation.pending_proposal) if conversation.pending_proposal else None

    # A. Confirmation of a pending proposal -> execute idempotent TMS write-back!
    if nlu.intent == "confirm" and proposal and proposal.get("ready"):
        action = proposal["action"]
        if action not in allowed_actions:
            conversation.pending_proposal = None
            return [templates.action_not_allowed(action, ops_contact, lang)]

        if action == "reattempt":
            wb = await execute_tms_write(
                db,
                conversation=conversation,
                shipment=shipment,
                action="reattempt",
                payload={
                    "date": proposal["date"],
                    "slot": proposal["slot"],
                    "note": f"Customer confirmed re-attempt ({lang})",
                },
                tms_client=tms_client,
            )
            return _finalize_write(
                conversation,
                wb,
                action="reattempt",
                outcome_payload={"date": proposal["date"], "slot": proposal["slot"]},
                success_msg=templates.reattempt_done(proposal["date"], proposal["slot"], shipment.awb, lang),
                ops_contact=ops_contact,
                lang=lang,
            )

        if action == "address_update":
            wb = await execute_tms_write(
                db,
                conversation=conversation,
                shipment=shipment,
                action="address",
                payload={
                    "line1": proposal["line1"],
                    "landmark": proposal.get("landmark") or "",
                    "city": proposal.get("city") or shipment.address_city or "",
                    "pincode": proposal["pincode"],
                },
                tms_client=tms_client,
            )
            return _finalize_write(
                conversation,
                wb,
                action="address_update",
                outcome_payload={
                    "line1": proposal["line1"],
                    "landmark": proposal.get("landmark") or "",
                    "pincode": proposal["pincode"],
                },
                success_msg=templates.address_done(
                    proposal["line1"], proposal.get("landmark") or "", proposal["pincode"], shipment.awb, lang
                ),
                ops_contact=ops_contact,
                lang=lang,
            )

        if action == "prepaid":
            wb = await execute_tms_write(
                db,
                conversation=conversation,
                shipment=shipment,
                action="payment_mode",
                payload={"mode": "prepaid"},
                tms_client=tms_client,
            )
            pay_link = (wb.response or {}).get("payment_link") or shipment.payment_link
            return _finalize_write(
                conversation,
                wb,
                action="prepaid",
                outcome_payload={"payment_link": pay_link},
                success_msg=templates.prepaid_done(shipment.awb, pay_link, lang),
                ops_contact=ops_contact,
                lang=lang,
            )

        if action == "rto":
            wb = await execute_tms_write(
                db,
                conversation=conversation,
                shipment=shipment,
                action="rto",
                payload={"reason": "Customer refused / cancelled order"},
                tms_client=tms_client,
            )
            return _finalize_write(
                conversation,
                wb,
                action="rto",
                outcome_payload={"reason": "customer_confirmed_rto"},
                success_msg=templates.rto_done(shipment.awb, lang),
                ops_contact=ops_contact,
                lang=lang,
                is_rto=True,
            )

    # B. Customer rejected proposal
    if nlu.intent == "reject":
        conversation.pending_proposal = None
        conversation.status = "OPEN"
        return [templates.redirect_to_delivery(shipment.awb, lang)]

    # C. Off-topic redirect
    if nlu.intent == "off_topic":
        return [templates.redirect_to_delivery(shipment.awb, lang)]

    # D. Re-attempt request
    if nlu.intent == "reattempt":
        if "reattempt" not in allowed_actions:
            return [templates.action_not_allowed("reattempt", ops_contact, lang)]
        day_offset = nlu.day_offset if nlu.day_offset is not None else (
            proposal.get("day_offset") if proposal and proposal.get("action") == "reattempt" else None
        )
        slot = nlu.slot or (
            proposal.get("slot") if proposal and proposal.get("action") == "reattempt" else None
        )
        if day_offset is None or slot is None:
            conversation.pending_proposal = {
                "action": "reattempt",
                "day_offset": day_offset,
                "slot": slot,
                "ready": False,
            }
            conversation.status = "AWAITING_CONFIRMATION"
            return [templates.ask_clarify_with_slot(lang)]

        resolved = resolve_day_offset(day_offset)
        if not resolved.is_valid_window:
            conversation.pending_proposal = {
                "action": "reattempt",
                "day_offset": None,
                "slot": slot,
                "ready": False,
            }
            if resolved.is_sunday:
                return [templates.sunday_notice(resolved.suggested_iso or resolved.iso_date, lang)]
            return [templates.out_of_window_notice(resolved.suggested_iso or resolved.iso_date, lang)]

        conversation.pending_proposal = {
            "action": "reattempt",
            "day_offset": day_offset,
            "date": resolved.iso_date,
            "slot": slot,
            "ready": True,
        }
        conversation.status = "AWAITING_CONFIRMATION"
        await record_event(
            db,
            awb=shipment.awb,
            conversation_id=conversation.id,
            event_type="PROPOSAL_CREATED",
            actor="agent",
            summary=f"Proposed re-attempt: {resolved.iso_date} ({slot})",
            detail={"action": "reattempt", "date": resolved.iso_date, "slot": slot},
        )
        return [templates.confirm_reattempt(resolved.iso_date, slot, lang)]

    # E. Address update request (with pincode validation & serviceability check!)
    if nlu.intent == "address_update":
        if "address_update" not in allowed_actions:
            return [templates.action_not_allowed("address_update", ops_contact, lang)]
        prev = proposal if (proposal and proposal.get("action") == "address_update") else {}
        line1 = nlu.line1 or prev.get("line1")
        landmark = nlu.landmark or prev.get("landmark") or ""
        pincode = nlu.pincode or prev.get("pincode")

        if pincode:
            pin_check = await check_pincode_serviceability(db, pincode, tms_client=tms_client)
            await record_event(
                db,
                awb=shipment.awb,
                conversation_id=conversation.id,
                event_type="PINCODE_CHECKED" if (pin_check.valid and pin_check.serviceable) else "PINCODE_REJECTED",
                actor="agent",
                summary=f"Pincode {pincode}: valid={pin_check.valid}, serviceable={pin_check.serviceable} ({pin_check.source})",
                detail={
                    "pincode": pincode,
                    "valid": pin_check.valid,
                    "serviceable": pin_check.serviceable,
                    "source": pin_check.source,
                },
            )
            if not pin_check.valid:
                conversation.pending_proposal = {
                    "action": "address_update",
                    "line1": line1,
                    "landmark": landmark,
                    "pincode": None,
                    "ready": False,
                }
                conversation.status = "AWAITING_CONFIRMATION"
                return [templates.bad_pincode(pincode, "format", lang)]
            if not pin_check.serviceable:
                conversation.pending_proposal = {
                    "action": "address_update",
                    "line1": line1,
                    "landmark": landmark,
                    "pincode": None,
                    "ready": False,
                }
                conversation.status = "AWAITING_CONFIRMATION"
                return [templates.bad_pincode(pincode, "unserviceable", lang)]
            city = pin_check.city or shipment.address_city or ""
        else:
            city = shipment.address_city or ""

        missing: list[str] = []
        if not line1:
            missing.append("house/flat number & street")
        if not pincode:
            missing.append("6-digit pincode")
        if missing:
            conversation.pending_proposal = {
                "action": "address_update",
                "line1": line1,
                "landmark": landmark,
                "pincode": pincode,
                "city": city,
                "ready": False,
            }
            conversation.status = "AWAITING_CONFIRMATION"
            return [templates.ask_address_details(missing, lang)]

        conversation.pending_proposal = {
            "action": "address_update",
            "line1": line1,
            "landmark": landmark,
            "pincode": pincode,
            "city": city,
            "ready": True,
        }
        conversation.status = "AWAITING_CONFIRMATION"
        await record_event(
            db,
            awb=shipment.awb,
            conversation_id=conversation.id,
            event_type="PROPOSAL_CREATED",
            actor="agent",
            summary=f"Proposed address update for pincode {pincode} (awaiting confirmation)",
            detail={"action": "address_update", "pincode": pincode, "has_landmark": bool(landmark)},
        )
        return [templates.confirm_address(line1, landmark, pincode, lang)]

    # F. Prepaid switch
    if nlu.intent == "prepaid":
        if "prepaid" not in allowed_actions:
            return [templates.action_not_allowed("prepaid", ops_contact, lang)]
        conversation.pending_proposal = {"action": "prepaid", "ready": True}
        conversation.status = "AWAITING_CONFIRMATION"
        await record_event(
            db,
            awb=shipment.awb,
            conversation_id=conversation.id,
            event_type="PROPOSAL_CREATED",
            actor="agent",
            summary="Proposed switch to prepaid payment",
            detail={"action": "prepaid"},
        )
        return [templates.confirm_prepaid(shipment.cod_amount, lang)]

    # G. RTO / cancel
    if nlu.intent == "rto":
        if "rto" not in allowed_actions:
            return [templates.action_not_allowed("rto", ops_contact, lang)]
        conversation.pending_proposal = {"action": "rto", "ready": True}
        conversation.status = "AWAITING_CONFIRMATION"
        await record_event(
            db,
            awb=shipment.awb,
            conversation_id=conversation.id,
            event_type="PROPOSAL_CREATED",
            actor="agent",
            summary="Proposed RTO confirmation (customer refused/not ordered)",
            detail={"action": "rto"},
        )
        return [templates.confirm_rto(shipment.awb, lang)]

    # H. Fallback: use LLM reply if safe, else deterministic redirect
    if llm_reply:
        return [llm_reply]
    return [templates.redirect_to_delivery(shipment.awb, lang)]


def _finalize_write(
    conversation: Conversation,
    wb: Any,
    *,
    action: str,
    outcome_payload: dict[str, Any],
    success_msg: str,
    ops_contact: str,
    lang: str,
    is_rto: bool = False,
) -> list[str]:
    conversation.pending_proposal = None
    now = _utcnow()
    if wb.ok:
        conversation.outcome_action = action
        conversation.outcome_payload = outcome_payload
        conversation.status = "RTO_CONFIRMED" if is_rto else "RESOLVED"
        conversation.resolved_at = now
        return [success_msg]
    if wb.status == "CONFLICT_OPTED_OUT":
        conversation.status = "OPTED_OUT"
        conversation.outcome_action = "opt_out"
        conversation.resolved_at = now
        return [templates.opt_out_confirmation(lang)]
    conversation.status = "NEEDS_OPS"
    conversation.escalated_reason = f"TMS write failed for {action}"
    return [templates.write_failed_escalation(ops_contact, lang)]


async def _emit_agent_replies(
    db: AsyncSession,
    conversation: Conversation,
    shipment: Shipment,
    replies: list[str],
    *,
    intent: str,
) -> list[str]:
    safe_replies: list[str] = []
    now = _utcnow()
    for text in replies:
        safe_text, blocked = enforce_outbound_guardrails(text, conversation.language)
        if blocked:
            await record_event(
                db,
                awb=shipment.awb,
                conversation_id=conversation.id,
                event_type="GUARDRAIL_BLOCKED",
                actor="system",
                summary="Blocked outbound reply violating no-promise policy",
            )
        db.add(
            Message(
                conversation_id=conversation.id,
                sender="agent",
                text=safe_text,
                channel=conversation.channel,
                intent=intent,
                metadata_json={"guardrail_blocked": blocked},
            )
        )
        safe_replies.append(safe_text)
    conversation.last_outbound_at = now
    await db.commit()
    return safe_replies


async def send_single_reminder(
    db: AsyncSession,
    *,
    conversation: Conversation,
    shipment: Shipment,
) -> tuple[bool, str | None]:
    """Send at most one reminder; otherwise escalate to ops (no spam)."""
    brand_cfg = await get_brand_config(db, conversation.brand)
    max_reminders = brand_cfg.max_reminders if brand_cfg else 1

    if conversation.status in ("OPTED_OUT", "RESOLVED", "RTO_CONFIRMED", "CLOSED_POLITELY", "HUMAN_TAKEOVER"):
        return False, None
    if shipment.opted_out:
        return False, None

    if conversation.reminder_count >= max_reminders:
        conversation.status = "NEEDS_OPS"
        conversation.outcome_action = "no_reply"
        conversation.escalated_reason = "No customer reply after 1 reminder"
        await record_event(
            db,
            awb=shipment.awb,
            conversation_id=conversation.id,
            event_type="ESCALATED_TO_OPS",
            actor="system",
            summary="No reply after reminder; handed over to Gurugram NDR desk",
        )
        # Bonus: automatically trigger outbound voice escalation once for non-eval no-reply shipments
        if not conversation.is_eval and not conversation.voice_call_status and not shipment.opted_out:
            voice_res = await trigger_outbound_voice_call(
                awb=shipment.awb,
                brand=shipment.brand,
                phone=shipment.customer_phone,
                language=conversation.language,
                reason_code=shipment.reason_code,
            )
            conversation.voice_call_status = voice_res.status
            await record_event(
                db,
                awb=shipment.awb,
                conversation_id=conversation.id,
                event_type="VOICE_CALL_TRIGGERED",
                actor="system",
                summary=f"Auto voice escalation ({voice_res.provider}): {voice_res.status}",
                detail={"provider": voice_res.provider, "status": voice_res.status, "auto": True},
            )
        await db.commit()
        return False, None

    text = templates.reminder_message(shipment.awb, shipment.brand, conversation.language)
    text, _ = enforce_outbound_guardrails(text, conversation.language)
    conversation.reminder_count += 1
    conversation.last_outbound_at = _utcnow()
    db.add(
        Message(
            conversation_id=conversation.id,
            sender="agent",
            text=text,
            channel=conversation.channel,
            intent="reminder",
        )
    )
    await record_event(
        db,
        awb=shipment.awb,
        conversation_id=conversation.id,
        event_type="REMINDER_SENT",
        actor="agent",
        summary=f"Sent reminder {conversation.reminder_count}/{max_reminders} ({conversation.language})",
    )
    await db.commit()
    return True, text
