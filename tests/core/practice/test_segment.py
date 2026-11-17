"""Finding notes in pitch frames."""

from euterpes.core.frames import PitchFrame
from euterpes.core.practice import HeardNote, Segmenter
from euterpes.core.tuning import frequency_of

STEP = 0.01


def frames(*parts):
    """Frames from (midi or None, level, count) parts, one every STEP seconds."""
    found, time = [], 0.0
    for midi, level, count in parts:
        for _ in range(count):
            frequency = None if midi is None else frequency_of(midi)
            found.append(PitchFrame(round(time, 6), frequency, level))
            time += STEP
    return found


def test_a_steady_pitch_makes_one_note_from_its_first_frame():
    assert Segmenter().feed(frames((69, 0.3, 10))) == [HeardNote(0.0, 69, 0.3)]


def test_too_short_a_pitch_is_not_a_note():
    assert Segmenter().feed(frames((69, 0.3, 2), (None, 0.0, 5))) == []


def test_a_new_pitch_makes_a_new_note():
    found = Segmenter().feed(frames((60, 0.3, 5), (62, 0.3, 5)))
    assert [(note.pitch, round(note.time, 2)) for note in found] == [(60, 0.0), (62, 0.05)]


def test_a_glitch_frame_inside_a_note_is_ignored():
    found = Segmenter().feed(frames((60, 0.3, 5), (72, 0.3, 1), (60, 0.3, 5)))
    assert [note.pitch for note in found] == [60]


def test_silence_ends_a_note_so_the_same_pitch_can_begin_again():
    found = Segmenter().feed(frames((60, 0.3, 5), (None, 0.0, 3), (60, 0.3, 5)))
    assert [note.pitch for note in found] == [60, 60]


def test_quiet_frames_count_as_silence():
    assert Segmenter(floor=0.05).feed(frames((60, 0.02, 10))) == []


def test_a_note_struck_again_after_fading_is_a_new_note():
    found = Segmenter().feed(frames((60, 0.4, 5), (60, 0.1, 3), (60, 0.4, 3)))
    assert [(note.pitch, round(note.time, 2)) for note in found] == [(60, 0.0), (60, 0.08)]


def test_a_note_fading_away_is_one_note():
    parts = [(60, 0.4 * 0.8**index, 1) for index in range(12)]
    assert len(Segmenter().feed(frames(*parts))) == 1


def test_notes_are_named_by_the_reference_pitch():
    heard = [PitchFrame(index * STEP, 415.0, 0.3) for index in range(5)]
    assert Segmenter(reference=415.0).feed(heard)[0].pitch == 69
    assert Segmenter().feed(heard)[0].pitch == 68
