"""Append-only timeline events and lightweight SSE broadcast hub."""

from __future__ import annotations

import asyncio
import json
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import TimelineEvent
from app.safety.pii import redact_dict_for_logs


class EventBroadcaster:
    def __init__(self) -> None:
        self._subscribers: set[asyncio.Queue[str]] = set()

    def subscribe(self) -> asyncio.Queue[str]:
        q: asyncio.Queue[str] = asyncio.Queue(maxsize=100)
        self._subscribers.add(q)
        return q

    def unsubscribe(self, q: asyncio.Queue[str]) -> None:
        self._subscribers.discard(q)

    def publish(self, event: dict[str, Any]) -> None:
        payload = json.dumps(event, default=str)
        dead: list[asyncio.Queue[str]] = []
        for q in list(self._subscribers):
            try:
                q.put_nowait(payload)
            except asyncio.QueueFull:
                dead.append(q)
        for q in dead:
            self._subscribers.discard(q)


broadcaster = EventBroadcaster()


async def record_event(
    db: AsyncSession,
    *,
    awb: str,
    event_type: str,
    summary: str,
    actor: str = "system",
    conversation_id: str | None = None,
    detail: dict[str, Any] | None = None,
) -> TimelineEvent:
    safe_detail = redact_dict_for_logs(detail or {})
    ev = TimelineEvent(
        awb=awb,
        conversation_id=conversation_id,
        event_type=event_type,
        actor=actor,
        summary=summary[:300],
        detail_json=safe_detail,
    )
    db.add(ev)
    await db.flush()
    broadcaster.publish(
        {
            "type": event_type,
            "awb": awb,
            "conversation_id": conversation_id,
            "actor": actor,
            "summary": ev.summary,
            "created_at": ev.created_at.isoformat() if ev.created_at else None,
        }
    )
    return ev
