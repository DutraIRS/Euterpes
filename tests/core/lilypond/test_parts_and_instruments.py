r"""Instrument names, ``\transposition``, and a part cut from the score's text."""

from euterpes.core.instruments import by_name
from euterpes.core.lilypond import parse
from euterpes.core.lilypond.editing import part_text, staff_extents, staff_text
from euterpes.core.playback import performance
from euterpes.core.timing import Timeline

TWO = r"""\header { title = "Duo" }
\score {
  <<
    \new Staff \with { instrumentName = "Flute" } { c''4( d'') e''2 }
    \addlyrics { la la la }
    \new Staff \with { instrumentName = "Cello" } { \clef bass c2 g, }
  >>
}
"""


def test_an_instrument_name_in_a_with_names_the_staff():
    staves = parse(TWO).score.staves
    assert [staff.instrument for staff in staves] == ["Flute", "Cello"]


def test_a_part_keeps_its_staff_as_written_and_drops_the_others():
    flute = part_text(TWO, 0, 2)
    assert flute is not None
    assert "c''4( d'')" in flute and "\\addlyrics { la la la }" in flute
    assert "Cello" not in flute and 'title = "Duo"' in flute
    cello = part_text(TWO, 1, 2)
    assert cello is not None and "Flute" not in cello and "addlyrics" not in cello
    assert [s.instrument for s in parse(cello).score.staves] == ["Cello"]


def test_music_outside_any_staff_is_one_staff_of_its_own():
    text = "<< \\relative c'' { a4 b } \\addlyrics { la la } \\new Staff { c'2 } >>"
    assert len(staff_extents(text)) == len(parse(text).score.staves) == 2
    first = part_text(text, 0, 2)
    assert first is not None and "\\new Staff" not in first and "addlyrics" in first


def test_a_part_is_none_when_the_staves_do_not_match():
    assert part_text(TWO, 0, 3) is None


def test_a_transposing_instruments_staff_plays_at_concert_pitch_in_its_written_key():
    clarinet = by_name("Clarinet in B flat")
    concert = parse(r"{ \key d \major d'4 }").score
    text = staff_text(clarinet.name, clarinet.clef, concert, clarinet.transposition)
    assert "\\transposition bes" in text and "\\key e \\major" in text
    staff = parse(text.replace("R4", "d'4")).score.staves[0]
    assert staff.sounding == -2
    played_score = parse(text.replace("R4", "d'4")).score
    played = performance(played_score, Timeline(played_score))
    assert [note.pitch for note in played] == [60]  # a written D sounds C
