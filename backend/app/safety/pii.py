"""PII masking utilities for LLM prompts, logs, and ops console display."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

# Indian mobile numbers with optional +91 / 0 prefix and separators
_PHONE_RE = re.compile(r"(?<!\d)(?:\+?91[\s\-]?|0)?([6-9]\d{4}[\s\-]?\d{5})(?!\d)")
_GENERIC_PHONE_RE = re.compile(r"(?<!\d)(?:\+?\d[\d\s\-]{8,13}\d)(?!\d)")
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b")
_API_KEY_RE = re.compile(r"\b(?:tms_[A-Za-z0-9]{12,}|sk-or-v1-[A-Za-z0-9]{12,})\b")
_ADDRESS_LIKE_RE = re.compile(
    r"(?i)\b(?:flat|house|h\.?no\.?|plot|door|apt|apartment|b-\d+|sector|lane|street|cross|nagar|colony)\b[^,\n.;]{0,55}"
)


def mask_phone_display(phone: str | None) -> str:
    if not phone:
        return "—"
    digits = re.sub(r"\D", "", phone)
    if len(digits) < 4:
        return "****"
    return f"******{digits[-4:]}"


def mask_name_display(name: str | None) -> str:
    if not name:
        return "Customer"
    parts = name.strip().split()
    if not parts:
        return "Customer"
    first = parts[0]
    if len(first) <= 2:
        masked_first = first[0] + "*"
    else:
        masked_first = first[0] + "*" * (len(first) - 2) + first[-1]
    if len(parts) == 1:
        return masked_first
    return f"{masked_first} {parts[-1][0]}."


def mask_address_display(line1: str | None, city: str | None = None, pincode: str | None = None) -> str:
    parts = []
    if line1:
        # Keep structural hint without exposing house number/exact street in summary views
        parts.append("[masked address]")
    if city:
        parts.append(city)
    if pincode:
        parts.append(pincode)
    return ", ".join(parts) if parts else "—"


@dataclass
class PiiMaskResult:
    masked_text: str
    token_map: dict[str, str] = field(default_factory=dict)
    redacted_count: int = 0


def mask_for_llm(
    text: str,
    existing_map: dict[str, str] | None = None,
    *,
    customer_name: str | None = None,
    customer_phone: str | None = None,
    known_address: str | None = None,
    mask_freeform_address: bool = False,
) -> PiiMaskResult:
    """Replace PII values with deterministic reversible tokens before sending to an LLM."""
    token_map: dict[str, str] = dict(existing_map or {})
    reverse_map: dict[str, str] = {v: k for k, v in token_map.items()}
    masked = text
    count = 0

    def _next_token(prefix: str, value: str) -> str:
        nonlocal count
        val = value.strip()
        if not val:
            return val
        if val in reverse_map:
            return reverse_map[val]
        idx = 1
        while f"<{prefix}_{idx}>" in token_map:
            idx += 1
        tok = f"<{prefix}_{idx}>"
        token_map[tok] = val
        reverse_map[val] = tok
        count += 1
        return tok

    # Known customer phone
    if customer_phone:
        raw_digits = re.sub(r"\D", "", customer_phone)
        if len(raw_digits) >= 10:
            last10 = raw_digits[-10:]
            tok = _next_token("PHONE", last10)
            masked = masked.replace(customer_phone, tok)
            masked = masked.replace(last10, tok)

    # Known customer name
    if customer_name and len(customer_name.strip()) >= 3:
        tok = _next_token("NAME", customer_name.strip())
        masked = re.sub(re.escape(customer_name.strip()), tok, masked, flags=re.IGNORECASE)

    # Known stored address line1
    if known_address and len(known_address.strip()) >= 5:
        tok = _next_token("ADDR", known_address.strip())
        masked = re.sub(re.escape(known_address.strip()), tok, masked, flags=re.IGNORECASE)

    # Regex emails
    def _sub_email(m: re.Match[str]) -> str:
        return _next_token("EMAIL", m.group(0))

    masked = _EMAIL_RE.sub(_sub_email, masked)

    # Regex Indian phones
    def _sub_phone(m: re.Match[str]) -> str:
        return _next_token("PHONE", m.group(0))

    masked = _PHONE_RE.sub(_sub_phone, masked)

    # API keys (just in case)
    masked = _API_KEY_RE.sub("<API_KEY_REDACTED>", masked)

    if mask_freeform_address:
        def _sub_addr(m: re.Match[str]) -> str:
            return _next_token("ADDR", m.group(0))

        masked = _ADDRESS_LIKE_RE.sub(_sub_addr, masked)

    return PiiMaskResult(masked_text=masked, token_map=token_map, redacted_count=count)


def unmask_from_llm(text: str, token_map: dict[str, str]) -> str:
    result = text
    for tok, raw in token_map.items():
        if tok in result:
            result = result.replace(tok, raw)
    return result


def redact_for_logs(value: Any) -> str:
    """Scrub phones, emails, API keys, and street-level fragments from log strings."""
    s = str(value)
    s = _API_KEY_RE.sub("tms_[REDACTED]", s)
    s = _EMAIL_RE.sub("[EMAIL]", s)
    s = _PHONE_RE.sub("[PHONE]", s)
    s = _GENERIC_PHONE_RE.sub(
        lambda m: "[PHONE]" if len(re.sub(r"\D", "", m.group(0))) >= 10 else m.group(0), s
    )
    return s


def redact_dict_for_logs(data: dict[str, Any]) -> dict[str, Any]:
    sensitive_keys = {
        "phone",
        "customer_phone",
        "line1",
        "address_line1",
        "api_key",
        "tms_api_key",
        "authorization",
        "token",
    }
    out: dict[str, Any] = {}
    for k, v in data.items():
        lk = k.lower()
        if lk in sensitive_keys:
            out[k] = "[REDACTED]"
        elif isinstance(v, dict):
            out[k] = redact_dict_for_logs(v)
        elif isinstance(v, str):
            out[k] = redact_for_logs(v)
        else:
            out[k] = v
    return out
