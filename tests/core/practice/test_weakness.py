"""Practice statistics and the suggestions drawn from them."""

import pytest

from euterpes.core.model import Clef
from euterpes.core.pitch import Key
from euterpes.core.practice import Stats, Verdict, analyse, piece_key, suggest
from euterpes.core.practice.suggest import MAX_RANGE
from euterpes.core.practice.weakness import (
    ACCIDENTAL,
    CHORD,
    DOTTED,
    FAST,
    LEAP,
    LEDGER,
    MAX_BARS,
    MAX_NOTES,
    SYNCOPATED,
    features,
)
from tests.builders import melody, score, simple_score, staff


def kinds_of(spec, index=0, **options):
    built = simple_score(spec, **options)
    return features(built)[index].kinds


def test_a_leap_of_a_sixth_is_a_leap_and_a_fifth_is_not():
    assert LEAP in kinds_of("C4:1/4 A4:1/4", 1)
    assert LEAP not in kinds_of("C4:1/4 G4:1/4", 1)


def test_a_note_outside_the_key_has_an_accidental():
    assert ACCIDENTAL in kinds_of("C4:1/4 F#4:1/4", 1)
    built = score(staff(melody("F#4:1/4"), key=Key(1)))
    assert ACCIDENTAL not in features(built)[0].kinds
    assert "key:1" in features(built)[0].kinds


def test_rhythm_and_size_kinds():
    assert DOTTED in kinds_of("C4:3/8")
    assert FAST in kinds_of("C4:1/16")
    assert FAST not in kinds_of("C4:1/8")
    assert CHORD in kinds_of("C4+E4+G4:1/4")
    assert SYNCOPATED in kinds_of("r:1/8 C4:1/4 r:1/2", 1)
    assert SYNCOPATED not in kinds_of("C4:1/8 D4:1/8 E4:1/4", 1)


def test_ledger_lines_depend_on_the_clef():
    assert LEDGER in kinds_of("C4:1/4")
    assert LEDGER not in kinds_of("E4:1/4")
    bass = score(staff(melody("C4:1/4 E2:1/4"), clef=Clef.BASS))
    assert LEDGER in features(bass)[0].kinds
    assert LEDGER in features(bass)[1].kinds


def test_the_piece_key_follows_the_notes_not_the_title():
    first = simple_score("C4:1/4 D4:1/4", header=(("title", "One"),))
    second = simple_score("C4:1/4 D4:1/4", header=(("title", "Two"),))
    assert piece_key(first) == piece_key(second)
    assert piece_key(first) != piece_key(simple_score("C4:1/4 E4:1/4"))


def hands(bars=12):
    """A piece of four crotchets a bar: the right hand repeats C-D-E-F, the left hand C."""
    right = " ".join(["C5:1/4 D5:1/4 E5:1/4 F5:1/4"] * bars)
    left = " ".join(["C3:1/4 C3:1/4 C3:1/4 C3:1/4"] * bars)
    return score(staff(melody(right)), staff(melody(left), number=1, clef=Clef.BASS))


def run(built, wrong_bars=(), staff_number=1):
    """Every note played, those of the bars named on one staff wrong."""
    bars = built.bars
    verdicts = []
    for number, current in enumerate(built.staves):
        for event in current.voices[0].events:
            bar = next(item for item in bars if item.start <= event.onset < item.end)
            bad = current.number == staff_number and bar.number in wrong_bars
            verdicts.append((event.id, Verdict.WRONG if bad else Verdict.CORRECT))
        assert number == current.number
    return verdicts


def test_a_hand_that_errs_in_the_same_bars_every_run_is_suggested_for_looping():
    built = hands()
    stats = Stats()
    for _ in range(3):
        stats = stats.merge(analyse(built, run(built, wrong_bars={5, 6, 7, 8})))
    first = suggest(stats, built)[0]
    assert (first.staff, first.first_bar, first.last_bar) == (1, 5, 8)
    assert first.arguments["runs"] == 3
    assert first.arguments["errors"] == 48
    assert "{part}" in first.message


def test_one_run_is_not_a_pattern_for_bars():
    built = hands()
    stats = analyse(built, run(built, wrong_bars={5, 6}))
    assert all(not item.has_bars for item in suggest(stats, built))


def test_long_stretches_are_cut_into_ranges_to_loop():
    built = hands()
    stats = Stats()
    for _ in range(2):
        stats = stats.merge(analyse(built, run(built, wrong_bars=set(range(1, 10)))))
    ranges = [(s.first_bar, s.last_bar) for s in suggest(stats, built) if s.has_bars]
    assert max(last - first + 1 for first, last in ranges) == MAX_RANGE
    assert sorted(ranges)[0] == (1, 4)


def test_bars_the_piece_no_longer_has_are_not_named():
    built = hands()
    stats = Stats()
    for _ in range(2):
        stats = stats.merge(analyse(built, run(built, wrong_bars={5})))
    assert any(item.has_bars for item in suggest(stats, built))
    assert not any(item.has_bars for item in suggest(stats, hands(bars=3)))
    assert not any(item.has_bars for item in suggest(stats))


def leaps_piece():
    """Steps in the first half of every bar, then a leap of a sixth and a step."""
    return simple_score(" ".join(["C4:1/4 D4:1/4 B4:1/4 C5:1/4"] * 6))


def test_many_leap_errors_suggest_leaps_and_nothing_else_stands_out():
    built = leaps_piece()
    verdicts = []
    for event in built.staves[0].voices[0].events:
        leap = LEAP in features(built)[event.id].kinds
        verdicts.append((event.id, Verdict.WRONG if leap else Verdict.CORRECT))
    stats = analyse(built, verdicts)
    found = suggest(stats.merge(analyse(built, verdicts)))
    assert found[0].message.startswith("Leaps of a sixth or more")
    assert found[0].arguments["errors"] > 0
    assert not found[0].has_bars


def test_too_few_notes_give_no_suggestion():
    built = simple_score("C4:1/4 A4:1/4 C4:1/4 A4:1/4")
    stats = analyse(built, [(i, Verdict.WRONG) for i in range(4)])
    assert suggest(stats, built) == []


def test_slips_everywhere_are_not_blamed_on_one_kind():
    built = leaps_piece()
    stats = analyse(built, [(i, Verdict.WRONG) for i in range(24)])
    stats = stats.merge(stats)
    assert [item for item in suggest(stats) if not item.has_bars] == []


def test_timing_slips_are_not_errors_but_missed_notes_are():
    built = simple_score("C4:1/4 D4:1/4 E4:1/4")
    stats = analyse(
        built, [(0, Verdict.EARLY), (1, Verdict.LATE), (2, Verdict.MISSED), (2, Verdict.CORRECT)]
    )
    assert (stats.total.notes, stats.total.errors) == (3, 1)


def test_the_worst_verdict_of_an_event_counts_and_unknown_events_are_ignored():
    built = simple_score("C4:1/4 D4:1/4")
    stats = analyse(built, [(0, Verdict.CORRECT), (0, Verdict.WRONG), (99, Verdict.WRONG)])
    assert (stats.total.notes, stats.total.errors) == (1, 1)


def test_statistics_round_trip_through_plain_values():
    built = hands()
    stats = analyse(built, run(built, wrong_bars={5}))
    again = Stats.from_mapping(stats.to_mapping())
    assert again == stats


def test_damaged_data_is_refused():
    with pytest.raises(ValueError):
        Stats.from_mapping({"runs": "x"})
    with pytest.raises(ValueError):
        Stats.from_mapping({"runs": -1, "total": [0, 0], "kinds": {}, "bars": {}})


def test_old_counts_are_halved_once_they_pass_the_limit():
    built = simple_score(" ".join(["C4:1/4"] * 50))
    once = analyse(built, [(i, Verdict.WRONG) for i in range(50)])
    stats = Stats()
    for _ in range(MAX_NOTES // 50 + 5):
        stats = stats.merge(once)
        assert stats.total.notes <= MAX_NOTES
    assert stats.total.errors == stats.total.notes


def test_the_bars_of_a_piece_are_bounded():
    built = simple_score(" ".join(["C4:1/1"] * (MAX_BARS + 50)))
    stats = analyse(built, [(i, Verdict.WRONG) for i in range(MAX_BARS + 50)])
    assert len(stats.merge(Stats()).bars) <= MAX_BARS


def test_a_habit_of_playing_early_is_suggested_and_a_late_one_is_told_apart():
    built = simple_score(" ".join(["C4:1/4 D4:1/4 E4:1/4 F4:1/4"] * 4))
    ids = [event.id for event in built.staves[0].voices[0].events]
    early = [(i, Verdict.EARLY if n % 2 else Verdict.CORRECT) for n, i in enumerate(ids)]
    stats = analyse(built, early).merge(analyse(built, early))
    found = suggest(stats)
    assert [item.message.startswith("Playing ahead") for item in found] == [True]
    assert found[0].arguments == {"errors": 16, "notes": 32}
    late = analyse(
        built, [(i, Verdict.LATE if n % 2 else Verdict.CORRECT) for n, i in enumerate(ids)]
    )
    assert suggest(late.merge(late))[0].message.startswith("Playing behind")


def test_an_occasional_early_note_is_no_habit():
    built = simple_score(" ".join(["C4:1/4 D4:1/4 E4:1/4 F4:1/4"] * 4))
    ids = [event.id for event in built.staves[0].voices[0].events]
    stats = analyse(
        built, [(i, Verdict.EARLY if n == 0 else Verdict.CORRECT) for n, i in enumerate(ids)]
    )
    assert suggest(stats) == []


def test_a_part_that_fails_far_more_than_the_other_is_told_to_practice_alone():
    built = hands()
    stats = Stats()
    for _ in range(2):
        stats = stats.merge(analyse(built, run(built, wrong_bars=set(range(1, 13)))))
    found = [item for item in suggest(stats, built) if not item.has_bars]
    assert [(item.staff, "{part}" in item.message) for item in found] == [(1, True)]
    assert found[0].message.startswith("{part} goes wrong more")


def test_two_parts_failing_alike_blame_neither():
    built = hands()
    wrong = run(built, wrong_bars=set(range(1, 13)), staff_number=0) + run(
        built, wrong_bars=set(range(1, 13)), staff_number=1
    )
    stats = analyse(built, wrong)
    assert [
        item
        for item in suggest(stats.merge(stats), built)
        if item.staff is not None and not item.has_bars
    ] == []
