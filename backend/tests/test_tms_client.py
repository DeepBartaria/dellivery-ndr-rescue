import httpx
import pytest
import respx

from app.db import get_session_factory, init_db, reset_engine
from app.models import Conversation, Shipment, TmsWriteOp
from app.tms.client import TmsClient
from app.tms.writeback import execute_tms_write


@pytest.mark.asyncio
async def test_pagination_and_500_retry():
    base = "https://tms.test"
    with respx.mock(base_url=base) as mock:
        route1 = mock.get("/v1/ndr", params={"status": "open", "page": "1", "per_page": "50"}).mock(
            side_effect=[
                httpx.Response(500, json={"error": "boom"}),
                httpx.Response(429, headers={"Retry-After": "0.1"}, json={"error": "slow"}),
                httpx.Response(
                    200,
                    json={
                        "data": [{"awb": "AWB1", "ndr_id": "N1"}],
                        "page": 1,
                        "per_page": 50,
                        "next_page": 2,
                    },
                ),
            ]
        )
        route2 = mock.get("/v1/ndr", params={"status": "open", "page": "2", "per_page": "50"}).mock(
            return_value=httpx.Response(
                200,
                json={
                    "data": [{"awb": "AWB2", "ndr_id": "N2"}],
                    "page": 2,
                    "per_page": 50,
                    "next_page": None,
                },
            )
        )
        client = TmsClient(api_key="tms_testkey123456", base_url=base, skip_rate_limit=True)
        items = [x async for x in client.iter_ndrs()]
        assert [x["awb"] for x in items] == ["AWB1", "AWB2"]
        assert route1.call_count == 3
        assert route2.call_count == 1


@pytest.mark.asyncio
async def test_idempotent_write_reconciles_lost_response():
    reset_engine("sqlite+aiosqlite:///:memory:")
    await init_db()
    factory = get_session_factory()
    base = "https://tms.test"

    async with factory() as db:
        ship = Shipment(
            awb="DLVRECON1",
            brand="Wakefit",
            reason_code="CUSTOMER_NOT_REACHABLE",
            cod_amount=500,
        )
        db.add(ship)
        await db.flush()
        conv = Conversation(
            shipment_id=ship.id,
            awb=ship.awb,
            brand=ship.brand,
            language="en",
        )
        db.add(conv)
        await db.commit()

        with respx.mock(base_url=base) as mock:
            # First POST commits on TMS but drops response (ReadTimeout)!
            post_route = mock.post("/v1/shipments/DLVRECON1/reattempt").mock(
                side_effect=httpx.ReadTimeout("connection dropped after commit")
            )
            get_route = mock.get("/v1/shipments/DLVRECON1").mock(
                return_value=httpx.Response(
                    200,
                    json={
                        "awb": "DLVRECON1",
                        "status": "REATTEMPT_SCHEDULED",
                        "next_attempt": {"date": "2026-12-22", "slot": "morning"},
                    },
                )
            )
            client = TmsClient(api_key="tms_testkey123456", base_url=base, skip_rate_limit=True)
            wb = await execute_tms_write(
                db,
                conversation=conv,
                shipment=ship,
                action="reattempt",
                payload={"date": "2026-12-22", "slot": "morning", "note": "confirmed"},
                tms_client=client,
            )
            assert wb.ok is True
            assert wb.reconciled is True
            assert post_route.call_count == 1  # Did NOT double-POST!
            assert get_route.call_count == 1
            assert "Idempotency-Key" in post_route.calls[0].request.headers

            # Calling again with same payload skips network completely
            wb2 = await execute_tms_write(
                db,
                conversation=conv,
                shipment=ship,
                action="reattempt",
                payload={"date": "2026-12-22", "slot": "morning", "note": "confirmed"},
                tms_client=client,
            )
            assert wb2.ok is True
            assert post_route.call_count == 1
