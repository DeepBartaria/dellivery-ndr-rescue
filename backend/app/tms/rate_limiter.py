"""Async per-key token-bucket rate limiter to respect TMS 30 RPM ceiling."""

from __future__ import annotations

import asyncio
import time


class TokenBucketRateLimiter:
    def __init__(self, rate_per_minute: float = 26.0, burst: float | None = None) -> None:
        self.rate_per_sec = max(rate_per_minute / 60.0, 0.05)
        self.capacity = float(burst if burst is not None else min(max(rate_per_minute / 6.0, 2.0), 10.0))
        self._tokens: float = self.capacity
        self._last_refill: float = time.monotonic()
        self._lock = asyncio.Lock()

    async def acquire(self) -> None:
        while True:
            async with self._lock:
                now = time.monotonic()
                elapsed = max(0.0, now - self._last_refill)
                self._tokens = min(self.capacity, self._tokens + elapsed * self.rate_per_sec)
                self._last_refill = now
                if self._tokens >= 1.0:
                    self._tokens -= 1.0
                    return
                wait_seconds = (1.0 - self._tokens) / self.rate_per_sec
            await asyncio.sleep(min(wait_seconds, 5.0))


class KeyedRateLimiterRegistry:
    """Maintains an independent rate limiter bucket per TMS API key."""

    def __init__(self, rate_per_minute: float = 26.0) -> None:
        self.rate_per_minute = rate_per_minute
        self._buckets: dict[str, TokenBucketRateLimiter] = {}

    def get(self, api_key: str) -> TokenBucketRateLimiter:
        key_id = api_key[-12:] if len(api_key) >= 12 else api_key
        if key_id not in self._buckets:
            self._buckets[key_id] = TokenBucketRateLimiter(self.rate_per_minute)
        return self._buckets[key_id]

    async def acquire(self, api_key: str) -> None:
        await self.get(api_key).acquire()
