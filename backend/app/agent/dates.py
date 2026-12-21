"""IST date resolution and validation for re-attempts ([today, today+3], no Sundays)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")
VALID_SLOTS = ("morning", "afternoon", "evening")


def today_ist() -> date:
    return datetime.now(IST).date()


@dataclass
class ResolvedDate:
    target_date: date
    iso_date: str
    is_valid_window: bool
    is_sunday: bool
    suggested_date: date | None = None
    suggested_iso: str | None = None
    day_offset: int = 0


def valid_reattempt_dates(base_date: date | None = None) -> list[date]:
    start = base_date or today_ist()
    return [start + timedelta(days=i) for i in range(0, 4) if (start + timedelta(days=i)).weekday() != 6]


def resolve_day_offset(day_offset: int, base_date: date | None = None) -> ResolvedDate:
    start = base_date or today_ist()
    target = start + timedelta(days=day_offset)
    is_sun = target.weekday() == 6
    in_window = 0 <= day_offset <= 3
    suggested: date | None = None
    if is_sun or not in_window:
        options = valid_reattempt_dates(start)
        if is_sun:
            # Prefer next valid day after Sunday, else latest earlier valid day
            after = [d for d in options if d > target]
            suggested = after[0] if after else (options[-1] if options else None)
        else:
            suggested = options[0] if options else None
    return ResolvedDate(
        target_date=target,
        iso_date=target.isoformat(),
        is_valid_window=in_window and not is_sun,
        is_sunday=is_sun,
        suggested_date=suggested,
        suggested_iso=suggested.isoformat() if suggested else None,
        day_offset=day_offset,
    )


def format_date_human(d: date | str, language: str = "en") -> str:
    if isinstance(d, str):
        d = date.fromisoformat(d)
    label = d.strftime("%a, %d %b")
    today = today_ist()
    diff = (d - today).days
    if language == "hinglish":
        if diff == 0:
            return f"aaj ({label})"
        if diff == 1:
            return f"kal ({label})"
        if diff == 2:
            return f"parso ({label})"
    elif language == "hi":
        if diff == 0:
            return f"आज ({label})"
        if diff == 1:
            return f"कल ({label})"
        if diff == 2:
            return f"परसों ({label})"
    elif language == "ta":
        if diff == 0:
            return f"இன்று ({label})"
        if diff == 1:
            return f"நாளை ({label})"
        if diff == 2:
            return f"நாளை மறுநாள் ({label})"
    else:
        if diff == 0:
            return f"today ({label})"
        if diff == 1:
            return f"tomorrow ({label})"
        if diff == 2:
            return f"day after tomorrow ({label})"
    return label


def format_slot_human(slot: str, language: str = "en") -> str:
    slots = {
        "en": {"morning": "morning (9 AM–12 PM)", "afternoon": "afternoon (12–4 PM)", "evening": "evening (4–8 PM)"},
        "hinglish": {"morning": "subah (9–12 baje)", "afternoon": "dopahar (12–4 baje)", "evening": "shaam (4–8 baje)"},
        "hi": {"morning": "सुबह (9–12 बजे)", "afternoon": "दोपहर (12–4 बजे)", "evening": "शाम (4–8 बजे)"},
        "ta": {"morning": "காலை (9–12 மணி)", "afternoon": "மதியம் (12–4 மணி)", "evening": "மாலை (4–8 மணி)"},
    }
    return slots.get(language, slots["en"]).get(slot, slot)
