"""Writing down a recording: the notes, the tempo and the metre (D5, D6)."""

from fractions import Fraction

from euterpes.core.frames import PitchFrame
from euterpes.core.model import TimeSignature
from euterpes.core.recording import TakenNote
from euterpes.core.transcription import guess_time, transcribe

TEMPO = 120.0
BEAT = 60.0 / TEMPO


def _bars(pattern: list[tuple[float, int]], bars: int = 8) -> list[TakenNote]:
    """Notes repeating a bar's pattern of (beats long, velocity), one after another."""
    notes, start = [], 0.0
    for _ in range(bars):
        for beats, velocity in pattern:
            notes.append(TakenNote(60 + len(notes) % 5, start, start + beats * BEAT, velocity))
            start += beats * BEAT
    return notes


WALTZ = [(2.0, 100), (1.0, 60)]
MARCH = [(2.0, 100), (1.0, 60), (1.0, 70)]


def test_long_loud_notes_every_third_beat_make_a_waltz():
    assert guess_time(_bars(WALTZ), TEMPO) == TimeSignature(3, 4)
    assert guess_time(_bars([(1.0, 110), (1.0, 60), (1.0, 60)]), TEMPO) == TimeSignature(3, 4)


def test_a_march_and_even_notes_stay_in_four():
    assert guess_time(_bars(MARCH), TEMPO) == TimeSignature(4, 4)
    assert guess_time(_bars([(1.0, 80)]), TEMPO) == TimeSignature(4, 4)


def test_too_few_notes_stay_in_four():
    assert guess_time(_bars(WALTZ, bars=2), TEMPO) == TimeSignature(4, 4)
    assert guess_time([], TEMPO) == TimeSignature(4, 4)


def _frames(notes: list[TakenNote], step: float = 0.01) -> list[PitchFrame]:
    """Pitch frames of the notes as a recording's analysis gives them, a short gap before each."""
    frames = []
    for index in range(round(notes[-1].end / step)):
        time = index * step
        note = next(n for n in notes if time < n.end - 1e-9)
        sounding = note.start - 1e-9 <= time < note.end - step - 1e-9
        frequency = 440.0 * 2 ** ((note.pitch - 69) / 12) if sounding else None
        level = note.velocity / 400 if sounding else 0.0
        attack = 1.0 if sounding and time - note.start < step - 1e-9 else 0.0
        frames.append(PitchFrame(time, frequency, level, attack))
    return frames


def test_a_recorded_waltz_is_written_in_three():
    score = transcribe(_frames(_bars(WALTZ)))
    assert score.times[0].time == TimeSignature(3, 4)
    assert score.tempos[0].per_minute == TEMPO
    lengths = [event.length for event in score.events() if event.notes]
    assert lengths[:4] == [Fraction(1, 2), Fraction(1, 4)] * 2, "a minim and a crotchet a bar"
