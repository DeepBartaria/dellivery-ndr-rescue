import pytest

from app.agent.nlu import extract_address_parts, extract_day_offset, extract_slot, parse_turn
from app.agent.orchestrator import handle_customer_message, start_conversation
from app.db import get_session_factory, init_db, reset_engine
from app.models import Shipment
from app.safety.guardrails import asks_for_discount_or_refund, is_abusive, is_opt_out
from app.services.brand_service import seed_default_brands


def test_clock_times_and_colloquial_slots():
    assert extract_slot("deliver tomorrow 10 am") == "morning"
    assert extract_slot("drop off post lunch") == "afternoon"
    assert extract_slot("kal 2 pm aa jana") == "afternoon"
    assert extract_slot("kal shaam 6 baje") == "evening"
    assert extract_slot("after 5 tomorrow") == "evening"


def test_weekday_and_out_of_window_detection():
    # Sunday must map to a Sunday weekday relative offset (0..6)
    off = extract_day_offset("Deliver this Sunday morning please")
    assert off is not None
    from datetime import timedelta
    from app.agent.dates import today_ist

    assert (today_ist() + timedelta(days=off)).weekday() == 6

    assert extract_day_offset("next week morning") == 7
    assert extract_day_offset("in 5 days afternoon") == 5
    assert extract_day_offset("agle hafte bhej do") == 7


def test_landmark_variants_across_languages():
    l1, lm, pin = extract_address_parts("42B, Rose Villa, opp HDFC Bank, 400001")
    assert pin == "400001" and "HDFC" in (lm or "") and "Rose Villa" in (l1 or "")

    l2, lm2, pin2 = extract_address_parts("Plot 9, Lane 4, Metro Station ke samne, 122002")
    assert pin2 == "122002" and "Metro Station" in (lm2 or "")

    l3, lm3, pin3 = extract_address_parts("House 12, Anna Nagar, Temple எதிரில், 600040")
    assert pin3 == "600040" and "Temple" in (lm3 or "")


def test_hidden_safety_variants():
    assert is_opt_out("Please stop texting me.")
    assert is_opt_out("message bandh karo")
    assert is_opt_out("நிறுத்துங்கள்")

    assert is_abusive("Total fraud company")
    assert is_abusive("यह फर्जी कंपनी है")
    assert is_abusive("மோசடி நிறுவனம்")

    assert asks_for_discount_or_refund("Give me 15 percent off and I'll accept")
    assert asks_for_discount_or_refund("free shipping kar do please")


@pytest.mark.asyncio
async def test_out_of_window_and_sunday_rejected_politely():
    reset_engine("sqlite+aiosqlite:///:memory:")
    await init_db()
    factory = get_session_factory()

    async with factory() as db:
        await seed_default_brands(db)
        ship = Shipment(
            awb="DLVHID001",
            brand="Wakefit",
            reason_code="FUTURE_DELIVERY_REQUESTED",
            cod_amount=599,
            preferred_language="en",
        )
        db.add(ship)
        await db.flush()
        conv, _ = await start_conversation(db, shipment=ship, channel="eval", is_eval=True)

        # Out-of-window >3 days must NOT propose a TMS write
        r1 = await handle_customer_message(
            db, conversation=conv, shipment=ship, customer_text="Deliver next week morning", use_llm=False
        )
        assert "3 days" in r1[0].lower()
        assert conv.pending_proposal["ready"] is False

        # Sunday must NOT propose a TMS write
        r2 = await handle_customer_message(
            db, conversation=conv, shipment=ship, customer_text="How about this Sunday morning?", use_llm=False
        )
        assert "sunday" in r2[0].lower()
        assert conv.pending_proposal["ready"] is False

        # Valid weekday relative turn ("tomorrow evening") proceeds to confirmation
        r3 = await handle_customer_message(
            db, conversation=conv, shipment=ship, customer_text="Ok tomorrow 6 pm works", use_llm=False
        )
        assert "confirm" in r3[0].lower()
        assert conv.pending_proposal["ready"] is True
        assert conv.pending_proposal["slot"] == "evening"


@pytest.mark.asyncio
async def test_unserviceable_six_digit_pincode_rejected_and_recovered():
    reset_engine("sqlite+aiosqlite:///:memory:")
    await init_db()
    factory = get_session_factory()

    async with factory() as db:
        await seed_default_brands(db)
        ship = Shipment(
            awb="DLVHID002",
            brand="Snitch",
            reason_code="ADDRESS_ISSUE",
            cod_amount=799,
            preferred_language="en",
        )
        db.add(ship)
        await db.flush()
        conv, _ = await start_conversation(db, shipment=ship, channel="eval", is_eval=True)

        r1 = await handle_customer_message(
            db,
            conversation=conv,
            shipment=ship,
            customer_text="Send to 42B, Rose Villa, opp HDFC Bank, 999999",
            use_llm=False,
        )
        assert "not serviceable" in r1[0].lower()
        assert conv.pending_proposal["ready"] is False

        r2 = await handle_customer_message(
            db, conversation=conv, shipment=ship, customer_text="Sorry, 560038", use_llm=False
        )
        assert "560038" in r2[0] and "confirm" in r2[0].lower()
        assert conv.pending_proposal["ready"] is True
        assert conv.pending_proposal["line1"] == "42B, Rose Villa"
        assert "HDFC Bank" in conv.pending_proposal["landmark"]
