"""A context Euterpes does not show, holding a variable, leaves the music around it whole."""

from euterpes.core.lilypond import parse

TEXT = r"""
chords = \chordmode { c2 g2:7 }
tune = { c'2 d'2 }
whole = \context Staff { << { \context ChordNames \chords } { \tune } >> }
\score { \whole \layout { } }
"""


def test_chord_names_held_in_a_variable_beside_the_notes():
    result = parse(TEXT)
    assert len(result.score.staves) == 1
    assert [note.pitch.midi for e in result.score.events() for note in e.notes] == [60, 62]
    assert not [d for d in result.diagnostics if d.severity.value == "error"]
