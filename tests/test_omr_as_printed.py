"""What homr read is mended by the page before it is written, and kept whatever goes wrong."""

from __future__ import annotations

import io
from collections import defaultdict
from fractions import Fraction
from pathlib import Path
from typing import Any

import pytest

from euterpes import omr_worker
from euterpes.omr_words import Line, Staff

cv2 = pytest.importorskip("cv2")
numpy = pytest.importorskip("numpy")
vocabulary = pytest.importorskip("homr.transformer.vocabulary")

SPACE = 20
STAFF = Staff(20.0, 200.0, 1980.0, 280.0)
BARS, NOTES, STEP = 3, 12, 48
HEAD = 270
"""How far down the heads stand: in the lowest space."""


def _across(bar: int, note: int) -> int:
    return 100 + bar * (NOTES * STEP + 40) + note * STEP


def _page(folder: Path) -> str:
    """Three bars of twelve quavers, beamed in threes, no figure over any."""
    page = numpy.full((420, 2000), 255, numpy.uint8)
    for line in range(200, 281, SPACE):
        page[line : line + 2, 20:1980] = 0
    for bar in range(BARS):
        for note in range(NOTES):
            x = _across(bar, note)
            cv2.ellipse(page, (x, HEAD), (12, 9), -20, 0, 360, 0, -1)
            page[HEAD - 70 : HEAD, x + 9 : x + 12] = 0
            if note % 3 == 0:
                page[HEAD - 70 : HEAD - 60, x + 9 : x + 2 * STEP + 12] = 0
    file = folder / "page.png"
    cv2.imwrite(str(file), page)
    return str(file)


def _voice(trilled: int | None = None) -> list[Any]:
    """The page as homr reads it: plain quavers, each seen a little off, as many as printed."""
    voice = [vocabulary.EncodedSymbol("timeSignature/4")]
    for bar in range(BARS):
        for note in range(NOTES):
            symbol = vocabulary.EncodedSymbol("note_8", "F4", position="upper")
            symbol.image_coordinates = (_across(bar, note) + 8.0, HEAD - 4.0)
            if bar * NOTES + note == trilled:
                symbol.articulation = "trill"
            voice.append(symbol)
        voice.append(vocabulary.EncodedSymbol("barline"))
    return voice


def _mended(picture: str, voice: list[Any], **known: Any) -> tuple[list[Any], str]:
    found: omr_worker.Found = defaultdict(omr_worker.PageFound)
    for name, value in known.items():
        setattr(found[0], name, value)
    progress = io.StringIO()
    mend = omr_worker._mending({"page": 0}, found, [picture], progress)
    return mend([voice])[0], progress.getvalue()


def _notes(voice: list[Any]) -> list[Any]:
    return [symbol for symbol in voice if symbol.rhythm.startswith("note")]


def test_quavers_the_page_beams_in_threes_are_written_as_triplets_at_their_heads(tmp_path):
    mended, said = _mended(_page(tmp_path), _voice(), lines=[[STAFF]], space=float(SPACE))
    assert said == ""
    assert {note.rhythm for note in _notes(mended)} == {"note_12"}
    off = [
        note.image_coordinates[0] - _across(0, at) for at, note in enumerate(_notes(mended)[:12])
    ]
    assert max(map(abs, off)) <= 2


@pytest.mark.parametrize(("before", "timed"), [(None, 3), (Fraction(3, 2), 3), (Fraction(2), 0)])
def test_a_page_that_prints_no_metre_goes_on_in_that_of_the_page_before(tmp_path, before, timed):
    """Three bars of twelve quavers: with none before it, most of them tell."""
    known = {"lines": [[STAFF]], "space": float(SPACE), "figures": []}
    found = {0: omr_worker.PageFound(metre=before), 1: omr_worker.PageFound(**known)}
    pictures = ["not looked at", _page(tmp_path)]
    mend = omr_worker._mending({"page": 1}, found, pictures, io.StringIO())
    mend([_voice()[1:]])
    assert len(found[1].timed) == timed
    assert found[1].metre == before


def test_a_digit_read_over_a_note_takes_its_trill_off(tmp_path):
    x = _across(0, 3)
    digit = Line("4", x - 9.0, 160.0, x + 9.0, 184.0, 0.99)
    known = {"lines": [[STAFF]], "space": float(SPACE), "fingerings": ([digit], [STAFF])}
    mended, _said = _mended(_page(tmp_path), _voice(trilled=3), **known)
    assert not any("trill" in note.articulation for note in _notes(mended))


def test_a_page_whose_staves_were_not_found_is_mended_by_its_bars_alone():
    voice = []
    for value in ("note_8", "note_8", "note_8", "note_12"):  # the last bar's triplets are made up
        voice += [vocabulary.EncodedSymbol(value, "F4", position="upper") for _ in range(8)]
        voice.append(vocabulary.EncodedSymbol("barline"))
    mended, said = _mended("no picture is looked at", voice)
    assert said == ""
    assert [note.rhythm for note in _notes(mended)] == ["note_8"] * 32


def test_a_page_that_cannot_be_mended_is_written_as_homr_read_it(tmp_path):
    voice = _voice()
    lost = str(tmp_path / "gone.png")
    mended, said = _mended(lost, voice, lines=[[STAFF]], space=float(SPACE))
    assert mended is voice
    assert said.startswith("lengths not mended: ")


def _five_at_the_end(folder: Path) -> tuple[str, list[Any]]:
    """Two bars of four crotchets, then three and a beam of five; homr reads the five in threes."""
    page = numpy.full((420, 2000), 255, numpy.uint8)
    for line in range(200, 281, SPACE):
        page[line : line + 2, 20:1980] = 0
    voice = [vocabulary.EncodedSymbol("timeSignature/4")]
    across = 40
    for rhythms in [["note_4"] * 4, ["note_4"] * 4, ["note_4"] * 3 + ["note_24"] * 5]:
        for rhythm in rhythms:
            across += 80
            cv2.ellipse(page, (across, HEAD), (12, 9), -20, 0, 360, 0, -1)
            page[HEAD - 70 : HEAD, across + 9 : across + 12] = 0
            symbol = vocabulary.EncodedSymbol(rhythm, "F4", position="upper")
            symbol.image_coordinates = (float(across), float(HEAD))
            voice.append(symbol)
        voice.append(vocabulary.EncodedSymbol("barline"))
        across += 40
    first, last = (note.image_coordinates[0] for note in (voice[-6], voice[-2]))
    for beam in (0, 14):
        page[HEAD - 70 + beam : HEAD - 60 + beam, int(first) + 9 : int(last) + 12] = 0
    file = folder / "page.png"
    cv2.imwrite(str(file), page)
    return str(file), voice


def test_a_printed_five_over_its_beam_makes_a_quintuplet(tmp_path):
    picture, voice = _five_at_the_end(tmp_path)
    middle = sum(each.image_coordinates[0] for each in voice[-6:-1]) / 5
    five = Line("5", middle - 6, HEAD - 105, middle + 6, HEAD - 85)
    mended, said = _mended(picture, voice, lines=[[STAFF]], space=float(SPACE), figures=[five])
    assert said == ""
    assert [note.rhythm for note in _notes(mended)] == ["note_4"] * 11 + ["note_20"] * 5


def test_tuplets_stay_as_they_were_read_where_no_digit_was_looked_for(tmp_path):
    picture, voice = _five_at_the_end(tmp_path)
    mended, said = _mended(picture, voice, lines=[[STAFF]], space=float(SPACE))
    assert said == ""
    assert [note.rhythm for note in _notes(mended)][-5:] == ["note_24"] * 5
