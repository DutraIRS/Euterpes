"""Orchestral and band instruments: their usual clef, transposition and playable range.

An instrument's transposition is the interval from a written pitch to the pitch that sounds: a
negative interval for instruments that sound lower than written, such as the clarinet in B flat
or the horn in F; zero for a non-transposing instrument.
"""

from __future__ import annotations

from dataclasses import dataclass

from euterpes.core.model import Clef, Event, Note, Score, Staff
from euterpes.core.pitch import Interval, Pitch

NO_TRANSPOSITION = Interval(0, 0)


@dataclass(frozen=True, slots=True)
class Instrument:
    """One instrument: its usual clef, transposition and playable range, in written pitch.

    Attributes:
        name: The instrument's name, for a picker.
        sound: Its General MIDI sound, as LilyPond's ``midiInstrument`` names it.
        clef: Its usual clef.
        transposition: The interval from a written pitch to the pitch that sounds.
        lowest: The lowest written pitch it can comfortably play.
        highest: The highest written pitch it can comfortably play.
        grand: Whether its staff is a brace of two (treble over bass), as the piano's is.
    """

    name: str
    sound: str
    clef: Clef
    transposition: Interval
    lowest: Pitch
    highest: Pitch
    grand: bool = False

    def sounding_pitch(self, written: Pitch) -> Pitch:
        """The pitch that sounds when ``written`` is played on this instrument."""
        return written.transposed(self.transposition)

    def written_pitch(self, sounding: Pitch) -> Pitch:
        """The pitch to write for this instrument so that ``sounding`` is heard."""
        return sounding.transposed(-self.transposition)

    def out_of_range(self, written: Pitch) -> bool:
        """Whether a written pitch falls outside this instrument's comfortable range."""
        return written.midi < self.lowest.midi or written.midi > self.highest.midi


INSTRUMENTS: tuple[Instrument, ...] = (
    Instrument(
        "Piccolo",
        "piccolo",
        Clef.TREBLE,
        Interval(7, 12),
        Pitch.parse("D4"),
        Pitch.parse("C7"),
    ),
    Instrument(
        "Flute", "flute", Clef.TREBLE, NO_TRANSPOSITION, Pitch.parse("C4"), Pitch.parse("D7")
    ),
    Instrument(
        "Oboe", "oboe", Clef.TREBLE, NO_TRANSPOSITION, Pitch.parse("Bb3"), Pitch.parse("A6")
    ),
    Instrument(
        "Clarinet in B flat",
        "clarinet",
        Clef.TREBLE,
        Interval(-1, -2),
        Pitch.parse("E3"),
        Pitch.parse("C7"),
    ),
    Instrument(
        "Bassoon", "bassoon", Clef.BASS, NO_TRANSPOSITION, Pitch.parse("Bb1"), Pitch.parse("Eb5")
    ),
    Instrument(
        "French Horn in F",
        "french horn",
        Clef.TREBLE,
        Interval(-4, -7),
        Pitch.parse("B1"),
        Pitch.parse("F5"),
    ),
    Instrument(
        "Trumpet in B flat",
        "trumpet",
        Clef.TREBLE,
        Interval(-1, -2),
        Pitch.parse("F#3"),
        Pitch.parse("D6"),
    ),
    Instrument(
        "Trombone", "trombone", Clef.BASS, NO_TRANSPOSITION, Pitch.parse("E2"), Pitch.parse("Bb4")
    ),
    Instrument("Tuba", "tuba", Clef.BASS, NO_TRANSPOSITION, Pitch.parse("D1"), Pitch.parse("F4")),
    Instrument(
        "Violin", "violin", Clef.TREBLE, NO_TRANSPOSITION, Pitch.parse("G3"), Pitch.parse("E7")
    ),
    Instrument("Viola", "viola", Clef.ALTO, NO_TRANSPOSITION, Pitch.parse("C3"), Pitch.parse("E6")),
    Instrument("Cello", "cello", Clef.BASS, NO_TRANSPOSITION, Pitch.parse("C2"), Pitch.parse("C6")),
    Instrument(
        "Double Bass",
        "contrabass",
        Clef.BASS,
        Interval(-7, -12),
        Pitch.parse("E2"),
        Pitch.parse("G5"),
    ),
    Instrument(
        "Piano",
        "acoustic grand",
        Clef.TREBLE,
        NO_TRANSPOSITION,
        Pitch.parse("A0"),
        Pitch.parse("C8"),
        grand=True,
    ),
)
"""The instruments offered to add a staff for, in the order they are picked from."""


def by_name(name: str) -> Instrument:
    """The instrument of this name.

    Raises:
        KeyError: If no instrument of this name is known.
    """
    found = next((instrument for instrument in INSTRUMENTS if instrument.name == name), None)
    if found is None:
        raise KeyError(f"no such instrument: {name!r}")
    return found


def guess_instrument(staff: Staff) -> Instrument | None:
    """The instrument a staff's name or instrument name speaks of, such as "Violin I", or None."""
    words = f"{staff.instrument} {staff.name}".lower()
    return next(
        (
            instrument
            for instrument in sorted(INSTRUMENTS, key=lambda each: -len(each.name))
            if instrument.name.lower() in words or instrument.name.split()[0].lower() in words
        ),
        None,
    )


def unplayable_notes(score: Score) -> frozenset[tuple[int, int]]:
    """The notes their staff's instrument cannot play, by (event id, index in its chord).

    Only staves that name one of :data:`INSTRUMENTS` are judged; the others have none.
    """
    known = {instrument.name: instrument for instrument in INSTRUMENTS}
    return frozenset(
        (event.id, index)
        for staff in score.staves
        if (instrument := known.get(staff.instrument))
        for voice in staff.voices
        for event in voice.events
        for index, note in enumerate(event.notes)
        if instrument.out_of_range(note.pitch)
    )


def out_of_range_notes(staff: Staff, instrument: Instrument) -> list[tuple[Event, Note]]:
    """Every note on this staff whose written pitch falls outside the instrument's range.

    Each result pairs the note with the event it belongs to, so a caller can go back to its
    place in the text.
    """
    return [
        (event, note)
        for voice in staff.voices
        for event in voice.events
        for note in event.notes
        if instrument.out_of_range(note.pitch)
    ]
