"""Words round the music: the program's own manner, and LilyPond's where a file places its lines.

The numbers are LilyPond 2.26's, measured on pages it set, in staff spaces.
"""

from __future__ import annotations

from fractions import Fraction

import pytest

from euterpes.core.engraving import LayoutOptions, Spacing, layout_score, metrics
from euterpes.core.engraving.manner import HOUSE, LILYPOND, manner_of
from euterpes.core.engraving.primitives import BOLD_WIDTH, Anchor, Glyph, Text, TextStyle
from euterpes.core.lilypond import parse

PLACE = (
    r"\once \override Score.NonMusicalPaperColumn.line-break-system-details = "
    "#'((Y-offset . {}) (alignment-distances . ({})))"
)


def _lines(text: str, spacing: Spacing = Spacing.ENGRAVED):
    score = parse(text).score
    return layout_score(score, LayoutOptions(width=80.0, spacing=spacing), float).systems


def _words(line, text: str) -> Text:
    return next(item for item in line.items if isinstance(item, Text) and item.text == text)


def _under(line, text: str, staff: int = 0) -> float:
    """How far below a staff's top line words stand."""
    return _words(line, text).y - line.staff_tops[staff]


def _placed(music: str, after: str = "", distance: float = 14.0) -> str:
    place = PLACE.format(20, distance)
    return rf"\score {{ << \new Staff {{ {place} {music} }} {after} >> }}"


BASS = r"\new Staff { \clef bass c1 }"


def test_a_file_that_places_its_lines_is_set_in_lilyponds_manner():
    assert manner_of(parse("{ c'1 }").score) is HOUSE
    assert manner_of(parse(f"{{ {PLACE.format(20, 10)} c'1 }}").score) == LILYPOND


@pytest.mark.parametrize(
    ("text", "size"),
    [("word", 2.2), ("Allegro", 2.2), ("la", 2.47), ("Flute", 2.2), ("cresc.", 2.2)],
)
def test_its_words_have_lilyponds_sizes(text, size):
    music = r"""\tempo "Allegro" c''4^"word" d''\cresc e'' f''\!"""
    staff = rf'\new Staff \with {{ instrumentName = "Flute" }} {{ {PLACE.format(20, 10)} {music} }}'
    (line,) = _lines(rf'\score {{ << {staff} \addlyrics {{ "la" }} >> }}')
    assert _words(line, text).size == pytest.approx(size, abs=0.01)


def test_at_constant_speed_the_lines_and_their_words_are_the_programs():
    (placed,) = _lines(_placed("c''1^\"word\""), Spacing.CONSTANT_SPEED)
    (free,) = _lines(r"""\score { \new Staff { c''1^"word" } }""", Spacing.CONSTANT_SPEED)
    assert _words(placed, "word").size == _words(free, "word").size == HOUSE.words


def test_words_stand_half_a_space_off_the_staff():
    (line,) = _lines(_placed('c\'\'1^"over"_"under"'))
    assert _under(line, "over") == pytest.approx(-0.55, abs=0.05)
    cap = 2.2 * 0.72
    assert _under(line, "under") == pytest.approx(4.0 + 0.55 + cap, abs=0.15)


def test_a_frame_keeps_as_far_off_as_words_do():
    """LilyPond 2.26 sets these words 2.81 and 4.46 spaces from the middle of the staff."""
    (line,) = _lines(_placed(r"""c''1^\markup \box "Aaa" c''1_\markup \box "Bbb" """))
    assert _under(line, "Aaa") == pytest.approx(2.0 - 2.81, abs=0.05)
    assert _under(line, "Bbb") == pytest.approx(2.0 + 4.46, abs=0.05)


def test_words_clear_the_notes_past_the_staff_by_little():
    (line,) = _lines(_placed('g\'\'\'2^"over" g2_"Under"'))
    heads = [item.y for item in line.items if isinstance(item, Glyph) and "notehead" in item.name]
    over, under = _words(line, "over"), _words(line, "Under")
    assert 0.3 <= min(heads) - 0.5 - over.y <= 0.8
    assert 0.3 <= under.y - under.size * 0.72 - (max(heads) + 0.5) <= 1.0


class TestLyrics:
    """LilyPond's springs between a staff, its lyrics and the next staff."""

    @pytest.mark.parametrize("distance", [10.0, 12.0, 20.0])
    def test_they_keep_one_distance_from_their_staff(self, distance):
        (line,) = _lines(_placed("c''1", r'\addlyrics { "la" } ' + BASS, distance))
        assert _under(line, "la") == pytest.approx(7.5, abs=0.05)

    def test_they_are_set_as_the_file_asks(self):
        verses = r'\addlyrics { "la" } \addlyrics { "lo" } '
        layout = (
            r"\layout { \context { \Lyrics \override LyricText.font-size = #-5"
            r" \override LyricText.font-shape = #'italic"
            r" \override VerticalAxisGroup.nonstaff-relatedstaff-spacing.basic-distance = #6.5"
            r" \override VerticalAxisGroup.nonstaff-nonstaff-spacing.minimum-distance = #3.5 } }"
        )
        text = _placed("c''1", verses + BASS, 20).replace(">> }", f">> {layout} }}")
        (line,) = _lines(text)
        assert _under(line, "la") == pytest.approx(8.5, abs=0.05)
        assert _under(line, "lo") == pytest.approx(12.0, abs=0.05)
        assert _words(line, "la").style is TextStyle.ITALIC
        assert _words(line, "la").size == pytest.approx(2.2 * 2 ** (-5 / 6), abs=0.01)

    def test_a_near_staff_draws_them_up(self):
        verses = r'\addlyrics { "la" } \addlyrics { "lo" } '
        (line,) = _lines(_placed("c''1", verses + BASS, 11.5))
        assert _under(line, "la") == pytest.approx(7.15, abs=0.05)
        assert _under(line, "lo") == pytest.approx(9.95, abs=0.05)

    def test_low_letters_come_nearer_than_tall_ones(self):
        tall, low = (
            _lines(_placed("a1", rf'\addlyrics {{ "{text}" }} ' + BASS))[0] for text in ("la", "na")
        )
        assert _under(tall, "la") - _under(low, "na") == pytest.approx(0.6, abs=0.11)

    def test_a_low_note_pushes_them_down(self):
        (line,) = _lines(_placed("c'1", r'\addlyrics { "la" } ' + BASS))
        assert _under(line, "la") == pytest.approx(7.8, abs=0.1)


def test_a_bar_number_ends_where_its_staff_begins():
    first, then = PLACE.format(20, 10), PLACE.format(40, 10)
    second = _lines(rf"\score {{ \new Staff {{ {first} c''1 \break {then} c''1 }} }}")[1]
    number = _words(second, "2")
    assert (number.anchor, number.style) == (Anchor.RIGHT, TextStyle.REGULAR)
    assert number.x == pytest.approx(second.left)
    assert _under(second, "2") == pytest.approx(-1.05, abs=0.01)
    assert number.size == pytest.approx(1.75, abs=0.01)


@pytest.mark.parametrize(
    ("settings", "clef", "number", "left", "foot"),
    [  # measured on LilyPond's pages: the number's left, its foot over the staff
        ("self-alignment-X = #LEFT", "treble", 8, 0.0, 1.05),
        ("self-alignment-X = #CENTER", "treble", 8, -0.45, 1.05),
        ("self-alignment-X = #LEFT", "treble", 12, 0.0, 1.9),
        ("self-alignment-X = #LEFT", "bass", 123, 0.0, 1.05),
        ("self-alignment-X = #LEFT|padding = #0.3", "bass", 12, 0.0, 0.51),
        ("self-alignment-X = #LEFT|padding = #2.4", "treble", 12, 0.0, 2.45),
        ("padding = #2.4", "treble", 12, -1.75, 2.45),
    ],
)
def test_a_bar_number_stands_as_the_file_sets_it(settings, clef, number, left, foot):
    first, then = PLACE.format(20, 10), PLACE.format(40, 10)
    look = " ".join(rf"\override BarNumber.{setting}" for setting in settings.split("|"))
    bars = " ".join(["c'1"] * (number - 1))
    (*_others, line) = _lines(
        rf"\score {{ \new Staff {{ \clef {clef} {first} {bars} \break {then} c'1 }}"
        rf" \layout {{ \context {{ \Score {look} }} }} }}"
    )
    drawn = _words(line, str(number))
    starts = drawn.x - (1.75 * 0.5 * len(str(number)) if drawn.anchor is Anchor.RIGHT else 0)
    assert starts - line.left == pytest.approx(left, abs=0.1)
    assert -_under(line, str(number)) == pytest.approx(foot, abs=0.08)


class TestTempo:
    """A tempo mark over the time signature, its number in plain letters."""

    def test_the_word_is_bold_and_the_number_plain_in_brackets(self):
        (line,) = _lines(_placed(r"""\tempo "Allegro" 4 = 60 c''1"""))
        word, number = _words(line, "Allegro"), _words(line, "\u00a0= 60)")
        assert (word.style, number.style) == (TextStyle.BOLD, TextStyle.REGULAR)
        assert word.y == number.y
        assert number.x > word.x + 5

    def test_it_begins_at_the_time_signature(self):
        (line,) = _lines(_placed(r"""\tempo "Allegro" c''1"""))
        time = next(i for i in line.items if isinstance(i, Glyph) and "timeSig" in i.name)
        its_ink = time.x + metrics.box(time.name).left
        assert _words(line, "Allegro").x == pytest.approx(its_ink, abs=0.05)
        assert _under(line, "Allegro") == pytest.approx(-1.27, abs=0.03)  # its g hangs

    def test_it_begins_at_a_new_time_signature_within_a_line_too(self):
        (line,) = _lines(_placed(r"""c''1 \time 3/4 \tempo "Allegro" c''2."""))
        signs = [i for i in line.items if isinstance(i, Glyph) and "timeSig" in i.name]
        its_ink = min(sign.x + metrics.box(sign.name).left for sign in signs[1:])
        assert _words(line, "Allegro").x == pytest.approx(its_ink, abs=0.07)

    def test_a_number_alone_is_plain_too_and_has_no_brackets(self):
        (line,) = _lines(_placed(r"\tempo 4 = 60 c''1"))
        assert _words(line, "\u00a0= 60").style is TextStyle.REGULAR

    def test_a_number_the_file_hides_is_not_shown(self):
        hidden = r"""\set Score.tempoHideNote = ##t \tempo "Allegro" 4 = 60 c''1"""
        (line,) = _lines(_placed(hidden))
        assert _words(line, "Allegro")
        assert not any(isinstance(item, Text) and "60" in item.text for item in line.items)

    def test_the_program_keeps_word_and_number_together(self):
        (line,) = _lines(r"""\score { \new Staff { \tempo "Allegro" 4 = 60 c''1 } }""")
        assert _words(line, "Allegro ♩ = 60").style is TextStyle.BOLD


def test_words_are_measured_where_the_font_is_known():
    score = parse(_placed(r"""\tempo "Allegro" 4 = 60 c''1""")).score
    starts = []
    for wide in (0.4, 0.8):
        options = LayoutOptions(
            width=80.0, text_width=lambda text, size, w=wide: len(text) * size * w
        )
        (line,) = layout_score(score, options, None).systems
        starts.append(_words(line, "(").x - _words(line, "Allegro").x)
    assert starts[1] == pytest.approx(2 * starts[0])
    assert starts[0] == pytest.approx(len("Allegro ") * 2.2 * 0.4 * BOLD_WIDTH)  # bold is wider
    assert score.bars[0].start == Fraction(0)
