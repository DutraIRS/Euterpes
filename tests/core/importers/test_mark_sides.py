r"""The marks of a note on the side its page prints them: ``^`` and ``_`` where LilyPond differs."""

import re
from dataclasses import replace
from fractions import Fraction

import pytest

from euterpes.core.exporters.musicxml import write_musicxml
from euterpes.core.importers import partwise, read_musicxml
from euterpes.core.importers.writing import write_score
from euterpes.core.lilypond import parse
from euterpes.core.model import Score

_MARKS = re.compile(r"[-^_](?:[.>!_^-]|\\[a-z]+)|\\(?:trill|turn|fermata|breathe)")


def _musicxml(*voices: tuple[partwise.Sounding, ...]) -> bytes:
    """One bar of quarter notes, as a page reader writes it."""
    lanes = {str(number): list(notes) for number, notes in enumerate(voices, start=1)}
    return partwise.to_musicxml([partwise.Part(bars=[partwise.Bar(lanes)])], {})


def _page(*voices: tuple[partwise.Sounding, ...]) -> Score:
    return read_musicxml(_musicxml(*voices))


def _note(name: str, marks: str = "", below: str | None = None, stem: int = 0) -> partwise.Sounding:
    (staff,) = parse(f"{{ {name}4 }}").score.staves
    pitch = staff.voices[0].events[0].notes[0].pitch
    return partwise.Sounding(
        length=Fraction(1, 4),
        pitches=(pitch,),
        marks=tuple(marks.split()),
        marks_below=None if below is None else tuple(below.split()),
        stem=stem,
    )


def _written(score: Score) -> list[str]:
    music = write_score(score)
    return _MARKS.findall(music[music.index(r"\score") :])


LOW, HIGH = "e'", "e''"
"""A note whose stem goes up, its dot under it, and one whose stem goes down, its dot over it."""


def test_a_mark_where_lilypond_has_it_is_written_plain():
    score = _page((_note(LOW, "staccato", "staccato"), _note(HIGH, "accent", "")))
    assert _written(score) == ["-.", "->"]


def test_a_mark_on_the_stems_side_says_so():
    score = _page((_note(LOW, "marcato", ""), _note(HIGH, "staccato tenuto", "staccato tenuto")))
    assert _written(score) == ["^^", "_.", "_-"]


def test_the_stem_the_page_prints_says_which_side_that_is():
    """A high note with its stem up has its dot under it by itself."""
    turned = _note(HIGH, "staccato", "staccato", stem=1), _note(HIGH, "staccato", "", stem=1)
    placed = [replace(note, at=5.0 + 9 * place) for place, note in enumerate(turned)]
    sheet = partwise.Sheet(148, 210, 2.0, (8, 10, 12, 12))
    part = partwise.Part(bars=[partwise.Bar({"1": placed}, width=50.0)])
    score = read_musicxml(partwise.to_musicxml([part], {}, sheet))
    assert _written(score) == ["-.", "^."]


def test_ornaments_and_fermatas_stand_over_a_note_unless_told():
    score = _page((_note(LOW, "trill fermata", ""), _note(LOW, "turn fermata", "turn fermata")))
    assert _written(score) == [r"\trill", r"\fermata", r"_\turn", r"_\fermata"]


def test_the_marks_of_two_voices_stand_away_from_each_other_unless_told():
    upper = _note(HIGH, "accent", ""), _note(HIGH, "accent", "accent")
    lower = _note(LOW, "accent", "accent"), _note(LOW, "accent", "")
    assert _written(_page(upper, lower)) == ["->", "_>", "->", "^>"]


def test_a_mark_whose_side_nobody_says_is_left_to_the_engraver():
    score = _page((_note(LOW, "staccato"), _note(HIGH, "breathe staccato", "")))
    assert _written(score) == ["-.", r"\breathe", "-."]
    assert not any(e.forced_above for e in score.events() if "breathe" not in e.articulations)


def test_a_sign_with_no_side_is_given_none():
    page = _musicxml((_note(HIGH, "breathe", ""),))
    assert b"breath-mark" in page
    assert b"placement" not in page


def test_two_marks_that_musicxml_has_no_names_for_keep_a_side_each():
    score = _page((_note(LOW, "prallprall thumb", "thumb"),))
    (event,) = (event for event in score.events() if event.notes)
    assert (event.forced_above, event.forced_below) == (("prallprall",), ("thumb",))


@pytest.mark.parametrize("mark", [".", ">", "-", "^", "!", "_"])
def test_a_mark_told_its_side_comes_back_from_musicxml_with_it(mark):
    text = rf"{{ e'4^{mark} e''4_{mark} }}"
    back = read_musicxml(write_musicxml(parse(text).score).encode("utf-8"))
    assert _written(back) == [f"^{mark}", f"_{mark}"]


def test_a_score_written_again_keeps_the_side_its_marks_were_told():
    text = r"{ e'4^. e''4_\trill e'4-. e''4_\fermata }"
    assert _written(parse(text).score) == ["^.", r"_\trill", "-.", r"_\fermata"]


def test_a_chord_told_its_marks_on_two_of_its_notes_keeps_the_sides_of_both():
    score = read_musicxml(
        b"""<score-partwise><part-list><score-part id="P1"><part-name/></score-part></part-list>
        <part id="P1"><measure number="1"><attributes><divisions>1</divisions></attributes>
        <note><pitch><step>E</step><octave>4</octave></pitch><duration>4</duration>
        <notations><articulations><accent placement="above"/></articulations></notations></note>
        <note><chord/><pitch><step>G</step><octave>4</octave></pitch><duration>4</duration>
        <notations><articulations><staccato placement="above"/></articulations></notations></note>
        </measure></part></score-partwise>"""
    )
    (event,) = (event for event in score.events() if event.notes)
    assert event.forced_above == ("accent", "staccato")


def test_a_breath_told_a_side_by_another_program_is_written_without_it():
    """LilyPond takes ``^`` before a mark of a note, and a breath is an event of its own."""
    page = _musicxml((_note(LOW, "breathe", ""), _note(LOW)))
    told = page.replace(b"<breath-mark />", b'<breath-mark placement="above" />')
    assert told != page
    assert _written(read_musicxml(told)) == [r"\breathe"]
