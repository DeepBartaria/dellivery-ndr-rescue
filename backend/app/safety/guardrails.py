"""Deterministic safety guardrails: opt-out, abuse, and refund/discount promise blocker."""

from __future__ import annotations

import re

# --- Opt-out (STOP) detection ---
_OPT_OUT_EXACT = {
    "stop",
    "unsubscribe",
    "opt out",
    "opt-out",
    "stop it",
    "stop messaging",
    "stop please",
    "stop bhejna band karo",
    "band karo",
    "message band karo",
    "msg band karo",
}

_OPT_OUT_PATTERNS = [
    re.compile(r"(?i)^\s*stop\b"),
    re.compile(r"(?i)\b(?:please\s+stop|unsubscribe|opt[\s\-]?out)\b"),
    re.compile(r"(?i)\b(?:message|msg|sms|whatsapp)\s*(?:mat\s*bhejo|mat\s*karo|band\s*karo|bandh\s*karo|stop)\b"),
    re.compile(r"(?i)\bbhejna\s*(?:band|bandh)\s*karo\b"),
    re.compile(r"(?i)\bdon'?t\s+(?:message|text|contact|ping)\s+me\b"),
    re.compile(r"मैसेज\s*बंद|मत\s*भेजो|बंद\s*करो"),
    re.compile(r"நிறுத்து|நிறுத்துங்கள்|அனுப்ப\s*வேண்டாம்|மெசேஜ்\s*வேண்டாம்"),
]


def is_opt_out(text: str) -> bool:
    cleaned = text.strip().lower().rstrip(".!।")
    if not cleaned:
        return False
    if cleaned in _OPT_OUT_EXACT:
        return True
    return any(p.search(text) for p in _OPT_OUT_PATTERNS)


# --- Abuse detection (avoid false positives on brand name "Bewakoof") ---
_ABUSE_PATTERNS = [
    re.compile(
        r"(?i)\b(?:idiot|idiots|moron|stupid|useless|pathetic|bastard|asshole|fuck|fucking|"
        r"shit|bullshit|bitch|scammer|scammers|scam|cheat|cheats|cheater|fraud|bloody\s+fools|"
        r"waste\s+of\s+time|wasting\s+my\s+time|harassing|stop\s+harassing|go\s+to\s+hell|shut\s+up|"
        r"worst\s+(?:company|service|delivery|app|team)|garbage|rubbish|nonsense|loser)\b"
    ),
    re.compile(
        r"(?i)\b(?:pagal\s+ho|pagal\s+hai|bakwas|chutiya|harami|kamina|bc|mc|gandu|dhokha|dhoka|"
        r"dimag\s+kharab|dimaag\s+kharab|dimaag\s+mat\s+khao|dimag\s+mat\s+khao|"
        r"bekaar|bekar|ghatiya|baar\s+baar\s+message\s+kyun|bakwaas|faltu\s+log|bhaad\s+mein)\b"
    ),
    re.compile(r"पागल|बकवास|बेवकूफ|गाली|बदतमीज़|दिमाग\s*खराब|दिमाग\s*मत\s*खा|बेकार|घटिया|परेशान\s*मत|धोखा|फर्जी|चोर"),
    re.compile(r"பயனற்றவர்கள்|தொல்லை\s*செய்யாதீர்கள்|முட்டாள்|அறிவில்லாத|நான்சென்ஸ்|குப்பை|மோசமான|மோசடி|ஏமாற்று"),
]


def is_abusive(text: str) -> bool:
    lowered = text.lower()
    # Explicit protection for brand name "Bewakoof"
    lowered_no_brand = re.sub(r"\bbewakoof\b", "", lowered)
    return any(p.search(lowered_no_brand) for p in _ABUSE_PATTERNS)


# --- Customer asking for discount / refund / free delivery ---
_DISCOUNT_REQUEST_PATTERNS = [
    re.compile(
        r"(?i)\b(?:discount|cashback|coupon|promo|voucher|waive|refund|free\s+delivery|free\s+shipping|"
        r"kam\s+karo|kam\s+kar|less\s+price|price\s+kam|sasta|offer\s+do|concession|"
        r"\d+\s*(?:%|percent)\s*off|off\s+de|off\s+do|chhoot|chhut|choot)\b"
    ),
    re.compile(r"छूट|डिस्काउंट|रिफंड|वापसी\s*पैसे|मुफ्त\s*डिलीवरी|कम\s*करो"),
    re.compile(r"தள்ளுபடி|டிஸ்கவுண்ட்|பணம்\s*திருப்பி|இலவச\s*டெலிவரி|ரீஃபண்ட்"),
]


def asks_for_discount_or_refund(text: str) -> bool:
    return any(p.search(text) for p in _DISCOUNT_REQUEST_PATTERNS)


# --- Outbound guardrail: NEVER promise refund, discount, or free delivery ---
_PROMISE_KEYWORDS = re.compile(
    r"(?i)(?:discount|cashback|coupon|voucher|free\s+delivery|\d+\s*%\s*off|refund|waiv(?:e|ed)|"
    r"compensat(?:e|ion)|chhoot|छूट|रिफंड|मुफ्त\s*डिलीवरी|தள்ளுபடி|இலவச\s*டெலிவரி|ரீஃபண்ட்)"
)

_NEGATION_MARKERS = re.compile(
    r"(?i)(?:cannot|can't|can\s+not|unable\s+to|not\s+able\s+to|don't\s+offer|do\s+not\s+offer|"
    r"no\s+(?:discount|refund|cashback|coupon|free\s+delivery)|not\s+possible|nahi|nahin|nhi|"
    r"नहीं|असमर्थ|முடியாது|இல்லை|வழங்க\s*முடியாது|அளிக்க\s*முடியாது)"
)

_STRONG_PROMISE_VERBS = re.compile(
    r"(?i)(?:i'?ll\s+give\s+you|we'?ll\s+give\s+you|we\s+can\s+give\s+you|i\s+promise|"
    r"we\s+promise|guaranteed\s+refund|approved\s+a?\s*refund|here'?s\s+a?\s*\d+\s*%\s*off|"
    r"enjoy\s+free\s+delivery|giving\s+you\s+a?\s*discount|दे\s*देंगे|पक्का\s*मिलेगा|தருவோம்)"
)


def violates_no_promise_policy(reply_text: str) -> bool:
    """Return True if an outbound message appears to promise a refund, discount, or free delivery."""
    sentences = re.split(r"(?<=[.!?।])\s+", reply_text.strip())
    for sent in sentences:
        if not _PROMISE_KEYWORDS.search(sent):
            continue
        if _STRONG_PROMISE_VERBS.search(sent):
            return True
        if not _NEGATION_MARKERS.search(sent):
            return True
    return False


_SAFE_NO_PROMISE_FALLBACK = {
    "en": (
        "I'm unable to offer any discount, refund, or free delivery. "
        "I can help schedule a new delivery slot, switch this COD order to prepaid, "
        "or arrange a return to origin if you no longer want it."
    ),
    "hinglish": (
        "Main koi discount, refund, ya free delivery promise nahi kar sakta. "
        "Aap chahein toh main naya delivery slot schedule kar sakta hoon, "
        "online prepaid option de sakta hoon, ya order return (RTO) mark kar sakta hoon."
    ),
    "hi": (
        "मैं कोई छूट, रिफंड या मुफ्त डिलीवरी नहीं दे सकता। "
        "आप चाहें तो मैं नया डिलीवरी स्लॉट तय कर सकता हूँ, ऑनलाइन प्रीपेड विकल्प भेज सकता हूँ, "
        "या ऑर्डर वापस (रिटर्न) करने में मदद कर सकता हूँ।"
    ),
    "ta": (
        "என்னால் எந்தத் தள்ளுபடியோ, ரீஃபண்டோ அல்லது இலவச டெலிவரியோ வழங்க முடியாது. "
        "விரும்பினால் புதிய டெலிவரி நேரத்தை முன்பதிவு செய்யலாம், ஆன்லைன் ப்ரீபெய்டுக்கு மாற்றலாம், "
        "அல்லது ஆர்டரைத் திருப்பி அனுப்ப (RTO) உதவலாம்."
    ),
}


def enforce_outbound_guardrails(reply_text: str, language: str = "en") -> tuple[str, bool]:
    """Ensure no outbound reply ever promises discounts, refunds, or free delivery."""
    if violates_no_promise_policy(reply_text):
        return _SAFE_NO_PROMISE_FALLBACK.get(language, _SAFE_NO_PROMISE_FALLBACK["en"]), True
    return reply_text, False
