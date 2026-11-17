"""The practice panel names the parts a player can choose."""

from euterpes.core.lilypond import parse
from euterpes.ui.practice_panel import staff_labels


def test_a_piano_staff_offers_hands_whatever_its_staves_are_called():
    text = r"""\new PianoStaff <<
      \new Staff = "OApartAG" { c''1 }
      \new Staff = "OApartBG" { \clef bass c1 }
    >>"""
    assert staff_labels(parse(text).score) == ["Right hand", "Left hand"]


def test_other_staves_keep_their_names_or_say_their_number_and_clef():
    text = r"""<<
      \new Staff = "Flute" { c''1 }
      \new Staff { \clef bass c1 }
    >>"""
    assert staff_labels(parse(text).score) == ["Flute", "Staff 2 (bass clef)"]
