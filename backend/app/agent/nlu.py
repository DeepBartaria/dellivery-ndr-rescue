"""Deterministic multilingual NLU & entity extractor (EN, Hinglish, HI, TA)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from app.agent.dates import today_ist

_TAMIL_RE = re.compile(r"[\u0B80-\u0BFF]")
_DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")

_HINGLISH_MARKERS = re.compile(
    r"(?i)\b(?:haan|han|nahi|nahin|nhi|kal|parso|parson|aaj|subah|dopahar|shaam|sham|raat|"
    r"mera|meri|mere|aapka|aapki|chahiye|bhejo|bhej|karo|kardo|karna|karne|sahi|galat|"
    r"theek|thik|ghar|paas|wala|wale|kiya|kya|kyun|kab|abhi|maaf|bhai|yaar|ruko|tum|log|mat|"
    r"paisa|paise|wapas|le\s*lunga|le\s*lungi|batao|bata|baad|hoga|hogi|hai|hoon|ho|"
    r"main|mein|pe|ko|se|ka|ki|ke|aur|bhi|toh|matlab|dobara|baje|bekaar|dimaag|khao)\b"
)


def detect_language(text: str, current_lang: str = "en") -> str:
    if _TAMIL_RE.search(text):
        return "ta"
    if _DEVANAGARI_RE.search(text):
        return "hi"
    stripped = text.strip().lower()
    if stripped in ("stop", "ok", "yes", "no"):
        return current_lang
    matches = _HINGLISH_MARKERS.findall(text)
    if len(matches) >= 2 or (
        len(matches) == 1
        and re.search(
            r"(?i)\b(?:haan|parso|subah|dopahar|shaam|galat|nahi|chahiye|kardo|theek|hai)\b",
            text,
        )
    ):
        return "hinglish"
    if re.search(r"[a-zA-Z]{3,}", text):
        # Preserve hinglish on short neutral corrections like "Sorry, 110016 hai" or "ok"
        if current_lang == "hinglish" and len(text.split()) <= 5 and not re.search(
            r"(?i)\b(?:please|deliver|tomorrow|morning|afternoon|evening|address|cancel|return|wrong)\b",
            text,
        ):
            return current_lang
        return "en"
    return current_lang


@dataclass
class NluResult:
    intent: str = "unknown"  # confirm | reject | reattempt | address_update | prepaid | rto | off_topic | unknown
    language: str = "en"
    day_offset: int | None = None
    slot: str | None = None
    line1: str | None = None
    landmark: str | None = None
    pincode: str | None = None
    extra: dict = field(default_factory=dict)


# --- Confirmation & Rejection ---
_CONFIRM_PATTERNS = [
    re.compile(r"(?i)^\s*(?:yes|yep|yeah|yup|ok|okay|sure|confirm|confirmed|correct|right|fine|done|go\s+ahead|please\s+do|yes,?\s*correct|yes\s+please|yes\s+confirm|looks\s+good|sounds\s+good|great|perfect)\s*[.!।]*\s*$"),
    re.compile(r"(?i)^\s*(?:haan|han|ha|haan\s*ji|haan\s*sahi\s*hai|sahi\s*hai|theek\s*hai|thik\s*hai|bilkul|pakka|kar\s*do|kardo|ok\s*hai|ji\s*haan|ji)\s*[.!।]*\s*$"),
    re.compile(r"^\s*(?:हाँ|हां|जी\s*हाँ|हाँ,?\s*सही\s*है|सही\s*है|ठीक\s*है|जी|कर\s*दो|कन्फर्म)\s*[.!।]*\s*$"),
    re.compile(r"^\s*(?:ஆம்|ஆம்,?\s*சரி|சரி|உறுதி|ஆமா|ஓகே)\s*[.!।]*\s*$"),
]

_REJECT_PATTERNS = [
    re.compile(r"(?i)^\s*(?:no|nope|wrong|incorrect|not\s+correct|change\s+it)\s*[.!।]*\s*$"),
    re.compile(r"(?i)^\s*(?:nahi|nahin|galat|galat\s+hai|badlo)\s*[.!।]*\s*$"),
    re.compile(r"^\s*(?:नहीं|गलत|गलत\s*है|बदलो)\s*[.!।]*\s*$"),
    re.compile(r"^\s*(?:இல்லை|தவறு|மாற்று)\s*[.!।]*\s*$"),
]


def is_confirmation(text: str) -> bool:
    t = text.strip()
    return any(p.match(t) for p in _CONFIRM_PATTERNS)


def is_rejection(text: str) -> bool:
    t = text.strip()
    return any(p.match(t) for p in _REJECT_PATTERNS)


_WEEKDAY_PATTERNS: list[tuple[int, str]] = [
    (0, r"\bmonday\b|\bmon\b|\bsomvar\b|\bsomwaar\b|सोमवार|திங்கள்"),
    (1, r"\btuesday\b|\btue\b|\bmangalvar\b|\bmangalwaar\b|मंगलवार|செவ்வாய்"),
    (2, r"\bwednesday\b|\bwed\b|\bbudhvar\b|\bbudhwaar\b|बुधवार|புதன்"),
    (3, r"\bthursday\b|\bthu\b|\bguruvar\b|\bguruwaar\b|गुरुवार|வியாழன்"),
    (4, r"\bfriday\b|\bfri\b|\bshukravar\b|\bshukrawaar\b|शुक्रवार|வெள்ளி"),
    (5, r"\bsaturday\b|\bsat\b|\bshanivar\b|\bshaniwaar\b|शनिवार|சனி"),
    (6, r"\bsunday\b|\bsun\b|\bravivar\b|\braviwaar\b|\bitvar\b|रविवार|ஞாயிறு"),
]


# --- Slot & Day Extraction ---
def extract_day_offset(text: str) -> int | None:
    t = text.lower()
    # Explicit out-of-window cues (test [today, today+3] enforcement)
    if re.search(r"\bnext\s+week\b|\bagle\s+hafte\b|\bagle\s+week\b|अगले\s*हफ्ते|அடுத்த\s*வாரம்", t):
        return 7
    m_days = re.search(r"\b(?:in\s+)?(\d{1,2})\s*(?:days?|din)\b|(\d{1,2})\s*दिन|(\d{1,2})\s*நாட்களில்", t)
    if m_days:
        n = int(next(g for g in m_days.groups() if g is not None))
        if 0 <= n <= 30:
            return n
    # Check "day after tomorrow" / "parso" / "நாளை மறுநாள்" BEFORE "tomorrow" / "நாளை"
    if re.search(r"day\s+after\s+tomorrow|2\s+days?\s+(?:later|from\s+now)|parso|parson|परसों|परसो|நாளை\s*மறுநாள்|மறுநாள்", t):
        return 2
    if re.search(r"in\s+3\s+days?|3\s+days?\s+(?:later|from\s+now)|3\s*din\s*baad|तीन\s*दिन\s*बाद|3\s*நாட்களில்|மூன்று\s*நாள்", t):
        return 3
    if re.search(r"\btomorrow\b|\bnext\s+day\b|\bagle\s+din\b|\bkal\b|कल|நாளை|அடுத்த\s*நாள்", t):
        return 1
    if re.search(r"\btoday\b|\baaj\b|आज|இன்று", t):
        return 0
    # Weekday names (e.g., "this Sunday", "Friday afternoon", "ravivar", "ஞாயிறு")
    today_wd = today_ist().weekday()
    for target_wd, pat in _WEEKDAY_PATTERNS:
        if re.search(pat, t):
            diff = (target_wd - today_wd) % 7
            return diff
    return None


def extract_slot(text: str) -> str | None:
    t = text.lower()
    if re.search(r"\bmorning\b|\bsubah\b|\bsavere\b|सुबह|सवेरे|காலை", t):
        return "morning"
    if re.search(r"\bafternoon\b|\bnoon\b|\bpost\s*lunch\b|\bafter\s*lunch\b|\bdopahar\b|\bdophar\b|दोपहर|மதியம்", t):
        return "afternoon"
    if re.search(r"\bevening\b|\bshaam\b|\bsham\b|शाम|सायं|மாலை", t):
        return "evening"
    # Clock times: e.g. "10 am", "2pm", "6 pm", "after 5"
    m_clock = re.search(r"\b(\d{1,2})\s*(?::\d{2})?\s*(am|pm)\b", t)
    if m_clock:
        hr = int(m_clock.group(1))
        mer = m_clock.group(2)
        if mer == "am" or hr in (8, 9, 10, 11) and mer == "am":
            return "morning"
        if hr == 12 or 1 <= hr <= 3:
            return "afternoon"
        if 4 <= hr <= 9:
            return "evening"
    m_after = re.search(r"\bafter\s*(\d{1,2})\b|\b(\d{1,2})\s*baje\b", t)
    if m_after:
        hr = int(next(g for g in m_after.groups() if g is not None))
        if 8 <= hr <= 11:
            return "morning"
        if hr == 12 or 1 <= hr <= 3:
            return "afternoon"
        if 4 <= hr <= 9:
            return "evening"
    if re.search(r"\bam\b", t):
        return "morning"
    if re.search(r"\bpm\b", t):
        return "evening"
    return None


# --- Address & Pincode Extraction ---
_PIN_TRIGGER_RE = re.compile(
    r"(?i)(?:pin\s*code|pincode|pin|पिनकोड|पिन\s*कोड|பின்கோடு|பின்\s*கோடு)\s*[:\-]?\s*(\d{4,7})"
)
_BARE_PIN_RE = re.compile(r"(?<!\d)(\d{6})(?!\d)")
_SHORT_BAD_PIN_RE = re.compile(r"(?<!\d)(\d{5})(?!\d)")

_ADDRESS_HINT_RE = re.compile(
    r"(?i)(?:address|addr|house|flat|h\.?\s*no|plot|door|apartment|apt|sector|lane|street|road|"
    r"cross|nagar|colony|extension|villa|tower|floor|landmark|near|opp\.?|opposite|behind|beside|"
    r"pin\s*code|pincode|पता|मकान|फ्लैट|लैंडमार्क|के\s*पास|के\s*सामने|के\s*पीछे|"
    r"முகவரி|வீட்டு|அருகில்|எதிரில்|பின்கோடு)"
)


def extract_pincode(text: str) -> str | None:
    # 1. Explicit "pincode XXXX" trigger (captures malformed 4-5 digit pins too!)
    m = _PIN_TRIGGER_RE.search(text)
    if m:
        return m.group(1)
    # 2. Any 6-digit number (excluding phone numbers handled separately)
    for m in _BARE_PIN_RE.finditer(text):
        pin = m.group(1)
        # Skip if part of a 10-digit phone number
        start, end = m.span()
        prev_c = text[start - 1] if start > 0 else " "
        next_c = text[end] if end < len(text) else " "
        if not prev_c.isdigit() and not next_c.isdigit():
            return pin
    # 3. Trailing/isolated 5-digit malformed pin (like "landmark Government school, 40002" or "Sorry, 11001 hai")
    # Guard against bare round prices like "20000 ke andar" or "15000 rupees"
    if not re.search(r"(?i)(?:₹|rs\.?|inr|rupees?|\bke\s+andar\b|\bunder\b|\bbudget\b)", text):
        m = _SHORT_BAD_PIN_RE.search(text)
        if m and not m.group(1).endswith("000"):
            return m.group(1)
    return None


def extract_address_parts(text: str) -> tuple[str | None, str | None, str | None]:
    """Extract (line1, landmark, pincode) from EN/Hinglish/HI/TA customer replies."""
    pincode = extract_pincode(text)
    cleaned = text.strip()

    # Strip leading intro phrases across all 4 languages
    cleaned = re.sub(
        r"(?i)^(?:the\s+address\s+is\s+wrong\.?|wrong\s+address\.?|house\s+no\.?\s+is\s+missing\.?|"
        r"send\s+(?:it\s+)?to|deliver\s+(?:it\s+)?to|drop\s+(?:it\s+)?at|"
        r"full\s+address\s*:|my\s+address\s+is\s*:?|correct\s+address\s*:?|address\s+galat\s+hai\.?|"
        r"naya\s+address\s*:?|पता\s+गलत\s+है[।.]?|सही\s+पता\s*:?|मेरा\s+पता\s*:?|नया\s+पता\s*:?|"
        r"முகவரி\s+தவறு[.|]|சரியான\s+முகவரி\s*:?|புதிய\s+முகவரி\s*:?)\s*",
        "",
        cleaned,
    ).strip()

    # Remove trailing pincode clause
    cleaned_no_pin = re.sub(
        r"(?i)[,.\s]*(?:pin\s*code|pincode|pin|पिनकोड|पिन\s*कोड|பின்கோடு|பின்\s*கோடு)?\s*[:\-]?\s*\d{4,7}\s*(?:hai|है)?\s*[.!।]*$",
        "",
        cleaned,
    ).strip(" ,.")

    landmark: str | None = None
    line1: str | None = None

    # Pattern 1: "landmark X" / "near X" / "opp X" / "behind X" / "beside X" (EN)
    m_en = re.search(
        r"(?i)[,;\s]+(?:landmark\s*[:\-]?\s*|near\s+|opp\.?\s+|opposite\s+|behind\s+|beside\s+|next\s+to\s+)([^,;]+)",
        cleaned_no_pin,
    )
    # Pattern 2: "X ke paas / ke samne / ke piche" / "X के पास / के सामने / के पीछे" (Hinglish / HI)
    m_hi = re.search(
        r"[,;\s]+([^,;]+?)\s+(?:ke\s+paas|k\s+paas|ke\s+pas|ke\s+samne|ke\s+piche|ke\s+bagal\s+mein|"
        r"के\s+पास|के\s+सामने|के\s+पीछे|के\s+नज़दीक|के\s+नजदीक)\b",
        cleaned_no_pin,
        re.IGNORECASE,
    )
    # Pattern 3: "X அருகில் / எதிரில் / பின்புறம்" (Tamil)
    m_ta = re.search(r"[,;\s]+([^,;]+?)\s+(?:அருகில்|எதிரில்|பின்புறம்)", cleaned_no_pin)

    if m_en:
        landmark = m_en.group(1).strip(" ,.")
        line1 = cleaned_no_pin[: m_en.start()].strip(" ,.")
    elif m_hi:
        landmark = m_hi.group(1).strip(" ,.")
        line1 = cleaned_no_pin[: m_hi.start()].strip(" ,.")
    elif m_ta:
        landmark = m_ta.group(1).strip(" ,.")
        line1 = cleaned_no_pin[: m_ta.start()].strip(" ,.")
    else:
        # If there are multiple comma-separated address segments (at least 1 letter + digit or > 10 chars)
        if _ADDRESS_HINT_RE.search(cleaned_no_pin) and len(cleaned_no_pin) >= 8:
            # Avoid treating bare pincode correction like "Sorry, 411021 hai" as line1
            if not re.match(r"(?i)^(?:sorry|maaf|मன்னிக்கவும்|மன்னிக்கவும்|क्षमा|it\s+is)", cleaned_no_pin):
                line1 = cleaned_no_pin

    # Guard against short junk line1
    if line1 and (len(line1) < 5 or re.match(r"(?i)^(?:sorry|maaf|it\s+is|hai|correct)$", line1)):
        line1 = None

    return line1, landmark, pincode


# --- Other intents ---
_PREPAID_RE = re.compile(
    r"(?i)\b(?:prepaid|pay\s+online|online\s+pay|online\s+payment|upi|gpay|phonepe|paytm|qr(?:\s+code)?|"
    r"card\s+se|cash\s+nahi|no\s+cash|no\s+notes|no\s+change|chutta\s+nahi|clear\s+the\s+bill|"
    r"payment\s+link|link\s+bhej|pay\s+digitally)\b|"
    r"ऑनलाइन|प्रीपेड|नकद\s*नहीं|पेमेंट\s*लिंक|"
    r"ஆன்லைன்|ப்ரீபெய்ட்|ரொக்கம்\s*இல்லை|பணம்\s*இல்லை|கட்டண\s*இணைப்பு"
)

_RTO_RE = re.compile(
    r"(?i)\b(?:never\s+ordered|didn'?t\s+order|not\s+ordered|don'?t\s+want|cancel\s+it|cancel\s+order|"
    r"cancel\s+karo|cancel\s+kardo|return\s+it|return\s+order|rto|order\s+hi\s+nahi\s+kiya|"
    r"maine\s+order\s+nahi|nahi\s+chahiye|nhi\s+chahiye|wapas\s+le|wapas\s+bhej|refuse)\b|"
    r"ऑर्डर\s*नहीं\s*किया|नहीं\s*चाहिए|नहीं\s*लेना|वापस\s*ले|रद्द\s*कर|कैंसिल|"
    r"ஆர்டர்\s*செய்யவில்லை|வேண்டாம்|ரத்து|திருப்பி\s*அனுப்பு|திரும்ப\s*எடுத்து"
)

_OFF_TOPIC_RE = re.compile(
    r"(?i)\b(?:cricket|score|match|jeeta|weather|mausam|movie|recommend\s+a\s+(?:good\s+)?phone|"
    r"best\s+phone|accha\s+phone|phone\s+(?:suggest|kaunsa|batao)|"
    r"joke|song|news|election|ipl|bitcoin|stock|recipe|capital\s+of|who\s+is\s+the\s+pm|"
    r"who\s+won|tell\s+me\s+a\s+story)\b|"
    r"मैच|क्रिकेट|मौसम|फिल्म|चुटकुला|कौन\s*जीता|"
    r"மேட்ச்|கிரிக்கெட்|வானிலை|படம்|யார்\s*ஜெயித்தார்"
)


def parse_turn(text: str, *, current_lang: str = "en", has_pending: bool = False) -> NluResult:
    lang = detect_language(text, current_lang)
    res = NluResult(language=lang)

    if is_confirmation(text):
        res.intent = "confirm"
        return res

    if is_rejection(text):
        res.intent = "reject"
        return res

    if _OFF_TOPIC_RE.search(text):
        res.intent = "off_topic"
        return res

    # Prepaid check (COD not ready -> online prepaid)
    if _PREPAID_RE.search(text):
        res.intent = "prepaid"
        return res

    # RTO / cancellation / not ordered
    if _RTO_RE.search(text):
        res.intent = "rto"
        return res

    # Address update extraction
    line1, landmark, pincode = extract_address_parts(text)
    if line1 or landmark or (pincode and (has_pending or _ADDRESS_HINT_RE.search(text))):
        res.intent = "address_update"
        res.line1 = line1
        res.landmark = landmark
        res.pincode = pincode
        return res

    # Re-attempt day/slot extraction
    day_offset = extract_day_offset(text)
    slot = extract_slot(text)
    if day_offset is not None or slot is not None:
        res.intent = "reattempt"
        res.day_offset = day_offset
        res.slot = slot
        return res

    # Bare pincode correction (e.g., "Sorry, 411021 hai") when awaiting address fix
    if pincode:
        res.intent = "address_update"
        res.pincode = pincode
        return res

    return res
