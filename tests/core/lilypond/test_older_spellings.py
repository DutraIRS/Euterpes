"""Spellings real LilyPond files use that the reader once rejected."""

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
