"""Ops console metrics API."""

from __future__ import annotations

import statistics
from collections import Counter, defaultdict

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.models import Conversation, Shipment
from app.schemas import MetricsOut

router = APIRouter(prefix="/api/metrics", tags=["metrics"])

AVG_RTO_FREIGHT_SAVED_INR = 175  # midpoint of ₹150–₹200 brand brief estimate


@router.get("", response_model=MetricsOut)
async def get_metrics(
    include_eval: bool = Query(default=True),
    db: AsyncSession = Depends(get_db),
) -> MetricsOut:
    stmt = select(Conversation, Shipment).join(Shipment, Conversation.shipment_id == Shipment.id)
    if not include_eval:
        stmt = stmt.where(Conversation.is_eval.is_(False))
    rows = (await db.execute(stmt)).all()

    total = len(rows)
    contacted = 0
    resolved = 0
    rescued = 0
    rto_confirmed = 0
    opted_out = 0
    closed_politely = 0
    needs_ops = 0
    human_takeover = 0
    open_active = 0
    total_cost = 0.0
    ttr_minutes: list[float] = []

    by_reason: Counter[str] = Counter()
    by_language: Counter[str] = Counter()
    by_outcome: Counter[str] = Counter()
    by_brand: dict[str, dict[str, int]] = defaultdict(lambda: {"total": 0, "rescued": 0, "rto": 0})

    for c, s in rows:
        if c.first_outbound_at is not None:
            contacted += 1
        total_cost += float(c.cost_inr or 0.0)
        by_reason[s.reason_code] += 1
        by_language[c.language] += 1
        by_outcome[c.outcome_action or c.status.lower()] += 1
        by_brand[c.brand]["total"] += 1

        if c.status == "RESOLVED":
            resolved += 1
            if c.outcome_action in ("reattempt", "address_update", "prepaid"):
                rescued += 1
                by_brand[c.brand]["rescued"] += 1
        elif c.status == "RTO_CONFIRMED":
            resolved += 1
            rto_confirmed += 1
            by_brand[c.brand]["rto"] += 1
        elif c.status == "OPTED_OUT":
            resolved += 1
            opted_out += 1
        elif c.status == "CLOSED_POLITELY":
            resolved += 1
            closed_politely += 1
        elif c.status == "NEEDS_OPS":
            needs_ops += 1
        elif c.status == "HUMAN_TAKEOVER":
            human_takeover += 1
        else:
            open_active += 1

        if c.resolved_at and c.created_at:
            start = c.created_at
            end = c.resolved_at
            delta_min = max(0.0, (end - start).total_seconds() / 60.0)
            ttr_minutes.append(delta_min)

    rescued_rate = round((rescued / contacted) * 100.0, 1) if contacted > 0 else 0.0
    rto_rate = round((rto_confirmed / total) * 100.0, 1) if total > 0 else 0.0
    median_ttr = round(statistics.median(ttr_minutes), 1) if ttr_minutes else None
    cost_per_rescued = round(total_cost / rescued, 2) if rescued > 0 else 0.0

    return MetricsOut(
        total_conversations=total,
        contacted=contacted,
        resolved=resolved,
        rescued=rescued,
        rto_confirmed=rto_confirmed,
        opted_out=opted_out,
        closed_politely=closed_politely,
        needs_ops=needs_ops,
        human_takeover=human_takeover,
        open_active=open_active,
        rescued_rate_pct=rescued_rate,
        rto_rate_pct=rto_rate,
        median_time_to_resolve_minutes=median_ttr,
        total_cost_inr=round(total_cost, 2),
        cost_per_rescued_inr=cost_per_rescued,
        estimated_freight_saved_inr=rescued * AVG_RTO_FREIGHT_SAVED_INR,
        by_reason=dict(by_reason),
        by_language=dict(by_language),
        by_outcome=dict(by_outcome),
        by_brand=dict(by_brand),
    )
