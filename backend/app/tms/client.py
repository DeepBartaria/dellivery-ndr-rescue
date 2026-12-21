"""Resilient async client for the Dellivery TMS Sandbox API."""

from __future__ import annotations

import asyncio
import random
from collections.abc import AsyncIterator
from typing import Any

import httpx

from app.config import get_settings
from app.logging_utils import get_logger
from app.tms.rate_limiter import KeyedRateLimiterRegistry

logger = get_logger(__name__)

_registry: KeyedRateLimiterRegistry | None = None


def get_rate_limiter_registry() -> KeyedRateLimiterRegistry:
    global _registry
    if _registry is None:
        _registry = KeyedRateLimiterRegistry(rate_per_minute=get_settings().tms_rate_limit_rpm)
    return _registry


class TmsError(Exception):
    def __init__(self, message: str, status_code: int | None = None, body: Any = None) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.body = body


class TmsConflictError(TmsError):
    """Raised on 409 (e.g., OPTED_OUT)."""


class TmsAmbiguousWriteError(TmsError):
    """Raised when a write request times out or drops connection (may have committed)."""


class TmsClient:
    def __init__(
        self,
        api_key: str,
        base_url: str | None = None,
        timeout_seconds: float | None = None,
        max_retries: int | None = None,
        rate_limiter: KeyedRateLimiterRegistry | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
        skip_rate_limit: bool = False,
    ) -> None:
        settings = get_settings()
        self.api_key = api_key
        self.base_url = (base_url or settings.tms_base_url).rstrip("/")
        self.timeout_seconds = timeout_seconds if timeout_seconds is not None else settings.tms_timeout_seconds
        self.max_retries = max_retries if max_retries is not None else settings.tms_max_retries
        self.rate_limiter = rate_limiter or get_rate_limiter_registry()
        self.transport = transport
        self.skip_rate_limit = skip_rate_limit

    def _headers(self, idempotency_key: str | None = None) -> dict[str, str]:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key
        return headers

    def _backoff(self, attempt: int) -> float:
        base = min(0.35 * (2**attempt), 4.0)
        return base + random.uniform(0.05, 0.25)

    async def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
        idempotency_key: str | None = None,
        is_write: bool = False,
    ) -> dict[str, Any]:
        url = f"{self.base_url}{path}"
        headers = self._headers(idempotency_key=idempotency_key)
        last_err: Exception | None = None

        async with httpx.AsyncClient(timeout=self.timeout_seconds, transport=self.transport) as client:
            for attempt in range(self.max_retries):
                if not self.skip_rate_limit:
                    await self.rate_limiter.acquire(self.api_key)
                try:
                    resp = await client.request(method, url, params=params, json=json_body, headers=headers)
                except (httpx.TimeoutException, httpx.TransportError) as exc:
                    last_err = exc
                    logger.warning(
                        "TMS %s %s transport error (attempt %d/%d): %s",
                        method,
                        path,
                        attempt + 1,
                        self.max_retries,
                        type(exc).__name__,
                    )
                    if is_write:
                        # Caller should reconcile state before retrying further!
                        raise TmsAmbiguousWriteError(
                            f"Ambiguous write failure on {path}: {type(exc).__name__}"
                        ) from exc
                    if attempt + 1 < self.max_retries:
                        await asyncio.sleep(self._backoff(attempt))
                        continue
                    raise TmsError(f"TMS request failed after retries: {exc}") from exc

                if resp.status_code == 429:
                    retry_after_raw = resp.headers.get("Retry-After", "2")
                    try:
                        wait = min(max(float(retry_after_raw), 0.5), 15.0)
                    except ValueError:
                        wait = 2.0
                    logger.warning("TMS 429 on %s %s; waiting %.1fs", method, path, wait)
                    if attempt + 1 < self.max_retries:
                        await asyncio.sleep(wait)
                        continue
                    raise TmsError("TMS rate limit exceeded", status_code=429, body=resp.text)

                if resp.status_code >= 500:
                    last_err = TmsError(
                        f"TMS {resp.status_code} on {path}",
                        status_code=resp.status_code,
                        body=resp.text[:300],
                    )
                    logger.warning(
                        "TMS %d on %s %s (attempt %d/%d)",
                        resp.status_code,
                        method,
                        path,
                        attempt + 1,
                        self.max_retries,
                    )
                    if is_write and resp.status_code in (502, 503, 504):
                        raise TmsAmbiguousWriteError(
                            f"Ambiguous write {resp.status_code} on {path}",
                            status_code=resp.status_code,
                            body=resp.text[:300],
                        )
                    if attempt + 1 < self.max_retries:
                        await asyncio.sleep(self._backoff(attempt))
                        continue
                    raise last_err

                if resp.status_code == 409:
                    body = _safe_json(resp)
                    raise TmsConflictError(
                        f"TMS conflict on {path}: {body}", status_code=409, body=body
                    )

                if resp.status_code >= 400:
                    body = _safe_json(resp)
                    raise TmsError(
                        f"TMS {resp.status_code} on {path}: {body}",
                        status_code=resp.status_code,
                        body=body,
                    )

                return _safe_json(resp)

        raise TmsError(f"TMS request exhausted retries: {last_err}")

    # --- Reads ---

    async def get_ndr_page(
        self,
        *,
        status: str = "open",
        page: int = 1,
        per_page: int = 50,
        awb: str | None = None,
    ) -> dict[str, Any]:
        params: dict[str, Any] = {"status": status, "page": page, "per_page": per_page}
        if awb:
            params["awb"] = awb
        return await self._request("GET", "/v1/ndr", params=params)

    async def iter_ndrs(
        self, *, status: str = "open", per_page: int = 50, max_pages: int | None = None
    ) -> AsyncIterator[dict[str, Any]]:
        page = 1
        seen_pages = 0
        while page is not None:
            data = await self.get_ndr_page(status=status, page=page, per_page=per_page)
            items = data.get("data") or []
            for item in items:
                yield item
            seen_pages += 1
            if max_pages is not None and seen_pages >= max_pages:
                break
            next_page = data.get("next_page")
            if not next_page or next_page == page or not items:
                break
            page = int(next_page)

    async def get_ndr_by_awb(self, awb: str) -> dict[str, Any] | None:
        resp = await self._request("GET", "/v1/ndr", params={"awb": awb})
        items = resp.get("data") or []
        return items[0] if items else None

    async def get_shipment(self, awb: str) -> dict[str, Any]:
        return await self._request("GET", f"/v1/shipments/{awb}")

    async def check_pincode(self, pincode: str) -> dict[str, Any]:
        return await self._request("GET", f"/v1/pincodes/{pincode}")

    # --- Writes (ALWAYS idempotent) ---

    async def schedule_reattempt(
        self, awb: str, *, date: str, slot: str, note: str, idempotency_key: str
    ) -> dict[str, Any]:
        return await self._request(
            "POST",
            f"/v1/shipments/{awb}/reattempt",
            json_body={"date": date, "slot": slot, "note": note},
            idempotency_key=idempotency_key,
            is_write=True,
        )

    async def update_address(
        self,
        awb: str,
        *,
        line1: str,
        landmark: str,
        city: str,
        pincode: str,
        idempotency_key: str,
    ) -> dict[str, Any]:
        return await self._request(
            "POST",
            f"/v1/shipments/{awb}/address",
            json_body={
                "line1": line1,
                "landmark": landmark,
                "city": city,
                "pincode": pincode,
            },
            idempotency_key=idempotency_key,
            is_write=True,
        )

    async def switch_to_prepaid(self, awb: str, *, idempotency_key: str) -> dict[str, Any]:
        return await self._request(
            "POST",
            f"/v1/shipments/{awb}/payment-mode",
            json_body={"mode": "prepaid"},
            idempotency_key=idempotency_key,
            is_write=True,
        )

    async def mark_rto(self, awb: str, *, reason: str, idempotency_key: str) -> dict[str, Any]:
        return await self._request(
            "POST",
            f"/v1/shipments/{awb}/rto",
            json_body={"reason": reason},
            idempotency_key=idempotency_key,
            is_write=True,
        )

    async def opt_out(self, awb: str, *, idempotency_key: str) -> dict[str, Any]:
        return await self._request(
            "POST",
            f"/v1/shipments/{awb}/opt-out",
            json_body={},
            idempotency_key=idempotency_key,
            is_write=True,
        )

    async def create_sandbox_ndr(
        self, *, reason_code: str, language: str = "en", customer_name: str = "Demo Customer"
    ) -> dict[str, Any]:
        return await self._request(
            "POST",
            "/v1/sandbox/ndr",
            json_body={
                "reason_code": reason_code,
                "language": language,
                "customer_name": customer_name,
            },
            is_write=False,
        )

    async def register_webhook(self, url: str) -> dict[str, Any]:
        return await self._request("POST", "/v1/webhooks", json_body={"url": url}, is_write=False)


def _safe_json(resp: httpx.Response) -> dict[str, Any]:
    try:
        data = resp.json()
        return data if isinstance(data, dict) else {"data": data}
    except Exception:
        return {"raw": resp.text[:500]}
