"""The exercises: random rhythms and melodies, in three clefs, and a dictation marked six ways."""

from fractions import Fraction
from itertools import pairwise

import pytest

from euterpes.core.exercises import (
    DIMENSIONS,
    LEVELS,
    POINTS_OF,
    Meter,
    mark,
    melody,
    meters,
    rhythm,
)
from euterpes.core.exercises.dictation import RANGES, rests
from euterpes.core.lilypond import parse
from euterpes.core.model import Clef, EventKind
from euterpes.core.pitch import Key

SEEDS = range(40)
FULL = [POINTS_OF[name] for name in DIMENSIONS]


def events(text):
    score = parse(text).score
    return [event for voice in score.staves[0].voices for event in voice.events]


# Rhythms ---------------------------------------------------------------------------------


@pytest.mark.parametrize("level", LEVELS)
def test_every_bar_of_a_rhythm_adds_up_to_its_time_signature(level):
    for seed in SEEDS:
        made = rhythm(level, bars=4, seed=seed)
        assert len(made.bars) == 4
        for bar in made.bars:
            assert sum(value.length for value in bar) == made.meter.length


@pytest.mark.parametrize("level", LEVELS)
def test_a_rhythm_reads_back_as_a_score_of_whole_bars(level):
    for seed in SEEDS:
        made = rhythm(level, bars=3, seed=seed)
        document = parse(made.text())
        score = document.score
        assert [bar.length for bar in score.bars] == [made.meter.length] * 3
        assert score.times[0].time.numerator == made.meter.beats
        assert score.times[0].time.denominator == made.meter.unit
        notes = [event for event in events(made.text()) if event.kind is EventKind.NOTE]
        assert len(notes) == made.notes
        assert {event.notes[0].pitch.midi for event in notes} == {71}  # B4


def test_the_time_signatures_grow_with_the_level():
    for level in (1, 2, 3):
        assert [str(meter) for meter in meters(level)] == ["2/4", "3/4", "4/4"]
    assert "6/8" in [str(meter) for meter in meters(4)]
    assert "5/4" in [str(meter) for meter in meters(5)]
    seen = {str(rhythm(6, seed=seed).meter) for seed in range(300)}
    assert seen == {"2/4", "3/4", "4/4", "6/8", "5/4", "9/8", "12/8"}


def test_each_level_brings_its_own_values():
    def lengths(level):
        return {
            (v.length, v.rest) for s in SEEDS for bar in rhythm(level, seed=s).bars for v in bar
        }

    assert not any(rest for _length, rest in lengths(1))  # quarter and half notes only
    assert min(length for length, _rest in lengths(1)) == Fraction(1, 4)
    assert any(rest for _length, rest in lengths(2))
    assert (Fraction(1, 8), False) in lengths(3)
    assert (Fraction(3, 8), False) in lengths(4)
    ties = [v.tie for s in SEEDS for bar in rhythm(6, bars=8, seed=s).bars for v in bar]
    assert any(ties)
    assert not any(v.tie for s in SEEDS for bar in rhythm(5, bars=8, seed=s).bars for v in bar)


def test_the_same_seed_makes_the_same_rhythm_and_another_seed_another():
    assert rhythm(2, seed=7) == rhythm(2, seed=7)
    assert len({rhythm(2, seed=seed).text() for seed in range(10)}) > 5


def test_level_two_has_no_quavers_and_level_five_has_semiquavers():
    lengths_two = {v.length for s in SEEDS for bar in rhythm(2, seed=s).bars for v in bar}
    assert min(lengths_two) == Fraction(1, 4)
    lengths_five = {v.length for s in SEEDS for bar in rhythm(5, seed=s).bars for v in bar}
    assert Fraction(1, 16) in lengths_five


def test_a_rhythm_begins_with_a_note_and_no_bar_is_silent():
    for level in LEVELS:
        for seed in SEEDS:
            made = rhythm(level, seed=seed)
            assert not made.bars[0][0].rest
            assert all(any(not value.rest for value in bar) for bar in made.bars)


@pytest.mark.parametrize("level", LEVELS)
def test_a_rhythm_is_a_phrase_that_says_its_bar_again_and_closes_on_a_held_note(level):
    from euterpes.core.exercises.phrase import FINAL_BEATS, plan
    from euterpes.core.exercises.rhythm import writable

    assert plan(8) == "AaBHAaBZ" and plan(1) == "Z" and plan(20) == plan(8)
    for seed in SEEDS:
        made = rhythm(level, bars=8, seed=seed)
        lengths = [[value.length for value in bar] for bar in made.bars]
        assert lengths[4] == lengths[0] or made.bars[3][-1].rest  # A again
        assert lengths[6] == lengths[2] or made.bars[5][-1].rest  # B again
        held = min(FINAL_BEATS.get(made.meter.pulses, 2), made.meter.pulses)
        if not writable(made.meter.beat * held):
            held -= 1  # 9/8 closes on two beats: nine eighths are no single note
        assert made.bars[-1][-1].length == made.meter.beat * held
        assert not made.bars[-1][-1].rest
        assert len(set(map(tuple, lengths))) >= 2  # not one bar over and over


def test_a_melody_brings_a_bar_back_with_its_notes_and_half_closes_on_the_dominant():
    from euterpes.core.lilypond.words import tonic_of

    brought_back = 0
    for seed in SEEDS:
        made = melody(1, bars=8, seed=seed)
        tonic = tonic_of(made.key)
        first = [v.pitch.diatonic for v in made.bars[0] if v.pitch]
        again = [v.pitch.diatonic for v in made.bars[4] if v.pitch]
        moves = {b - a for a, b in zip(first, again, strict=True)}
        brought_back += len(moves) == 1 and abs(moves.pop()) <= 2  # the same, or a sequence
        half = next(v for v in reversed(made.bars[3]) if v.pitch)
        assert (half.pitch.diatonic - tonic.diatonic) % 7 == 4  # the dominant
    # where the range or a leap forbids it, the bar is new
    assert brought_back >= len(SEEDS) * 3 // 4


def test_six_eight_is_written_in_dotted_beats():
    made = rhythm(4, bars=2, seed=1, meter=Meter(6, 8), tempo=50)
    assert "\\time 6/8" in made.text()
    assert "\\tempo 4. = 50" in made.text()
    for bar in made.bars:
        if len(bar) == 1:
            continue  # the close's held note fills its bar
        # no value crosses the middle of the bar
        at, edges = Fraction(0), set()
        for value in bar:
            edges.add(at)
            at += value.length
        assert Fraction(3, 8) in edges


# Melodies --------------------------------------------------------------------------------


@pytest.mark.parametrize("clef", sorted(RANGES))
@pytest.mark.parametrize("level", LEVELS)
def test_a_melody_adds_up_stays_in_its_clef_s_range_and_ends_on_its_tonic(level, clef):
    low, high = RANGES[clef]
    for seed in SEEDS:
        made = melody(level, bars=4, seed=seed, clef=clef)
        for bar in made.bars:
            assert sum(value.length for value in bar) == made.meter.length
        pitches = [value.pitch for bar in made.bars for value in bar if value.pitch]
        assert all(low <= pitch.diatonic <= high for pitch in pitches)
        last = pitches[-1]
        assert not made.bars[-1][-1].rest
        tonic_step = parse(made.text()).score.staves[0].keys[0].key
        assert tonic_step == made.key
        assert (last.step, last.alter) == _tonic(made.key)
        assert abs(pitches[-1].diatonic - pitches[-2].diatonic) <= 1  # home by step
        assert made.bars[-1][-1].articulation == made.bars[-1][-1].dynamic == ""


def _tonic(key):
    from euterpes.core.lilypond.words import tonic_of

    tonic = tonic_of(key)
    return tonic.step, tonic.alter


@pytest.mark.parametrize("clef", sorted(RANGES))
def test_a_melody_is_written_and_sheeted_in_its_clef(clef):
    made = melody(2, bars=2, seed=4, clef=clef)
    score = parse(made.text()).score
    assert f"\\clef {clef}" in made.text()
    assert score.staves[0].clefs[0].clef is Clef(clef)
    sheet = parse(made.answer_sheet()).score
    assert sheet.staves[0].clefs[0].clef is Clef(clef)
    heard = [e.notes[0].pitch for e in events(made.text()) if e.kind is EventKind.NOTE]
    assert heard == [value.pitch for bar in made.bars for value in bar if value.pitch]


def test_a_melody_reads_back_with_its_key_and_its_notes():
    made = melody(3, bars=4, seed=3, key=Key(-2))
    score = parse(made.text()).score
    assert score.staves[0].keys[0].key.fifths == -2
    heard = [e.notes[0].pitch for e in events(made.text()) if e.kind is EventKind.NOTE]
    assert heard == [value.pitch for bar in made.bars for value in bar if value.pitch]


@pytest.mark.parametrize("clef", sorted(RANGES))
@pytest.mark.parametrize("level", LEVELS)
def test_a_melody_of_one_bar_is_made_at_every_level_in_every_time_and_clef(level, clef):
    low, high = RANGES[clef]
    for meter in meters(level):
        for seed in range(12):
            made = melody(level, bars=1, seed=seed, meter=meter, clef=clef)
            pitches = [value.pitch for bar in made.bars for value in bar if value.pitch]
            assert all(low <= pitch.diatonic <= high for pitch in pitches)


def test_a_single_note_in_the_bass_clef_is_the_tonic_on_the_bass_staff():
    made = melody(1, bars=1, meter=Meter(2, 4), key=Key(1), clef="bass")
    low, high = RANGES["bass"]
    assert [value.pitch.diatonic for value in made.bars[0] if value.pitch] == [
        made.first.pitch.diatonic
    ]
    assert low <= made.first.pitch.diatonic <= high
    assert (made.first.pitch.step, made.first.pitch.alter) == _tonic(made.key)


def test_the_same_seed_makes_the_same_melody():
    assert melody(2, seed=11) == melody(2, seed=11)
    assert melody(2, seed=11) != melody(2, seed=12)


def test_level_one_moves_mostly_by_step_in_easy_keys():
    for seed in SEEDS:
        made = melody(1, seed=seed)
        assert made.key.fifths in (-1, 0, 1) and made.key.mode == "major"
        assert all(value.articulation == "" and not value.tie for b in made.bars for value in b)
        assert all(not value.rest for bar in made.bars for value in bar)


def test_level_five_has_ties_and_articulations_somewhere_and_level_four_none():
    made = [melody(5, seed=seed) for seed in range(60)]
    assert any(value.tie for m in made for bar in m.bars for value in bar)
    assert any(value.articulation for m in made for bar in m.bars for value in bar)
    plain = [melody(4, seed=seed) for seed in range(60)]
    assert not any(v.tie or v.articulation or v.dynamic for m in plain for b in m.bars for v in b)


def test_the_keys_and_the_leaps_grow_with_the_level():
    def keys(level):
        return {(m.key.fifths, m.key.mode) for m in (melody(level, seed=s) for s in range(80))}

    assert keys(1) == {(0, "major"), (1, "major"), (-1, "major")}
    assert max(abs(fifths) for fifths, _mode in keys(4)) == 3
    assert {mode for _fifths, mode in keys(4)} == {"major"}
    assert "minor" in {mode for _fifths, mode in keys(5)}
    assert max(abs(fifths) for fifths, _mode in keys(6)) == 4

    def moves(level):
        found = []
        for seed in range(40):
            made = melody(level, bars=8, seed=seed)
            heights = [v.pitch.diatonic for bar in made.bars for v in bar if v.pitch]
            found += [abs(b - a) for a, b in pairwise(heights)]
        return found

    first = moves(1)  # steps; only the half close and the way home may leap a little
    assert sum(move <= 1 for move in first) >= 0.8 * len(first) and max(first) <= 4
    assert max(moves(6)) >= 6


def test_the_answer_sheet_has_the_same_signatures_bars_of_rests_and_the_first_note():
    made = melody(2, bars=4, seed=5)
    sheet = parse(made.answer_sheet()).score
    assert [bar.length for bar in sheet.bars] == [made.meter.length] * 4
    notes = [e for e in events(made.answer_sheet()) if e.kind is EventKind.NOTE]
    assert [e.notes[0].pitch for e in notes] == [made.first.pitch]
    empty = [e for e in events(made.answer_sheet(first_note=False)) if e.kind is EventKind.NOTE]
    assert empty == []


def test_rests_fill_a_bar_as_rests_are_written():
    lengths = [value.length for value in rests(Fraction(1, 4), Fraction(1))]
    assert lengths == [Fraction(1, 4), Fraction(1, 2)]
    six_eight = [value.length for value in rests(Fraction(0), Fraction(3, 4), compound=True)]
    assert six_eight == [Fraction(3, 4)]
    half = [value.length for value in rests(Fraction(1, 8), Fraction(3, 4), compound=True)]
    assert half == [Fraction(1, 8), Fraction(1, 8), Fraction(3, 8)]
    assert [value.length for value in rests(Fraction(0), Fraction(3, 4))] == [Fraction(3, 4)]


# Marking ---------------------------------------------------------------------------------

MELODY = r"""{ \time 4/4 c'4 d'8 e' f'4-. r4 | g'2~ g'4 e'4-> | c'1 }"""


def score_of(music):
    return parse(music).score


def points(answer, melody_text=MELODY):
    marking = mark(score_of(melody_text), score_of(answer))
    return {dimension: marking.points(dimension) for dimension in DIMENSIONS}, marking


def test_the_melody_itself_has_every_point():
    found, marking = points(MELODY)
    assert found == POINTS_OF
    assert marking.total == marking.maximum == 100


def test_a_transposed_answer_has_every_interval_and_no_pitch():
    transposed = r"""{ \time 4/4 d'4 e'8 fis' g'4-. r4 | a'2~ a'4 fis'4-> | d'1 }"""
    found, marking = points(transposed)
    assert found["intervals"] == 20
    assert found["pitch"] == 0
    assert all(found[name] == POINTS_OF[name] for name in ("rhythm", "articulation", "rests"))
    assert marking.total == 100 - POINTS_OF["pitch"]
    assert marking.right == frozenset()


def test_the_right_pitches_in_a_wrong_rhythm_lose_only_rhythm_and_rests():
    even = r"""{ \time 4/4 c'4 d' e' f'-. | g'1 | e'2-> c'2 }"""
    found, _marking = points(even)
    assert found["pitch"] == found["intervals"] == 20
    assert found["articulation"] == POINTS_OF["articulation"]
    assert 0 < found["rhythm"] < 20
    assert found["rests"] == 0


def test_one_wrong_note_costs_one_pitch_and_two_intervals():
    one_off = r"""{ \time 4/4 c'4 d'8 e' f'4-. r4 | a'2~ a'4 e'4-> | c'1 }"""
    found, marking = points(one_off)
    assert all(found[name] == POINTS_OF[name] for name in ("rhythm", "articulation", "rests"))
    assert found["pitch"] == round(6 / 7 * 20)  # six of seven notes (the tie joins two)
    assert found["intervals"] == round(4 / 6 * 20)  # four of six steps
    assert len(marking.right) == 6


def test_a_missing_note_costs_only_itself_in_pitch():
    missing = r"""{ \time 4/4 c'4 d'4 f'4-. r4 | g'2~ g'4 e'4-> | c'1 }"""
    found, _marking = points(missing)
    assert found["pitch"] == round(6 / 7 * 20)
    assert found["intervals"] == round(4 / 6 * 20)  # E to F is gone, D to F is new


def test_articulation_and_ties_are_marked_on_their_own():
    plain = r"""{ \time 4/4 c'4 d'8 e' f'4 r4 | g'2. e'4 | c'1 }"""
    found, _marking = points(plain)
    assert found["pitch"] == found["intervals"] == found["rhythm"] == 20
    assert found["articulation"] == 0
    assert found["rests"] == round(1 / 2 * POINTS_OF["rests"])  # the rest, but not the tie


def test_marks_the_melody_lacks_give_no_points_to_an_answer_that_lacks_its_notes():
    plain = r"""{ \time 4/4 c'4 d' e' f' | g'1 }"""
    only_first = r"""{ \time 4/4 c'4 r2. | r1 }"""
    found, _marking = points(only_first, plain)
    assert found["articulation"] == round(1 / 5 * POINTS_OF["articulation"])
    assert found["dynamics"] == round(1 / 5 * POINTS_OF["dynamics"])
    whole, _marking = points(plain, plain)
    assert whole["articulation"] == POINTS_OF["articulation"]
    assert whole["rests"] == POINTS_OF["rests"]


def test_an_empty_answer_has_nothing():
    found, marking = points(r"""{ \time 4/4 r1 | r1 | r1 }""")
    assert marking.total == 0
    assert found == dict.fromkeys(DIMENSIONS, 0)


def test_a_generated_melody_marks_full_against_itself_and_its_sheet_less():
    for seed in range(10):
        made = melody(3, seed=seed)
        assert mark(score_of(made.text()), score_of(made.text())).total == 100
        assert mark(score_of(made.text()), score_of(made.answer_sheet())).total < 100


def test_both_halves_of_a_tie_are_right_and_a_dynamic_on_a_tied_note_is_marked():
    tied = r"""{ \time 4/4 c'4 d'2.\f~ | d'4 e' f' g' | c'1 }"""
    untied = r"""{ \time 4/4 c'4 d'2. | d'4 e' f' g' | c'1 }"""
    melody_score = score_of(tied)
    marking = mark(melody_score, melody_score)
    note_ids = {e.id for v in melody_score.staves[0].voices for e in v.events if e.notes}
    assert marking.total == 100
    assert marking.right == note_ids  # the tie's second half as well as its first
    found, _marking = points(untied, tied)
    assert found["dynamics"] == 0  # the forte on the tied note is wanted
    for seed in range(20):
        made = score_of(melody(3, bars=6, seed=seed).text())
        ids = {e.id for v in made.staves[0].voices for e in v.events if e.notes}
        assert mark(made, made).right == ids


def test_the_given_first_note_earns_nothing_on_an_untouched_sheet():
    for level in LEVELS:
        for seed in range(10):
            made = melody(level, seed=seed)
            wanted = score_of(made.text())
            sheet = mark(wanted, score_of(made.answer_sheet()), first_given=True)
            assert sheet.total == 0
            assert len(sheet.right) == 1  # the given note is shown right all the same
            assert mark(wanted, wanted, first_given=True).total == 100


def test_a_lone_given_note_leaves_nothing_to_write():
    made = melody(1, bars=1, meter=Meter(2, 4), key=Key(0))
    wanted = score_of(made.text())
    assert mark(wanted, score_of(made.answer_sheet()), first_given=True).total == 100
