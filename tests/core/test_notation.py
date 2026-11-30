"""The common marks, each end to end: written on the staff, read, drawn, heard and exchanged."""

from fractions import Fraction

from euterpes.core.engraving import Glyph, LayoutOptions, layout_score
from euterpes.core.exporters.musicxml import write_musicxml
from euterpes.core.importers import read_musicxml
from euterpes.core.lilypond import parse
from euterpes.core.lilypond.note_edits import toggle_mark
from euterpes.core.playback import performance
from euterpes.core.timing import Timeline


def _score(text: str):
    document = parse(text)
    assert not document.diagnostics, [d.message for d in document.diagnostics]
    return document.score


def _glyphs(text: str) -> list[str]:
    layout = layout_score(_score(text), LayoutOptions(width=110.0, title=False), None)
    return [i.name for s in layout.systems for i in s.items if isinstance(i, Glyph)]


def _heard(text: str) -> list[tuple[float, float, int]]:
    score = _score(text)
    return [(n.start, n.end, n.pitch) for n in performance(score, Timeline(score))]


def _again(text: str):
    """The score after a trip through MusicXML."""
    return read_musicxml(write_musicxml(_score(text)).encode("utf-8"))


def _marks(score) -> list[tuple[str, ...]]:
    return [e.articulations for e in score.staves[0].voices[0].events if e.notes]


def _toggled(text: str, event: int, mark: str) -> str:
    edit = toggle_mark(parse(text), event, mark)
    return edit.apply(text)


def test_a_breath_mark_shortens_its_note_and_takes_no_time():
    heard = _heard(r"{ c''4 \breathe d''4 e''2 }")
    assert heard[0][:2] == (0.0, 0.85)
    assert heard[1][0] == 1.0


def test_a_caesura_is_drawn_and_stops_the_music_for_a_beat():
    text = r"{ c''4 d''4\caesura e''2 }"
    assert "caesura" in _glyphs(text)
    heard = _heard(text)
    assert heard[1][:2] == (1.0, 2.0)  # its own length, then silence
    assert heard[2][0] == 3.0


def test_a_caesura_written_by_itself_belongs_to_the_note_before():
    score = _score(r"{ c''4 d''4 \caesura e''2 }")
    assert _marks(score) == [(), ("caesura",), ()]
    assert Timeline(score).seconds(Fraction(1, 2)) == 3.0


def test_the_staff_writes_a_caesura_and_takes_it_away():
    text = "{ c''4 d''4 e''2 }"
    marked = _toggled(text, 1, "caesura")
    assert marked == r"{ c''4 d''4\caesura e''2 }"
    assert _toggled(marked, 1, "caesura") == text


def test_breath_marks_and_caesuras_survive_musicxml():
    again = _again(r"{ c''4\breathe d''4\caesura e''2 }")
    assert _marks(again) == [("breathe",), ("caesura",), ()]
