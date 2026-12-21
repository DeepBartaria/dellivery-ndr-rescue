"""Ops console and WhatsApp-style customer chat API endpoints."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.orchestrator import handle_customer_message, send_single_reminder
from app.api.serializers import serialize_detail, serialize_summary
from app.config import get_settings
from app.db import get_db
from app.models import Conversation, Message, Shipment, TimelineEvent, TmsWriteOp
from app.schemas import (
    ConversationDetailOut,
    ConversationSummaryOut,
    CustomerChatMessageRequest,
    HumanReplyRequest,
    MessageOut,
    TakeoverRequest,
)
from app.services.events import record_event
from app.services.voice import trigger_outbound_voice_call
from app.tms.client import TmsClient

router = APIRouter(prefix="/api/conversations", tags=["conversations"])


@router.get("", response_model=list[ConversationSummaryOut])
async def list_conversations(
    status: str | None = Query(default=None),
    reason_code: str | None = Query(default=None),
    brand: str | None = Query(default=None),
    language: str | None = Query(default=None),
    search: str | None = Query(default=None),
    include_eval: bool = Query(default=True),
    limit: int = Query(default=100, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
) -> list[ConversationSummaryOut]:
    stmt = (
        select(Conversation, Shipment)
        .join(Shipment, Conversation.shipment_id == Shipment.id)
        .order_by(desc(Conversation.updated_at))
        .limit(limit)
    )
    if not include_eval:
        stmt = stmt.where(Conversation.is_eval.is_(False))
    if status:
        stmt = stmt.where(Conversation.status == status)
    if reason_code:
        stmt = stmt.where(Shipment.reason_code == reason_code)
    if brand:
        stmt = stmt.where(Conversation.brand == brand)
    if language:
        stmt = stmt.where(Conversation.language == language)
    if search:
        like = f"%{search.strip()}%"
        stmt = stmt.where(Conversation.awb.ilike(like) | Conversation.brand.ilike(like))

    rows = (await db.execute(stmt)).all()
    if not rows:
        return []

    conv_ids = [c.id for c, _ in rows]
    msg_res = await db.execute(
        select(Message)
        .where(Message.conversation_id.in_(conv_ids))
        .order_by(desc(Message.created_at))
    )
    latest_msg: dict[str, str] = {}
    for m in msg_res.scalars().all():
        if m.conversation_id not in latest_msg:
            latest_msg[m.conversation_id] = m.text

    return [serialize_summary(c, s, latest_msg.get(c.id)) for c, s in rows]


@router.get("/{conversation_id}", response_model=ConversationDetailOut)
async def get_conversation(
    conversation_id: str,
    db: AsyncSession = Depends(get_db),
) -> ConversationDetailOut:
    conv = await db.get(Conversation, conversation_id)
    if conv is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    ship = await db.get(Shipment, conv.shipment_id)
    if ship is None:
        raise HTTPException(status_code=404, detail="Shipment not found")

    msgs = (
        await db.execute(
            select(Message)
            .where(Message.conversation_id == conv.id)
            .order_by(Message.created_at.asc())
        )
    ).scalars().all()
    timeline = (
        await db.execute(
            select(TimelineEvent)
            .where(TimelineEvent.awb == conv.awb)
            .order_by(TimelineEvent.created_at.asc())
        )
    ).scalars().all()
    write_ops = (
        await db.execute(
            select(TmsWriteOp)
            .where(TmsWriteOp.conversation_id == conv.id)
            .order_by(TmsWriteOp.created_at.asc())
        )
    ).scalars().all()

    return serialize_detail(conv, ship, list(msgs), list(timeline), list(write_ops))


@router.post("/{conversation_id}/customer-message")
async def post_customer_message(
    conversation_id: str,
    body: CustomerChatMessageRequest,
    db: AsyncSession = Depends(get_db),
) -> dict:
    conv = await db.get(Conversation, conversation_id)
    if conv is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    ship = await db.get(Shipment, conv.shipment_id)
    if ship is None:
        raise HTTPException(status_code=404, detail="Shipment not found")

    api_key = conv.tms_api_key or get_settings().tms_api_key
    tms_client = TmsClient(api_key=api_key) if api_key else None
    replies = await handle_customer_message(
        db,
        conversation=conv,
        shipment=ship,
        customer_text=body.text,
        tms_client=tms_client,
    )
    return {"messages": [{"text": r} for r in replies], "status": conv.status}


@router.post("/{conversation_id}/takeover")
async def takeover_conversation(
    conversation_id: str,
    body: TakeoverRequest,
    db: AsyncSession = Depends(get_db),
) -> dict:
    conv = await db.get(Conversation, conversation_id)
    if conv is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    conv.status = "HUMAN_TAKEOVER"
    conv.taken_over_by = body.operator
    await record_event(
        db,
        awb=conv.awb,
        conversation_id=conv.id,
        event_type="HUMAN_TAKEOVER",
        actor="human_ops",
        summary=f"Conversation taken over by {body.operator}",
        detail={"operator": body.operator},
    )
    await db.commit()
    return {"status": conv.status, "taken_over_by": conv.taken_over_by}


@router.post("/{conversation_id}/release")
async def release_conversation(
    conversation_id: str,
    db: AsyncSession = Depends(get_db),
) -> dict:
    conv = await db.get(Conversation, conversation_id)
    if conv is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    conv.status = "OPEN" if conv.resolved_at is None else "RESOLVED"
    prev = conv.taken_over_by
    conv.taken_over_by = None
    await record_event(
        db,
        awb=conv.awb,
        conversation_id=conv.id,
        event_type="HUMAN_RESUMED",
        actor="human_ops",
        summary=f"Returned conversation to AI agent (from {prev or 'ops'})",
    )
    await db.commit()
    return {"status": conv.status}


@router.post("/{conversation_id}/human-reply", response_model=MessageOut)
async def send_human_reply(
    conversation_id: str,
    body: HumanReplyRequest,
    db: AsyncSession = Depends(get_db),
) -> MessageOut:
    conv = await db.get(Conversation, conversation_id)
    if conv is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    ship = await db.get(Shipment, conv.shipment_id)
    if ship and ship.opted_out:
        raise HTTPException(status_code=409, detail="Cannot message an opted-out customer")

    conv.status = "HUMAN_TAKEOVER"
    conv.taken_over_by = body.operator
    conv.last_outbound_at = datetime.now(timezone.utc)
    msg = Message(
        conversation_id=conv.id,
        sender="human_ops",
        text=body.text,
        channel=conv.channel,
        intent="human_reply",
        metadata_json={"operator": body.operator},
    )
    db.add(msg)
    await record_event(
        db,
        awb=conv.awb,
        conversation_id=conv.id,
        event_type="OUTBOUND_SENT",
        actor="human_ops",
        summary=f"Human reply sent by {body.operator}",
    )
    await db.commit()
    await db.refresh(msg)
    return MessageOut(
        id=msg.id,
        sender=msg.sender,
        text=msg.text,
        llm_text_masked=msg.llm_text_masked,
        channel=msg.channel,
        intent=msg.intent,
        metadata_json=msg.metadata_json or {},
        created_at=msg.created_at,
    )


@router.post("/{conversation_id}/remind")
async def trigger_reminder(
    conversation_id: str,
    db: AsyncSession = Depends(get_db),
) -> dict:
    conv = await db.get(Conversation, conversation_id)
    if conv is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    ship = await db.get(Shipment, conv.shipment_id)
    if ship is None:
        raise HTTPException(status_code=404, detail="Shipment not found")

    sent, text = await send_single_reminder(db, conversation=conv, shipment=ship)
    return {
        "sent": sent,
        "text": text,
        "status": conv.status,
        "reminder_count": conv.reminder_count,
    }


@router.post("/{conversation_id}/voice-call")
async def trigger_voice_call(
    conversation_id: str,
    db: AsyncSession = Depends(get_db),
) -> dict:
    conv = await db.get(Conversation, conversation_id)
    if conv is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    ship = await db.get(Shipment, conv.shipment_id)
    if ship is None:
        raise HTTPException(status_code=404, detail="Shipment not found")
    if ship.opted_out or conv.status == "OPTED_OUT":
        raise HTTPException(status_code=409, detail="Customer opted out; cannot place voice call")

    res = await trigger_outbound_voice_call(
        awb=ship.awb,
        brand=ship.brand,
        phone=ship.customer_phone,
        language=conv.language,
        reason_code=ship.reason_code,
    )
    conv.voice_call_status = res.status
    await record_event(
        db,
        awb=ship.awb,
        conversation_id=conv.id,
        event_type="VOICE_CALL_TRIGGERED",
        actor="system",
        summary=f"Outbound voice call ({res.provider}): {res.status}",
        detail={"provider": res.provider, "status": res.status, "detail": res.detail},
    )
    await db.commit()
    return {"ok": res.ok, "provider": res.provider, "status": res.status, "detail": res.detail}
