"""Bonus: outbound voice escalation adapter for no-reply customers."""

from __future__ import annotations

from dataclasses import dataclass
from html import escape

import httpx

from app.config import get_settings
from app.logging_utils import get_logger
from app.safety.pii import mask_phone_display

logger = get_logger(__name__)


@dataclass
class VoiceCallResult:
    ok: bool
    provider: str
    status: str  # INITIATED | SIMULATED | DISABLED | FAILED
    detail: str


async def trigger_outbound_voice_call(
    *, awb: str, brand: str, phone: str | None, language: str, reason_code: str
) -> VoiceCallResult:
    settings = get_settings()
    provider = settings.voice_provider.lower()
    masked = mask_phone_display(phone)

    if provider == "none":
        return VoiceCallResult(
            ok=False, provider="none", status="DISABLED", detail="Voice escalation disabled."
        )

    if provider == "twilio" and settings.twilio_account_sid and settings.twilio_auth_token and phone:
        script = _voice_script(brand=brand, awb=awb, language=language, reason_code=reason_code)
        twiml = _build_twiml(script=script, language=language)
        url = f"https://api.twilio.com/2010-04-01/Accounts/{settings.twilio_account_sid}/Calls.json"
        to_number = phone if phone.startswith("+") else f"+91{phone[-10:]}"
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                r = await client.post(
                    url,
                    auth=(settings.twilio_account_sid, settings.twilio_auth_token),
                    data={"To": to_number, "From": settings.twilio_from_number, "Twiml": twiml},
                )
                if r.status_code in (200, 201):
                    sid = r.json().get("sid", "unknown")
                    logger.info("Twilio voice call initiated for %s (%s)", awb, masked)
                    return VoiceCallResult(
                        ok=True, provider="twilio", status="INITIATED", detail=f"Call SID {sid}"
                    )
                return VoiceCallResult(
                    ok=False,
                    provider="twilio",
                    status="FAILED",
                    detail=f"Twilio HTTP {r.status_code}",
                )
        except Exception as exc:
            logger.warning("Twilio call failed for %s: %s", awb, exc)
            return VoiceCallResult(ok=False, provider="twilio", status="FAILED", detail=str(exc))

    # Safe simulated call when credentials are not configured
    logger.info("Simulated outbound voice call for %s to %s (%s)", awb, masked, language)
    return VoiceCallResult(
        ok=True,
        provider="mock",
        status="SIMULATED",
        detail=f"Simulated automated voice follow-up in {language} for {masked} (configure TWILIO_* for live dialing).",
    )


_TWILIO_LOCALES: dict[str, str] = {
    "en": "en-IN",
    "hinglish": "en-IN",
    "hi": "hi-IN",
    "ta": "ta-IN",
}


def _build_twiml(*, script: str, language: str) -> str:
    locale = _TWILIO_LOCALES.get(language, "en-IN")
    return f'<Response><Say language="{locale}">{escape(script)}</Say></Response>'


def _voice_script(*, brand: str, awb: str, language: str, reason_code: str) -> str:
    if language == "hi":
        return f"Namaste. Dellivery se bol rahe hain. Aapka {brand} order {awb} deliver nahi ho paya. Kripya WhatsApp message par reply karein."
    if language == "ta":
        return f"Vanakkam. Dellivery pesugirom. Ungal {brand} order {awb} delivery aagavillai. Thayavu seidhu WhatsApp seithikku badhil alikkavum."
    return (
        f"Hello, this is Dellivery calling regarding your {brand} shipment {awb}. "
        "Please reply to our WhatsApp message to reschedule or update your delivery details."
    )
