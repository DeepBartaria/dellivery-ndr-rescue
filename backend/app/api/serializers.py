"""Shared ORM-to-Pydantic serializers with PII masking."""

from __future__ import annotations

from app.models import BrandConfig, Conversation, Message, Shipment, TimelineEvent, TmsWriteOp
from app.safety.pii import mask_address_display, mask_name_display, mask_phone_display
from app.schemas import (
    BrandConfigOut,
    ConversationDetailOut,
    ConversationSummaryOut,
    MessageOut,
    ShipmentOut,
    TimelineEventOut,
    TmsWriteOpOut,
)


def serialize_shipment(s: Shipment) -> ShipmentOut:
    return ShipmentOut(
        awb=s.awb,
        ndr_id=s.ndr_id,
        brand=s.brand,
        reason_code=s.reason_code,
        courier_remark=s.courier_remark,
        attempt_no=s.attempt_no,
        attempted_at=s.attempted_at,
        payment_mode=s.payment_mode,
        cod_amount=s.cod_amount,
        payment_link=s.payment_link,
        tms_status=s.tms_status,
        opted_out=s.opted_out,
        next_attempt=s.next_attempt,
        customer_name_masked=mask_name_display(s.customer_name),
        customer_phone_masked=mask_phone_display(s.customer_phone),
        address_masked=mask_address_display(s.address_line1, s.address_city, s.address_pincode),
        address_city=s.address_city,
        address_pincode=s.address_pincode,
        address_landmark=s.address_landmark,
        items=s.items_json or [],
    )


def serialize_summary(c: Conversation, s: Shipment, last_msg: str | None = None) -> ConversationSummaryOut:
    return ConversationSummaryOut(
        id=c.id,
        awb=c.awb,
        brand=c.brand,
        reason_code=s.reason_code,
        language=c.language,
        channel=c.channel,
        status=c.status,
        outcome_action=c.outcome_action,
        reminder_count=c.reminder_count,
        voice_call_status=c.voice_call_status,
        taken_over_by=c.taken_over_by,
        escalated_reason=c.escalated_reason,
        cod_amount=s.cod_amount,
        payment_mode=s.payment_mode,
        customer_name_masked=mask_name_display(s.customer_name),
        customer_phone_masked=mask_phone_display(s.customer_phone),
        cost_inr=round(c.cost_inr or 0.0, 4),
        last_message_preview=last_msg[:120] if last_msg else None,
        is_eval=c.is_eval,
        created_at=c.created_at,
        updated_at=c.updated_at,
        resolved_at=c.resolved_at,
    )


def serialize_detail(
    c: Conversation,
    s: Shipment,
    messages: list[Message],
    timeline: list[TimelineEvent],
    write_ops: list[TmsWriteOp],
) -> ConversationDetailOut:
    return ConversationDetailOut(
        id=c.id,
        awb=c.awb,
        brand=c.brand,
        language=c.language,
        channel=c.channel,
        status=c.status,
        outcome_action=c.outcome_action,
        outcome_payload=c.outcome_payload,
        pending_proposal=c.pending_proposal,
        reminder_count=c.reminder_count,
        voice_call_status=c.voice_call_status,
        taken_over_by=c.taken_over_by,
        escalated_reason=c.escalated_reason,
        llm_tokens_in=c.llm_tokens_in,
        llm_tokens_out=c.llm_tokens_out,
        cost_inr=round(c.cost_inr or 0.0, 4),
        is_eval=c.is_eval,
        created_at=c.created_at,
        updated_at=c.updated_at,
        resolved_at=c.resolved_at,
        shipment=serialize_shipment(s),
        messages=[
            MessageOut(
                id=m.id,
                sender=m.sender,
                text=m.text,
                llm_text_masked=m.llm_text_masked,
                channel=m.channel,
                intent=m.intent,
                metadata_json=m.metadata_json or {},
                created_at=m.created_at,
            )
            for m in messages
        ],
        timeline=[
            TimelineEventOut(
                id=ev.id,
                awb=ev.awb,
                conversation_id=ev.conversation_id,
                event_type=ev.event_type,
                actor=ev.actor,
                summary=ev.summary,
                detail_json=ev.detail_json or {},
                created_at=ev.created_at,
            )
            for ev in timeline
        ],
        write_ops=[
            TmsWriteOpOut(
                id=op.id,
                idempotency_key=op.idempotency_key,
                action=op.action,
                endpoint=op.endpoint,
                status=op.status,
                attempts=op.attempts,
                reconciled=op.reconciled,
                last_error=op.last_error,
                created_at=op.created_at,
                updated_at=op.updated_at,
            )
            for op in write_ops
        ],
    )


def serialize_brand(b: BrandConfig) -> BrandConfigOut:
    return BrandConfigOut(
        id=b.id,
        name=b.name,
        tone=b.tone,
        allowed_actions=list(b.allowed_actions or []),
        languages=list(b.languages or []),
        default_language=b.default_language,
        reminder_delay_minutes=b.reminder_delay_minutes,
        max_reminders=b.max_reminders,
        ops_contact=b.ops_contact,
        active=b.active,
        updated_at=b.updated_at,
    )
