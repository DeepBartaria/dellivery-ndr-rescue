import pytest
from sqlalchemy import select

from app.agent.orchestrator import handle_customer_message, send_single_reminder, start_conversation
from app.db import get_session_factory, init_db, reset_engine
from app.models import BrandConfig, Shipment, TimelineEvent
from app.services.brand_service import seed_default_brands


@pytest.mark.asyncio
async def test_brand_language_config_enforced():
    reset_engine("sqlite+aiosqlite:///:memory:")
    await init_db()
    factory = get_session_factory()

    async with factory() as db:
        await seed_default_brands(db)
        brand = (await db.execute(select(BrandConfig).where(BrandConfig.name == "Wakefit"))).scalar_one()
        brand.languages = ["en", "hinglish"]  # Disable Tamil & Hindi for this test
        brand.default_language = "en"
        await db.commit()

        ship = Shipment(
            awb="DLVLANGTEST1",
            brand="Wakefit",
            reason_code="CUSTOMER_NOT_REACHABLE",
            cod_amount=599,
            preferred_language="ta",
        )
        db.add(ship)
        await db.flush()

        # Opening falls back to brand default 'en'
        conv, opening = await start_conversation(db, shipment=ship, channel="whatsapp")
        assert conv.language == "en"
        assert "Wakefit" in opening[0]

        # Reply in Tamil script also respects brand's allowed languages
        await handle_customer_message(
            db,
            conversation=conv,
            shipment=ship,
            customer_text="ஆம் வேண்டும். நாளை மாலை வாருங்கள்.",
            tms_client=None,
            use_llm=False,
        )
        assert conv.language == "en"
        evs = (
            await db.execute(
                select(TimelineEvent).where(
                    TimelineEvent.awb == ship.awb,
                    TimelineEvent.event_type == "BRAND_LANGUAGE_FALLBACK",
                )
            )
        ).scalars().all()
        assert len(evs) == 1


@pytest.mark.asyncio
async def test_auto_voice_escalation_after_single_reminder():
    reset_engine("sqlite+aiosqlite:///:memory:")
    await init_db()
    factory = get_session_factory()

    async with factory() as db:
        await seed_default_brands(db)
        ship = Shipment(
            awb="DLVVOICETEST1",
            brand="Plum",
            reason_code="CUSTOMER_NOT_REACHABLE",
            cod_amount=499,
            customer_phone="9876543210",
            preferred_language="en",
        )
        db.add(ship)
        await db.flush()

        conv, _ = await start_conversation(db, shipment=ship, channel="whatsapp", is_eval=False)
        # 1st call sends the single reminder; no voice call yet
        sent1, _ = await send_single_reminder(db, conversation=conv, shipment=ship)
        assert sent1 is True
        assert conv.reminder_count == 1
        assert conv.voice_call_status is None

        # 2nd call escalates to NEEDS_OPS and automatically initiates voice call once
        sent2, _ = await send_single_reminder(db, conversation=conv, shipment=ship)
        assert sent2 is False
        assert conv.status == "NEEDS_OPS"
        assert conv.outcome_action == "no_reply"
        assert conv.voice_call_status == "SIMULATED"

        # 3rd call does NOT duplicate the voice call
        await send_single_reminder(db, conversation=conv, shipment=ship)
        voice_events = (
            await db.execute(
                select(TimelineEvent).where(
                    TimelineEvent.awb == ship.awb,
                    TimelineEvent.event_type == "VOICE_CALL_TRIGGERED",
                )
            )
        ).scalars().all()
        assert len(voice_events) == 1
