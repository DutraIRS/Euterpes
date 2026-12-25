"""The program's own PDFs, drawn with a modern music font, are read back note for note."""

from collections import Counter

import pytest

pytest.importorskip("PySide6.QtWidgets")

from euterpes.adapters.pdf_glyphs import read_pages
from euterpes.core.importers import read_musicxml_book, write_book
from euterpes.core.lilypond.document import parse
from euterpes.core.reading import build
from euterpes.ui.exporting import export_pdf
from euterpes.ui.score_view import load_music_font


def _notes(score):
    return Counter(
        (event.onset, event.length, note.pitch.midi, note.finger)
        for event in score.events()
        for note in event.notes
    )


@pytest.mark.parametrize(
    "music",
    [
        pytest.param("<fis'' a''>4 q8 <e'' g''>4 <g'' b''>8 r4", id="heads a third apart"),
        pytest.param("c'8 d' e' f' g'16 a' g' f' e'4", id="beams"),
        pytest.param("c'4-1 e'-3 g'-5 e'-2", id="fingers"),
        pytest.param("\\tuplet 5/4 { c'16 d' e' f' g' } a'4 g'2", id="a tuplet"),
        pytest.param("\\clef \"treble_8\" c'4 e g c'", id="a clef an octave down"),
    ],
)
def test_what_is_printed_is_read_back(qt, tmp_path, music):
    score = parse(f'\\version "2.24.0"\n{{ {music} }}\n').score
    path = tmp_path / "own.pdf"
    export_pdf(path, score, load_music_font())
    data, unsolved = build.read_score(read_pages(path))
    back = parse(write_book(read_musicxml_book(data))).score
    assert not unsolved
    assert _notes(back) == _notes(score)
