"""Marks that stand on spacer rests, or are kept in a variable, are drawn like any other."""

from euterpes.core.engraving.layout import layout_score
from euterpes.core.engraving.options import LayoutOptions
from euterpes.core.engraving.primitives import Glyph, Text
from euterpes.core.lilypond import parse


def _drawn(text):
    layout = layout_score(parse(text).score, LayoutOptions(width=90))
    return [item for system in layout.systems for item in system.items]


def test_the_words_dynamics_and_pedal_of_a_spacer_are_drawn():
    drawn = _drawn(
        r"""<< { c''4 d'' e'' f'' } \\
          { s4_\markup\italic "con sordina" s4\p s4\sustainOn s4^"sopra" } >>"""
    )
    words = {item.text for item in drawn if isinstance(item, Text)}
    assert {"con sordina", "sopra"} <= words
    glyphs = {item.name for item in drawn if isinstance(item, Glyph)}
    assert {"dynamicPiano", "keyboardPedalPed"} <= glyphs


def test_words_kept_in_a_variable_are_written_at_the_note():
    text = r"""again = ^\markup { \bold "Tempo I." }
    soft = _\markup { \italic dolcissimo }
    { c''4\again d''\soft e''2 }"""
    events = list(parse(text).score.events())
    assert [(mark.text, mark.below) for event in events for mark in event.texts] == [
        ("Tempo I.", False),
        ("dolcissimo", True),
    ]
