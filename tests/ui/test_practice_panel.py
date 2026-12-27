"""The practice panel names the parts a player can choose."""

from euterpes.core.lilypond import parse
from euterpes.ui.practice_panel import staff_labels


def test_a_piano_staff_offers_hands_whatever_its_staves_are_called():
    text = r"""\new PianoStaff <<
      \new Staff = "OApartAG" { c''1 }
      \new Staff = "OApartBG" { \clef bass c1 }
    >>"""
    assert staff_labels(parse(text).score) == ["Right hand", "Left hand"]


def test_two_instruments_that_share_a_brace_are_not_two_hands():
    """The violins of a symphony read "Right hand" and "Left hand"."""
    text = r"""<<
      \new GrandStaff <<
        \new Staff = "eight" \with { instrumentName = "Violino I" } { g'1 }
        \new Staff = "nine" \with { instrumentName = "Violino II" } { g1 }
      >>
      \new PianoStaff <<
        \new Staff = "ten" \with { instrumentName = "Pianoforte" } { c''1 }
        \new Staff = "eleven" { \clef bass c1 }
      >>
    >>"""
    assert staff_labels(parse(text).score) == [
        "Violino I",
        "Violino II",
        "Right hand",
        "Left hand",
    ]


def test_other_staves_keep_their_names_or_say_their_number_and_clef():
    text = r"""<<
      \new Staff = "Flute" { c''1 }
      \new Staff { \clef bass c1 }
    >>"""
    assert staff_labels(parse(text).score) == ["Flute", "Staff 2 (bass clef)"]


def test_a_staff_is_offered_under_its_instrument_not_its_number():
    """Twelve staves of a symphony read "Flute", "Horn in F", not "Staff 4 (bass clef)"."""
    text = r"""<<
      \new Staff \with { instrumentName = "Flute" } { c''1 }
      \new Staff \with { instrumentName = "Horn in F" } { c'1 }
      \new Staff \with { instrumentName = "Horn in F" } { c'1 }
      \new Staff { \clef bass c1 }
    >>"""
    assert staff_labels(parse(text).score) == [
        "Flute",
        "Horn in F 2",
        "Horn in F 3",
        "Staff 4 (bass clef)",
    ]
