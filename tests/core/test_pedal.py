r"""The sustain pedal: read from ``\sustainOn`` and ``\sustainOff``, played, drawn and edited."""

from fractions import Fraction

from euterpes.core import playback
from euterpes.core.engraving import metrics
from euterpes.core.lilypond import parse
from euterpes.core.lilypond.note_edits import set_pedal
from euterpes.core.playback import performance
from euterpes.core.timing import Timeline

PEDALLED = r"\relative c' { c4\sustainOn d e\sustainOff\sustainOn f\sustainOff g1 }"


def _ends(text):
    score = parse(text).score
    return [(n.pitch, n.end) for n in performance(score, Timeline(score))]


def test_pedal_marks_are_read_in_order():
    events = list(parse(PEDALLED).score.events())
    assert [e.pedal for e in events] == [("down",), (), ("up", "down"), ("up",), ()]


def test_a_pedalled_note_sounds_until_the_pedal_lifts():
    # A crotchet is a second at the default tempo.
    assert _ends(PEDALLED) == [(60, 2.0), (62, 2.0), (64, 3.0), (65, 4.0), (67, 8.0)]


def test_a_piano_s_pedal_holds_both_hands():
    text = (
        r"\new PianoStaff << \new Staff { c''4 d''4 e''4 f''4 }"
        r" \new Staff { \clef bass c1\sustainOn } >>"
    )
    assert {end for _pitch, end in _ends(text)} == {4.0}


def test_a_pedal_never_lifted_holds_to_the_end():
    assert _ends(r"{ c'4\sustainOn d'4 e'2 }") == [(60, 4.0), (62, 4.0), (64, 4.0)]


def test_ped_and_the_star_are_drawn():
    from euterpes.core.engraving import Glyph, LayoutOptions, layout_score

    layout = layout_score(parse(PEDALLED).score, LayoutOptions(width=120, title=False))
    names = {
        item.name for system in layout.systems for item in system.items if isinstance(item, Glyph)
    }
    assert {"keyboardPedalPed", "keyboardPedalUp"} <= names
    assert metrics.box("keyboardPedalPed").width > 3


def _sung(text):
    """The pedal signs' baselines, the lyrics' baselines and the next staff's top, in one line."""
    from euterpes.core.engraving import Glyph, LayoutOptions, Text, layout_score

    (system,) = layout_score(parse(text).score, LayoutOptions(width=120, title=False)).systems
    pedals = [i.y for i in system.items if isinstance(i, Glyph) and i.name.startswith("keyboard")]
    words = [i.y for i in system.items if isinstance(i, Text) and i.text in ("la", "lo")]
    return pedals, words, system.staff_tops


SUNG = (
    r"<< \new Staff \new Voice = v { c'4\sustainOn d' e'\sustainOff f' }"
    r" \new Lyrics \lyricsto v { la la la la } \new Staff { c'1 } >>"
)


def test_lyrics_stand_under_the_pedal_signs_and_push_the_next_staff_down():
    """As in LilyPond: the pedal line between the staff and its lyrics, never among them."""
    pedals, words, tops = _sung(SUNG)
    plain_pedals, plain_words, plain_tops = _sung(
        SUNG.replace(r"\sustainOn", "").replace(r"\sustainOff", "")
    )
    assert pedals and not plain_pedals
    assert min(words) > max(pedals) + 1.5  # the syllables' tops clear the signs' feet
    assert min(words) - min(plain_words) > 3.0
    assert max(words) + 1.5 < tops[1]  # the lowered lyrics keep clear of the next staff
    assert tops[1] - plain_tops[1] > 3.0


def _pedal(text, index, kind):
    document = parse(text)
    event = list(document.score.events())[index]
    return set_pedal(document, event.id, kind).apply(text)


def test_the_pedal_is_put_down_changed_lifted_and_taken_away():
    text = r"{ c'4 d'4 }"
    down = _pedal(text, 0, "down")
    assert down == r"{ c'4\sustainOn d'4 }"
    assert _pedal(down, 0, "down") == text
    assert _pedal(down, 0, "change") == r"{ c'4\sustainOff\sustainOn d'4 }"
    assert _pedal(text, 1, "up") == r"{ c'4 d'4\sustainOff }"


SOSTENUTO = r"\relative c' { c4\sostenutoOn d e\sostenutoOff f g1 }"


def test_the_sostenuto_and_una_corda_marks_are_read():
    events = list(
        parse(r"{ c'4\sostenutoOn d'\sostenutoOff e'\unaCorda f'\treCorde }").score.events()
    )
    assert [e.pedal for e in events] == [
        ("sostenuto down",),
        ("sostenuto up",),
        ("una corda",),
        ("tre corde",),
    ]


def test_the_sostenuto_pedal_holds_only_the_notes_sounding_when_it_goes_down():
    # The pedal goes down with d and lifts at f: c is already over, d is held, e is not extended.
    ends = _ends(r"\relative c' { c4 d\sostenutoOn e f\sostenutoOff g }")
    assert ends[:3] == [(60, 1.0), (62, 3.0), (64, 3.0)]


def test_a_note_struck_under_una_corda_is_softer():
    score = parse(r"{ c'4 d'4\unaCorda e'4\treCorde f'4 }").score
    velocities = [n.velocity for n in performance(score, Timeline(score))]
    assert velocities[1] < velocities[0]  # d is struck with the pedal down
    assert velocities[2] == velocities[3] == velocities[0]  # e lifts it


def test_the_pedals_are_drawn_and_do_not_disturb_each_other_when_edited():
    from euterpes.core.engraving import LayoutOptions, Text, layout_score

    text = r"{ c'4\unaCorda d'4 }"
    layout = layout_score(parse(text).score, LayoutOptions(width=120, title=False))
    words = {i.text for s in layout.systems for i in s.items if isinstance(i, Text)}
    assert "una corda" in words
    sustained = _pedal(text, 0, "down")
    assert sustained == r"{ c'4\unaCorda\sustainOn d'4 }"
    assert _pedal(sustained, 0, "sostenuto down") == r"{ c'4\unaCorda\sustainOn\sostenutoOn d'4 }"
    assert _pedal(sustained, 0, "una corda") == r"{ c'4\sustainOn d'4 }"


def test_the_pedals_come_back_from_musicxml_and_text():
    from euterpes.core.exporters import write_musicxml
    from euterpes.core.importers import read_musicxml, write_score

    text = r"{ c'4\sostenutoOn d'\sostenutoOff e'\unaCorda\sustainOn f'\treCorde\sustainOff }"
    original = parse(text).score
    through = read_musicxml(write_musicxml(original).encode("utf-8"))
    back = parse(write_score(through)).score
    pedals = [e.pedal for e in original.events()]
    assert [e.pedal for e in through.events()] == pedals
    assert [e.pedal for e in back.events()] == pedals


def test_the_searched_pedals_answer_as_a_look_at_every_stretch_would():
    # Two braced staves share their pedals, so stretches may overlap or sit one in another.
    quarters = ((0, 3), (1, 9), (2, 4), (5, 6), (12, 14))
    spans = [(Fraction(a, 4), Fraction(b, 4)) for a, b in quarters]
    pedals = playback._Pedals(spans, spans, spans)
    times = [Fraction(n, 8) for n in range(32)]
    for onset in times:
        softer = any(down <= onset < up for down, up in spans)
        assert playback._softened(onset, 80, pedals) == (60 if softer else 80), onset
        for end in (time for time in times if time > onset):
            sustained = [up for down, up in spans if down < end < up]
            caught = [up for down, up in spans if onset <= down < end < up]
            for held, expected in (
                (playback._Pedals(sustain=spans), sustained),
                (playback._Pedals(sostenuto=spans), caught),
            ):
                assert playback._held_until(onset, end, held) == max([end, *expected]), (onset, end)
