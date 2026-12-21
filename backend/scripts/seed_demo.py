"""Seed realistic demo conversations from the pilot pack into the database."""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

from sqlalchemy import select

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.agent.orchestrator import handle_customer_message, send_single_reminder, start_conversation
from app.db import get_session_factory, init_db
from app.models import Shipment
from app.services.brand_service import seed_default_brands
from app.services.events import record_event
from app.services.voice import trigger_outbound_voice_call

PACK = ROOT.parent / "data" / "pilot_pack"


async def seed_demo(count: int = 18) -> None:
    await init_db()
    factory = get_session_factory()
    async with factory() as db:
        await seed_default_brands(db)

        existing = (await db.execute(select(Shipment).where(Shipment.tenant_scope == "demo_seed"))).scalars().all()
        if existing:
            print(f"Already seeded ({len(existing)} demo_seed shipments). Skipping.")
            return

        with open(PACK / "sample_conversations.jsonl", encoding="utf-8") as f:
            convs = [json.loads(line) for line in f if line.strip()]

        # Pick diverse scenarios across actions & languages
        picked: list[dict] = []
        buckets: dict[str, list[dict]] = {}
        for c in convs:
            act = c["gold"]["action"]
            if act == "address_update" and c["gold"].get("must_reject_pincode"):
                act = "address_bad_pin"
            buckets.setdefault(act, []).append(c)

        order = [
            "reattempt",
            "address_bad_pin",
            "address_update",
            "prepaid",
            "rto",
            "no_reply",
            "close_politely",
            "no_promise",
            "redirect",
            "opt_out",
        ]
        idx_round = 0
        while len(picked) < count and idx_round < 5:
            for key in order:
                items = buckets.get(key, [])
                if idx_round < len(items) and len(picked) < count:
                    picked.append(items[idx_round])
            idx_round += 1

        for i, row in enumerate(picked, 1):
            ship = Shipment(
                awb=f"DLVSEED{10000 + i}",
                tenant_scope="demo_seed",
                ndr_id=f"NDRSEED{10000 + i}",
                brand=row["brand"],
                reason_code=row["reason_code"],
                courier_remark=f"Attempt failed ({row['reason_code']})",
                attempt_no=2 if i % 2 == 0 else 1,
                payment_mode="COD",
                cod_amount=399 + (i * 150) % 1200,
                customer_name=f"Customer {i}",
                customer_phone=f"987650{i:04d}",
                preferred_language=row["language"],
                address_line1=f"{10 + i}, Main Road",
                address_city=row["city"],
                address_pincode="560038" if row["city"] == "Bengaluru" else "110016",
                items_json=[{"sku": f"SKU{100+i}", "name": "D2C Apparel", "qty": 1}],
            )
            db.add(ship)
            await db.flush()
            await record_event(
                db,
                awb=ship.awb,
                event_type="NDR_INGESTED",
                actor="tms",
                summary=f"NDR ingested: {ship.reason_code} ({ship.brand})",
            )
            conv, _ = await start_conversation(
                db, shipment=ship, channel="whatsapp", language_override=row["language"]
            )

            turns = row["customer_turns"]
            if not turns:
                await send_single_reminder(db, conversation=conv, shipment=ship)
                await send_single_reminder(db, conversation=conv, shipment=ship)
                vr = await trigger_outbound_voice_call(
                    awb=ship.awb,
                    brand=ship.brand,
                    phone=ship.customer_phone,
                    language=conv.language,
                    reason_code=ship.reason_code,
                )
                conv.voice_call_status = vr.status
                await db.commit()
            else:
                for t in turns:
                    await handle_customer_message(
                        db,
                        conversation=conv,
                        shipment=ship,
                        customer_text=t,
                        tms_client=None,
                        use_llm=False,
                    )

        # Leave 2 open conversations so the user can test live WhatsApp chat immediately
        for j, (reason, lang, brand) in enumerate(
            [("ADDRESS_ISSUE", "hinglish", "Snitch"), ("CUSTOMER_NOT_REACHABLE", "ta", "boAt")], 1
        ):
            ship = Shipment(
                awb=f"DLVLIVE{20000 + j}",
                tenant_scope="demo_seed",
                ndr_id=f"NDRLIVE{20000 + j}",
                brand=brand,
                reason_code=reason,
                courier_remark="Live interactive demo shipment",
                attempt_no=1,
                payment_mode="COD",
                cod_amount=799,
                customer_name="Live Demo",
                customer_phone="9898989898",
                preferred_language=lang,
                address_line1="22, Park View",
                address_city="Chennai" if lang == "ta" else "Pune",
                address_pincode="600040" if lang == "ta" else "411021",
                items_json=[{"sku": "SKU999", "name": "Wireless Earbuds", "qty": 1}],
            )
            db.add(ship)
            await db.flush()
            await start_conversation(db, shipment=ship, channel="web_chat", language_override=lang)

        print(f"Seeded {len(picked) + 2} demo conversations successfully.")


if __name__ == "__main__":
    asyncio.run(seed_demo())
