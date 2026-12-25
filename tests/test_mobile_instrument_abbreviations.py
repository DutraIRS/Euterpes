"""Android's JSON bridge names the lines as the desktop does."""

import json

from euterpes import mobile


def _words(page):
    return [item[3] for item in page["items"] if item[0] == "t"]


def test_mobile_names_lines_and_takes_the_repeat_option(monkeypatch):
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
    words = [word for page in usual for word in _words(page)]
    assert words.count("Flute") == 1 and words.count("Oboe") == 1 and "Fl." in words
    mobile.score_look('{"repeat_instrument_names": true}')
    shown = json.loads(mobile.engrave())["pages"]
    words = [word for page in shown for word in _words(page)]
    assert words.count("Flute") == 1 and words.count("Oboe") > 1 and "Fl." in words
    scroll = json.loads(mobile.engrave(view="scroll"))["pages"][0]
    assert "Flute" in _words(scroll)
    picture = json.loads(mobile.engrave_picture())["pages"][0]
    assert _words(picture).count("Oboe") > 1  # a picture exported follows the option too
