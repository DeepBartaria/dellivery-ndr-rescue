"""Per-brand configuration API (G2: tone, allowed actions, languages)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.serializers import serialize_brand
from app.db import get_db
from app.models import BrandConfig
from app.schemas import BrandConfigOut, BrandConfigUpdate

router = APIRouter(prefix="/api/brands", tags=["brands"])


@router.get("", response_model=list[BrandConfigOut])
async def list_brands(db: AsyncSession = Depends(get_db)) -> list[BrandConfigOut]:
    rows = (await db.execute(select(BrandConfig).order_by(BrandConfig.name.asc()))).scalars().all()
    return [serialize_brand(b) for b in rows]


@router.put("/{brand_id}", response_model=BrandConfigOut)
async def update_brand(
    brand_id: str,
    body: BrandConfigUpdate,
    db: AsyncSession = Depends(get_db),
) -> BrandConfigOut:
    brand = await db.get(BrandConfig, brand_id)
    if brand is None:
        raise HTTPException(status_code=404, detail="Brand not found")
    if body.tone is not None:
        if body.tone not in ("warm", "concise", "formal"):
            raise HTTPException(status_code=400, detail="tone must be warm, concise, or formal")
        brand.tone = body.tone
    if body.allowed_actions is not None:
        valid_actions = {"reattempt", "address_update", "prepaid", "rto"}
        brand.allowed_actions = [a for a in body.allowed_actions if a in valid_actions]
    if body.languages is not None:
        valid_langs = {"en", "hinglish", "hi", "ta"}
        brand.languages = [l for l in body.languages if l in valid_langs]
    if body.default_language is not None:
        brand.default_language = body.default_language
    if body.reminder_delay_minutes is not None:
        brand.reminder_delay_minutes = max(1, min(1440, body.reminder_delay_minutes))
    if body.max_reminders is not None:
        brand.max_reminders = max(0, min(1, body.max_reminders))  # Enforce anti-spam cap <= 1
    if body.ops_contact is not None:
        brand.ops_contact = body.ops_contact
    if body.active is not None:
        brand.active = body.active
    await db.commit()
    await db.refresh(brand)
    return serialize_brand(brand)
