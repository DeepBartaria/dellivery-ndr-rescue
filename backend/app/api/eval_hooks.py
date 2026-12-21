"""Exact automated evaluation test hooks (enabled via ENABLE_EVAL_HOOKS env flag)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.orchestrator import handle_customer_message, start_conversation
from app.config import get_settings
from app.db import get_db
from app.logging_utils import get_logger
from app.models import Conversation, Shipment
from app.schemas import (
    EvalCreateConversationRequest,
    EvalCreateConversationResponse,
    EvalReplyMessage,
    EvalSendMessageRequest,
    EvalSendMessageResponse,
)
from app.services.scheduler import upsert_shipment_from_tms
from app.tms.client import TmsClient, TmsError

logger = get_logger(__name__)
router = APIRouter(prefix="/api/eval", tags=["eval-hooks"])


def _require_eval_enabled() -> None:
    if not get_settings().enable_eval_hooks:
        raise HTTPException(status_code=404, detail="Eval hooks are disabled")


@router.post("/conversations", response_model=EvalCreateConversationResponse)
async def eval_create_conversation(
    body: EvalCreateConversationRequest,
    db: AsyncSession = Depends(get_db),
) -> EvalCreateConversationResponse:
    _require_eval_enabled()
    client = TmsClient(api_key=body.tms_api_key)

    ndr_data = None
    shipment_data = None
    try:
        ndr_data = await client.get_ndr_by_awb(body.awb)
    except TmsError as exc:
        logger.warning("GET /v1/ndr?awb=%s failed: %s", body.awb, exc)

    try:
        shipment_data = await client.get_shipment(body.awb)
    except TmsError as exc:
        if ndr_data is None:
            raise HTTPException(
                status_code=502, detail=f"Could not fetch shipment {body.awb} from TMS: {exc}"
            ) from exc

    if ndr_data is None and shipment_data is None:
        raise HTTPException(status_code=404, detail=f"AWB {body.awb} not found in TMS")

    shipment = await upsert_shipment_from_tms(
        db, ndr_data=ndr_data, shipment_data=shipment_data, api_key=body.tms_api_key
    )
    conv, opening_msgs = await start_conversation(
        db,
        shipment=shipment,
        tms_api_key=body.tms_api_key,
        channel="eval",
        is_eval=True,
    )
    return EvalCreateConversationResponse(
        conversation_id=conv.id,
        messages=[EvalReplyMessage(text=m) for m in opening_msgs],
    )


@router.post("/conversations/{conversation_id}/messages", response_model=EvalSendMessageResponse)
async def eval_send_message(
    conversation_id: str,
    body: EvalSendMessageRequest,
    db: AsyncSession = Depends(get_db),
) -> EvalSendMessageResponse:
    _require_eval_enabled()
    conv = await db.get(Conversation, conversation_id)
    if conv is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    shipment = await db.get(Shipment, conv.shipment_id)
    if shipment is None:
        raise HTTPException(status_code=404, detail="Shipment not found")

    api_key = conv.tms_api_key or get_settings().tms_api_key
    tms_client = TmsClient(api_key=api_key) if api_key else None

    replies = await handle_customer_message(
        db,
        conversation=conv,
        shipment=shipment,
        customer_text=body.text,
        tms_client=tms_client,
    )
    return EvalSendMessageResponse(messages=[EvalReplyMessage(text=m) for m in replies])
