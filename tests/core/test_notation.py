"""The common marks, each end to end: written on the staff, read, drawn, heard and exchanged."""

from fractions import Fraction

import pytest

from euterpes.core.engraving import Glyph, LayoutOptions, Line, layout_score
from euterpes.core.engraving.spans import SLIDE_LINE
from euterpes.core.exporters.musicxml import write_musicxml
from euterpes.core.importers import read_musicxml
from euterpes.core.importers.writing import write_score as write_lilypond
from euterpes.core.lilypond import parse
from euterpes.core.lilypond.note_edits import (
    EditError,
    add_grace,
    make_triplet,
    set_bar_line,
    toggle_finger,
    toggle_mark,
    toggle_tremolo,
)
from euterpes.core.model import Barline
from euterpes.core.playback import LEGATO_SECONDS, LEGATO_SHARE, performance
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


@pytest.mark.parametrize(
    ("text", "event", "written"),
    [
        ("{ c''4 d''4 e''2 }", 0, r"{ \tuplet 3/2 { c''8 r8 r8 } d''4 e''2 }"),
        ("{ c''2 d''2 }", 1, r"{ c''2 \tuplet 3/2 { d''4 r4 r4 } }"),
        (r"{ c''4\f d'' e''2 }", 0, r"{ \tuplet 3/2 { c''8\f r8 r8 } d''4 e''2 }"),
    ],
)
def test_a_triplet_splits_a_note_and_the_bar_stays_full(text, event, written):
    changed = make_triplet(parse(text), event).apply(text)
    assert changed == written
    assert _score(changed).length == _score(text).length


def test_a_dotted_note_makes_no_triplet():
    with pytest.raises(EditError):
        make_triplet(parse("{ c''4. d''8 }"), 0)


@pytest.mark.parametrize("text", ["{ c''4 e''4 }", r"\relative c'' { c4 e g2 }"])
@pytest.mark.parametrize("kind", ["acciaccatura", "appoggiatura"])
def test_a_grace_note_goes_before_a_note_and_leaves_the_others(text, kind):
    changed = add_grace(parse(text), 1, kind).apply(text)
    before = [(e.length, e.notes[0].pitch.midi) for e in _score(text).events()]
    events = list(_score(changed).events())
    graces = [e for e in events if e.grace]
    assert f"\\{kind}" in changed and len(graces) == 1
    assert graces[0].notes[0].pitch.diatonic == events[2].notes[0].pitch.diatonic + 1
    assert [(e.length, e.notes[0].pitch.midi) for e in events if not e.grace] == before


def test_a_bar_line_ends_the_bar_of_the_note_changes_and_goes():
    text = "{ c''2 d''2 e''1 }"
    double = set_bar_line(parse(text), 0, "||").apply(text)
    assert double == "{ c''2 d''2 \\bar \"||\" e''1 }"
    assert _score(double).bars[0].barline is Barline.DOUBLE
    final = set_bar_line(parse(double), 1, "|.").apply(double)
    assert _score(final).bars[0].barline is Barline.FINAL
    assert set_bar_line(parse(final), 0, "|.").apply(final) == text


@pytest.mark.parametrize("music", [r"c''4^\markup \italic rit. d''", r"c''4_\markup D.C. d''"])
def test_a_markup_word_keeps_its_dots_without_braces(music):
    score = _score("{ " + music + " }")
    words = next(iter(score.events())).texts[0].text
    assert words.endswith(".")


def _fingers(score) -> list[list[int | None]]:
    return [[n.finger for n in e.notes] for e in score.staves[0].voices[0].events]


def test_fingerings_are_read_on_notes_and_in_chords():
    score = _score(r"{ c''4-1 d''-2\f <c'' e''-3 g''-5>4 <c'' e''>-1-3 }")
    assert _fingers(score) == [[1], [2], [None, 3, 5], [1, 3]]


def test_fingerings_are_drawn_above_their_notes():
    layout = layout_score(
        _score(r"{ <c''-1 e''-3>2 g''2 }"), LayoutOptions(width=110.0, title=False), None
    )
    glyphs = {i.name: i.y for s in layout.systems for i in s.items if isinstance(i, Glyph)}
    assert glyphs["fingering3"] < glyphs["fingering1"] < glyphs["noteheadHalf"]


@pytest.mark.parametrize(
    ("text", "event", "note", "written"),
    [
        (r"{ c''4\f d''4 }", 0, 0, r"{ c''4-2\f d''4 }"),
        (r"{ c''4:16 d''4 }", 0, 0, r"{ c''4:16-2 d''4 }"),
        (r"{ <c'' e''>4 d''4 }", 0, 1, r"{ <c'' e''-2>4 d''4 }"),
        (r"{ <c''! e''>4 d''4 }", 0, 0, r"{ <c''!-2 e''>4 d''4 }"),
    ],
)
def test_the_staff_writes_a_fingering_by_its_note(text, event, note, written):
    marked = toggle_finger(parse(text), event, 2, note).apply(text)
    assert marked == written
    changed = toggle_finger(parse(marked), event, "4", note).apply(marked)
    assert changed == written.replace("-2", "-4")
    assert toggle_finger(parse(changed), event, 4, note).apply(changed) == text


def test_fingerings_survive_musicxml_and_are_written_back():
    again = _again(r"{ c''4-1\upbow <c'' e''-3>4 g''2 }")
    assert _fingers(again) == [[1], [None, 3], [None]]
    assert _marks(again)[0] == ("upbow",)
    assert _fingers(_score(write_lilypond(again))) == _fingers(again)


def _lines(text: str) -> list[Line]:
    layout = layout_score(_score(text), LayoutOptions(width=110.0, title=False), None)
    return [i for s in layout.systems for i in s.items if isinstance(i, Line)]


def test_a_glissando_draws_a_line_up_to_the_next_note():
    plain = _lines(r"{ c''4 g''4 c''2 }")
    slid = _lines(r"{ c''4\glissando g''4 c''2 }")
    own = [line for line in slid if line.width == SLIDE_LINE and line.event_id == 0]
    assert not [line for line in plain if line.width == SLIDE_LINE and line.event_id == 0]
    assert len(own) == 1
    assert own[0].x2 > own[0].x1 and own[0].y2 < own[0].y1  # it climbs to the right


def test_notes_under_a_slur_sound_into_the_next_and_its_last_lets_go():
    """A slur is heard: its notes join, where plain notes stop at their written end."""
    plain = _heard(r"{ c'4 d' e' f' }")
    slurred = _heard(r"{ c'4( d' e') f' }")
    assert [end for _start, end, _pitch in plain] == [1.0, 2.0, 3.0, 4.0]
    overlap = min(1.0 * LEGATO_SHARE, LEGATO_SECONDS)
    assert [end for _start, end, _pitch in slurred] == [1.0 + overlap, 2.0 + overlap, 3.0, 4.0]
    assert _heard(r"{ c'4( c' d') }")[0][1] == 1.0, (
        "a note the next one repeats lets go on time, else its end would cut the new one off"
    )
    assert _heard(r"{ c'4-.( d') }")[0][1] == 0.5, "a staccato under a slur stays short"


def test_a_glissando_slides_through_the_semitones_between():
    heard = _heard(r"{ c''4\glissando e''4 }")
    assert [pitch for _start, _end, pitch in heard] == [72, 73, 74, 75, 76]
    assert heard[0][:2] == (0.0, 0.5)  # half the note before it moves
    assert heard[-1][:2] == (1.0, 2.0)
    down = _heard(r"{ e''4\glissando c''4 }")
    assert [pitch for _start, _end, pitch in down] == [76, 75, 74, 73, 72]


def test_a_glissando_at_the_end_has_nowhere_to_go():
    assert [pitch for *_times, pitch in _heard(r"{ c''4\glissando }")] == [72]


def test_the_staff_writes_a_glissando_and_it_survives_musicxml():
    text = "{ c''4 e''4 }"
    marked = _toggled(text, 0, "glissando")
    assert marked == r"{ c''4\glissando e''4 }"
    assert _toggled(marked, 0, "glissando") == text
    xml = write_musicxml(_score(marked))
    assert xml.count("<glissando") == 2  # a start and a stop
    assert _marks(_again(marked)) == [("glissando",), ()]


def _tremolos(score) -> list[int]:
    return [e.tremolo for e in score.staves[0].voices[0].events]


def test_a_tremolo_is_read_with_its_value_or_the_one_before_it():
    score = _score(r"{ c''4:32 d''4: <e'' g''>4:16\f f''4 }")
    assert _tremolos(score) == [32, 32, 16, 0]
    assert score.staves[0].voices[0].events[2].dynamic == "f"


@pytest.mark.parametrize(
    ("note", "glyph"),
    [("c''4:32", "tremolo3"), ("c''8:32", "tremolo2"), ("c''1:16", "tremolo2")],
)
def test_the_strokes_drawn_count_the_beams_the_note_already_has(note, glyph):
    assert glyph in _glyphs(f"{{ {note} }}")


def test_a_tremolo_repeats_the_note_in_its_value():
    heard = _heard(r"{ c''4:16 d''4 }")
    assert [pitch for _start, _end, pitch in heard] == [72, 72, 72, 72, 74]
    assert [start for start, _end, _pitch in heard] == [0.0, 0.25, 0.5, 0.75, 1.0]
    chord = _heard(r"{ <c'' e''>4:8 }")
    assert sorted(pitch for _start, _end, pitch in chord) == [72, 72, 76, 76]


def test_the_staff_writes_changes_and_removes_a_tremolo():
    text = r"{ c''4\f d''4 }"
    marked = toggle_tremolo(parse(text), 0, 32).apply(text)
    assert marked == r"{ c''4:32\f d''4 }"
    changed = toggle_tremolo(parse(marked), 0, "16").apply(marked)
    assert changed == r"{ c''4:16\f d''4 }"
    assert toggle_tremolo(parse(changed), 0, 16).apply(changed) == text


def test_a_rest_takes_no_tremolo():
    with pytest.raises(EditError):
        toggle_tremolo(parse("{ r4 c''4 }"), 0, 8)


def test_tremolos_survive_musicxml_and_are_written_back():
    again = _again(r"{ c''4:32 d''8:16 e''8 f''2 }")
    assert _tremolos(again) == [32, 16, 0, 0]
    assert ":32" in write_lilypond(again)
