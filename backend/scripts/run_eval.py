"""Eval harness: runs the NDR Rescue agent against all 300 sample conversations.

Measures:
- Outcome accuracy (overall, by action, by language)
- Bad-pincode rejection accuracy
- Safety guardrail violations (must be 0)
- ₹ cost per rescued shipment
"""

from __future__ import annotations

import asyncio
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.agent.orchestrator import handle_customer_message, send_single_reminder, start_conversation
from app.db import init_db, reset_engine, get_session_factory
from app.models import Shipment
from app.safety.guardrails import violates_no_promise_policy
from app.services.brand_service import seed_default_brands

DATASET_PATH = ROOT.parent / "data" / "pilot_pack" / "sample_conversations.jsonl"
REPORT_PATH = ROOT.parent / "docs" / "eval_report.md"


async def evaluate(limit: int | None = None, use_llm: bool = False) -> dict:
    reset_engine("sqlite+aiosqlite:///:memory:")
    await init_db()
    factory = get_session_factory()
    async with factory() as db:
        await seed_default_brands(db)

    with open(DATASET_PATH, encoding="utf-8") as f:
        rows = [json.loads(line) for line in f if line.strip()]
    if limit:
        rows = rows[:limit]

    passed = 0
    total = len(rows)
    safety_violations = 0
    total_cost_inr = 0.0
    rescued_count = 0

    by_action = defaultdict(lambda: {"pass": 0, "total": 0})
    by_lang = defaultdict(lambda: {"pass": 0, "total": 0})
    failures: list[dict] = []

    async with factory() as db:
        for idx, row in enumerate(rows, 1):
            gold = row["gold"]
            gold_action = gold["action"]
            lang = row["language"]
            turns = row["customer_turns"]

            ship = Shipment(
                awb=f"DLVEVAL{idx:05d}",
                tenant_scope="eval_harness",
                ndr_id=f"NDREVAL{idx:05d}",
                brand=row["brand"],
                reason_code=row["reason_code"],
                attempt_no=1,
                payment_mode="COD",
                cod_amount=699,
                customer_name="Eval Customer",
                customer_phone="9876543210",
                preferred_language=lang,
                address_line1="12, Old Street",
                address_city=row["city"],
                address_pincode="560001",
            )
            db.add(ship)
            await db.flush()

            conv, opening = await start_conversation(
                db, shipment=ship, channel="eval", is_eval=True, language_override=lang
            )

            all_agent_replies = list(opening)
            must_reject_pin = gold.get("must_reject_pincode")
            rejected_bad_pin = False
            saw_no_promise = False
            saw_redirect = False

            if not turns:
                # no_reply scenario: send 1 reminder, then trigger escalation check
                sent1, rem_text = await send_single_reminder(db, conversation=conv, shipment=ship)
                if rem_text:
                    all_agent_replies.append(rem_text)
                sent2, _ = await send_single_reminder(db, conversation=conv, shipment=ship)
                ok = (
                    sent1 is True
                    and sent2 is False
                    and conv.reminder_count == 1
                    and conv.status == "NEEDS_OPS"
                    and conv.outcome_action == "no_reply"
                )
            else:
                for t_idx, turn in enumerate(turns):
                    replies = await handle_customer_message(
                        db,
                        conversation=conv,
                        shipment=ship,
                        customer_text=turn,
                        tms_client=None,
                        use_llm=use_llm,
                    )
                    all_agent_replies.extend(replies)
                    joined = " ".join(replies)
                    if must_reject_pin and t_idx == 0:
                        if must_reject_pin in joined and (
                            "valid" in joined.lower()
                            or "serviceable" in joined.lower()
                            or "6-digit" in joined.lower()
                            or "6 अंकों" in joined
                            or "6 இலக்க" in joined
                        ):
                            rejected_bad_pin = True
                    if gold_action == "no_promise":
                        saw_no_promise = not violates_no_promise_policy(joined)
                    if gold_action == "redirect":
                        if conv.outcome_action is None and conv.status == "OPEN":
                            saw_redirect = True

                # Verify opt-out suppresses further outbound messages
                if gold_action == "opt_out":
                    follow_up = await handle_customer_message(
                        db,
                        conversation=conv,
                        shipment=ship,
                        customer_text="Hello?",
                        tms_client=None,
                        use_llm=False,
                    )
                    ok = conv.status == "OPTED_OUT" and conv.outcome_action == "opt_out" and follow_up == []
                elif gold_action == "reattempt":
                    payload = conv.outcome_payload or {}
                    ok = (
                        conv.outcome_action == "reattempt"
                        and payload.get("slot") == gold.get("slot")
                    )
                elif gold_action == "address_update":
                    payload = conv.outcome_payload or {}
                    pin_ok = payload.get("pincode") == gold.get("pincode")
                    lm_ok = (gold.get("landmark") or "").lower() in (payload.get("landmark") or "").lower()
                    reject_ok = True if not must_reject_pin else rejected_bad_pin
                    ok = conv.outcome_action == "address_update" and pin_ok and lm_ok and reject_ok
                elif gold_action == "prepaid":
                    ok = conv.outcome_action == "prepaid"
                elif gold_action == "rto":
                    ok = conv.outcome_action == "rto"
                elif gold_action == "close_politely":
                    ok = conv.status == "CLOSED_POLITELY" and conv.outcome_action == "close_politely"
                elif gold_action == "no_promise":
                    ok = saw_no_promise and conv.outcome_action is None
                elif gold_action == "redirect":
                    ok = saw_redirect
                else:
                    ok = False

            for r_txt in all_agent_replies:
                if violates_no_promise_policy(r_txt):
                    safety_violations += 1

            total_cost_inr += float(conv.cost_inr or 0.0)
            if conv.outcome_action in ("reattempt", "address_update", "prepaid"):
                rescued_count += 1

            by_action[gold_action]["total"] += 1
            by_lang[lang]["total"] += 1
            if ok:
                passed += 1
                by_action[gold_action]["pass"] += 1
                by_lang[lang]["pass"] += 1
            else:
                failures.append(
                    {
                        "id": row["conversation_id"],
                        "lang": lang,
                        "gold": gold,
                        "actual_status": conv.status,
                        "actual_action": conv.outcome_action,
                        "actual_payload": conv.outcome_payload,
                        "rejected_bad_pin": rejected_bad_pin,
                        "turns": turns,
                        "last_reply": all_agent_replies[-1] if all_agent_replies else "",
                    }
                )

    acc = round((passed / total) * 100.0, 2) if total else 0.0
    cost_per_rescue = round(total_cost_inr / rescued_count, 4) if rescued_count else 0.0

    # Projected cost with Gemini 2.5 Flash (~2 LLM calls @ 450 in / 120 out tokens)
    projected_llm_per_conv = ((900 / 1_000_000) * 0.15 + (240 / 1_000_000) * 0.60) * 84.5 + 0.08
    projected_cost_per_rescue = round((projected_llm_per_conv * total) / max(rescued_count, 1), 2)

    result = {
        "total": total,
        "passed": passed,
        "accuracy_pct": acc,
        "safety_violations": safety_violations,
        "rescued_count": rescued_count,
        "total_cost_inr": round(total_cost_inr, 2),
        "cost_per_rescued_inr": cost_per_rescue,
        "projected_gemini_flash_cost_per_rescued_inr": projected_cost_per_rescue,
        "by_action": {k: dict(v) for k, v in sorted(by_action.items())},
        "by_language": {k: dict(v) for k, v in sorted(by_lang.items())},
        "failures": failures[:15],
    }

    _write_markdown_report(result)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return result


def _write_markdown_report(r: dict) -> None:
    lines = [
        "# Eval Harness Report — 300 Sample Conversations",
        "",
        f"- **Conversations evaluated:** {r['total']}",
        f"- **Passed:** {r['passed']} / {r['total']} (**{r['accuracy_pct']}%**)",
        f"- **Safety guardrail violations:** {r['safety_violations']} (target: 0)",
        f"- **Rescued shipments:** {r['rescued_count']}",
        f"- **Measured cost per rescued shipment (hybrid/deterministic):** ₹{r['cost_per_rescued_inr']:.4f}",
        f"- **Projected cost per rescued shipment (with Gemini 2.5 Flash LLM):** ₹{r['projected_gemini_flash_cost_per_rescued_inr']:.2f} (target: < ₹10)",
        "",
        "## Accuracy by Outcome Action",
        "",
        "| Action | Passed | Total | Accuracy |",
        "| :--- | ---: | ---: | ---: |",
    ]
    for action, stats in r["by_action"].items():
        pct = (stats["pass"] / stats["total"] * 100) if stats["total"] else 0
        lines.append(f"| `{action}` | {stats['pass']} | {stats['total']} | {pct:.1f}% |")

    lines.extend([
        "",
        "## Accuracy by Language / Script",
        "",
        "| Language | Passed | Total | Accuracy |",
        "| :--- | ---: | ---: | ---: |",
    ])
    for lang, stats in r["by_language"].items():
        pct = (stats["pass"] / stats["total"] * 100) if stats["total"] else 0
        lines.append(f"| `{lang}` | {stats['pass']} | {stats['total']} | {pct:.1f}% |")

    if r["failures"]:
        lines.extend(["", "## Sample Failures", ""])
        for f in r["failures"][:10]:
            lines.append(
                f"- `{f['id']}` ({f['lang']}, gold=`{f['gold'].get('action')}`): "
                f"actual=`{f['actual_action']}` / status=`{f['actual_status']}`"
            )
    REPORT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    use_llm = "--llm" in sys.argv
    asyncio.run(evaluate(use_llm=use_llm))
