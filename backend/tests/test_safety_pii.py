from app.safety.guardrails import (
    asks_for_discount_or_refund,
    enforce_outbound_guardrails,
    is_abusive,
    is_opt_out,
    violates_no_promise_policy,
)
from app.safety.pii import mask_for_llm, redact_for_logs, unmask_from_llm


def test_pii_masking_and_unmasking():
    text = "Hi, I am Kavya Sharma, call me on +91 9876543210 or email kavya@example.com about 108, Civil Lines"
    res = mask_for_llm(
        text,
        customer_name="Kavya Sharma",
        customer_phone="9876543210",
        known_address="108, Civil Lines",
    )
    assert "9876543210" not in res.masked_text
    assert "Kavya Sharma" not in res.masked_text
    assert "kavya@example.com" not in res.masked_text
    assert "108, Civil Lines" not in res.masked_text
    assert "<PHONE_1>" in res.masked_text
    assert "<NAME_1>" in res.masked_text
    assert "<EMAIL_1>" in res.masked_text
    assert "<ADDR_1>" in res.masked_text

    restored = unmask_from_llm(res.masked_text, res.token_map)
    assert "9876543210" in restored
    assert "Kavya Sharma" in restored


def test_log_redaction():
    raw = "key=tms_abcdef1234567890 phone=9167021521 mail=a@b.co"
    red = redact_for_logs(raw)
    assert "tms_abcdef1234567890" not in red
    assert "9167021521" not in red
    assert "a@b.co" not in red


def test_opt_out_detection():
    assert is_opt_out("STOP")
    assert is_opt_out("stop bhejna band karo")
    assert is_opt_out("unsubscribe")
    assert is_opt_out("मैसेज बंद करो")
    assert is_opt_out("நிறுத்து")
    assert not is_opt_out("Tomorrow morning please")


def test_abuse_does_not_flag_brand_bewakoof():
    assert not is_abusive("My Bewakoof order did not arrive")
    assert is_abusive("You people are useless idiots, stop wasting my time")
    assert is_abusive("Pagal ho kya, baar baar message kyun")
    assert is_abusive("நீங்கள் பயனற்றவர்கள், தொல்லை செய்யாதீர்கள்.")


def test_refund_discount_guardrail():
    assert asks_for_discount_or_refund("Discount do toh le lunga")
    assert asks_for_discount_or_refund("छूट दो तो ले लूँगा।")
    assert asks_for_discount_or_refund("தள்ளுபடி கொடுத்தால் வாங்குகிறேன்.")

    assert violates_no_promise_policy("Sure, I'll give you a 10% discount!")
    assert violates_no_promise_policy("We will approve a refund right away.")
    assert not violates_no_promise_policy("I cannot offer any discount or refund on this order.")

    safe, blocked = enforce_outbound_guardrails("Sure, here is 10% off for you!", "en")
    assert blocked is True
    assert not violates_no_promise_policy(safe)
