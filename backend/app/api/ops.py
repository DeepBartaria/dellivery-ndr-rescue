"""Ops utility endpoints: demo NDR creation, TMS poll trigger, pincode check, SSE stream."""

from __future__ import annotations

import asyncio
import random
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.orchestrator import start_conversation
from app.config import get_settings
from app.db import get_db
from app.models import Shipment
from app.schemas import CreateDemoNdrRequest
from app.services.events import broadcaster, record_event
from app.services.pincode import check_pincode_serviceability
from app.services.scheduler import poll_tms_ndrs, process_due_reminders, upsert_shipment_from_tms
from app.tms.client import TmsClient, TmsError

router = APIRouter(prefix="/api", tags=["ops"])

_BRANDS = [
    "Wakefit",
    "Plum",
    "Bewakoof",
    "boAt",
    "Snitch",
    "Mamaearth",
    "Sugar Cosmetics",
    "The Souled Store",
]
_REMARKS = {
    "CUSTOMER_NOT_REACHABLE": "Phone switched off, no answer at door",
    "ADDRESS_ISSUE": "Address incomplete, house number missing",
    "FUTURE_DELIVERY_REQUESTED": "Customer asked to come later",
    "CUSTOMER_REFUSED": "Customer says not ordered",
    "COD_NOT_READY": "Customer did not have cash",
}


@router.post("/ops/poll-tms")
async def trigger_tms_poll(
    max_items: int = Query(default=5, ge=1, le=50),
    db: AsyncSession = Depends(get_db),
) -> dict:
    api_key = get_settings().tms_api_key
    if not api_key:
        raise HTTPException(
            status_code=400, detail="TMS_API_KEY is not configured on backend."
        )
    return await poll_tms_ndrs(db, api_key=api_key, max_pages=1, max_items=max_items)


@router.post("/ops/run-reminders")
async def trigger_reminders(db: AsyncSession = Depends(get_db)) -> dict:
    return await process_due_reminders(db)


@router.post("/ops/demo-ndr")
async def create_demo_ndr(
    body: CreateDemoNdrRequest,
    db: AsyncSession = Depends(get_db),
) -> dict:
    api_key = get_settings().tms_api_key
    if body.use_tms_sandbox and api_key:
        try:
            client = TmsClient(api_key=api_key)
            ndr = await client.create_sandbox_ndr(
                reason_code=body.reason_code,
                language=body.language,
                customer_name=body.customer_name,
            )
            ship = await upsert_shipment_from_tms(db, ndr_data=ndr, api_key=api_key)
            conv, msgs = await start_conversation(
                db,
                shipment=ship,
                tms_api_key=api_key,
                channel="web_chat",
                language_override=body.language,
            )
            return {"conversation_id": conv.id, "awb": ship.awb, "opening": msgs[0], "source": "tms"}
        except TmsError as exc:
            raise HTTPException(status_code=502, detail=f"TMS sandbox NDR creation failed: {exc}") from exc

    awb = f"DLVDEMO{uuid4().hex[:7].upper()}"
    brand = body.brand or random.choice(_BRANDS)
    ship = Shipment(
        awb=awb,
        tenant_scope="demo",
        ndr_id=f"NDRDEMO{uuid4().hex[:6].upper()}",
        brand=brand,
        reason_code=body.reason_code,
        courier_remark=_REMARKS.get(body.reason_code, "Failed delivery attempt"),
        attempt_no=random.choice([1, 2]),
        attempted_at=datetime.now(timezone.utc),
        payment_mode="COD",
        cod_amount=random.choice([399, 549, 749, 999, 1299]),
        tms_status="NDR",
        customer_name=body.customer_name,
        customer_phone="9876543210",
        preferred_language=body.language,
        address_line1="108, Civil Lines",
        address_city="Bengaluru" if body.language == "en" else ("Chennai" if body.language == "ta" else "Lucknow"),
        address_pincode="560038" if body.language == "en" else ("600040" if body.language == "ta" else "226010"),
        items_json=[{"sku": "SKU1042", "name": "Cotton Kurta", "qty": 1}],
    )
    db.add(ship)
    await db.flush()
    await record_event(
        db,
        awb=awb,
        event_type="NDR_INGESTED",
        actor="system",
        summary=f"Demo NDR created: {ship.reason_code} ({brand})",
        detail={"demo": True, "reason_code": ship.reason_code, "brand": brand},
    )
    conv, msgs = await start_conversation(
        db,
        shipment=ship,
        channel="web_chat",
        language_override=body.language,
    )
    return {"conversation_id": conv.id, "awb": ship.awb, "opening": msgs[0], "source": "demo"}


@router.get("/pincodes/{pincode}")
async def check_pincode(
    pincode: str,
    db: AsyncSession = Depends(get_db),
) -> dict:
    api_key = get_settings().tms_api_key
    client = TmsClient(api_key=api_key) if api_key else None
    res = await check_pincode_serviceability(db, pincode, tms_client=client)
    await db.commit()
    return {
        "pincode": res.pincode,
        "valid": res.valid,
        "serviceable": res.serviceable,
        "city": res.city,
        "state": res.state,
        "source": res.source,
    }


@router.get("/events/stream")
async def stream_events() -> StreamingResponse:
    queue = broadcaster.subscribe()

    async def event_gen():
        try:
            yield ": connected\n\n"
            while True:
                try:
                    data = await asyncio.wait_for(queue.get(), timeout=20.0)
                    yield f"data: {data}\n\n"
                except asyncio.TimeoutError:
                    yield ": keepalive\n\n"
        finally:
            broadcaster.unsubscribe(queue)

    return StreamingResponse(
        event_gen(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
    )
