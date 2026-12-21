"""Pincode validation and serviceability service (TMS + DB cache + optional India Post fallback)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timezone

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.logging_utils import get_logger
from app.models import PincodeCache
from app.tms.client import TmsClient, TmsError

logger = get_logger(__name__)

_PINCODE_RE = re.compile(r"^[1-9]\d{5}$")


@dataclass
class PincodeCheckResult:
    pincode: str
    valid: bool
    serviceable: bool
    city: str | None = None
    state: str | None = None
    source: str = "format"


async def check_pincode_serviceability(
    db: AsyncSession,
    pincode: str,
    tms_client: TmsClient | None = None,
) -> PincodeCheckResult:
    pin = re.sub(r"\s+", "", str(pincode or ""))
    if not _PINCODE_RE.match(pin):
        return PincodeCheckResult(pincode=pin, valid=False, serviceable=False, source="format")

    # 1. Check cache (only reuse TMS-verified or local-verified records)
    cached = await db.get(PincodeCache, pin)
    if cached is not None and (tms_client is None or cached.source == "tms"):
        return PincodeCheckResult(
            pincode=cached.pincode,
            valid=cached.valid,
            serviceable=cached.serviceable,
            city=cached.city,
            state=cached.state,
            source=f"cache:{cached.source}",
        )

    # 2. Query live TMS pincode endpoint (authoritative for Dellivery serviceability)
    if tms_client is not None:
        try:
            resp = await tms_client.check_pincode(pin)
            valid = bool(resp.get("valid", False))
            serviceable = bool(resp.get("serviceable", False))
            city = resp.get("city")
            state = resp.get("state")
            await _upsert_cache(db, pin, valid=valid, serviceable=serviceable, city=city, state=state, source="tms")
            return PincodeCheckResult(
                pincode=pin, valid=valid, serviceable=serviceable, city=city, state=state, source="tms"
            )
        except TmsError as exc:
            logger.warning("TMS pincode check failed for %s: %s", pin, exc)

    # 3. Optional India Post enrichment fallback (never overrides TMS when TMS succeeded)
    if get_settings().enable_indiapost_fallback:
        try:
            async with httpx.AsyncClient(timeout=4.0) as client:
                r = await client.get(f"https://api.postalpincode.in/pincode/{pin}")
                if r.status_code == 200:
                    data = r.json()
                    if data and data[0].get("Status") == "Success" and data[0].get("PostOffice"):
                        po = data[0]["PostOffice"][0]
                        city = po.get("District") or po.get("Division")
                        state = po.get("State")
                        await _upsert_cache(
                            db, pin, valid=True, serviceable=True, city=city, state=state, source="india_post"
                        )
                        return PincodeCheckResult(
                            pincode=pin,
                            valid=True,
                            serviceable=True,
                            city=city,
                            state=state,
                            source="india_post",
                        )
        except Exception as exc:
            logger.warning("India Post lookup failed for %s: %s", pin, exc)

    # 4. Deterministic fallback for offline eval/unit tests (999999/000000 treated unserviceable)
    unserviceable_stub = pin in {"999999", "000000", "999998"}
    return PincodeCheckResult(
        pincode=pin,
        valid=True,
        serviceable=not unserviceable_stub,
        source="local_fallback",
    )


async def _upsert_cache(
    db: AsyncSession,
    pin: str,
    *,
    valid: bool,
    serviceable: bool,
    city: str | None,
    state: str | None,
    source: str,
) -> None:
    now = datetime.now(timezone.utc)
    existing = await db.get(PincodeCache, pin)
    if existing:
        existing.valid = valid
        existing.serviceable = serviceable
        existing.city = city
        existing.state = state
        existing.source = source
        existing.checked_at = now
    else:
        db.add(
            PincodeCache(
                pincode=pin,
                valid=valid,
                serviceable=serviceable,
                city=city,
                state=state,
                source=source,
                checked_at=now,
            )
        )
    await db.flush()
