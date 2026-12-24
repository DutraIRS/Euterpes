"""Grace notes with their accidentals and slurs, and the side ties take among several voices."""

import pytest

from euterpes.core.engraving import metrics
from euterpes.core.engraving.layout import layout_score
from euterpes.core.engraving.options import LayoutOptions
from euterpes.core.engraving.primitives import Curve, Glyph
from euterpes.core.importers import write_score
from euterpes.core.lilypond import parse


def _drawn(text):
    layout = layout_score(parse(text).score, LayoutOptions(width=90))
    return [item for system in layout.systems for item in system.items]


def _curves(text):
    return [item for item in _drawn(text) if isinstance(item, Curve)]


def test_a_grace_rest_is_laid_out_without_drawing_and_its_group_still_is():
    r"""``\appoggiatura r8`` is LilyPond's; it used to stop the whole score from being drawn."""
    for text, notes in (
        (r"{ c'4 \appoggiatura r8 d'4 }", 2),
        (r"{ c'4 \grace { d'16 r16 e'16 } d'4 }", 4),
    ):
        heads = [g for g in _drawn(text) if isinstance(g, Glyph) and g.name == "noteheadBlack"]
        assert len(heads) == notes, text


def test_an_appoggiatura_and_an_acciaccatura_are_slurred_to_their_note():
    for command in ("appoggiatura", "acciaccatura"):
        assert len(_curves(rf"{{ \{command} d''16 c''4 }}")) == 1
    assert not _curves(r"{ \grace d''16 c''4 }")
    assert len(_curves(r"{ \appoggiatura d''16( c''4) }")) == 1  # the one written, not two


def test_the_grace_commands_come_back_from_the_writer():
    text = r"{ \grace d''16 c''4 \appoggiatura d''16 c''4 \acciaccatura d''16 c''4 }"
    score = parse(text).score
    back = parse(write_score(score)).score
    assert [(e.grace_slash, e.grace_slur) for e in back.events() if e.grace] == [
        (False, False),
        (False, True),
        (True, True),
    ]


def test_a_grace_note_prints_its_accidental():
    plain = [i for i in _drawn(r"{ \grace d''16 c''4 }") if isinstance(i, Glyph)]
    sharp = [i for i in _drawn(r"{ \grace dis''16 c''4 }") if isinstance(i, Glyph)]
    names = [glyph.name for glyph in sharp]
    assert "accidentalSharp" in names and len(sharp) == len(plain) + 1


def test_among_two_voices_each_ties_on_its_own_side():
    upper, lower = _curves(r"<< { e''2~ e''2 } \\ { g'2~ g'2 } >>")
    for curve in (upper, lower):
        assert curve.start[1] == curve.end[1]
    upper, lower = sorted((upper, lower), key=lambda curve: curve.start[1])
    assert upper.control1[1] < upper.start[1]  # up, away from the lower voice
    assert lower.control1[1] > lower.start[1]


def test_one_note_with_two_accidentals_in_a_chord_has_its_heads_side_by_side():
    score = parse(r"{ \time 4/4 <c'' cis''>4 <c'' e''> r2 }").score
    system = layout_score(score, LayoutOptions(width=80.0)).systems[0]
    heads = [i.x for i in system.items if isinstance(i, Glyph) and i.name == "noteheadBlack"]
    first, second, third, fourth = sorted(heads)
    assert second - first == pytest.approx(metrics.box("noteheadBlack").width, abs=0.2)
    assert third == fourth
