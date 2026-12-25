import xml.etree.ElementTree as ET

from app.services.voice import _build_twiml, _voice_script


def test_twiml_escapes_special_chars_and_stays_valid_xml():
    script = _voice_script(
        brand="H&M <Express>", awb="DLV&123", language="en", reason_code="CUSTOMER_NOT_REACHABLE"
    )
    twiml = _build_twiml(script=script, language="en")
    root = ET.fromstring(twiml)
    say = root.find("Say")
    assert say is not None
    assert say.attrib["language"] == "en-IN"
    assert "H&M <Express>" in (say.text or "")


def test_twiml_sets_indian_locales():
    assert 'language="hi-IN"' in _build_twiml(script="Namaste", language="hi")
    assert 'language="ta-IN"' in _build_twiml(script="Vanakkam", language="ta")
    assert 'language="en-IN"' in _build_twiml(script="Hi", language="hinglish")
