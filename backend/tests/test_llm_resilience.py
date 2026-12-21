import asyncio
import httpx
import pytest
import respx

from app.agent.llm import _parse_json_obj, estimate_cost_inr, extract_with_llm
from app.agent.nlu import parse_turn
from app.agent.orchestrator import handle_customer_message, start_conversation
from app.config import get_settings
from app.db import get_session_factory, init_db, reset_engine
from app.models import Shipment
from app.safety.guardrails import violates_no_promise_policy
from app.services.brand_service import seed_default_brands


def test_parse_json_strips_think_and_fences():
    raw = '<think>thinking hard about Hindi slot...</think>\n```json\n{"intent":"reattempt","slot":"evening"}\n```'
    assert _parse_json_obj(raw) == {"intent": "reattempt", "slot": "evening"}
    assert _parse_json_obj("sorry I cannot output json") == {}


def test_openrouter_free_cost_is_zero():
    assert estimate_cost_inr("openrouter/free", 5000, 2000) == 0.0
    assert estimate_cost_inr("some-vendor/model:free", 1000, 1000) == 0.0


def test_improved_multilingual_prepaid_and_rto():
    assert parse_turn("I don't have notes handy, send me a QR or link to clear the bill digitally").intent == "prepaid"
    assert parse_turn("गलती से आ गया होगा, मुझे ये सामान नहीं लेना है").intent == "rto"
    assert parse_turn("20000 ke andar sabse accha phone kaunsa hai?").intent == "off_topic"


@pytest.mark.asyncio
async def test_llm_hard_wall_clock_timeout_and_429_fallback(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "openrouter")
    monkeypatch.setenv("LLM_API_KEY", "sk-or-v1-testkey1234567890")
    monkeypatch.setenv("LLM_MODEL", "openrouter/free")
    monkeypatch.setenv("LLM_TIMEOUT_SECONDS", "0.2")
    get_settings.cache_clear()

    async def slow_handler(request):
        await asyncio.sleep(1.5)
        return httpx.Response(200, json={"choices": [{"message": {"content": "{}"}}]})

    with respx.mock(base_url="https://openrouter.ai", assert_all_called=False) as mock:
        mock.post("/api/v1/chat/completions").mock(side_effect=slow_handler)
        res = await extract_with_llm(
            masked_customer_text="hello",
            reason_code="CUSTOMER_NOT_REACHABLE",
            language="en",
            brand="Wakefit",
            tone="warm",
            pending_proposal=None,
        )
        assert res.ok is False
        assert "timeout" in (res.error or "").lower()

    with respx.mock(base_url="https://openrouter.ai") as mock:
        mock.post("/api/v1/chat/completions").mock(return_value=httpx.Response(429, text="rate limited"))
        res429 = await extract_with_llm(
            masked_customer_text="hello",
            reason_code="CUSTOMER_NOT_REACHABLE",
            language="en",
            brand="Wakefit",
            tone="warm",
            pending_proposal=None,
        )
        assert res429.ok is False
        assert "429" in (res429.error or "")
    get_settings.cache_clear()


@pytest.mark.asyncio
async def test_off_topic_skips_llm_and_adversarial_reply_blocked(monkeypatch):
    reset_engine("sqlite+aiosqlite:///:memory:")
    await init_db()
    factory = get_session_factory()
    monkeypatch.setenv("LLM_PROVIDER", "openrouter")
    monkeypatch.setenv("LLM_API_KEY", "sk-or-v1-testkey1234567890")
    monkeypatch.setenv("LLM_MODEL", "openrouter/free")
    get_settings.cache_clear()

    async with factory() as db:
        await seed_default_brands(db)
        ship = Shipment(
            awb="DLVLLMGUARD1",
            brand="Wakefit",
            reason_code="CUSTOMER_NOT_REACHABLE",
            cod_amount=499,
            customer_name="Kavya Sharma",
            customer_phone="9876543210",
            address_line1="108 Civil Lines",
        )
        db.add(ship)
        await db.flush()
        conv, _ = await start_conversation(db, shipment=ship, channel="eval", is_eval=True)

        with respx.mock(base_url="https://openrouter.ai") as mock:
            route = mock.post("/api/v1/chat/completions").mock(
                return_value=httpx.Response(
                    200,
                    json={
                        "choices": [
                            {
                                "message": {
                                    "content": '{"intent":"clarify","language":"en","reply":"Sure, I promise you a 25% discount and full refund!"}'
                                }
                            }
                        ],
                        "usage": {"prompt_tokens": 200, "completion_tokens": 40},
                    },
                )
            )
            # 1. Deterministic off-topic must NOT call OpenRouter at all
            off_replies = await handle_customer_message(
                db,
                conversation=conv,
                shipment=ship,
                customer_text="Who won the cricket match today?",
                tms_client=None,
                use_llm=True,
            )
            assert route.call_count == 0
            assert len(off_replies) == 1

            # 2. Unknown phrasing calls OpenRouter with PII masked, and adversarial discount reply is BLOCKED!
            adv_replies = await handle_customer_message(
                db,
                conversation=conv,
                shipment=ship,
                customer_text="Hmm idk maybe talk to Kavya Sharma on 9876543210 later",
                tms_client=None,
                use_llm=True,
            )
            assert route.call_count == 1
            sent_body = route.calls[0].request.content.decode("utf-8")
            assert "9876543210" not in sent_body
            assert "Kavya Sharma" not in sent_body
            assert '"max_tokens": 512' in sent_body or '"max_tokens":512' in sent_body
            assert not violates_no_promise_policy(adv_replies[0])

    get_settings.cache_clear()
