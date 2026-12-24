r"""Music between ``\cadenzaOn`` and ``\cadenzaOff`` has no bar lines of its own: one long bar."""

from fractions import Fraction

from euterpes.core.lilypond import parse

TEXT = (
    r"""\relative c' { \time 4/4 c1 | \cadenzaOn d4 e f g a b c d e f \cadenzaOff \bar "|" g1 }"""
)


def test_the_cadenza_is_one_bar_as_long_as_its_music():
    r"""LilyPond 2.26 counts no time in it, and so gives the bar after it the same number."""
    score = parse(TEXT).score
    assert [bar.length for bar in score.bars] == [1, Fraction(10, 4), 1]
    assert [bar.number for bar in score.bars] == [1, 2, 2]


def test_a_cadenza_that_starts_inside_a_bar_still_ends_where_it_is_turned_off():
    score = parse(
        r"""\relative c' { c2 \cadenzaOn d4 e f g a b c2 \cadenzaOff \bar "|" c1 }"""
    ).score
    assert score.bars[0].start == 0
    assert score.bars[0].end == Fraction(1, 2) + Fraction(6, 4) + Fraction(1, 2)
    assert len(score.bars) == 2


def test_without_a_bar_line_asked_for_the_cadenza_bar_lasts_a_bar_more():
    r"""LilyPond puts no bar line after ``\cadenzaOff`` until a whole bar has gone by.

    Beethoven's fifth in the library has the cadenza's fermatas, then ``s2`` of spacer: one bar.
    """
    score = parse(r"\relative c' { \time 2/4 c2 \cadenzaOn d4 e f \cadenzaOff s2 c2 d2 }").score
    half, cadenza = Fraction(1, 2), Fraction(3, 4) + Fraction(1, 2)  # d e f, then the spacer
    assert [bar.length for bar in score.bars] == [half, cadenza, half, half]


def test_no_bar_check_fails_for_the_end_of_a_cadenza():
    result = parse(TEXT)
    assert not [d for d in result.diagnostics if "Bar check" in d.message]


def test_a_cadenza_shorter_than_a_bar_ends_at_its_bar_line_and_a_whole_bar_follows():
    r"""As a mazurka's upbeat written ``\cadenzaOn fis4 \cadenzaOff \bar "|"``."""
    score = parse(
        r"""\relative c' { \time 3/4 \cadenzaOn fis4 \cadenzaOff \bar "|" g4 a b | c2. }"""
    )
    assert [bar.length for bar in score.score.bars] == [
        Fraction(1, 4),
        Fraction(3, 4),
        Fraction(3, 4),
    ]
    assert not [d for d in score.diagnostics if "Bar check" in d.message]
