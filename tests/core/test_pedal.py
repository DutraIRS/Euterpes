r"""The sustain pedal: read from ``\sustainOn`` and ``\sustainOff``, played, drawn and edited."""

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
