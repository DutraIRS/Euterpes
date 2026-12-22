"""Spellings real LilyPond files use that the reader once rejected."""

from fractions import Fraction

from euterpes.core.lilypond import Severity, parse


def _errors(text: str):
    return [d for d in parse(text).diagnostics if d.severity is Severity.ERROR]


def _count(text: str) -> int:
    return sum(len(event.notes) for event in parse(text).score.events())


def test_a_repeat_may_name_its_kind_in_quotes():
    text = r'{ \repeat "volta" 2 { c4 d e f } }'
    assert not _errors(text)
    assert parse(text).score.bars  # the repeat is read as a repeat


def test_the_old_property_path_with_several_parts_is_skipped():
    text = r"""{ c4 \override TextSpanner #'bound-details #'left #'text = "poco rit. " d e f }"""
    assert not _errors(text) and _count(text) == 4


def test_a_negative_decimal_may_be_assigned_to_a_property():
    text = r"{ \once \override NoteColumn.force-hshift = -1.7 c4 d e f }"
    assert not _errors(text) and _count(text) == 4


def test_the_short_staccatissimo_after_a_direction():
    text = r"{ c4-| d^| e_| f-|-4 }"
    assert not _errors(text) and _count(text) == 4


def test_shape_takes_its_offsets_and_the_kind_of_curve():
    text = r"{ \shape #'((0 . 1.5) (0 . 1)) Slur c4( d) e f }"
    assert not _errors(text) and _count(text) == 4


def test_a_music_glyph_named_in_the_scheme_form_is_read_as_the_quoted_form_is():
    r"""``\musicglyph #"scripts.ufermata"`` (Mutopia's Bach) is a fermata, not left unshown."""
    for glyph in ('#"scripts.ufermata"', '"scripts.ufermata"'):
        result = parse(rf"{{ c'1 \mark \markup {{ \musicglyph {glyph} }} d'1 }}")
        first = next(e for v in result.score.staves[0].voices for e in v.events if e.notes)
        assert first.articulations == ("fermata",), glyph
        assert not result.diagnostics, glyph


def _tuplets_of(text: str):
    seen = {}
    for event in parse(text).score.events():
        for tuplet in event.tuplets:
            seen[tuplet.id] = tuplet
    return list(seen.values())


def test_the_old_transparent_tuplet_number_hides_the_figure_only():
    text = r"""{ \override TupletNumber #'transparent = ##t \times 2/3 { c8 d e } f4 g2 }"""
    (tuplet,) = _tuplets_of(text)
    assert not tuplet.number and tuplet.bracket


def test_the_old_visibility_properties_hide_the_figure_or_the_bracket():
    text = r"""{ \override TupletBracket #'number-visibility = ##f
      \override TupletBracket #'bracket-visibility = ##f \times 2/3 { c8 d e } f4 g2 }"""
    (tuplet,) = _tuplets_of(text)
    assert not tuplet.number and not tuplet.bracket


def test_transparent_set_back_to_false_shows_the_figure_again():
    text = r"""{ \override TupletNumber #'transparent = ##t
      \override TupletNumber #'transparent = ##f \times 2/3 { c8 d e } f4 g2 }"""
    (tuplet,) = _tuplets_of(text)
    assert tuplet.number


def test_the_octave_sign_before_ottava_is_read():
    text = "{ c''4 #(set-octavation 1) c'''4 #(set-octavation 0) c''2 }"
    document = parse(text)
    assert [event.ottava for event in document.score.events()] == [0, 1, 0]
    assert document.text == text


def test_a_time_signature_may_show_other_numbers_than_the_bars_have():
    text = "{ \\time 5/4 c'1 e'4 \\set Score.timeSignatureFraction = #'(4 . 4) c'1 e'4 g'1 g'4 }"
    score = parse(text).score
    shown = [(at.time.numerator, at.time.denominator, at.position) for at in score.times]
    assert shown == [(5, 4, 0), (4, 4, Fraction(5, 4))]
    assert [bar.length for bar in score.bars] == [Fraction(5, 4)] * 3
