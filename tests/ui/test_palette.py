"""The palette draws each symbol with its own SMuFL glyph, and every glyph is in the font."""

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtGui import QFont, QFontMetrics

from euterpes.ui.palette import GROUPS, ICON_PIXELS, Palette, symbol_pixmap
from euterpes.ui.score_view import load_music_font

SMUFL = {
    "value 0": 0xE1D2,  # noteWhole
    "value 2": 0xE1D5,  # noteQuarterUp
    "rest": 0xE4E5,  # restQuarter
    "dot": 0xE1E7,  # augmentationDot
    "sharp": 0xE262,  # accidentalSharp
    "flat": 0xE260,  # accidentalFlat
    "natural": 0xE261,  # accidentalNatural
    "double sharp": 0xE263,  # accidentalDoubleSharp
    "double flat": 0xE264,  # accidentalDoubleFlat
    "rest 0": 0xE4E3,  # restWhole
    "rest 5": 0xE4E8,  # rest32nd
    "mark staccato": 0xE4A2,  # articStaccatoAbove
    "mark staccatissimo": 0xE4A6,  # articStaccatissimoAbove
    "mark accent": 0xE4A0,  # articAccentAbove
    "mark tenuto": 0xE4A4,  # articTenutoAbove
    "mark marcato": 0xE4AC,  # articMarcatoAbove
    "mark fermata": 0xE4C0,  # fermataAbove
    "mark trill": 0xE566,  # ornamentTrill
    "mark mordent": 0xE56D,  # ornamentMordent
    "mark prallprall": 0xE56E,  # ornamentTremblement
    "mark turn": 0xE567,  # ornamentTurn
    "mark breathe": 0xE4CE,  # breathMarkComma
    "mark segno": 0xE047,  # segno
    "mark caesura": 0xE4D1,  # caesura
    "tremolo 32": 0xE222,  # tremolo3
    "finger 1": 0xED11,  # fingering1
    "triplet": 0xE883,  # tuplet3
    "acciaccatura": 0xE560,  # graceNoteAcciaccaturaStemUp
    "barline ||": 0xE031,  # barlineDouble
    "barline |.": 0xE032,  # barlineFinal
    "dynamic mf": 0xE52D,  # dynamicMF
    "hairpin cresc": 0xE53E,  # dynamicCrescendoHairpin
    "hairpin dim": 0xE53F,  # dynamicDiminuendoHairpin
    "clef treble": 0xE050,  # gClef
    "clef bass": 0xE062,  # fClef
    "clef alto": 0xE05C,  # cClef
}

SYMBOLS = {symbol.command: symbol for group in GROUPS for symbol in group}


@pytest.mark.parametrize(("command", "code"), sorted(SMUFL.items()))
def test_each_symbol_is_drawn_with_its_smufl_glyph(command, code):
    assert SYMBOLS[command].glyph == chr(code)


def test_every_glyph_is_in_the_bundled_font_and_draws_ink(qt):
    font = QFont(load_music_font())
    metrics = QFontMetrics(font)
    for symbol in SYMBOLS.values():
        # the interface's letters or emoji, not the music font's glyphs
        own_font = symbol.command in ("text", "emoji", "scribble")
        if own_font or "/" in symbol.glyph or symbol.glyph == "…":
            continue
        music = [c for c in symbol.glyph if ord(c) > 127]  # a plain "!" is any font's
        assert all(metrics.inFontUcs4(ord(c)) for c in music), symbol.command
        image = symbol_pixmap(load_music_font(), symbol, ICON_PIXELS, 1.0).toImage()
        ink = sum(
            1
            for x in range(image.width())
            for y in range(image.height())
            if image.pixelColor(x, y).alpha() > 0
        )
        assert ink > 5, f"{symbol.command} draws nothing"


def test_the_emoji_button_offers_the_emoji_tab_and_writes_the_pick(qt):
    palette = Palette(load_music_font())
    received = []
    palette.chosen.connect(received.append)
    button = next(b for b in palette._buttons if b.symbol.command == "emoji")

    button.click()

    picker = palette._emoji_picker
    assert picker is not None and picker.isVisible()
    assert picker.tabs.tabText(picker.tabs.currentIndex()) == "Emoji"
    picker.chosen.emit("🎵")
    assert received == ["text 🎵"]
    assert not picker.isVisible()


def test_the_scribble_button_is_greyed_until_scribbling_is_written(qt):
    palette = Palette(load_music_font())
    button = next(b for b in palette._buttons if b.symbol.command == "scribble")
    assert not button.isEnabled()
    assert "coming soon" in button.toolTip()
