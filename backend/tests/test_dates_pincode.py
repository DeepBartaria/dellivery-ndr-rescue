from datetime import date

import httpx
import pytest
import respx

from app.agent.dates import resolve_day_offset
from app.db import get_session_factory, init_db, reset_engine
from app.services.pincode import check_pincode_serviceability
from app.tms.client import TmsClient


def test_sunday_resolution_skips_to_monday():
    # 2026-12-19 is Saturday; offset 1 is Sunday (2026-12-20)
    sat = date(2026, 12, 19)
    res = resolve_day_offset(1, base_date=sat)
    assert res.is_sunday is True
    assert res.is_valid_window is False
    assert res.suggested_iso == "2026-12-21"  # Monday

    # Offset 2 (Monday) is valid
    mon = resolve_day_offset(2, base_date=sat)
    assert mon.is_sunday is False
    assert mon.is_valid_window is True


def test_out_of_window_rejected():
    base = date(2026, 12, 21)
    assert resolve_day_offset(5, base_date=base).is_valid_window is False


@pytest.mark.asyncio
async def test_pincode_serviceability_checks():
    reset_engine("sqlite+aiosqlite:///:memory:")
    await init_db()
    factory = get_session_factory()
    base = "https://tms.test"
    async with factory() as db:
        # Format rejection without wasting TMS RPM
        bad = await check_pincode_serviceability(db, "11001", tms_client=None)
        assert bad.valid is False
        assert bad.serviceable is False

        with respx.mock(base_url=base) as mock:
            mock.get("/v1/pincodes/560038").mock(
                return_value=httpx.Response(200, json={"pincode": "560038", "valid": True, "serviceable": True})
            )
            mock.get("/v1/pincodes/999999").mock(
                return_value=httpx.Response(200, json={"pincode": "999999", "valid": True, "serviceable": False})
            )
            client = TmsClient(api_key="tms_testkey123456", base_url=base, skip_rate_limit=True)
            ok = await check_pincode_serviceability(db, "560038", tms_client=client)
            assert ok.valid is True and ok.serviceable is True
            unsvc = await check_pincode_serviceability(db, "999999", tms_client=client)
            assert unsvc.valid is True and unsvc.serviceable is False
