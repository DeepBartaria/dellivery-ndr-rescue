"""Per-brand configuration seeding and lookup."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import BrandConfig

DEFAULT_BRANDS = [
    ("Wakefit", "warm", ["reattempt", "address_update", "prepaid", "rto"], ["en", "hinglish", "hi", "ta"]),
    ("Plum", "warm", ["reattempt", "address_update", "prepaid", "rto"], ["en", "hinglish", "hi", "ta"]),
    ("Bewakoof", "concise", ["reattempt", "address_update", "prepaid", "rto"], ["en", "hinglish", "hi", "ta"]),
    ("boAt", "concise", ["reattempt", "address_update", "prepaid", "rto"], ["en", "hinglish", "hi", "ta"]),
    ("Snitch", "concise", ["reattempt", "address_update", "prepaid", "rto"], ["en", "hinglish", "hi", "ta"]),
    ("Mamaearth", "warm", ["reattempt", "address_update", "prepaid", "rto"], ["en", "hinglish", "hi", "ta"]),
    ("Sugar Cosmetics", "warm", ["reattempt", "address_update", "prepaid", "rto"], ["en", "hinglish", "hi", "ta"]),
    ("The Souled Store", "concise", ["reattempt", "address_update", "prepaid", "rto"], ["en", "hinglish", "hi", "ta"]),
    ("Bombay Shaving Co", "formal", ["reattempt", "address_update", "prepaid", "rto"], ["en", "hinglish", "hi", "ta"]),
    ("Lenskart Lite", "formal", ["reattempt", "address_update", "prepaid", "rto"], ["en", "hinglish", "hi", "ta"]),
]


async def seed_default_brands(db: AsyncSession) -> None:
    res = await db.execute(select(BrandConfig.name))
    existing = set(res.scalars().all())
    added = 0
    for name, tone, actions, langs in DEFAULT_BRANDS:
        if name not in existing:
            db.add(
                BrandConfig(
                    name=name,
                    tone=tone,
                    allowed_actions=actions,
                    languages=langs,
                    default_language="en",
                    reminder_delay_minutes=15,
                    max_reminders=1,
                )
            )
            added += 1
    if added:
        await db.commit()


async def get_brand_config(db: AsyncSession, brand_name: str) -> BrandConfig | None:
    res = await db.execute(select(BrandConfig).where(BrandConfig.name == brand_name))
    return res.scalar_one_or_none()
