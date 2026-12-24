"""From a score to the notes that sound.

The score is written time: a repeat appears once, and a tied note is two events. Playback needs
performance time: every note with the second it starts and the second it stops, repeats played
out and ties joined. :func:`performance` makes that list. The synthesiser plays it, and the MIDI
export writes it to a file. The practice tools take their expected notes from
:func:`written_notes`: the same list with each ornamented note once.
"""

from __future__ import annotations

from bisect import bisect_left, bisect_right, insort
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field, replace
from fractions import Fraction
from itertools import accumulate

from euterpes.core.model import (
    Event,
    EventKind,
    GroupKind,
    Score,
    Section,
    Staff,
    Voice,
)
from euterpes.core.pitch import Pitch
from euterpes.core.timing import CAESURA_PAUSE, Timeline

VELOCITIES = {"ppp": 20, "pp": 33, "p": 49, "mp": 64, "mf": 80, "f": 96, "ff": 112, "fff": 127}
"""The loudness of each dynamic, as a MIDI velocity."""

ACCENTS = {"sf": 115, "sfz": 115, "fp": 100}
"""Dynamics that accent their own note only, and leave the level of what follows."""

DEFAULT_VELOCITY = VELOCITIES["mf"]
"""The loudness of music before its first dynamic."""

LENGTH_FACTORS = {"staccato": 0.5, "staccatissimo": 0.25, "portato": 0.75, "breathe": 0.85}
"""How much of its written length a detached note sounds, or one followed by a breath."""

LEGATO_SHARE = 0.1
"""How much of its length a note under a slur sounds on into the next, so the two join as a
player's legato does, where unslurred notes stop at their written end."""

LEGATO_SECONDS = 0.05
"""The longest that overlap lasts."""

STRESS = {"accent": 16, "marcato": 24}
"""How much louder a stressed note sounds, added to its velocity."""

HAIRPIN_STEP = 24
"""How far a hairpin changes the velocity when no dynamic says where it ends."""

ORNAMENT_SECONDS = 0.075
"""How long each quick note of a trill, mordent or turn sounds."""

ARPEGGIO_SECONDS = 0.04
"""How long after the note below it each note of an arpeggio starts."""

_ORNAMENTS = {
    "mordent": (0, -1),
    "prall": (0, 1),
    "prallprall": (0, 1, 0, 1),
    "turn": (1, 0, -1),
    "reverseturn": (-1, 0, 1),
}
"""The quick notes an ornament plays before the written one, in steps of the key."""

GRACE_SECONDS = 0.07
"""How long a grace note sounds. Grace notes are played just before their main note."""


PLAIN: frozenset[int] = frozenset()
"""The ornament of a note without one."""


@dataclass(frozen=True, slots=True)
class PlayedNote:
    """One sounding note of a performance.

    Times are seconds from the start of the performance at the written tempo. A slower or faster
    practice tempo is applied later, by the transport.

    Attributes:
        start: When the note begins.
        end: When it is released.
        pitch: The MIDI note number.
        velocity: Loudness, 1 to 127.
        staff: The number of the staff it is written on.
        voice: The number of its voice on that staff.
        event_id: The written event it comes from. For tied notes, the first event of the tie.
        program: The General MIDI sound its staff asks for, or None for the chosen sound.
        ornament: In :func:`written_notes`, the pitches a trill, another ornament or a tremolo
            goes through on this note, its own among them; else empty.
    """

    start: float
    end: float
    pitch: int
    velocity: int
    staff: int
    voice: int
    event_id: int
    program: int | None = None
    ornament: frozenset[int] = PLAIN


@dataclass(frozen=True, slots=True)
class _Sound:
    """One pitch of the written music as it sounds, before it is placed in time.

    Attributes:
        event: The event it starts in.
        pitch: The MIDI number.
        length: The written length with its ties joined. Zero for a grace note.
        grace_rank: For a grace note, 1 if it comes right before the main note, 2 before that.
        rolled: For a note of an arpeggio, how many notes of the chord are struck before it.
        neighbours: For an ornamented note, the pitches a step below and above, in the key.
        slides_to: For a note of a glissando, the pitch it slides to, else None.
    """

    event: Event
    pitch: int
    length: Fraction
    grace_rank: int = 0
    rolled: int = 0
    neighbours: tuple[int, int] = (0, 0)
    slides_to: int | None = None
    alternates: int | None = None
    """For the first note of a two-note tremolo, the pitch of the second that it alternates with."""
    slurred: bool = False
    """Whether a slur joins it to the note after it, which it then sounds into."""
    tied: tuple[Event, ...] = ()
    """The events it is tied to, in written order."""


def performance(score: Score, timeline: Timeline) -> tuple[PlayedNote, ...]:
    """Every note that sounds, in every pass of the play order, sorted by start then pitch."""
    return _all_notes(score, timeline, as_written=False)


def written_notes(score: Score, timeline: Timeline) -> tuple[PlayedNote, ...]:
    """The same performance with its ornaments not played out: what a player is asked for.

    A note with a trill, a mordent or a tremolo is there once in each pass, from its beginning to
    its end, and says in ``ornament`` which pitches it goes through.
    """
    return _all_notes(score, timeline, as_written=True)


def _all_notes(score: Score, timeline: Timeline, as_written: bool) -> tuple[PlayedNote, ...]:
    """The notes of every staff, sorted by start then pitch."""
    pedals = _pedals(score)
    notes = [
        note
        for staff in score.staves
        for note in _staff_notes(
            staff, timeline, pedals.get(staff.number, _Pedals()), score, as_written
        )
    ]
    notes.sort(key=lambda note: (note.start, note.pitch, note.staff, note.voice))
    return tuple(notes)


Pedalled = list[tuple[Fraction, Fraction]]
"""When a pedal is down, as written positions from and to."""

UNA_CORDA_FACTOR = 0.75
"""How much softer a note sounds under the una corda pedal."""


@dataclass(frozen=True, slots=True)
class _Pedals:
    """The three pedals of one staff: when each is down."""

    sustain: Pedalled = field(default_factory=list)
    sostenuto: Pedalled = field(default_factory=list)
    soft: Pedalled = field(default_factory=list)
    sustained: _Spans = field(init=False)
    """The sustain pedal's stretches, ready to be searched; so for the two below."""
    caught: _Spans = field(init=False)
    softened: _Spans = field(init=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "sustained", _Spans.of(self.sustain))
        object.__setattr__(self, "caught", _Spans.of(self.sostenuto))
        object.__setattr__(self, "softened", _Spans.of(self.soft))


@dataclass(frozen=True, slots=True)
class _Spans:
    """The stretches of one pedal, searched by bisection: a long piece has many of each."""

    starts: list[Fraction]
    """When each stretch begins, in order."""
    reach: list[Fraction]
    """The latest end among each stretch and those before it."""

    @classmethod
    def of(cls, spans: Pedalled) -> _Spans:
        """The spans, given in the order of their beginnings."""
        starts = [down for down, _up in spans]
        return cls(starts, list(accumulate((up for _down, up in spans), max)))


def _pedals(score: Score) -> dict[int, _Pedals]:
    """When the pedals are down for each staff: one instrument's braced staves share them."""
    own = {staff.number: _staff_pedals(staff) for staff in score.staves}
    shared = dict(own)
    for group in score.groups:
        if group.kind is GroupKind.BRACE:
            members = [own[number] for number in group.staves if number in own]
            joined = _Pedals(
                sorted(span for p in members for span in p.sustain),
                sorted(span for p in members for span in p.sostenuto),
                sorted(span for p in members for span in p.soft),
            )
            for number in group.staves:
                shared[number] = joined
    return shared


def _staff_pedals(staff: Staff) -> _Pedals:
    """Read the sustain, sostenuto and una corda pedals of a staff."""
    return _Pedals(
        _pedal_down(staff, "down", "up"),
        _pedal_down(staff, "sostenuto down", "sostenuto up"),
        _pedal_down(staff, "una corda", "tre corde"),
    )


def _pedal_down(staff: Staff, press: str, lift: str) -> Pedalled:
    r"""The stretches between each press of a pedal and the lift after it."""
    moves = sorted((e.onset, e.pedal) for v in staff.voices for e in v.events if e.pedal)
    spans: Pedalled = []
    down: Fraction | None = None
    for onset, pedal in moves:
        for move in pedal:
            if move == lift and down is not None:
                spans.append((down, onset))
                down = None
            elif move == press and down is None:
                down = onset
    if down is not None:  # never lifted: it holds to the end of the staff
        spans.append((down, max(e.end for v in staff.voices for e in v.events)))
    return spans


def _held_until(onset: Fraction, end: Fraction, pedals: _Pedals) -> Fraction:
    """Where a note released at ``end`` stops sounding.

    The sustain pedal holds it until it lifts. The sostenuto pedal holds only the notes already
    sounding when it went down.
    """
    held = end
    pressed = bisect_left(pedals.sustained.starts, end)  # the presses before the release
    if pressed:
        held = max(held, pedals.sustained.reach[pressed - 1])
    first = bisect_left(pedals.caught.starts, onset)
    for _down, up in pedals.sostenuto[first : bisect_left(pedals.caught.starts, end)]:
        held = max(held, up)
    return held


def _softened(onset: Fraction, velocity: int, pedals: _Pedals) -> int:
    """A note struck under the una corda pedal is softer."""
    pressed = bisect_right(pedals.softened.starts, onset)
    if pressed and onset < pedals.softened.reach[pressed - 1]:
        return max(1, round(velocity * UNA_CORDA_FACTOR))
    return velocity


def _staff_notes(
    staff: Staff,
    timeline: Timeline,
    pedals: _Pedals,
    score: Score | None = None,
    as_written: bool = False,
) -> Iterator[PlayedNote]:
    """The notes of one staff, placed in performance time."""
    loudness = _Loudness(staff, score)
    pedalled = bool(pedals.sustain or pedals.sostenuto)
    for voice in staff.voices:
        trilled = _under_trills(voice)
        for sound in _sounds(voice, staff, trilled):
            velocity = _softened(sound.event.onset, loudness.at(sound.event), pedals)
            for section, heard in _played(sound, timeline, score.play_order if score else ()):
                start, end = _times(heard, section, timeline)
                if pedalled and not heard.grace_rank:
                    written_end = heard.event.onset + heard.length
                    held = _held_until(heard.event.onset, written_end, pedals)
                    if held != written_end:
                        end = max(end, timeline.seconds_in(section, held))
                quick = tuple(_ornamented(heard, start, end, heard.event.id in trilled))
                shift = staff.sounding_at(heard.event.onset)
                for begin, stop, pitch, ornament in _struck(heard, end, quick, as_written):
                    yield PlayedNote(
                        begin,
                        stop,
                        pitch + shift,
                        velocity,
                        staff.number,
                        voice.number,
                        heard.event.id,
                        staff.program,
                        frozenset(turned + shift for turned in ornament) if ornament else PLAIN,
                    )


def _under_trills(voice: Voice) -> set[int]:
    """The ids of the events a trill line runs over."""
    found: set[int] = set()
    running = False
    for event in voice.events:
        running = running or "start" in event.trill_span
        if running:
            found.add(event.id)
        if "stop" in event.trill_span:
            running = False
    return found


def _ornamented(
    sound: _Sound, start: float, end: float, trilled: bool
) -> Iterator[tuple[float, float, int]]:
    """The notes a sound is played as: itself, or the quick notes of its ornament."""
    names = sound.event.articulations
    low, high = sound.neighbours
    if sound.grace_rank or end <= start:
        yield start, end, sound.pitch
        return
    if sound.alternates is not None:  # two notes in turn, in the value of the tremolo
        count = max(2, round(sound.length * sound.event.tremolo))
        step = (end - start) / count
        for index in range(count):
            pitch = sound.alternates if index % 2 else sound.pitch
            yield start + index * step, start + (index + 1) * step, pitch
        return
    if sound.event.tremolo:  # the note again and again, in the value written after ":"
        count = max(1, round(sound.length * sound.event.tremolo))
        step = (end - start) / count
        for index in range(count):
            yield start + index * step, start + (index + 1) * step, sound.pitch
        return
    if sound.slides_to is not None:
        yield from _slid(start, end, sound.pitch, sound.slides_to)
        return
    if trilled or "trill" in names:
        count = max(3, round((end - start) / ORNAMENT_SECONDS))
        count += 1 - count % 2  # it begins and ends on the written note
        step = (end - start) / count
        for index in range(count):
            pitch = high if index % 2 else sound.pitch
            yield start + index * step, start + (index + 1) * step, pitch
        return
    steps = next((_ORNAMENTS[name] for name in names if name in _ORNAMENTS), ())
    quick = min(ORNAMENT_SECONDS, (end - start) / (len(steps) + 1)) if steps else 0.0
    for index, step_of in enumerate(steps):
        pitch = {-1: low, 0: sound.pitch, 1: high}[step_of]
        yield start + index * quick, start + (index + 1) * quick, pitch
    yield start + len(steps) * quick, end, sound.pitch


def _struck(
    sound: _Sound, end: float, quick: Sequence[tuple[float, float, int]], as_written: bool
) -> Iterator[tuple[float, float, int, tuple[int, ...]]]:
    """The quick notes a sound is played as; or, as written, the note or two they play out.

    A note that stands for its quick notes comes with their pitches.
    """
    if not as_written or len(quick) == 1:
        for start, stop, pitch in quick:
            yield start, stop, pitch, ()
        return
    pitches = tuple({pitch for _start, _stop, pitch in quick})
    yield quick[0][0], end, sound.pitch, pitches
    if sound.alternates is not None:
        yield quick[1][0], end, sound.alternates, pitches


def _slid(start: float, end: float, pitch: int, target: int) -> Iterator[tuple[float, float, int]]:
    """A glissando: the note for half its time, then the semitones on the way to ``target``."""
    step = 1 if target > pitch else -1
    passed = range(pitch + step, target, step)
    if not passed:
        yield start, end, pitch
        return
    middle = (start + end) / 2
    yield start, middle, pitch
    each = (end - middle) / len(passed)
    for index, between in enumerate(passed):
        yield middle + index * each, middle + (index + 1) * each, between


def _slide_target(
    events: Sequence[Event], index: int, note_index: int, following: Event | None
) -> int | None:
    """Where a glissando from a note lands: the matching note of ``following``, the next one."""
    if "glissando" not in events[index].articulations:
        return None
    if following is None:
        return None
    return following.notes[min(note_index, len(following.notes) - 1)].pitch.midi


def _times(sound: _Sound, section: int, timeline: Timeline) -> tuple[float, float]:
    """When a sound starts and stops while a section plays."""
    onset = timeline.seconds_in(section, sound.event.onset)
    if sound.grace_rank:
        start = max(0.0, onset - sound.grace_rank * GRACE_SECONDS)
        return start, start + GRACE_SECONDS
    end = timeline.seconds_in(section, sound.event.onset + sound.length)
    marks = sound.event.articulations
    factor = min((LENGTH_FACTORS.get(name, 1.0) for name in marks), default=1.0)
    if "caesura" in marks:  # the time the timeline added is silence
        factor *= float(sound.event.length / (sound.event.length + CAESURA_PAUSE))
    stop = onset + (end - onset) * factor
    if factor == 1.0 and sound.slurred:
        stop += min((end - onset) * LEGATO_SHARE, LEGATO_SECONDS)
    return min(onset + sound.rolled * ARPEGGIO_SECONDS, stop), stop


def _neighbours(staff: Staff, event: Event, pitch: Pitch) -> tuple[int, int]:
    """The pitches a step of the key below and above a note, as MIDI numbers."""
    key = staff.key_at(event.onset)
    below, above = (
        Pitch.from_diatonic(pitch.diatonic + step, key.alteration((pitch.diatonic + step) % 7))
        for step in (-1, 1)
    )
    return below.midi, above.midi


def _sounds(voice: Voice, staff: Staff, trilled: set[int]) -> Iterator[_Sound]:
    """The sounds of one voice: one per pitch, ties joined, rests and skips silent."""
    events = voice.events
    consumed: set[tuple[int, int]] = set()
    joined = _slurred(events)
    next_note = _next_notes(events)
    for index, event in enumerate(events):
        if event.kind is not EventKind.NOTE:
            continue
        if event.grace:
            rank = _grace_rank(events, index)
            yield from (_Sound(event, note.pitch.midi, Fraction(0), rank) for note in event.notes)
            continue
        if event.tremolo_pair == 2:
            continue  # sounded with the first note of its two
        following = next_note[index]
        twin = following if event.tremolo_pair == 1 else None
        rolled = "arpeggio" in event.articulations and event.arpeggio_shape in ("", "up", "down")
        decorated = event.id in trilled or any(
            name == "trill" or name in _ORNAMENTS for name in event.articulations
        )
        upward = sorted(note.pitch.midi for note in event.notes)
        first_to_last = upward[::-1] if event.arpeggio_shape == "down" else upward
        for note_index, note in enumerate(event.notes):
            if (index, note_index) not in consumed:
                length, chain = _tied_length(events, (index, note_index), consumed)
                last = chain[-1]
                if twin is not None:
                    other = twin.notes[min(note_index, len(twin.notes) - 1)].pitch.midi
                    yield _Sound(
                        event, note.pitch.midi, event.length + twin.length, alternates=other
                    )
                    continue
                yield _Sound(
                    event,
                    note.pitch.midi,
                    length,
                    rolled=first_to_last.index(note.pitch.midi) if rolled else 0,
                    neighbours=_neighbours(staff, event, note.pitch) if decorated else (0, 0),
                    slides_to=_slide_target(events, index, note_index, following),
                    slurred=last in joined and not _repeated(next_note[last], note.pitch.midi),
                    tied=tuple(events[later] for later in chain[1:]),
                )


def _slurred(events: Sequence[Event]) -> set[int]:
    """The indexes of the notes a slur joins to the next note: all under it but its last."""
    joined, depth = set(), 0
    for index, event in enumerate(events):
        if event.grace:
            continue  # a grace note is slurred to its main note by its own rule
        starts = event.slur_starts + event.phrase_starts
        depth = max(depth + starts - event.slur_ends - event.phrase_ends, 0)
        if depth and event.kind is EventKind.NOTE:
            joined.add(index)
    return joined


def _next_notes(events: Sequence[Event]) -> list[Event | None]:
    """For each event, the next main note after it in its voice (a rest is passed over).

    Found in one pass from the end, so a voice of many notes is not scanned once for each.
    """
    found: list[Event | None] = [None] * len(events)
    after: Event | None = None
    for index in range(len(events) - 1, -1, -1):
        found[index] = after
        event = events[index]
        if not event.grace and event.kind is EventKind.NOTE:
            after = event
    return found


def _repeated(following: Event | None, pitch: int) -> bool:
    """Whether ``following``, the next note, sounds ``pitch`` again.

    Sounding on into it would end the new note when the old one lets go of the same key.
    """
    return following is not None and any(n.pitch.midi == pitch for n in following.notes)


def _grace_rank(events: Sequence[Event], index: int) -> int:
    """1 for the grace note right before a main note, 2 for the one before it, and so on."""
    rank = 1
    for later in events[index + 1 :]:
        if not later.grace:
            break
        rank += 1
    return rank


def _played(
    sound: _Sound, timeline: Timeline, order: Sequence[Section]
) -> Iterator[tuple[int, _Sound]]:
    """Each time a sound is heard: the section playing, and the sound as it is heard there.

    A tie holds only where playing goes straight on. One cut by a jump stops there, and a note
    tied to, reached by a jump instead of from the note it is tied to, is struck again.
    """
    if not sound.tied or not order:
        for section in timeline.sections_playing(sound.event.onset):
            yield section, sound
        return
    end = sound.event.onset + sound.length
    for number, event in enumerate((sound.event, *sound.tied)):
        for section in timeline.sections_playing(event.onset):
            first, last = section, section
            while first and order[first - 1].end == order[first].start:
                first -= 1
            while last + 1 < len(order) and order[last].end == order[last + 1].start:
                last += 1
            if number and order[first].start <= sound.event.onset:
                continue  # still sounding from the note it is tied to
            length = min(end, order[last].end) - event.onset
            yield section, replace(sound, event=event, length=length)


def _tied_length(
    events: Sequence[Event], place: tuple[int, int], consumed: set[tuple[int, int]]
) -> tuple[Fraction, list[int]]:
    """The length of a note and the notes it is tied to, and the indexes of them all.

    Marks the tied notes as consumed.
    """
    index, note_index = place
    length = events[index].length
    chain = [index]
    while events[index].notes[note_index].tie:
        follower = _tie_follower(events, index, note_index)
        if follower is None:
            break
        consumed.add(follower)
        index, note_index = follower
        length += events[index].length
        chain.append(index)
    return length, chain


def _tie_follower(events: Sequence[Event], index: int, note_index: int) -> tuple[int, int] | None:
    """Where a tie from a note lands: the same pitch in the next main event, if it touches."""
    current = events[index]
    pitch = current.notes[note_index].pitch.midi
    following = next(
        (later for later in range(index + 1, len(events)) if not events[later].grace), None
    )
    if following is None:
        return None
    candidate = events[following]
    if candidate.kind is not EventKind.NOTE or candidate.onset != current.end:
        return None
    for later_index, note in enumerate(candidate.notes):
        if note.pitch.midi == pitch:
            return following, later_index
    return None


class _Loudness:
    """The velocity of each event of a staff, from the dynamics written on it."""

    def __init__(self, staff: Staff, score: Score | None = None) -> None:
        own_marks = {
            event.onset: VELOCITIES[event.dynamic]
            for voice in staff.voices
            for event in voice.events
            if event.dynamic in VELOCITIES
        }
        braced_marks: dict[Fraction, int] = {}
        if score is not None:
            for group in score.groups:
                if group.kind is GroupKind.BRACE and staff.number in group.staves:
                    for other_num in group.staves:
                        if other_num != staff.number and 0 <= other_num < len(score.staves):
                            other_staff = score.staves[other_num]
                            for voice in other_staff.voices:
                                for event in voice.events:
                                    if (
                                        event.dynamic in VELOCITIES
                                        and event.onset not in own_marks
                                        and event.onset not in braced_marks
                                    ):
                                        braced_marks[event.onset] = VELOCITIES[event.dynamic]
        combined = {**braced_marks, **own_marks}
        self._ramps = _ramps(staff, combined)
        sorted_marks = sorted(combined.items())
        self._positions = [position for position, _ in sorted_marks]
        self._levels = [level for _, level in sorted_marks]
        self._ramp_starts = [ramp[0] for ramp in self._ramps]
        self._ramp_reach = list(accumulate((ramp[1] for ramp in self._ramps), max))

    def at(self, event: Event) -> int:
        """The velocity of an event: its own accent, or the last dynamic at or before it."""
        if event.dynamic in ACCENTS:
            return ACCENTS[event.dynamic]
        index = bisect_right(self._positions, event.onset) - 1
        level = self._levels[index] if index >= 0 else DEFAULT_VELOCITY
        ramp = bisect_right(self._ramp_starts, event.onset) - 1  # the last begun wins
        while ramp >= 0 and self._ramp_reach[ramp] > event.onset:
            start, end, first, last = self._ramps[ramp]
            if event.onset < end:
                level = round(first + (last - first) * float((event.onset - start) / (end - start)))
                break
            ramp -= 1
        stress = max((STRESS.get(name, 0) for name in event.articulations), default=0)
        return min(level + stress, 127)


def _ramps(staff: Staff, marks: dict[Fraction, int]) -> list[tuple[Fraction, Fraction, int, int]]:
    """Each hairpin of a staff as its start, end and the velocities it runs between.

    A hairpin ends on the dynamic written where it ends; without one it moves a fixed step,
    and that level, added to ``marks``, holds until the next dynamic.
    """
    spans: list[tuple[Fraction, Fraction, str]] = []
    for voice in staff.voices:
        running: tuple[Fraction, str] | None = None
        for event in voice.events:
            if running and (event.hairpin_end or event.hairpin_start):
                spans.append((running[0], event.onset, running[1]))
                running = None
            if event.hairpin_start:
                running = (event.onset, event.hairpin_start)
    ramps = []
    positions = sorted(marks)
    for start, end, kind in sorted(spans):
        if end <= start:
            continue
        before = bisect_right(positions, start)
        first = marks[positions[before - 1]] if before else DEFAULT_VELOCITY
        step = HAIRPIN_STEP if kind == "cresc" else -HAIRPIN_STEP
        if end not in marks:
            insort(positions, end)
        last = marks.setdefault(end, max(16, min(first + step, 127)))
        ramps.append((start, end, first, last))
    return ramps
