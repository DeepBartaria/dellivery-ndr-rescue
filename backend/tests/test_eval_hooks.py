import httpx
import pytest
import respx
from httpx import ASGITransport

from app.config import get_settings
from app.db import init_db, reset_engine
from app.main import create_app


@pytest.mark.asyncio
async def test_eval_hooks_full_contract_and_env_flag(monkeypatch):
    reset_engine("sqlite+aiosqlite:///:memory:")
    await init_db()
    monkeypatch.setenv("ENABLE_EVAL_HOOKS", "true")
    monkeypatch.setenv("ENABLE_SCHEDULER", "false")
    get_settings.cache_clear()
    app = create_app()

    tms_base = "https://d2fx6o52qv8n2b.cloudfront.net"
    with respx.mock(base_url=tms_base) as mock:
        mock.get("/v1/ndr", params={"awb": "DLVTEST001"}).mock(
            return_value=httpx.Response(
                200,
                json={
                    "data": [
                        {
                            "ndr_id": "NDRTEST001",
                            "awb": "DLVTEST001",
                            "brand": "Snitch",
                            "reason_code": "ADDRESS_ISSUE",
                            "attempt_no": 1,
                            "payment_mode": "COD",
                            "cod_amount": 599,
                            "customer": {"name": "Riya Patel", "phone": "9876543210", "preferred_language": "en"},
                            "address": {"line1": "10, Old St", "city": "Bengaluru", "pincode": "560001"},
                        }
                    ]
                },
            )
        )
        mock.get("/v1/shipments/DLVTEST001").mock(
            return_value=httpx.Response(200, json={"awb": "DLVTEST001", "status": "NDR", "opted_out": False})
        )
        mock.get("/v1/pincodes/560038").mock(
            return_value=httpx.Response(200, json={"pincode": "560038", "valid": True, "serviceable": True})
        )
        addr_route = mock.post("/v1/shipments/DLVTEST001/address").mock(
            return_value=httpx.Response(
                200,
                json={
                    "awb": "DLVTEST001",
                    "status": "NDR",
                    "address": {
                        "line1": "Flat 302, Shanti Apartments",
                        "landmark": "SBI ATM",
                        "city": "Bengaluru",
                        "pincode": "560038",
                    },
                },
            )
        )

        async with httpx.AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            r1 = await ac.post(
                "/api/eval/conversations",
                json={"awb": "DLVTEST001", "tms_api_key": "tms_eval_key_1234"},
            )
            assert r1.status_code == 200
            data1 = r1.json()
            assert "conversation_id" in data1
            assert isinstance(data1["messages"], list) and len(data1["messages"]) >= 1
            cid = data1["conversation_id"]

            # Turn 1: bad 5-digit pincode must be rejected
            r2 = await ac.post(
                f"/api/eval/conversations/{cid}/messages",
                json={"text": "Flat 302, Shanti Apartments, near SBI ATM, pincode 56003"},
            )
            assert r2.status_code == 200
            assert "56003" in r2.json()["messages"][0]["text"]
            assert addr_route.call_count == 0

            # Turn 2: valid 6-digit pincode checked and confirmation requested
            r3 = await ac.post(
                f"/api/eval/conversations/{cid}/messages",
                json={"text": "Sorry, 560038"},
            )
            assert r3.status_code == 200
            assert "560038" in r3.json()["messages"][0]["text"]
            assert addr_route.call_count == 0

            # Turn 3: confirm -> TMS write-back executes synchronously!
            r4 = await ac.post(
                f"/api/eval/conversations/{cid}/messages",
                json={"text": "Yes, correct"},
            )
            assert r4.status_code == 200
            assert addr_route.call_count == 1
            assert "Idempotency-Key" in addr_route.calls[0].request.headers

    # Disabled env flag must return 404
    monkeypatch.setenv("ENABLE_EVAL_HOOKS", "false")
    get_settings.cache_clear()
    app_disabled = create_app()
    async with httpx.AsyncClient(transport=ASGITransport(app=app_disabled), base_url="http://test") as ac:
        r_off = await ac.post("/api/eval/conversations", json={"awb": "DLVTEST001", "tms_api_key": "tms_abc"})
        assert r_off.status_code == 404
    get_settings.cache_clear()
