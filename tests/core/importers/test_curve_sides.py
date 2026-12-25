"""Slurs and ties on the side of their notes where a page has them."""

import re
from xml.etree import ElementTree

import pytest

from euterpes.core.exporters import write_musicxml
from euterpes.core.importers import read_musicxml, write_score
from euterpes.core.lilypond import parse

_CURVES = re.compile(
    r"\\(?:slashedGrace|acciaccatura|appoggiatura|grace)|(?<!<)<[^<>]+>(?!>)|[\^_]?(?:\\?[()]|~)"
)


def _written(source: str) -> str:
    """The slurs, the ties and the graces of a file that has been MusicXML on its way."""
    text = write_score(read_musicxml(write_musicxml(parse(source).score).encode()))
    assert not [each for each in parse(text).diagnostics if each.severity.name != "INFO"]
    text = text[text.index("\\new Staff") :].replace("'", "")
    return " ".join(_CURVES.findall(text))


@pytest.mark.parametrize(
    ("source", "written"),
    [
        ("{ c'4( d') c''( d'') }", "( ) ( )"),  # on the side of the heads
        ("{ c'4_( d') c''^( d'') }", "( ) ( )"),
        ("{ c'4^( d') c''_( d'') }", "^( ) _( )"),
        ("{ c'4^( d'' d') e' }", "( )"),  # one stem goes down: it is over them all
        ("{ c'4_( d'' d') e' }", "_( )"),
        ("{ c'4_( r d') e' }", "( )"),
        (r"{ c'4^\( d' e' f'\) }", "^( )"),  # MusicXML has one kind of slur
        (r"{ c'4^( d'_\( e'\) f') }", r"^( \( \) )"),
        (r"{ c'4( d'^\( e'\) f') }", r"( ^\( \) )"),
    ],
)
def test_a_slur_is_told_its_side_where_it_is_not_its_own(source, written):
    assert _written(source) == written


def test_the_slurs_of_two_voices_are_on_their_own_sides():
    voices = r"{{ << {{ c''4{}( d'') }} \\ {{ c'4{}( d') }} >> }}"
    assert _written(voices.format("^", "_")) == "( ) ( )"
    assert _written(voices.format("_", "^")) == "_( ) ^( )"


def test_the_slur_of_a_grace_note_is_written_out_where_it_is_over_it():
    r"""It is under it by itself, and ``\acciaccatura`` takes no side."""
    graces = r"{ \slurUp \acciaccatura d''8 c''2 \slurDown \acciaccatura d''8 c''2 }"
    assert _written(graces) == r"\slashedGrace ^( ) \acciaccatura"
    graces = r"{ \slurUp \appoggiatura d''8 c''2 }"
    assert _written(graces) == r"\grace ^( )"


@pytest.mark.parametrize(
    ("source", "written"),
    [
        ("{ c'2_~ c' c''^~ c'' }", "~ ~"),  # across from the stems
        ("{ c'2^~ c' c''_~ c'' }", "^~ _~"),
        ("{ c'1^~ c' c''_~ c'' }", "^~ _~"),  # without stems, by its half of the staff
        ("{ <c' f'>1~ <c' f'> }", "<c f> ~ <c f>"),
        ("{ <c'^~ f'^~>1 <c' f'> }", "<c^~ f~> <c f>"),
        ("{ <c'^~ f' a'_~>1 <c' f' a'> }", "<c^~ f a_~> <c f a>"),
        ("{ <f' c'>1^~ <c' f'> }", "<f~ c^~> <c f>"),  # however they are written
    ],
)
def test_a_tie_is_told_its_side_where_it_is_not_its_own(source, written):
    assert _written(source) == written


def test_the_stem_a_whole_note_would_have_says_nothing_of_its_tie():
    """LilyPond has it bow by the half of the staff the note stands in, ``\\stemUp`` or not."""
    source = parse(r"{ \stemUp c''1^~ c'' }").score
    assert "^" not in write_score(source)
    source = parse(r"{ \stemUp c''1_~ c'' }").score
    assert "_~" in write_score(source)


def test_the_ties_of_two_voices_are_on_their_own_sides():
    voices = r"{{ << {{ c''2{}~ c'' }} \\ {{ c'2{}~ c' }} >> }}"
    assert _written(voices.format("^", "_")) == "~ ~"
    assert _written(voices.format("_", "^")) == "_~ ^~"


def _xml(first: str, second: str, more: str = "") -> bytes:
    """Two notes of one pitch, or a chord and another, with what their notations say."""
    note = """<note>{chord}<pitch><step>{step}</step><octave>4</octave></pitch>
    <duration>1</duration>{ties}<type>quarter</type><notations>{marks}</notations></note>"""
    start, stop = '<tie type="start"/>', '<tie type="stop"/>'
    music = note.format(chord="", step="C", ties=start, marks=first)
    if more:
        music += note.format(chord="<chord/>", step="E", ties="", marks=more)
    music += note.format(chord="", step="C", ties=stop, marks=second)
    return (
        f'<score-partwise><part-list/><part id="P1"><measure number="1">{music}</measure></part>'
        "</score-partwise>"
    ).encode()


@pytest.mark.parametrize(
    ("said", "side"),
    [
        ('placement="above"', 1),
        ('orientation="under"', -1),  # as other programs say it
        ("", 0),
        ('placement="aside"', 0),
    ],
)
def test_a_file_may_say_a_curves_side_either_way(said, side):
    ends = f'<tied type="start" {said}/><slur type="start" {said}/>'
    first, _second = read_musicxml(_xml(ends, '<tied type="stop"/><slur type="stop"/>')).events()
    assert first.slur_side == side
    assert first.notes[0].tie_up == {1: True, -1: False, 0: None}[side]


def test_the_end_of_a_curve_says_nothing_of_the_next():
    stop = '<slur type="stop" placement="above"/><slur type="start" placement="below"/>'
    first, second = read_musicxml(_xml('<slur type="start"/>', stop)).events()
    assert (first.slur_side, second.slur_side) == (0, -1)


def test_a_slur_told_at_another_note_of_its_chord_keeps_its_side():
    slur = '<slur type="start" placement="above"/>'
    first, _second = read_musicxml(_xml("", '<slur type="stop"/>', slur)).events()
    assert (first.slur_starts, first.slur_side) == (1, 1)


def test_two_slurs_from_a_note_on_two_sides_leave_theirs_to_the_engraver():
    slur = '<slur type="start" number="{}" placement="{}"/>'
    both = slur.format(1, "above") + slur.format(2, "below")
    ends = '<slur type="stop" number="1"/><slur type="stop" number="2"/>'
    assert read_musicxml(_xml(both, ends)).events().__next__().slur_side == 0


def test_the_sides_are_written_for_other_programs():
    source = r"{ c'4^( d'_\( e') f'\) \slurUp \acciaccatura d'8 c'2_~ c' }"
    root = ElementTree.fromstring(write_musicxml(parse(source).score))
    said = [
        (curve.tag, curve.get("type"), curve.get("placement"))
        for curve in root.iter()
        if curve.tag in ("slur", "tied")
    ]
    assert said == [
        ("slur", "start", "above"),
        ("slur", "start", "below"),
        ("slur", "stop", None),
        ("slur", "stop", None),
        ("slur", "start", "above"),
        ("tied", "start", "below"),
        ("slur", "stop", None),
        ("tied", "stop", None),
    ]
