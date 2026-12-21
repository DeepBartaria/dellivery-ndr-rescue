"""Best-effort TMS webhook ingestion endpoint (polling remains source of truth)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.orchestrator import start_conversation
from app.config import get_settings
from app.db import get_db
from app.logging_utils import get_logger
from app.models import Shipment
from app.schemas import TmsWebhookPayload
from app.services.scheduler import tenant_scope_from_key, upsert_shipment_from_tms
from app.tms.client import TmsClient, TmsError

logger = get_logger(__name__)
router = APIRouter(prefix="/api/webhooks", tags=["webhooks"])


@router.post("/tms")
async def receive_tms_webhook(
    payload: TmsWebhookPayload,
    db: AsyncSession = Depends(get_db),
) -> dict:
    awb = payload.awb or payload.data.get("awb")
    if not awb:
        raise HTTPException(status_code=400, detail="Missing awb in webhook payload")

    api_key = get_settings().tms_api_key
    scope = tenant_scope_from_key(api_key)
    existing = await db.execute(
        select(Shipment).where(Shipment.awb == awb, Shipment.tenant_scope == scope)
    )
    if existing.scalar_one_or_none() is not None:
        return {"status": "duplicate_ignored", "awb": awb}

    ndr_data = payload.data if payload.data.get("reason_code") else None
    if ndr_data is None and api_key:
        try:
            ndr_data = await TmsClient(api_key=api_key).get_ndr_by_awb(awb)
        except TmsError as exc:
            logger.warning("Webhook follow-up fetch failed for %s: %s", awb, exc)

    if ndr_data is None:
        return {"status": "queued_for_poll", "awb": awb}

    ship = await upsert_shipment_from_tms(db, ndr_data=ndr_data, api_key=api_key)
    conv, _ = await start_conversation(db, shipment=ship, tms_api_key=api_key, channel="whatsapp")
    return {"status": "ingested", "awb": awb, "conversation_id": conv.id}
