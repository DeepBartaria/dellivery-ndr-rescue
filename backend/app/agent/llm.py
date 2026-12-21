"""Optional pluggable LLM adapter (Gemini / OpenAI / OpenRouter) with strict JSON + cost tracking."""

from __future__ import annotations

import asyncio
import json
import re
from dataclasses import dataclass
from typing import Any

import httpx

from app.config import get_settings
from app.logging_utils import get_logger

logger = get_logger(__name__)

# Approximate per-1M token pricing in USD (for ₹ cost per rescued shipment reporting)
_PRICING_USD_PER_1M: dict[str, tuple[float, float]] = {
    "openrouter/free": (0.0, 0.0),
    ":free": (0.0, 0.0),
    "gemini-2.5-flash": (0.15, 0.60),
    "gemini-2.0-flash": (0.10, 0.40),
    "gpt-4o-mini": (0.15, 0.60),
    "gpt-4.1-mini": (0.40, 1.60),
    "claude-3-5-haiku": (0.80, 4.00),
}

_SYSTEM_PROMPT = """You are Dellivery's multilingual NDR (failed delivery) rescue assistant.
RULES (NEVER VIOLATE):
1. Reply in the SAME language & script as the customer (en, hinglish in Roman script, hi in Devanagari, ta in Tamil script).
2. NEVER promise refunds, discounts, cashback, coupons, waivers, or free delivery.
3. Keep replies short (1-2 sentences), polite, WhatsApp-friendly.
4. Extract ONLY structured facts present in the message. Never invent pincodes or addresses.
5. Note: customer PII has been replaced with tokens like <PHONE_1>, <NAME_1>, <ADDR_1>. Keep tokens untouched if referenced.
6. Off-topic messages: politely steer back to the delivery.
7. Return STRICT JSON only with keys:
{
  "intent": "reattempt|address_update|prepaid|rto|confirm|reject|off_topic|clarify",
  "language": "en|hinglish|hi|ta",
  "day_offset": null or 0..3,
  "slot": null or "morning"|"afternoon"|"evening",
  "line1": null or string,
  "landmark": null or string,
  "pincode": null or string,
  "reply": "short helpful reply in customer's language"
}
"""


@dataclass
class LlmExtraction:
    ok: bool
    data: dict[str, Any] | None = None
    tokens_in: int = 0
    tokens_out: int = 0
    cost_inr: float = 0.0
    error: str | None = None


def estimate_cost_inr(model: str, tokens_in: int, tokens_out: int) -> float:
    settings = get_settings()
    m = model.lower()
    in_price, out_price = (0.20, 0.80)
    for prefix, prices in _PRICING_USD_PER_1M.items():
        if prefix in m:
            in_price, out_price = prices
            break
    usd = (tokens_in / 1_000_000.0) * in_price + (tokens_out / 1_000_000.0) * out_price
    return round(usd * settings.llm_usd_to_inr, 6)


def is_llm_enabled() -> bool:
    s = get_settings()
    return s.llm_provider.lower() in ("gemini", "openai", "openrouter") and bool(s.llm_api_key)


async def extract_with_llm(
    *,
    masked_customer_text: str,
    reason_code: str,
    language: str,
    brand: str,
    tone: str,
    pending_proposal: dict[str, Any] | None,
) -> LlmExtraction:
    if not is_llm_enabled():
        return LlmExtraction(ok=False, error="LLM disabled")

    settings = get_settings()
    provider = settings.llm_provider.lower()
    user_prompt = json.dumps(
        {
            "brand": brand,
            "tone": tone,
            "reason_code": reason_code,
            "current_language": language,
            "pending_proposal": pending_proposal,
            "customer_message_masked": masked_customer_text,
        },
        ensure_ascii=False,
    )

    try:
        # Enforce a HARD wall-clock timeout (httpx timeout is per-read, so slow reasoning streams can hang 200s+)
        coro = (
            _call_gemini(user_prompt)
            if provider == "gemini"
            else _call_openai_compat(user_prompt, provider=provider)
        )
        return await asyncio.wait_for(coro, timeout=settings.llm_timeout_seconds)
    except asyncio.TimeoutError:
        logger.warning("LLM call timed out after %.1fs (%s)", settings.llm_timeout_seconds, provider)
        return LlmExtraction(ok=False, error=f"{provider} timeout after {settings.llm_timeout_seconds}s")
    except Exception as exc:
        logger.warning("LLM call failed (%s): %s", provider, exc)
        return LlmExtraction(ok=False, error=str(exc))


async def _call_gemini(user_prompt: str) -> LlmExtraction:
    s = get_settings()
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{s.llm_model}:generateContent"
    payload = {
        "system_instruction": {"parts": [{"text": _SYSTEM_PROMPT}]},
        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
        "generationConfig": {"temperature": 0.1, "responseMimeType": "application/json"},
    }
    async with httpx.AsyncClient(timeout=s.llm_timeout_seconds) as client:
        r = await client.post(url, params={"key": s.llm_api_key}, json=payload)
        if r.status_code >= 400:
            return LlmExtraction(ok=False, error=f"Gemini HTTP {r.status_code}")
        body = r.json()
    text = body["candidates"][0]["content"]["parts"][0]["text"]
    usage = body.get("usageMetadata") or {}
    t_in = int(usage.get("promptTokenCount") or 0)
    t_out = int(usage.get("candidatesTokenCount") or 0)
    return LlmExtraction(
        ok=True,
        data=_parse_json_obj(text),
        tokens_in=t_in,
        tokens_out=t_out,
        cost_inr=estimate_cost_inr(s.llm_model, t_in, t_out),
    )


async def _call_openai_compat(user_prompt: str, provider: str) -> LlmExtraction:
    s = get_settings()
    url = (
        "https://openrouter.ai/api/v1/chat/completions"
        if provider == "openrouter"
        else "https://api.openai.com/v1/chat/completions"
    )
    headers = {
        "Authorization": f"Bearer {s.llm_api_key}",
        "Content-Type": "application/json",
    }
    if provider == "openrouter":
        headers["HTTP-Referer"] = "https://dellivery-ndr-rescue.local"
        headers["X-Title"] = "Dellivery NDR Rescue"

    payload: dict[str, Any] = {
        "model": s.llm_model,
        "temperature": 0.1,
        "max_tokens": 512,
        "messages": [
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
    }
    # Some openrouter/free models reject response_format: json_object
    if provider != "openrouter":
        payload["response_format"] = {"type": "json_object"}

    async with httpx.AsyncClient(timeout=s.llm_timeout_seconds) as client:
        r = await client.post(url, headers=headers, json=payload)
        if r.status_code >= 400:
            return LlmExtraction(ok=False, error=f"{provider} HTTP {r.status_code}: {r.text[:200]}")
        body = r.json()
    text = body["choices"][0]["message"].get("content") or ""
    usage = body.get("usage") or {}
    t_in = int(usage.get("prompt_tokens") or 0)
    t_out = int(usage.get("completion_tokens") or 0)
    return LlmExtraction(
        ok=True,
        data=_parse_json_obj(text),
        tokens_in=t_in,
        tokens_out=t_out,
        cost_inr=estimate_cost_inr(s.llm_model, t_in, t_out),
    )


def _parse_json_obj(raw: str) -> dict[str, Any]:
    cleaned = raw.strip()
    # Strip <think>...</think> blocks emitted by reasoning models on openrouter/free
    cleaned = re.sub(r"<think>.*?</think>", "", cleaned, flags=re.DOTALL).strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned).strip()
    try:
        obj = json.loads(cleaned)
        return obj if isinstance(obj, dict) else {}
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
        if m:
            obj = json.loads(m.group(0))
            return obj if isinstance(obj, dict) else {}
        return {}
