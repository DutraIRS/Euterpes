"""rit., rall. and accel. bend the tempo of playing, and practice's clicks follow."""

from fractions import Fraction
from itertools import pairwise

import pytest

from euterpes.core.lilypond import parse
from euterpes.core.metronome import clicks
from euterpes.core.tempo_words import Bend, bends
from euterpes.core.timing import Timeline

SLOW = '\\markup \\italic "rit."'


def _score(music):
    return parse(f"{{ \\tempo 4 = 60 {music} }}").score


def _beats(score, count):
    """The seconds each of the first crotchets lasts."""
    line = Timeline(score)
    times = [line.seconds(Fraction(beat, 4)) for beat in range(count + 1)]
    return [after - before for before, after in pairwise(times)]


def test_a_rit_slows_gradually_to_the_end_of_the_piece():
    beats = _beats(_score(f"c'4 d' e'-{SLOW} f' | g' a' b' c'' |"), 8)
    assert beats[:2] == pytest.approx([1.0, 1.0])
    assert all(later > earlier for earlier, later in pairwise(beats[2:]))
    assert 1.3 < beats[-1] < 1.43  # it ends near 70 per cent of the speed


def test_a_tempo_brings_the_written_tempo_back():
    music = f"c'4-{SLOW} d' e' f' | g'-\\markup {{ a tempo }} a' b' c'' |"
    (bend,) = bends(_score(music))
    assert (bend.start, bend.end) == (0, 1)
    assert _beats(_score(music), 8)[4:] == pytest.approx([1.0] * 4)


def test_a_new_tempo_mark_and_a_double_bar_end_the_change():
    marked = _score(f"c'4-{SLOW} d' \\tempo 4 = 120 e' f' |")
    assert bends(marked)[0].end == Fraction(1, 2)
    assert _beats(marked, 4)[2:] == pytest.approx([0.5, 0.5])
    barred = _score(f"c'4-{SLOW} d' e' f' \\bar \"||\" g' a' b' c'' |")
    assert bends(barred)[0].end == 1


@pytest.mark.parametrize(
    ("words", "speed"),
    [
        ("rit.", Fraction(70, 100)),
        ("poco rall.", Fraction(85, 100)),
        ("molto ritardando", Fraction(55, 100)),
        ("accel.", Fraction(130, 100)),
        ("poco accelerando", Fraction(115, 100)),
        ("dolce", None),
        ("spirito", None),
        ("rite of spring", None),
    ],
)
def test_the_words_that_bend_the_tempo(words, speed):
    found = bends(_score(f"c'4-\\markup {{ {words} }} d' e' f' |"))
    assert [bend.speed for bend in found] == ([] if speed is None else [speed])


def test_a_word_standing_alone_as_a_tempo_mark_counts():
    assert bends(_score("c'4 d' \\tempo \"rit.\" e' f' |"))[0].start == Fraction(1, 2)


def test_the_metronome_follows_the_change():
    score = _score(f"c'4-{SLOW} d' e' f' |")
    times = [click.time for click in clicks(score, Timeline(score))]
    gaps = [after - before for before, after in pairwise(times)]
    assert gaps == sorted(gaps) and gaps[-1] > gaps[0]


def test_the_speed_steps_every_quaver():
    bend = Bend(Fraction(0), Fraction(3, 8), Fraction(1, 2))
    assert list(bend.steps()) == [0, Fraction(1, 8), Fraction(1, 4), Fraction(3, 8)]
    assert bend.stretch(Fraction(0)) == 1 and bend.stretch(Fraction(3, 8)) == 2
