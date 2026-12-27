"""Written time against performance time, and the beats of the bars."""

from dataclasses import replace
from fractions import Fraction

import pytest
from hypothesis import given
from hypothesis import strategies as st

from euterpes.core.model import Section, TempoMark, TimeChange, TimeSignature
from euterpes.core.timing import Location, Timeline, beat_at, beat_unit, beats
from tests.builders import simple_score

F = Fraction
FOUR_BARS = "C4:1 D4:1 E4:1 F4:1"


def with_tempos(score, *marks):
    return replace(score, tempos=tuple(marks))


def crotchets(position, per_minute, text=""):
    return TempoMark(F(position), F(1, 4), per_minute, text)


def test_without_a_tempo_a_crotchet_lasts_a_second():
    timeline = Timeline(simple_score(FOUR_BARS))
    assert timeline.duration == 16.0
    assert timeline.seconds(F(1, 4)) == 1.0
    assert timeline.seconds(F(3, 2)) == 6.0


def test_a_tempo_mark_sets_the_speed_from_the_start():
    timeline = Timeline(simple_score(FOUR_BARS, tempo=120))
    assert timeline.duration == 8.0
    assert timeline.seconds(F(1)) == 2.0


def test_a_dotted_crotchet_beat_counts_in_dotted_crotchets():
    score = with_tempos(simple_score("C4:3/4 D4:3/4"), TempoMark(F(0), F(3, 8), 60.0))
    timeline = Timeline(score)
    assert timeline.duration == 4.0
    assert timeline.seconds(F(3, 8)) == 1.0


def test_a_tempo_change_takes_effect_where_it_is_written():
    score = with_tempos(simple_score(FOUR_BARS), crotchets(0, 60), crotchets(2, 120))
    timeline = Timeline(score)
    assert timeline.seconds(F(2)) == 8.0
    assert timeline.seconds(F(3)) == 10.0
    assert timeline.duration == 12.0


def test_a_word_alone_does_not_change_the_speed():
    score = with_tempos(
        simple_score(FOUR_BARS), crotchets(0, 120), TempoMark(F(2), F(1, 4), None, "Andante")
    )
    assert Timeline(score).duration == 8.0


def test_the_last_mark_at_a_position_wins():
    score = with_tempos(simple_score(FOUR_BARS), crotchets(0, 60), crotchets(0, 120))
    assert Timeline(score).duration == 8.0


REPEAT = (Section(F(0), F(2)), Section(F(0), F(4)))  # the first two bars twice, then on


def test_a_repeated_passage_is_played_again():
    timeline = Timeline(simple_score(FOUR_BARS, play_order=REPEAT))
    assert timeline.duration == 24.0
    assert timeline.occurrences(F(1)) == (4.0, 12.0)
    assert timeline.occurrences(F(3)) == (20.0,)
    assert timeline.seconds(F(1), occurrence=1) == 12.0


def test_a_tempo_change_inside_a_repeat_applies_again_on_the_second_pass():
    score = with_tempos(
        simple_score(FOUR_BARS, play_order=REPEAT), crotchets(0, 60), crotchets(1, 120)
    )
    timeline = Timeline(score)
    # Pass 1: bar 1 at 60 (4 s), bar 2 at 120 (2 s). Pass 2 restarts at the mark at 0.
    assert timeline.occurrences(F(1)) == (4.0, 10.0)
    assert timeline.occurrences(F(3, 2)) == (5.0, 11.0)
    assert timeline.duration == 16.0  # 6 s for the first pass, 10 s for the second


def test_a_mark_after_the_repeat_waits_until_playing_reaches_it():
    score = with_tempos(simple_score(FOUR_BARS, play_order=REPEAT), crotchets(3, 120))
    timeline = Timeline(score)
    assert timeline.occurrences(F(1)) == (4.0, 12.0)  # still at 60 on both passes
    assert timeline.seconds(F(3)) == 20.0
    assert timeline.duration == 22.0


def test_a_mark_reached_in_the_first_ending_stays_in_force_after_the_jump_back():
    play_order = (
        Section(F(0), F(2)),
        Section(F(2), F(3)),
        Section(F(0), F(2)),
        Section(F(3), F(4)),
    )
    score = with_tempos(simple_score(FOUR_BARS, play_order=play_order), crotchets(2, 120))
    timeline = Timeline(score)
    # Bars 1-2 at 60 (8 s), first ending at 120 (2 s), bars 1-2 again at 120 (4 s), then bar 4.
    assert timeline.occurrences(F(0)) == (0.0, 10.0)
    assert timeline.seconds(F(3)) == 14.0
    assert timeline.duration == 16.0


def test_a_border_between_sections_belongs_to_the_section_that_starts_there():
    timeline = Timeline(simple_score(FOUR_BARS, play_order=REPEAT))
    assert timeline.sections_playing(F(2)) == (1,)
    assert timeline.sections_playing(F(0)) == (0, 1)
    assert timeline.occurrences(F(2)) == (16.0,)


def test_the_very_end_is_the_end_of_the_last_section():
    timeline = Timeline(simple_score(FOUR_BARS, play_order=REPEAT))
    assert timeline.occurrences(F(4)) == (24.0,)
    assert timeline.seconds(F(4)) == timeline.duration


def test_an_end_reached_twice_has_two_occurrences():
    da_capo_al_fine = (Section(F(0), F(4)), Section(F(0), F(2)))
    timeline = Timeline(simple_score(FOUR_BARS, play_order=da_capo_al_fine))
    assert timeline.occurrences(F(2)) == (8.0, 24.0)


def test_asking_for_what_is_never_played_is_an_error():
    timeline = Timeline(simple_score(FOUR_BARS, play_order=REPEAT))
    with pytest.raises(ValueError, match="not played"):
        timeline.seconds(F(5))
    with pytest.raises(ValueError, match="2 time"):
        timeline.seconds(F(3), occurrence=1)
    assert timeline.occurrences(F(-1)) == ()


def test_seconds_in_a_section_extend_beyond_it_at_its_tempo():
    timeline = Timeline(simple_score(FOUR_BARS, play_order=REPEAT))
    assert timeline.seconds_in(0, F(3)) == 12.0
    assert timeline.seconds_in(1, F(1)) == 12.0


def test_locate_finds_the_place_and_the_section():
    timeline = Timeline(simple_score(FOUR_BARS, play_order=REPEAT))
    assert timeline.locate(4.0) == Location(F(1), 0)
    assert timeline.locate(8.0) == Location(F(0), 1)  # the jump back
    assert timeline.locate(13.0) == Location(F(5, 4), 1)
    assert timeline.locate(-3.0) == Location(F(0), 0)
    assert timeline.locate(99.0) == Location(F(4), 1)


@given(st.fractions(min_value=0, max_value=24))
def test_locate_and_seconds_in_are_inverse(moment):
    score = with_tempos(
        simple_score(FOUR_BARS, play_order=REPEAT), crotchets(0, 75), crotchets(1, 110)
    )
    timeline = Timeline(score)
    location = timeline.locate(float(moment))
    assert timeline.seconds_in(location.section, location.position) == pytest.approx(
        min(float(moment), timeline.duration), abs=1e-9
    )


def test_a_score_without_a_play_order_is_played_once_through():
    score = replace(simple_score(FOUR_BARS), play_order=())
    assert Timeline(score).duration == 16.0


def test_an_empty_score_lasts_no_time():
    timeline = Timeline(replace(simple_score("C4:1"), staves=(), bars=(), play_order=()))
    assert timeline.duration == 0.0
    assert timeline.locate(3.0) == Location(F(0), 0)
    assert timeline.written_seconds(F(1)) == 4.0


def test_written_seconds_count_each_written_stretch_once_at_its_first_tempo():
    score = with_tempos(
        simple_score(FOUR_BARS, play_order=REPEAT), crotchets(0, 60), crotchets(1, 120)
    )
    timeline = Timeline(score)
    assert timeline.written_seconds(F(0)) == 0.0
    assert timeline.written_seconds(F(1)) == 4.0
    assert timeline.written_seconds(F(2)) == 6.0
    assert timeline.written_seconds(F(4)) == 10.0  # bars 3 and 4 stay at 120
    assert timeline.written_seconds(F(-1, 4)) == -1.0  # before the start, at the first tempo


def test_written_seconds_skip_over_stretches_that_are_never_played():
    skips_bar_three = (Section(F(0), F(2)), Section(F(3), F(4)))
    timeline = Timeline(simple_score(FOUR_BARS, play_order=skips_bar_three))
    assert timeline.written_seconds(F(5, 2)) == 10.0
    assert timeline.written_seconds(F(4)) == 16.0


@pytest.mark.parametrize(
    ("mark", "held"),
    [(r"\fermata", 2.0), (r"\shortfermata", 1.5), (r"\longfermata", 2.5)],
)
def test_a_fermata_holds_its_note_and_everything_under_it(mark, held):
    from euterpes.core.lilypond import parse
    from euterpes.core.playback import performance

    text = rf"<< \new Staff {{ c''4 d''{mark} e''2 }} \new Staff {{ c'4 c' c'2 }} >>"
    score = parse(text).score
    timeline = Timeline(score)
    assert timeline.duration == 3.0 + held
    for staff in (0, 1):  # both staves wait for the held beat
        starts = [n.start for n in performance(score, timeline) if n.staff == staff]
        assert starts == [0.0, 1.0, 1.0 + held]
    held_note = performance(score, timeline)[2]
    assert held_note.end - held_note.start == held


def test_a_fermata_on_a_rest_holds_the_silence():
    from euterpes.core.lilypond import parse

    score = parse(r"{ c''2 r2\fermata c''1 }").score
    assert Timeline(score).seconds(F(1)) == 6.0


def test_a_fermata_reaches_midi_as_a_slower_tempo():
    from euterpes.core.lilypond import parse
    from euterpes.core.midifile import TempoMap

    score = parse(r"{ \tempo 4 = 120 c''4 d''\fermata e''2 }").score
    tempo = TempoMap.of(score, Timeline(score))
    assert tempo.changes == [(0.0, 120.0), (0.5, 60.0), (1.5, 120.0)]
    assert tempo.beats(Timeline(score).duration) == pytest.approx(4.0)  # as written


@given(st.lists(st.fractions(min_value=0, max_value=6), min_size=2, max_size=6))
def test_written_seconds_never_go_backwards(positions):
    score = with_tempos(
        simple_score(FOUR_BARS, play_order=REPEAT), crotchets(0, 90), crotchets(F(3, 2), 140)
    )
    timeline = Timeline(score)
    values = [timeline.written_seconds(position) for position in sorted(positions)]
    assert values == sorted(values)


@pytest.mark.parametrize(
    ("time", "unit"),
    [
        ((4, 4), F(1, 4)),
        ((3, 4), F(1, 4)),
        ((2, 2), F(1, 2)),
        ((5, 4), F(1, 4)),
        ((3, 8), F(1, 8)),
        ((6, 8), F(3, 8)),
        ((9, 8), F(3, 8)),
        ((12, 8), F(3, 8)),
        ((6, 4), F(3, 4)),
        ((7, 8), F(1, 8)),
    ],
)
def test_the_beat_of_each_metre(time, unit):
    assert beat_unit(TimeSignature(*time)) == unit


def beat_list(score):
    return [(beat.position, beat.bar, beat.beat, beat.accent) for beat in beats(score)]


def test_four_four_beats_four_crotchets_with_the_first_accented():
    assert beat_list(simple_score("C4:1 D4:1")) == [
        (F(0), 0, 1, True),
        (F(1, 4), 0, 2, False),
        (F(1, 2), 0, 3, False),
        (F(3, 4), 0, 4, False),
        (F(1), 1, 1, True),
        (F(5, 4), 1, 2, False),
        (F(3, 2), 1, 3, False),
        (F(7, 4), 1, 4, False),
    ]


def test_six_eight_beats_two_dotted_crotchets():
    assert beat_list(simple_score("C4:3/4", time=(6, 8))) == [
        (F(0), 0, 1, True),
        (F(3, 8), 0, 2, False),
    ]


def test_a_pickup_bar_holds_the_last_beats_of_a_bar():
    score = simple_score("G3:1/4 C4:3/4", time=(3, 4), partial=F(1, 4))
    assert beat_list(score) == [
        (F(0), 0, 3, False),
        (F(1, 4), 1, 1, True),
        (F(1, 2), 1, 2, False),
        (F(3, 4), 1, 3, False),
    ]


def test_a_quaver_pickup_in_four_four_holds_no_beat():
    score = simple_score("G3:1/8 C4:1", partial=F(1, 8))
    assert [beat.position for beat in beats(score)][:2] == [F(1, 8), F(3, 8)]


@pytest.mark.parametrize(
    ("music", "counted"),
    [
        (r"\time 4/4 c'1 | \partial 2 d'2 | e'1", [1, 2, 3, 4, 3, 4, 1, 2, 3, 4]),
        (r"""\time 4/4 c'2 \bar ":|." \break d'2 | e'1""", [1, 2, 3, 4, 1, 2, 3, 4]),
        (r"""\time 4/4 \partial 2 c'4 \bar "||" \break d'4 | e'1""", [3, 4, 1, 2, 3, 4]),
    ],
)
def test_a_bar_begun_late_or_cut_in_two_goes_on_counting(music, counted):
    from euterpes.core.lilypond import parse

    found = beats(parse(f"{{ {music} }}").score)
    assert [beat.beat for beat in found] == counted
    assert [beat.accent for beat in found] == [beat == 1 for beat in counted]


def test_a_change_of_metre_changes_the_beats_and_a_short_last_bar_keeps_what_fits():
    score = simple_score("C4:1 D4:3/4 E4:1/4")
    score = replace(
        score, times=(TimeChange(F(0), TimeSignature(4, 4)), TimeChange(F(1), TimeSignature(6, 8)))
    )
    found = beat_list(replace(score, bars=_bars(score)))
    assert found[4:] == [(F(1), 1, 1, True), (F(11, 8), 1, 2, False), (F(7, 4), 2, 1, True)]


def test_the_beat_of_a_place_is_that_of_the_metronome_and_goes_on_between_two():
    score = simple_score("G3:1/4 C4:3/4", time=(3, 4), partial=F(1, 4))
    for beat in beats(score):
        bar, number = beat_at(score, beat.position)
        assert (bar.index, number) == (beat.bar, beat.beat)
    assert beat_at(score, F(3, 8))[1] == F(3, 2)
    assert beat_at(score, F(9)) is None
    assert beat_at(simple_score("C4:3/4", time=(6, 8)), F(1, 2))[1] == F(7, 3)


def _bars(score):
    from euterpes.core.bars import build_bars

    return build_bars(score.times, score.length)
