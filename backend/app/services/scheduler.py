"""Background scheduler: paginated NDR polling, single no-reply reminder, and ops escalation."""

from __future__ import annotations

import asyncio
import hashlib
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.orchestrator import send_single_reminder, start_conversation
from app.config import get_settings
from app.db import get_session_factory
from app.logging_utils import get_logger
from app.models import Conversation, Shipment
from app.services.events import record_event
from app.tms.client import TmsClient, TmsError

logger = get_logger(__name__)


def tenant_scope_from_key(api_key: str | None) -> str:
    if not api_key:
        return "default"
    return hashlib.sha256(api_key.encode("utf-8")).hexdigest()[:16]


def parse_iso_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


async def upsert_shipment_from_tms(
    db: AsyncSession,
    *,
    ndr_data: dict[str, Any] | None = None,
    shipment_data: dict[str, Any] | None = None,
    api_key: str | None = None,
) -> Shipment:
    awb = (ndr_data or {}).get("awb") or (shipment_data or {}).get("awb")
    if not awb:
        raise ValueError("Missing AWB in TMS payload")
    scope = tenant_scope_from_key(api_key)

    res = await db.execute(
        select(Shipment).where(Shipment.awb == awb, Shipment.tenant_scope == scope)
    )
    shipment = res.scalar_one_or_none()
    cust = (ndr_data or {}).get("customer") or {}
    addr = (ndr_data or {}).get("address") or (shipment_data or {}).get("address") or {}

    if shipment is None:
        shipment = Shipment(
            awb=awb,
            tenant_scope=scope,
            ndr_id=(ndr_data or {}).get("ndr_id"),
            brand=(ndr_data or {}).get("brand") or (shipment_data or {}).get("brand") or "Dellivery",
            reason_code=(ndr_data or {}).get("reason_code") or "CUSTOMER_NOT_REACHABLE",
            courier_remark=(ndr_data or {}).get("courier_remark"),
            attempt_no=int((ndr_data or {}).get("attempt_no") or 1),
            attempted_at=parse_iso_dt((ndr_data or {}).get("attempted_at")),
            payment_mode=(ndr_data or {}).get("payment_mode")
            or (shipment_data or {}).get("payment_mode")
            or "COD",
            cod_amount=int(
                (ndr_data or {}).get("cod_amount")
                if (ndr_data or {}).get("cod_amount") is not None
                else (shipment_data or {}).get("cod_amount") or 0
            ),
            tms_status=(shipment_data or {}).get("status") or "NDR",
            opted_out=bool((shipment_data or {}).get("opted_out", False)),
            next_attempt=(shipment_data or {}).get("next_attempt"),
            customer_name=cust.get("name"),
            customer_phone=cust.get("phone"),
            preferred_language=cust.get("preferred_language"),
            address_line1=addr.get("line1"),
            address_landmark=addr.get("landmark"),
            address_city=addr.get("city"),
            address_pincode=addr.get("pincode"),
            items_json=(ndr_data or {}).get("items") or [],
        )
        db.add(shipment)
        await db.flush()
        await record_event(
            db,
            awb=awb,
            event_type="NDR_INGESTED",
            actor="tms",
            summary=f"NDR ingested: {shipment.reason_code} (attempt #{shipment.attempt_no}, {shipment.brand})",
            detail={
                "ndr_id": shipment.ndr_id,
                "reason_code": shipment.reason_code,
                "brand": shipment.brand,
                "cod_amount": shipment.cod_amount,
            },
        )
    else:
        if ndr_data:
            shipment.reason_code = ndr_data.get("reason_code") or shipment.reason_code
            shipment.courier_remark = ndr_data.get("courier_remark") or shipment.courier_remark
            shipment.ndr_id = ndr_data.get("ndr_id") or shipment.ndr_id
        if shipment_data:
            shipment.tms_status = shipment_data.get("status") or shipment.tms_status
            shipment.opted_out = bool(shipment_data.get("opted_out", shipment.opted_out))
            shipment.next_attempt = shipment_data.get("next_attempt") or shipment.next_attempt
        await db.flush()
    return shipment


async def poll_tms_ndrs(
    db: AsyncSession, *, api_key: str, max_pages: int = 1, max_items: int = 20
) -> dict[str, int]:
    client = TmsClient(api_key=api_key)
    ingested = 0
    started = 0
    try:
        async for ndr in client.iter_ndrs(status="open", per_page=50, max_pages=max_pages):
            if ingested >= max_items:
                break
            awb = ndr.get("awb")
            if not awb:
                continue
            scope = tenant_scope_from_key(api_key)
            existing = await db.execute(
                select(Shipment).where(Shipment.awb == awb, Shipment.tenant_scope == scope)
            )
            if existing.scalar_one_or_none() is not None:
                continue
            shipment = await upsert_shipment_from_tms(db, ndr_data=ndr, api_key=api_key)
            ingested += 1
            await start_conversation(db, shipment=shipment, tms_api_key=api_key, channel="whatsapp")
            started += 1
    except TmsError as exc:
        logger.warning("TMS poll stopped early: %s", exc)
    await db.commit()
    return {"ingested": ingested, "conversations_started": started}


async def process_due_reminders(db: AsyncSession) -> dict[str, int]:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    remind_cutoff = now - timedelta(minutes=settings.reminder_delay_minutes)
    escalate_cutoff = now - timedelta(minutes=settings.escalate_delay_minutes)

    res = await db.execute(
        select(Conversation, Shipment)
        .join(Shipment, Conversation.shipment_id == Shipment.id)
        .where(
            Conversation.status.in_(["OPEN", "AWAITING_CONFIRMATION"]),
            Conversation.is_eval.is_(False),
            Conversation.last_customer_message_at.is_(None),
        )
    )
    reminded = 0
    escalated = 0
    for conv, ship in res.all():
        anchor = conv.last_outbound_at or conv.created_at
        if anchor is None:
            continue
        if anchor.tzinfo is None:
            anchor = anchor.replace(tzinfo=timezone.utc)
        if conv.reminder_count == 0 and anchor <= remind_cutoff:
            sent, _ = await send_single_reminder(db, conversation=conv, shipment=ship)
            if sent:
                reminded += 1
        elif conv.reminder_count >= 1 and anchor <= escalate_cutoff:
            await send_single_reminder(db, conversation=conv, shipment=ship)
            escalated += 1
    return {"reminded": reminded, "escalated": escalated}


async def run_scheduler_loop(stop_event: asyncio.Event) -> None:
    settings = get_settings()
    factory = get_session_factory()
    logger.info("Background scheduler started (poll every %ds)", settings.poll_interval_seconds)
    while not stop_event.is_set():
        try:
            async with factory() as db:
                await process_due_reminders(db)
                if settings.tms_api_key:
                    await poll_tms_ndrs(db, api_key=settings.tms_api_key, max_pages=1, max_items=5)
        except Exception as exc:
            logger.warning("Scheduler iteration error: %s", exc)
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=settings.poll_interval_seconds)
        except asyncio.TimeoutError:
            continue
