"""Spelled pitches, intervals and key signatures.

A pitch is *spelled*: C sharp and D flat are different pitches that share a MIDI number. The
LilyPond reader, the score model and the engraver need the spelling. Playback and practice only
need :attr:`Pitch.midi`.
"""

from __future__ import annotations

from dataclasses import dataclass

STEP_NAMES = "CDEFGAB"
"""The step letters in order. A step number indexes this string."""

STEPS_PER_OCTAVE = 7
SEMITONES_PER_OCTAVE = 12

_NATURAL_SEMITONES = (0, 2, 4, 5, 7, 9, 11)
_ACCIDENTAL_SIGNS = {-2: "bb", -1: "b", 0: "", 1: "#", 2: "##"}
_SIGN_ALTERS = {sign: alter for alter, sign in _ACCIDENTAL_SIGNS.items()}

# Where each natural step sits on the line of fifths, with C at 0: F C G D A E B is -1 to 5.
_FIFTHS_OF_STEP = (0, 2, 4, -1, 1, 3, 5)
# The order in which a key signature adds sharps: F C G D A E B. Flats use it backwards.
_SHARP_ORDER = (3, 0, 4, 1, 5, 2, 6)

MODE_OFFSETS = {
    "major": 0,
    "ionian": 0,
    "lydian": 1,
    "mixolydian": -1,
    "dorian": -2,
    "minor": -3,
    "aeolian": -3,
    "phrygian": -4,
    "locrian": -5,
}
"""Fifths to add to a major key to get the key of each mode on the same tonic."""


@dataclass(frozen=True, slots=True)
class Pitch:
    """A spelled pitch: a step, an alteration and an octave.

    Attributes:
        step: 0 to 6 for C, D, E, F, G, A, B.
        alter: The alteration in semitones: -1 is a flat, 1 a sharp, 2 a double sharp.
        octave: The scientific octave number. Middle C is ``Pitch(0, 0, 4)``.
    """

    step: int
    alter: int
    octave: int

    def __post_init__(self) -> None:
        if not 0 <= self.step < STEPS_PER_OCTAVE:
            raise ValueError(f"step must be 0 to 6, got {self.step}")
        if self.alter not in _ACCIDENTAL_SIGNS:
            raise ValueError(f"alter must be -2 to 2, got {self.alter}")

    @property
    def midi(self) -> int:
        """The MIDI note number. Middle C is 60."""
        natural = SEMITONES_PER_OCTAVE * (self.octave + 1) + _NATURAL_SEMITONES[self.step]
        return natural + self.alter

    @property
    def diatonic(self) -> int:
        """Steps above C0, ignoring the alteration: the height of the note on a staff."""
        return self.octave * STEPS_PER_OCTAVE + self.step

    @classmethod
    def from_diatonic(cls, diatonic: int, alter: int = 0) -> Pitch:
        """The pitch at a height counted in steps above C0 (see :attr:`diatonic`)."""
        octave, step = divmod(diatonic, STEPS_PER_OCTAVE)
        return cls(step, alter, octave)

    @classmethod
    def parse(cls, name: str) -> Pitch:
        """Read scientific pitch notation such as ``"C4"``, ``"F#3"``, ``"Bb5"`` or ``"C-1"``.

        Raises:
            ValueError: If ``name`` is not a letter, an optional ``#``, ``##``, ``b`` or ``bb``,
                and an octave number.
        """
        letter, rest = name[:1].upper(), name[1:]
        sign = rest.rstrip("-0123456789")
        octave_text = rest[len(sign) :]
        if letter not in STEP_NAMES or not letter or sign not in _SIGN_ALTERS:
            raise ValueError(f"not a pitch name: {name!r}")
        try:
            octave = int(octave_text)
        except ValueError:
            raise ValueError(f"not a pitch name: {name!r}") from None
        return cls(STEP_NAMES.index(letter), _SIGN_ALTERS[sign], octave)

    def name(self) -> str:
        """Scientific pitch notation, the inverse of :meth:`parse`."""
        return f"{STEP_NAMES[self.step]}{_ACCIDENTAL_SIGNS[self.alter]}{self.octave}"

    def transposed(self, interval: Interval) -> Pitch:
        """This pitch moved by ``interval``, keeping the spelling the interval implies.

        Raises:
            ValueError: If the result would need more than a double sharp or double flat.
        """
        target = Pitch.from_diatonic(self.diatonic + interval.steps)
        alter = self.midi + interval.semitones - target.midi
        return Pitch(target.step, alter, target.octave)


_NAMED_BY = (0, 1, 1, 2, 2, 3, 3, 4, 5, 5, 6, 6)
"""The step a transposing instrument is named by, for each semitone above C: B flat, E flat."""


def instrument_pitch(semitones: int) -> Pitch:
    """What a written middle C sounds on an instrument that sounds ``semitones`` from it."""
    octaves, within = divmod(semitones, SEMITONES_PER_OCTAVE)
    step = _NAMED_BY[within]
    return Pitch(step, within - _NATURAL_SEMITONES[step], 4 + octaves)


@dataclass(frozen=True, slots=True)
class Interval:
    """The distance between two spelled pitches.

    Attributes:
        steps: Diatonic steps: 2 for any third, upwards.
        semitones: Semitones: 4 for a major third, 3 for a minor third.
    """

    steps: int
    semitones: int

    @classmethod
    def between(cls, start: Pitch, end: Pitch) -> Interval:
        """The interval that takes ``start`` to ``end``."""
        return cls(end.diatonic - start.diatonic, end.midi - start.midi)

    def __neg__(self) -> Interval:
        return Interval(-self.steps, -self.semitones)


@dataclass(frozen=True, slots=True)
class Key:
    """A key signature.

    Attributes:
        fifths: The number of sharps when positive, of flats when negative.
        mode: The mode name, kept for display. It does not change the signature.
    """

    fifths: int
    mode: str = "major"

    @classmethod
    def from_tonic(cls, tonic: Pitch, mode: str = "major") -> Key:
        """The key with this tonic and mode. A minor has no sharps, like C major.

        Raises:
            ValueError: If ``mode`` is not in :data:`MODE_OFFSETS`.
        """
        if mode not in MODE_OFFSETS:
            raise ValueError(f"unknown mode: {mode!r}")
        major_fifths = _FIFTHS_OF_STEP[tonic.step] + STEPS_PER_OCTAVE * tonic.alter
        return cls(major_fifths + MODE_OFFSETS[mode], mode)

    def alteration(self, step: int) -> int:
        """The alteration this signature gives to a step: 1 for F in G major."""
        order = _SHARP_ORDER if self.fifths > 0 else _SHARP_ORDER[::-1]
        if step not in order:
            return 0
        # Counted, not looped over: a file can ask for a signature of millions of sharps.
        rounds, left = divmod(abs(self.fifths), STEPS_PER_OCTAVE)
        count = rounds + (order.index(step) < left)
        return count if self.fifths > 0 else -count

    def altered_steps(self) -> tuple[int, ...]:
        """The steps that carry an accidental, in the order the signature writes them."""
        order = _SHARP_ORDER if self.fifths > 0 else _SHARP_ORDER[::-1]
        return order[: min(abs(self.fifths), STEPS_PER_OCTAVE)]


C_MAJOR = Key(0)
"""The key with no accidentals, the default of a staff."""
