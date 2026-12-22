"""What homr read is mended by the page before it is written, and kept whatever goes wrong."""

from __future__ import annotations

import io
from collections import defaultdict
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
