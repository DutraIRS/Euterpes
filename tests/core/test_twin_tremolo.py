r"""``\repeat tremolo 8 { c16 e16 }`` is two notes drawn as one tremolo, and sounds in turn."""

from fractions import Fraction

from euterpes.core.engraving import LayoutOptions, Polygon, layout_score
from euterpes.core.lilypond import parse
from euterpes.core.playback import performance
from euterpes.core.timing import Timeline

TEXT = r"\relative c' { \repeat tremolo 8 { c16 e } d1 }"


def _score(text=TEXT):
    return parse(text).score


def test_the_two_notes_each_last_as_long_as_the_repeats_of_one():
    events = [e for e in _score().events() if e.notes]
    assert [(e.length, e.tremolo_pair, e.tremolo) for e in events[:2]] == [
        (Fraction(1, 2), 1, 16),
        (Fraction(1, 2), 2, 16),
    ]
    assert events[0].duration.log2 == 1, "drawn as a half note"
    assert events[2].tremolo_pair == 0


def test_the_notes_sound_in_turn_for_the_length_of_both():
    score = _score()
    played = [n for n in performance(score, Timeline(score)) if n.start < 3.9]
    pitches = [n.pitch for n in sorted(played, key=lambda n: n.start)]
    assert pitches[:4] == [60, 64, 60, 64]
    assert len(pitches) == 16


def test_a_tremolo_of_other_notes_is_still_written_out():
    events = [e for e in _score(r"\repeat tremolo 4 { c16 d e }").events() if e.notes]
    assert len(events) == 12 and not any(e.tremolo_pair for e in events)


def _polygons(text):
    layout = layout_score(_score(text), LayoutOptions(width=60))
    return [item for system in layout.systems for item in system.items if isinstance(item, Polygon)]


def test_the_strokes_are_drawn_between_the_stems():
    plain = _polygons(r"\relative c' { c2 e d1 }")
    assert len(_polygons(TEXT)) - len(plain) == 2, "two strokes, for sixteenth notes"
