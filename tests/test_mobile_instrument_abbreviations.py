"""Android's JSON bridge uses the same physical-page names as desktop."""

import json

from euterpes import mobile


def _words(page):
    return [item[3] for item in page["items"] if item[0] == "t"]


def test_mobile_option_controls_later_page_names(monkeypatch):
    monkeypatch.setattr(mobile, "_state", mobile._MobileState())
    notes = r"c'4 d' e' f' | " * 100
    mobile.open_text(
        r'<< \new Staff \with { instrumentName = "Flute" shortInstrumentName = "Fl." } { '
        + notes
        + r'} \new Staff \with { instrumentName = "Oboe" } { '
        + notes
        + "} >>"
    )
    usual = json.loads(mobile.engrave())["pages"]
    assert len(usual) > 1
    assert all("Fl." not in _words(page) and "Flute" in _words(page) for page in usual)
    mobile.score_look('{"abbreviate_instrument_names": true}')
    shown = json.loads(mobile.engrave())["pages"]
    assert len(shown) > 1 and _words(shown[0]).count("Flute") > 1
    for number, page in enumerate(shown):
        words = _words(page)
        assert ("Flute" if number == 0 else "Fl.") in words
        assert ("Fl." if number == 0 else "Flute") not in words
        assert "Oboe" in words
    scroll = json.loads(mobile.engrave(view="scroll"))["pages"][0]
    assert "Flute" in _words(scroll) and "Fl." not in _words(scroll)
