"""The tempo map, the play order and the grid of bars and beats."""

from fractions import Fraction

import pytest
from hypothesis import given
from hypothesis import strategies as st

from euterpes.core.model import (
    DEFAULT_TEMPO,
    Section,
    TempoMark,
    TimeChange,
    TimeSignature,
)
from euterpes.core.timing import (
    PlayOrder,
    TempoMap,
    bar_starts,
    beat_length,
    beat_times,
    metronome,
)
from tests.builders import simple_score

Q = Fraction(1, 4)


def test_default_tempo_is_the_crotchet_at_sixty():
    assert DEFAULT_TEMPO.beat == Q
    assert DEFAULT_TEMPO.per_minute == 60.0


class TestTempoMap:
    def test_a_piece_without_a_mark_plays_at_the_default(self):
        tempo = TempoMap(simple_score("C4:1/4"))
        assert tempo.written_to_seconds(Fraction(0)) == 0
        assert tempo.written_to_seconds(Q) == 1  # a crotchet a second
        assert tempo.written_to_seconds(Fraction(1)) == 4

    def test_a_faster_mark_scales_everything(self):
        tempo = TempoMap(simple_score("C4:1/4", tempo=120))
        assert tempo.written_to_seconds(Q) == Fraction(1, 2)

    def test_the_beat_length_matters(self):
        # A minim at 60 lasts two seconds: half as many beats per whole note.
        score = simple_score("C4:1/2")
        score = _with_tempos(score, (TempoMark(Fraction(0), Fraction(1, 2), 60.0),))
        assert TempoMap(score).written_to_seconds(Fraction(1)) == 2

    def test_a_mark_part_way_through_changes_the_rate_from_there(self):
        score = simple_score("C4:1/4 D4:1/4 E4:1/2")
        score = _with_tempos(
            score,
            (TempoMark(Fraction(0), Q, 60.0), TempoMark(Fraction(1, 2), Q, 120.0)),
        )
        tempo = TempoMap(score)
        # First half: 1 s per crotchet; second half: 0.5 s per crotchet.
        assert tempo.written_to_seconds(Q) == 1
        assert tempo.written_to_seconds(Fraction(1, 2)) == 2
        assert tempo.written_to_seconds(Fraction(3, 4)) == Fraction(5, 2)
        assert tempo.written_to_seconds(Fraction(1)) == 3

    def test_seconds_to_written_undoes_written_to_seconds(self):
        score = simple_score("C4:1/4 D4:1/4 E4:1/2")
        score = _with_tempos(
            score,
            (TempoMark(Fraction(0), Q, 90.0), TempoMark(Q, Fraction(1, 8), 60.0)),
        )
        tempo = TempoMap(score)
        for position in (Fraction(0), Q, Fraction(1, 3), Fraction(9, 8), Fraction(2)):
            assert tempo.seconds_to_written(tempo.written_to_seconds(position)) == position

    def test_word_only_marks_change_nothing(self):
        score = simple_score("C4:1/4")
        marked = _with_tempos(score, (TempoMark(Fraction(0), Q, None, "Allegro"),))
        assert TempoMap(marked).written_to_seconds(Q) == 1

    @given(st.fractions(0, 8), st.integers(1, 400), st.integers(1, 8))
    def test_round_trips_both_ways(self, position, per_minute, beat_num):
        beat = Fraction(1, beat_num)
        score = _with_tempos(
            simple_score("C4:1 C4:1 C4:1 C4:1"),
            (
                TempoMark(Fraction(0), Fraction(1, 4), 60.0),
                TempoMark(Fraction(1), beat, float(per_minute)),
            ),
        )
        tempo = TempoMap(score)
        seconds = tempo.written_to_seconds(position)
        assert tempo.seconds_to_written(seconds) == position


def _with_tempos(score, tempos):
    from dataclasses import replace

    return replace(score, tempos=tempos)


class TestPlayOrder:
    def test_one_section_is_the_identity(self):
        order = PlayOrder((Section(Fraction(0), Fraction(2)),))
        assert order.total_length == 2
        for position in (Fraction(0), Q, Fraction(1), Fraction(2)):
            assert order.performance_to_written(position) == position
            assert order.written_to_performance(position) == position

    def test_a_simple_repeat_doubles_the_length(self):
        order = PlayOrder((Section(Fraction(0), Fraction(2)), Section(Fraction(0), Fraction(2))))
        assert order.total_length == 4
        # The first pass is the identity, the second jumps back to the page start.
        assert order.performance_to_written(Fraction(0)) == 0
        assert order.performance_to_written(Fraction(2)) == 0
        assert order.performance_to_written(Fraction(3)) == 1
        assert order.performance_to_written(Fraction(4)) == 2
        # Backwards, a repeated position maps to its first pass.
        assert order.written_to_performance(Fraction(1)) == 1
        assert order.written_to_performance(Fraction(0)) == 0

    def test_a_middle_section_can_repeat(self):
        order = PlayOrder(
            (
                Section(Fraction(0), Fraction(1)),
                Section(Fraction(1), Fraction(2)),
                Section(Fraction(1), Fraction(2)),
                Section(Fraction(2), Fraction(3)),
            )
        )
        assert order.total_length == 4
        assert order.performance_to_written(Fraction(1)) == 1
        assert order.performance_to_written(Fraction(2)) == 1
        assert order.performance_to_written(Fraction(5, 2)) == Fraction(3, 2)
        assert order.performance_to_written(Fraction(3)) == 2

    def test_a_section_that_ends_before_it_starts_is_refused(self):
        with pytest.raises(ValueError):
            PlayOrder((Section(Fraction(2), Fraction(1)),))

    @given(
        st.lists(
            st.tuples(st.integers(0, 4), st.integers(1, 4)),
            min_size=1,
            max_size=6,
        )
    )
    def test_round_trips_through_performance(self, bounds):
        sections = [Section(Fraction(start), Fraction(start + length)) for start, length in bounds]
        order = PlayOrder(sections)
        cursor = Fraction(0)
        for section in sections:
            length = section.end - section.start
            offsets = {Fraction(0), length / 2, length} if length else {Fraction(0)}
            for offset in offsets:
                # Inside the section, performance time maps onto the page.
                if offset < length:
                    assert order.performance_to_written(cursor + offset) == section.start + offset
            cursor += length


class TestBeatsAndBars:
    def test_simple_quadruple_clicks_four_crotchets_a_bar(self):
        score = simple_score("C4:1 D4:1", time=(4, 4))
        beats = [position for position, _ in beat_times(score)]
        assert beats == [Fraction(n, 4) for n in range(8)]

    def test_the_first_beat_of_every_bar_carries_the_accent(self):
        score = simple_score("C4:1 D4:1", time=(4, 4))
        accents = [accent for _, accent in beat_times(score)]
        assert accents == [True, False, False, False] * 2

    def test_compound_metres_click_dotted_beats(self):
        assert beat_length(TimeSignature(6, 8)) == Fraction(3, 8)
        assert beat_length(TimeSignature(9, 8)) == Fraction(3, 8)
        assert beat_length(TimeSignature(12, 8)) == Fraction(3, 8)
        assert beat_length(TimeSignature(3, 4)) == Q  # 3/4 is not compound
        assert beat_length(TimeSignature(4, 4)) == Q

    def test_six_eight_clicks_two_dotted_crotchets_a_bar(self):
        score = simple_score("C4:3/8 C4:3/8 C4:3/8 C4:3/8", time=(6, 8))
        beats = list(beat_times(score))
        assert [position for position, _ in beats] == [
            Fraction(0),
            Fraction(3, 8),
            Fraction(3, 4),
            Fraction(9, 8),
        ]
        assert [accent for _, accent in beats] == [True, False, True, False]

    def test_bar_starts_list_every_bar_line(self):
        score = simple_score("C4:1 D4:1", time=(4, 4))
        assert bar_starts(score) == (Fraction(0), Fraction(1))

    def test_a_time_change_takes_effect_at_the_bar(self):
        from dataclasses import replace

        score = simple_score("C4:1 D4:1")
        score = replace(
            score,
            times=(
                TimeChange(Fraction(0), TimeSignature(4, 4)),
                TimeChange(Fraction(1), TimeSignature(3, 4)),
            ),
        )
        # Two bars: 4/4 then 3/4. The last bar clicks 1, 5/4, 3/2.
        from euterpes.core.bars import build_bars

        score = replace(
            score,
            times=(
                TimeChange(Fraction(0), TimeSignature(4, 4)),
                TimeChange(Fraction(1), TimeSignature(3, 4)),
            ),
            bars=build_bars(
                (
                    TimeChange(Fraction(0), TimeSignature(4, 4)),
                    TimeChange(Fraction(1), TimeSignature(3, 4)),
                ),
                Fraction(7, 4),
            ),
        )
        beats = [position for position, _ in beat_times(score)]
        assert beats == [
            Fraction(0),
            Q,
            Fraction(1, 2),
            Fraction(3, 4),
            Fraction(1),
            Fraction(5, 4),
            Fraction(3, 2),
        ]

    def test_the_metronome_clicks_a_repeat_twice_in_seconds(self):
        length = Fraction(1)
        score = simple_score(
            "C4:1 D4:1",
            play_order=(Section(length, length * 2), Section(length, length * 2)),
        )
        clicks = list(metronome(score))
        # First pass: 0..4 s (60 crotchets a minute); the repeat starts at 4 s.
        assert [time for time, _ in clicks] == [0, 1, 2, 3, 4, 5, 6, 7]
