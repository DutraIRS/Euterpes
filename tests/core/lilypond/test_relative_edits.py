r"""Moving many notes of a ``\relative`` score: every note sounds as it should afterwards.

In ``\relative`` mode a note is read from the one before it in the order LilyPond reads the music,
which is not the order of a voice. Every test here compares every pitch of the score.
"""

from pathlib import Path

import pytest

from euterpes.core.lilypond import parse
from euterpes.core.lilypond.bar_edits import delete_bars
from euterpes.core.lilypond.note_edits import (
    EditError,
    add_to_chord,
    delete_many,
    make_triplet,
    move_in_time,
    move_many,
    set_pitch,
    transpose,
)
from euterpes.core.model import EventKind
from euterpes.core.pitch import Interval, Pitch

SEEDS = sorted(
    Path(__file__).parents[3].joinpath("euterpes", "resources", "library_seed").glob("*/*.ly")
)

INTERVALS = {
    "major second up": Interval(1, 2),
    "minor third down": Interval(-2, -3),
    "fifth up": Interval(4, 7),
    "octave down": Interval(-7, -12),
}

CASES = {
    "two voices": r"\relative c'' { << { c4 d e f } \\ { c,2 c } >> | g''4 a b c | d1 }",
    "voices in the second bar": (
        r"\relative c'' { c4 d e f | << { g4 a b c } \\ { e,2 e } >> | d1 }"
    ),
    "an empty second voice": r"\relative c' { << { c4 d e f } \\ { r1 } >> | g4 a b c | d1 }",
    "simultaneous music": r"\relative c' { << { c4 e g c } { g,1 } >> c4 }",
    "two variables": (
        "a = \\relative c' { c4 e g e }\nb = \\relative c' { c4 d e f }\n{ \\a \\b }"
    ),
    "a variable used twice": r"mel = \relative c'' { c4 g' c, g } { \mel \mel }",
    "a plain variable in relative": ("m = { g'4 a }\n\\relative c' { c4 \\m b c' }"),
    "a plain variable used twice in relative": ("m = { g'4 a }\n\\relative c' { c4 \\m \\m c }"),
    "two blocks": r"{ \relative c' { c4 e g e } \relative c' { c4 d e f } }",
    "nested": r"\relative c' { c4 e g e \relative c'' { c4 d e f } g1 }",
    "two staves": (
        "upper = \\relative c'' { c4 g' c, g }\nlower = \\relative c { c1 }\n"
        r"\new PianoStaff << \new Staff \upper \new Staff \lower >>"
    ),
    "chords": r"\relative c' { <c e g>4 <g' c e> q d <b d>2 q4 r }",
    "grace notes": (
        r"\relative c' { c4 \grace d8 e4 \acciaccatura { f16 g } a4 \appoggiatura b8 c4 }"
    ),
    "after grace": r"\relative c' { \afterGrace c1 { g'16 c } e4 }",
    "volta and endings": (
        r"\relative c' { \repeat volta 2 { c4 e g e } \alternative { { c'1 } { c,,1 } } d4 e f g }"
    ),
    "unfolded repeat": r"\relative c' { \repeat unfold 3 { g'4 b d f } c1 }",
    "unfolded repeat with endings": (
        r"\relative c' { \repeat unfold 3 { g'4 } \alternative { { c1 } { e1 } } c4 }"
    ),
    "percent repeat": r"\relative c' { \repeat percent 2 { g'4 b g e } c1 }",
    "tremolo": r"\relative c' { \repeat tremolo 4 { c'16 g' } c,4 }",
    "tuplet": r"\relative c' { c4 \tuplet 3/2 { g'8 b d } c2 }",
    "rests": r"\relative c' { b4 r b' r | b1 }",
    "a pitched rest": r"\relative c' { c4 a'\rest c, d }",
    "an octave check": r"\relative c' { c4 a' \octaveCheck e' b c }",
    "transposed inside relative": r"\relative c' { g'4 \transpose c d { g' a } c4 }",
    "relative inside transposed": r"\transpose c d \relative c' { c4 e g e | c1 }",
    "no starting pitch": r"\relative { c'4 g' c, g }",
    "bare durations": r"\relative c' { c'4 4 8 8 r4 4 d 4 <e g>4 4 }",
    "absolute and fixed": r"{ c'4 d' e' f' \fixed c'' { c4 d } }",
    "keys": r"\relative c' { \key g \major g4 b d fis | \key d \minor g1 }",
}


def _notes(text):
    """Every note of a score, by event: its pitches."""
    return {
        event.id: tuple(note.pitch for note in event.notes) for event in parse(text).score.events()
    }


def _shared(text, ids):
    """The events written where any of ``ids`` is written: they change together."""
    events = list(parse(text).score.events())
    places = {e.span for e in events if e.id in ids and e.span is not None}
    return {e.id for e in events if e.span in places} | set(ids)


def _repeats_of(text, ids):
    """The ``q`` events that repeat one of the chords of ``ids``: a ``q`` follows its chord."""
    found, last = set(), None
    for event in sorted(parse(text).score.events(), key=lambda e: e.id):
        if event.kind is not EventKind.NOTE:
            continue
        written = text[event.span.start]
        if written == "<":
            last = event.id
        elif written == "q" and last in ids:
            found.add(event.id)
    return found


def _check(text, edit, change, ids):
    """Every note of the edited text: changed if chosen, else as it was."""
    before = _notes(text)
    after = _notes(edit.apply(text))
    chosen = _shared(text, ids)
    chosen |= _repeats_of(text, chosen)
    assert list(after) == list(before), "the notes and rests are the same ones"
    wanted = {
        event_id: tuple(change(p) for p in pitches) if event_id in chosen else pitches
        for event_id, pitches in before.items()
    }
    wrong = {i: (before[i], wanted[i], after[i]) for i in wanted if wanted[i] != after[i]}
    assert not wrong, f"{len(wrong)} wrong, first: {next(iter(wrong.items()))}\n{edit}"


def _by(interval):
    return lambda pitch: pitch.transposed(interval)


def _octaves(count):
    return lambda pitch: Pitch(pitch.step, pitch.alter, pitch.octave + count)


@pytest.mark.parametrize("name", CASES)
@pytest.mark.parametrize("interval", INTERVALS)
def test_transposing_a_whole_score_moves_every_pitch_by_the_interval(name, interval):
    text = CASES[name]
    ids = {e.id for e in parse(text).score.events()}
    edit = transpose(parse(text), INTERVALS[interval])
    _check(text, edit, _by(INTERVALS[interval]), ids)


@pytest.mark.parametrize("name", CASES)
@pytest.mark.parametrize("octaves", [1, -1])
def test_moving_every_note_an_octave(name, octaves):
    text = CASES[name]
    ids = {e.id for e in parse(text).score.events() if e.kind is EventKind.NOTE}
    edit = move_many(parse(text), ids, 7 * octaves)
    _check(text, edit, _octaves(octaves), ids)


# Selections that would move both uses of a variable but not the note before it. The two uses
# are read from different notes, so no single text of the variable moves both by an octave.
CANNOT_BE_WRITTEN = {("a plain variable used twice in relative", start) for start in (1, 2)}


@pytest.mark.parametrize("name", CASES)
@pytest.mark.parametrize(("start", "step"), [(0, 2), (1, 3), (2, 1)])
def test_a_selection_of_a_few_notes_moves_and_the_others_stay(name, start, step):
    text = CASES[name]
    notes = [e.id for e in parse(text).score.events() if e.kind is EventKind.NOTE]
    ids = set(notes[start::step][:3])
    if (name, start) in CANNOT_BE_WRITTEN:
        with pytest.raises(EditError, match="would move other notes"):
            move_many(parse(text), ids, 7)
        return
    edit = move_many(parse(text), ids, 7)
    _check(text, edit, _octaves(1), ids)
    edit = transpose(parse(text), Interval(4, 7), ids)
    _check(text, edit, _by(Interval(4, 7)), ids)


@pytest.mark.parametrize("name", CASES)
def test_one_note_set_to_a_new_pitch_leaves_the_others(name):
    text = CASES[name]
    events = [e for e in parse(text).score.events() if e.kind is EventKind.NOTE]
    for event in events[:4]:
        new = Pitch.from_diatonic(event.notes[0].pitch.diatonic + 5, 0)
        try:
            edit = set_pitch(parse(text), event.id, 0, new)
        except EditError:
            continue  # refusing is allowed; changing another note is not
        before, after = _notes(text), _notes(edit.apply(text))
        shared = _shared(text, {event.id})
        shared |= _repeats_of(text, shared)
        untouched = {i for i in before if i not in shared}
        assert {i: after[i] for i in untouched} == {i: before[i] for i in untouched}, edit
        assert after[event.id][0] == new


def test_an_edit_changes_only_what_it_must():
    text = (
        "% a tune\n"
        r"\relative c' { << { c4 d e f } \\ { c,2 c } >> | g''4 a b c | d1 } % end"
    )
    edited = move_many(parse(text), [e.id for e in parse(text).score.events()], 7).apply(text)
    assert edited == (
        "% a tune\n"
        r"\relative c' { << { c'4 d e f } \\ { c,2 c } >> | g''4 a b c | d1 } % end"
    )


def test_a_note_written_against_the_next_word_stays_a_word_of_its_own():
    text = r"{ g'4 r g'r g'b r1 }"
    document = parse(text)
    edited = transpose(document, Interval(-7, -12)).apply(text)
    assert edited == r"{ g4 r g r g b, r1 }"
    before_a_rest = [e.id for e in document.score.events() if e.kind is EventKind.NOTE][1]
    deleted = delete_many(document, {before_a_rest}).apply(text)
    kinds = [e.kind for e in parse(deleted).score.events()]
    assert [i for i, kind in enumerate(kinds) if kind is EventKind.REST] == [1, 2, 3, 6]


def test_a_duration_alone_is_written_out_only_where_it_must_be():
    text = "{ c'4 4 4 8 8 }"
    document = parse(text)
    first, second = [e.id for e in document.score.events()][:2]
    assert set_pitch(document, second, 0, Pitch(1, 0, 4)).apply(text) == "{ c'4 d'4 c'4 8 8 }"
    assert delete_many(document, {first}).apply(text) == "{ r4 c'4 4 8 8 }"
    chord = add_to_chord(document, second, Pitch(4, 0, 4)).apply(text)
    assert chord == "{ c'4 <c' g'>4 c'4 8 8 }"
    triplet = make_triplet(document, second).apply(text)
    assert [n.pitch.step for e in parse(triplet).score.events() for n in e.notes] == [0] * 5


def test_a_bar_taken_out_leaves_a_duration_alone_its_pitch():
    text = "{ c'4 d' e' f' | 4 g' a' b' | c''1 | }"
    edited = delete_bars(parse(text), 0, 0).apply(text)
    assert edited == "{ f'4 g' a' b' | c''1 | }"


def test_a_whole_score_keeps_its_relative_starting_pitch_when_it_can():
    text = r"\relative c' { c4 e g c }"
    assert transpose(parse(text), Interval(1, 2)).apply(text) == r"\relative c' { d4 fis a d }"


def test_notes_moved_in_time_across_voices_keep_their_pitch():
    text = r"\relative c'' { << { c4 d r r } \\ { c,2 c } >> | g''4 a b c }"
    document = parse(text)
    upper = [e for e in document.score.staves[0].voices[1].events]
    if upper[0].notes[0].pitch.midi < 70:
        upper = [e for e in document.score.staves[0].voices[2].events]
    first, second, third = upper[0], upper[1], upper[2]
    edit = move_in_time(document, first.id, third.id, block=(second.id,))
    after = {e.id: e for e in parse(edit.apply(text)).score.events()}
    assert [n.pitch for n in after[third.id].notes] == [n.pitch for n in first.notes]
    assert [n.pitch for n in after[upper[3].id].notes] == [n.pitch for n in second.notes]
    moved = {first.id, second.id, third.id, upper[3].id}
    for event in document.score.events():
        if event.id not in moved:
            assert after[event.id].notes == event.notes or [
                n.pitch for n in after[event.id].notes
            ] == [n.pitch for n in event.notes]


def test_many_deleted_notes_leave_every_other_octave():
    text = r"\relative c' { " + "c4 g' c g " * 12 + "}"
    events = list(parse(text).score.events())
    ids = {e.id for e in events[1::2]}
    edit = delete_many(parse(text), ids)
    after = list(parse(edit.apply(text)).score.events())
    for was, now in zip(events, after, strict=True):
        if was.id in ids:
            assert now.kind is EventKind.REST
        else:
            assert [n.pitch for n in now.notes] == [n.pitch for n in was.notes]


@pytest.mark.parametrize("path", SEEDS, ids=lambda path: path.stem)
def test_every_bundled_score_transposes_up_and_down(path):
    text = path.read_text(encoding="utf-8")
    document = parse(text)
    before = _notes(text)
    for name, interval in INTERVALS.items():
        edited = transpose(document, interval).apply(text)
        after = _notes(edited)
        assert list(after) == list(before), name
        wrong = [
            (i, pitches, after[i])
            for i, pitches in before.items()
            if tuple(p.transposed(interval) for p in pitches) != after[i]
        ]
        assert not wrong, f"{name}: {len(wrong)} of {len(before)} wrong, first {wrong[0]}"


@pytest.mark.parametrize("path", SEEDS, ids=lambda path: path.stem)
def test_selections_in_every_bundled_score(path):
    text = path.read_text(encoding="utf-8")
    document = parse(text)
    notes = [e.id for e in document.score.events() if e.kind is EventKind.NOTE]
    step = max(len(notes) // 5, 1)
    ids = {i for at in range(0, len(notes), step) for i in notes[at : at + 4]}
    _check(text, move_many(document, ids, 7), _octaves(1), ids)
    _check(text, move_many(document, ids, -7), _octaves(-1), ids)
    _check(text, transpose(document, Interval(1, 2), ids), _by(Interval(1, 2)), ids)
