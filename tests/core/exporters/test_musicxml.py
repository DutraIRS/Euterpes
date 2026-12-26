"""Writing MusicXML: what goes out comes back through the importer with the same notes."""

import functools
from dataclasses import replace
from fractions import Fraction
from pathlib import Path
from xml.etree import ElementTree

import pytest

from euterpes.core.bars import build_bars
from euterpes.core.duration import Duration
from euterpes.core.exporters import write_musicxml
from euterpes.core.importers import read_musicxml, write_score
from euterpes.core.lilypond import Document, parse
from euterpes.core.model import (
    Barline,
    Clef,
    ClefChange,
    Event,
    EventKind,
    GroupKind,
    KeyChange,
    Note,
    Score,
    StaffGroup,
    TempoMark,
    Tuplet,
    Voice,
    Volta,
)
from euterpes.core.pitch import Key, Pitch
from euterpes.paths import resource_path
from tests.builders import MINUET, melody, score, simple_score, staff

F = Fraction
SEED = Path(resource_path("library_seed"))
CORPUS = sorted(SEED.glob("*/*.ly"))
CORPUS += [Path(MINUET)]
CORPUS += sorted((Path(__file__).resolve().parents[2] / "fixtures").rglob("*.ly"))


@functools.cache
def _corpus_round_trip(path: Path) -> tuple[Score, Score, Document]:
    original = parse(path.read_text(encoding="utf-8")).score
    through = read_musicxml(write_musicxml(original).encode("utf-8"))
    return original, through, parse(write_score(through))


def corpus_round_trip(path: Path) -> tuple[Score, Score, Document]:
    """A corpus piece read, through MusicXML and read back from the text written for it.

    Done once per piece for every test that checks it: the round trip is the slow part.
    The scores are shared, so a test must only read them.
    """
    return _corpus_round_trip(path.resolve())


ARTICULATIONS = {"staccato", "staccatissimo", "accent", "tenuto", "marcato", "portato", "fermata"}
DYNAMICS = {"ppp", "pp", "p", "mp", "mf", "f", "ff", "fff", "sf", "sfz", "fp"}


def notes_of(result: Score) -> list:
    """What the importer understands of a score, in a form two scores can be compared by."""
    staves = []
    for staff_ in result.staves:
        lanes = []
        for voice in staff_.voices:
            lanes.append(
                [
                    (
                        event.onset,
                        event.length,
                        event.kind.value,
                        event.grace,
                        tuple(
                            (n.pitch.step, n.pitch.alter, n.pitch.octave, n.tie)
                            for n in event.notes
                        ),
                        (event.tuplets[0].numerator, event.tuplets[0].denominator)
                        if event.tuplets
                        else 0,
                        tuple(sorted(set(event.articulations) & ARTICULATIONS)),
                        event.dynamic if event.dynamic in DYNAMICS else "",
                    )
                    for event in voice.events
                    if event.kind is not EventKind.SKIP
                ]
            )
        staves.append(
            (
                sorted(lane for lane in lanes if lane),
                [(c.position, c.clef) for c in staff_.clefs],
                [(c.position, c.key) for c in staff_.keys],
            )
        )
    return staves


def frame_of(result: Score) -> tuple:
    """Metre, tempo, bars and braces: the rest of what comes back.

    MusicXML says how long a bar is by what the bar holds. So the metre that comes back is
    the numbers that are printed, and the lengths are those of the bars.
    """
    return (
        [(c.position, c.time.numerator, c.time.denominator) for c in result.times if c.printed],
        [(m.position, m.beat, m.per_minute) for m in result.tempos if m.per_minute],
        [(b.start, b.length, b.barline, b.number) for b in result.bars],
        [g.staves for g in result.groups if g.kind is GroupKind.BRACE],
    )


def round_trip(original: Score) -> Score:
    return read_musicxml(write_musicxml(original).encode("utf-8"))


@pytest.mark.parametrize("path", CORPUS, ids=lambda path: path.stem)
def test_the_corpus_comes_back_with_the_same_notes(path):
    original, again, _back = corpus_round_trip(path)
    assert notes_of(again) == notes_of(original)
    assert frame_of(again)[0] == frame_of(original)[0]
    assert frame_of(again)[2] == frame_of(original)[2]


@pytest.mark.parametrize("path", CORPUS, ids=lambda path: path.stem)
def test_the_corpus_keeps_its_tempo_and_staff_groups(path):
    original, again, _back = corpus_round_trip(path)
    assert frame_of(again)[1] == frame_of(original)[1]
    braces = [g.staves for g in original.groups if g.kind is GroupKind.BRACE and len(g.staves) > 1]
    assert frame_of(again)[3] == braces


def test_the_output_is_partwise_musicxml_four():
    root = ElementTree.fromstring(write_musicxml(simple_score("C4:1/4 D4:1/4")).split("\n", 2)[2])
    assert root.tag == "score-partwise"
    assert root.get("version") == "4.0"
    assert root.findtext("part-list/score-part/part-name")


def test_ties_and_dotted_values_survive():
    original = simple_score("C4:3/8~ C4:1/8 D4:1/4 E4:1/4")
    assert notes_of(round_trip(original)) == notes_of(original)


def test_a_chord_keeps_all_its_pitches():
    chord = Event(
        0,
        EventKind.NOTE,
        F(0),
        F(1, 2),
        Duration(1),
        notes=(Note(Pitch(0, 0, 4)), Note(Pitch(2, 0, 4), tie=True), Note(Pitch(4, 1, 4))),
    )
    original = score(staff(Voice(0, (chord,))))
    assert notes_of(round_trip(original)) == notes_of(original)


def test_triplets_come_back_as_triplets():
    original = simple_score("C4:1/12 D4:1/12 E4:1/12 F4:1/4 G4:1/2")
    again = round_trip(original)
    assert notes_of(again) == notes_of(original)
    runs = {e.tuplets[0].id for e in again.staves[0].voices[0].events if e.tuplets}
    assert len(runs) == 1


def test_two_triplets_in_a_row_stay_two_brackets():
    original = simple_score("C4:1/12 D4:1/12 E4:1/12 F4:1/12 G4:1/12 A4:1/12 B4:1/2")
    ids = {e.tuplets[0].id for e in round_trip(original).staves[0].voices[0].events if e.tuplets}
    assert len(ids) == 2


def test_grace_notes_take_no_time():
    grace = Event(
        0, EventKind.NOTE, F(0), F(0), Duration(3), notes=(Note(Pitch(1, 0, 4)),), grace=True
    )
    main = Event(1, EventKind.NOTE, F(0), F(1, 4), Duration(2), notes=(Note(Pitch(0, 0, 4)),))
    original = score(staff(Voice(0, (grace, main))))
    again = round_trip(original)
    assert [e.grace for e in again.events()] == [True, False]
    assert notes_of(again) == notes_of(original)


def test_dynamics_and_articulations_survive():
    event = Event(
        0,
        EventKind.NOTE,
        F(0),
        F(1, 4),
        Duration(2),
        notes=(Note(Pitch(0, 0, 4)),),
        articulations=("staccato", "accent", "fermata"),
        dynamic="mf",
    )
    original = score(staff(Voice(0, (event,))))
    again = next(iter(round_trip(original).events()))
    assert again.dynamic == "mf"
    assert set(again.articulations) == {"staccato", "accent", "fermata"}


def test_slurs_are_written_for_other_programs():
    event = Event(
        0,
        EventKind.NOTE,
        F(0),
        F(1, 4),
        Duration(2),
        notes=(Note(Pitch(0, 0, 4)),),
        slur_starts=1,
    )
    end = Event(
        1,
        EventKind.NOTE,
        F(1, 4),
        F(1, 4),
        Duration(2),
        notes=(Note(Pitch(1, 0, 4)),),
        slur_ends=1,
    )
    text = write_musicxml(score(staff(Voice(0, (event, end)))))
    assert 'slur type="start"' in text
    assert 'slur type="stop"' in text


def test_two_voices_on_a_staff_are_kept_apart():
    original = score(staff(melody("C5:1/2 D5:1/2", voice=1), melody("C4:1 ", voice=2)))
    again = round_trip(original)
    assert [voice.number for voice in again.staves[0].voices] == [1, 2]
    assert notes_of(again) == notes_of(original)


def test_a_piano_group_is_one_part_with_two_staves():
    upper = staff(melody("C5:1/2 D5:1/2"), clef=Clef.TREBLE)
    lower = staff(melody("C3:1 "), clef=Clef.BASS, key=Key(-2, "major"))
    original = score(upper, lower, groups=(StaffGroup(GroupKind.BRACE, (0, 1)),))
    text = write_musicxml(original)
    assert text.count("<part ") == 1
    again = round_trip(original)
    assert [g.staves for g in again.groups] == [(0, 1)]
    assert again.staves[1].clefs[0].clef is Clef.BASS
    assert again.staves[1].keys[0].key.fifths == -2
    assert notes_of(again) == notes_of(original)


def test_separate_staves_are_separate_parts():
    original = score(staff(melody("C4:1 ")), staff(melody("E4:1 ")))
    assert write_musicxml(original).count("<part ") == 2
    assert notes_of(round_trip(original)) == notes_of(original)


def test_clef_key_and_time_changes_inside_a_piece_come_back():
    text = r"""\relative c' {
      \clef treble \key d \major \time 3/4 d4 e fis |
      \clef bass \key g \minor \time 2/4 g4 a |
      \time 4/4 bes4 c d e |
    }"""
    original = parse(text).score
    again = round_trip(original)
    assert notes_of(again) == notes_of(original)
    assert frame_of(again)[0] == frame_of(original)[0]
    assert len(again.staves[0].clefs) == 2


def test_bars_that_only_change_their_length_write_no_time_signature():
    text = r"{ \time 3/8 c'8 d' e' \set Timing.measureLength = #1/4 g'4 a'4 }"
    original = parse(text).score
    assert write_musicxml(original).count("<time") == 1
    assert notes_of(round_trip(original)) == notes_of(original)


def test_a_clef_change_in_the_middle_of_a_bar_keeps_its_place():
    original = parse(r"\relative c' { c4 d \clef bass e4 f | g1 }").score
    again = round_trip(original)
    assert [(c.position, c.clef) for c in again.staves[0].clefs] == [
        (F(0), Clef.TREBLE),
        (F(1, 2), Clef.BASS),
    ]


def test_tempo_is_kept_with_its_beat():
    original = simple_score("C4:1/4 D4:1/4 E4:1/4 F4:1/4")
    original = Score(
        staves=original.staves,
        times=original.times,
        bars=original.bars,
        play_order=original.play_order,
        tempos=(TempoMark(F(0), F(3, 8), 54.0), TempoMark(F(1, 2), F(1, 4), 90.5, "Allegro")),
    )
    again = round_trip(original)
    assert [(m.position, m.beat, m.per_minute) for m in again.tempos] == [
        (F(0), F(3, 8), 54.0),
        (F(1, 2), F(1, 4), 90.5),
    ]


def test_a_pickup_bar_stays_a_pickup():
    original = simple_score("C4:1/4 D4:1/2 E4:1/4 F4:1", partial=F(1, 4))
    again = round_trip(original)
    assert [(b.number, b.length) for b in again.bars[:2]] == [(0, F(1, 4)), (1, F(1))]
    assert notes_of(again) == notes_of(original)


@pytest.mark.parametrize(
    ("music", "bars"),
    [
        ("\\time 2/4 c'1 d'2 e'2", [F(1, 2)] * 4),  # held over a bar line
        ("\\time 2/4 c'2. d'4 e'2", [F(1, 2)] * 3),
        ("\\time 2/4 r4 c'1 d'4", [F(1, 2)] * 3),
        ("\\time 2/4 c'4 d'1 \\cadenzaOn d'1. \\cadenzaOff \\bar \"|\" e'2", None),
        ("\\cadenzaOn c'\\breve \\cadenzaOff \\bar \"|\" d'1", [F(2), F(1)]),
        ("\\cadenzaOn c'2 d'1 \\cadenzaOff \\bar \"|\" e'1", [F(3, 2), F(1)]),
        ("c'1 \\cadenzaOn d'\\longa \\cadenzaOff \\bar \"|.\"", [F(1), F(4)]),
    ],
)
def test_a_long_bar_without_a_metre_stays_whole_and_a_note_held_over_a_line_is_cut(music, bars):
    """Both are written as one measure: the second says where the bar line is."""
    original = parse(f"{{ {music} }}").score
    lengths = [bar.length for bar in original.bars]
    assert bars is None or lengths == bars
    again = round_trip(original)
    assert [bar.length for bar in again.bars] == lengths
    assert notes_of(again) == notes_of(original)


def with_barline(mark: Barline) -> Score:
    """Two bars of one whole note each, with ``mark`` between them."""
    base = simple_score("C4:1 D4:1")
    bars = build_bars(base.times, F(2), None, {F(1): mark})
    return replace(base, bars=bars)


@pytest.mark.parametrize("mark", [b for b in Barline if b is not Barline.NORMAL])
def test_bar_lines_and_repeats_come_back(mark):
    assert round_trip(with_barline(mark)).bars[0].barline is mark


def test_voltas_are_written_as_endings():
    original = replace(with_barline(Barline.REPEAT_END), voltas=(Volta(F(1), F(2), "1."),))
    text = write_musicxml(original)
    assert 'ending number="1" type="start"' in text
    assert 'ending number="1" type="discontinue"' in text


def test_an_event_that_crosses_a_bar_line_is_not_cut():
    long = Event(0, EventKind.NOTE, F(1, 2), F(3, 4), Duration(1, 1), notes=(Note(Pitch(0, 0, 4)),))
    start = Event(1, EventKind.NOTE, F(0), F(1, 2), Duration(1), notes=(Note(Pitch(2, 0, 4)),))
    end = Event(2, EventKind.NOTE, F(5, 4), F(3, 4), Duration(1, 1), notes=(Note(Pitch(4, 0, 4)),))
    original = score(staff(Voice(0, (start, long, end))))
    assert notes_of(round_trip(original)) == notes_of(original)


def test_text_and_composer_are_kept_and_escaped():
    original = score(staff(melody("C4:1 ")), header=(("title", "Rock & <Roll>"), ("composer", "A")))
    again = round_trip(original)
    assert again.title == "Rock & <Roll>"
    assert again.header_field("composer") == "A"


def test_rests_and_bar_rests_are_kept():
    rest = Event(0, EventKind.REST, F(0), F(1, 4), Duration(2))
    note = Event(1, EventKind.NOTE, F(1, 4), F(3, 4), Duration(1, 1), notes=(Note(Pitch(0, 0, 4)),))
    bar = Event(2, EventKind.MEASURE_REST, F(1), F(1), Duration(0))
    original = score(staff(Voice(0, (rest, note, bar))))
    assert notes_of(round_trip(original)) == notes_of(original)


def test_an_empty_score_is_still_written():
    again = round_trip(score(staff()))
    assert list(again.events()) == []


def test_every_length_is_exact_whatever_the_tuplet():
    quintuplet = Tuplet(0, 5, 4)
    events = tuple(
        Event(
            index,
            EventKind.NOTE,
            F(index, 20),
            F(1, 20),
            Duration(4),
            notes=(Note(Pitch(0, 0, 4)),),
            tuplets=(quintuplet,),
        )
        for index in range(5)
    )
    original = score(staff(Voice(0, events)))
    assert notes_of(round_trip(original)) == notes_of(original)


def test_clef_and_key_objects_are_preserved_on_staff_changes():
    original = score(staff(melody("C4:1/2 D4:1/2 E4:1")))
    changed = Score(
        staves=(
            type(original.staves[0])(
                number=0,
                voices=original.staves[0].voices,
                clefs=(ClefChange(F(0), Clef.TREBLE_8VB),),
                keys=(KeyChange(F(0), Key(2, "major")),),
            ),
        ),
        times=original.times,
        bars=original.bars,
        play_order=original.play_order,
    )
    again = round_trip(changed)
    assert again.staves[0].clefs[0].clef is Clef.TREBLE_8VB
    assert again.staves[0].keys[0].key == Key(2, "major")


def test_a_multi_bar_rest_comes_back_as_the_bars_it_fills():
    original = parse(r"{ \time 2/4 c'2 R2*4 d'2 << { s2*2 } \\ { g'2 g' } >> }").score
    again = round_trip(original)
    assert [(b.start, b.length) for b in again.bars] == [(b.start, b.length) for b in original.bars]
    assert len(again.bars) == 8


def test_notes_that_overlap_past_a_bar_line_stay_together_with_the_other_voices():
    """The measure stretched by the first of them holds those that start in the stretch too."""
    original = parse(
        "\\new Staff << { c'2. d'2 e'4 f'2 | g'1 } \\\\ { c'2 b2. a2. | g1 } \\\\ { e1 f1 g1 } >>"
    ).score
    text = write_musicxml(original)
    through = read_musicxml(text.encode("utf-8"))
    assert [
        [(event.onset, event.length, event.notes[0].pitch) for event in voice.events]
        for voice in through.staves[0].voices
    ] == [
        [(event.onset, event.length, event.notes[0].pitch) for event in voice.events]
        for voice in original.staves[0].voices
    ]
