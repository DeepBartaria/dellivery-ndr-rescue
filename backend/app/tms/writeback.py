"""DB-backed idempotent TMS write-back executor with reconcile-on-ambiguous-write."""

from __future__ import annotations

import asyncio
import hashlib
import json
from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.logging_utils import get_logger
from app.models import Conversation, Shipment, TmsWriteOp
from app.safety.pii import redact_dict_for_logs
from app.services.events import record_event
from app.tms.client import TmsAmbiguousWriteError, TmsClient, TmsConflictError, TmsError

logger = get_logger(__name__)


@dataclass
class WriteBackResult:
    ok: bool
    status: str  # SUCCEEDED | CONFLICT_OPTED_OUT | FAILED
    reconciled: bool = False
    response: dict[str, Any] | None = None
    error: str | None = None
    idempotency_key: str = ""


def make_idempotency_key(conversation_id: str, action: str, payload: dict[str, Any]) -> str:
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    digest = hashlib.sha256(f"{conversation_id}:{action}:{canonical}".encode("utf-8")).hexdigest()[:16]
    return f"ndr-{action}-{conversation_id[:8]}-{digest}"


def _state_matches_write(action: str, payload: dict[str, Any], shipment_state: dict[str, Any]) -> bool:
    """Check whether GET /v1/shipments/{awb} already reflects our intended write."""
    status = (shipment_state.get("status") or "").upper()
    if action == "reattempt":
        na = shipment_state.get("next_attempt") or {}
        return na.get("date") == payload.get("date") and na.get("slot") == payload.get("slot")
    if action == "address":
        addr = shipment_state.get("address") or {}
        return (
            addr.get("pincode") == payload.get("pincode")
            and (addr.get("line1") or "").strip().lower() == (payload.get("line1") or "").strip().lower()
        )
    if action == "payment_mode":
        pm = (shipment_state.get("payment_mode") or "").upper()
        return pm in ("PREPAID", "PREPAID_PENDING")
    if action == "rto":
        return "RTO" in status
    if action == "opt_out":
        return bool(shipment_state.get("opted_out")) is True
    return False


async def _dispatch(client: TmsClient, awb: str, action: str, payload: dict[str, Any], key: str) -> dict[str, Any]:
    if action == "reattempt":
        return await client.schedule_reattempt(
            awb,
            date=payload["date"],
            slot=payload["slot"],
            note=payload.get("note", "Confirmed by customer via NDR rescue"),
            idempotency_key=key,
        )
    if action == "address":
        return await client.update_address(
            awb,
            line1=payload["line1"],
            landmark=payload.get("landmark", ""),
            city=payload.get("city", ""),
            pincode=payload["pincode"],
            idempotency_key=key,
        )
    if action == "payment_mode":
        return await client.switch_to_prepaid(awb, idempotency_key=key)
    if action == "rto":
        return await client.mark_rto(
            awb,
            reason=payload.get("reason", "Customer refused or cancelled"),
            idempotency_key=key,
        )
    if action == "opt_out":
        return await client.opt_out(awb, idempotency_key=key)
    raise ValueError(f"Unsupported TMS write action: {action}")


def _endpoint_for(awb: str, action: str) -> str:
    mapping = {
        "reattempt": f"/v1/shipments/{awb}/reattempt",
        "address": f"/v1/shipments/{awb}/address",
        "payment_mode": f"/v1/shipments/{awb}/payment-mode",
        "rto": f"/v1/shipments/{awb}/rto",
        "opt_out": f"/v1/shipments/{awb}/opt-out",
    }
    return mapping[action]


async def execute_tms_write(
    db: AsyncSession,
    *,
    conversation: Conversation,
    shipment: Shipment,
    action: str,
    payload: dict[str, Any],
    tms_client: TmsClient | None,
    max_ambiguous_retries: int = 3,
) -> WriteBackResult:
    """Persist an idempotency key, execute write against TMS, and reconcile on lost responses."""
    idem_key = make_idempotency_key(conversation.id, action, payload)

    existing_res = await db.execute(
        select(TmsWriteOp).where(TmsWriteOp.idempotency_key == idem_key)
    )
    op = existing_res.scalar_one_or_none()
    if op and op.status == "SUCCEEDED":
        logger.info("Skipping duplicate TMS write for %s (%s)", shipment.awb, idem_key)
        return WriteBackResult(
            ok=True,
            status="SUCCEEDED",
            reconciled=op.reconciled,
            response=op.response_json,
            idempotency_key=idem_key,
        )

    if op is None:
        op = TmsWriteOp(
            idempotency_key=idem_key,
            conversation_id=conversation.id,
            awb=shipment.awb,
            action=action,
            endpoint=_endpoint_for(shipment.awb, action),
            payload_json=payload,
            status="IN_FLIGHT",
            attempts=0,
        )
        db.add(op)
        await db.flush()

    await record_event(
        db,
        awb=shipment.awb,
        conversation_id=conversation.id,
        event_type="TMS_WRITE_STARTED",
        actor="agent",
        summary=f"Writing {action} to TMS (key={idem_key[:20]}…)",
        detail={"action": action, "idempotency_key": idem_key, "payload": redact_dict_for_logs(payload)},
    )

    # Local-only mode (eval harness / offline demo without TMS key)
    if tms_client is None:
        op.status = "SUCCEEDED"
        op.attempts += 1
        op.response_json = {"simulated": True, "action": action, "awb": shipment.awb}
        _apply_local_shipment_update(shipment, action, payload, op.response_json)
        await record_event(
            db,
            awb=shipment.awb,
            conversation_id=conversation.id,
            event_type="TMS_WRITE_SUCCEEDED",
            actor="system",
            summary=f"TMS write simulated locally: {action}",
            detail={"simulated": True, "action": action},
        )
        await db.flush()
        return WriteBackResult(
            ok=True, status="SUCCEEDED", response=op.response_json, idempotency_key=idem_key
        )

    last_error: str | None = None
    for attempt in range(max_ambiguous_retries):
        op.attempts += 1
        op.status = "IN_FLIGHT"
        await db.flush()
        try:
            resp = await _dispatch(tms_client, shipment.awb, action, payload, idem_key)
            op.status = "SUCCEEDED"
            op.response_json = resp
            op.last_error = None
            _apply_local_shipment_update(shipment, action, payload, resp)
            await record_event(
                db,
                awb=shipment.awb,
                conversation_id=conversation.id,
                event_type="TMS_WRITE_SUCCEEDED",
                actor="tms",
                summary=f"TMS updated: {action} succeeded on attempt {op.attempts}",
                detail={"action": action, "idempotency_key": idem_key, "attempts": op.attempts},
            )
            await db.flush()
            return WriteBackResult(
                ok=True, status="SUCCEEDED", response=resp, idempotency_key=idem_key
            )
        except TmsConflictError as exc:
            op.status = "CONFLICT_OPTED_OUT"
            op.last_error = str(exc)
            shipment.opted_out = True
            await record_event(
                db,
                awb=shipment.awb,
                conversation_id=conversation.id,
                event_type="TMS_WRITE_FAILED",
                actor="tms",
                summary=f"TMS returned 409 conflict on {action} (customer opted out)",
                detail={"action": action, "status_code": 409},
            )
            await db.flush()
            return WriteBackResult(
                ok=False,
                status="CONFLICT_OPTED_OUT",
                error=str(exc),
                idempotency_key=idem_key,
            )
        except TmsAmbiguousWriteError as exc:
            last_error = str(exc)
            logger.warning(
                "Ambiguous TMS write for %s (%s), attempting reconciliation before retry",
                shipment.awb,
                action,
            )
            # Reconcile: check if the TMS actually committed the write before dropping the response!
            try:
                state = await tms_client.get_shipment(shipment.awb)
                if _state_matches_write(action, payload, state):
                    op.status = "SUCCEEDED"
                    op.reconciled = True
                    op.response_json = state
                    op.last_error = None
                    _apply_local_shipment_update(shipment, action, payload, state)
                    await record_event(
                        db,
                        awb=shipment.awb,
                        conversation_id=conversation.id,
                        event_type="TMS_WRITE_RECONCILED",
                        actor="tms",
                        summary=f"Reconciled {action}: write had succeeded despite dropped response",
                        detail={"action": action, "idempotency_key": idem_key},
                    )
                    await db.flush()
                    return WriteBackResult(
                        ok=True,
                        status="SUCCEEDED",
                        reconciled=True,
                        response=state,
                        idempotency_key=idem_key,
                    )
            except Exception as rec_exc:
                logger.warning("Reconciliation GET failed for %s: %s", shipment.awb, rec_exc)

            if attempt + 1 < max_ambiguous_retries:
                await asyncio.sleep(0.4 * (2**attempt))
                continue
        except TmsError as exc:
            last_error = str(exc)
            op.last_error = last_error
            if attempt + 1 < max_ambiguous_retries and (exc.status_code is None or exc.status_code >= 500):
                await asyncio.sleep(0.4 * (2**attempt))
                continue
            break

    op.status = "FAILED"
    op.last_error = last_error
    await record_event(
        db,
        awb=shipment.awb,
        conversation_id=conversation.id,
        event_type="TMS_WRITE_FAILED",
        actor="tms",
        summary=f"TMS write failed for {action}; queued for reconciliation",
        detail={"action": action, "idempotency_key": idem_key, "error": (last_error or "")[:200]},
    )
    await db.flush()
    return WriteBackResult(
        ok=False, status="FAILED", error=last_error, idempotency_key=idem_key
    )


def _apply_local_shipment_update(
    shipment: Shipment, action: str, payload: dict[str, Any], response: dict[str, Any]
) -> None:
    if action == "reattempt":
        shipment.tms_status = response.get("status") or "REATTEMPT_SCHEDULED"
        shipment.next_attempt = response.get("next_attempt") or {
            "date": payload["date"],
            "slot": payload["slot"],
        }
    elif action == "address":
        addr = response.get("address") or payload
        shipment.address_line1 = addr.get("line1") or payload["line1"]
        shipment.address_landmark = addr.get("landmark") or payload.get("landmark")
        shipment.address_city = addr.get("city") or payload.get("city") or shipment.address_city
        shipment.address_pincode = addr.get("pincode") or payload["pincode"]
    elif action == "payment_mode":
        shipment.payment_mode = response.get("payment_mode") or "PREPAID_PENDING"
        if response.get("payment_link"):
            shipment.payment_link = response["payment_link"]
    elif action == "rto":
        shipment.tms_status = response.get("status") or "RTO_INITIATED"
    elif action == "opt_out":
        shipment.opted_out = True
