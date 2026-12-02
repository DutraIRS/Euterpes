r"""From the syntax tree to the score model.

The interpreter walks the music with a running position and a description of where it is:
which staff and voice, which pitch mode, inside which tuplets and transpositions. It decides
what LilyPond decides while it runs the music: the octave of a note in ``\relative`` mode,
which voice a note belongs to, where repeats and bars fall.
"""

from __future__ import annotations

from bisect import bisect_right
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from fractions import Fraction
from typing import Any

from euterpes.core.bars import build_bars
from euterpes.core.duration import Duration
from euterpes.core.general_midi import program_of
from euterpes.core.jumps import find_jump, with_jump
from euterpes.core.lilypond.parser import GROUP_CONTEXTS, STAFF_CONTEXTS
from euterpes.core.lilypond.syntax import (
    BarCheckNode,
    BarNode,
    CadenzaNode,
    ChangeNode,
    ClefNode,
    ContextNode,
    Diagnostic,
    GraceNode,
    HiddenNotesNode,
    KeyNode,
    LyricsNode,
    LyricToken,
    MarkNode,
    Marks,
    ModeNode,
    Node,
    NoteNode,
    NoteSyntax,
    OctaveCheckNode,
    OttavaNode,
    PartialNode,
    PitchMode,
    PitchSyntax,
    RepeatNode,
    RestNode,
    SequentialNode,
    Severity,
    ShortInstrumentNameNode,
    SimultaneousNode,
    SlurSideNode,
    SpannerTextNode,
    StemNode,
    TempoNode,
    TimeNode,
    TransposeNode,
    TranspositionNode,
    TupletNode,
    TupletStyleNode,
    VoiceNumberNode,
)
from euterpes.core.lilypond.token_reader import ParsedFile
from euterpes.core.lyrics import singable
from euterpes.core.model import (
    DEFAULT_TIME,
    Bar,
    Barline,
    Clef,
    ClefChange,
    Event,
    EventKind,
    GroupKind,
    KeyChange,
    LyricLine,
    Note,
    Score,
    Section,
    Span,
    Staff,
    StaffGroup,
    Syllable,
    TempoMark,
    TextMark,
    TimeChange,
    TimeSignature,
    Tuplet,
    Voice,
    Volta,
    change_at,
)
from euterpes.core.pitch import C_MAJOR, STEPS_PER_OCTAVE, Interval, Key, Pitch
from euterpes.core.repeats import Repeat, joined
from euterpes.core.text import N_

MIDDLE_C_MIDI = 60
r"""The MIDI number of c', which a staff's ``\transposition`` is measured from."""

ABSOLUTE_OCTAVE = 3
"""The octave of a note name without marks: ``c`` is C3, ``c'`` middle C."""

RELATIVE_START = Pitch(3, 0, 3)
r"""Where ``\relative`` without a pitch starts: from F3 the first note reads as absolute."""

_BRACES = frozenset({"PianoStaff", "GrandStaff"})
_NEAREST = STEPS_PER_OCTAVE // 2  # a fourth: the furthest a relative note may lie


def interpret(parsed: ParsedFile) -> tuple[Score, dict[int, NoteSyntax]]:
    """The score of a parsed file and the syntax of each of its events, by event id.

    Diagnostics found while interpreting are added to ``parsed.diagnostics``.
    """
    score, syntax = _Interpreter(parsed.diagnostics).run(parsed.music, parsed.header)
    shown = replace(
        score,
        paragraphs=tuple(parsed.paragraphs),
        paragraph_padding=parsed.paragraph_padding,
        tempo_shown=parsed.tempo_shown,
        accidental_style=parsed.accidental_style,
        numeric_time=parsed.numeric_time,
    )
    if parsed.remove_empty:
        first = parsed.remove_empty == "all"
        staves = tuple(
            replace(staff, remove_empty=True, remove_first=staff.remove_first or first)
            for staff in shown.staves
        )
        shown = replace(shown, staves=staves)
    return shown, syntax


class _Voice:
    """A voice context: the events written into it, in lanes that never overlap.

    Notes that start together with the same length are merged into a chord, as LilyPond does
    for simultaneous notes in one voice. Anything else that overlaps goes to a further lane.
    """

    def __init__(self, name: str) -> None:
        self.name = name
        self.number = 0
        self.stem = 0
        r"""The stem direction asked for by ``\stemUp`` or ``\stemDown``; 0 when free."""
        self.slur_side = 0
        r"""The side asked for by ``\slurUp`` or ``\slurDown``; 0 when free."""
        self.hidden = False
        r"""Whether ``\hideNotes`` is in force: the notes sound but are not drawn."""
        self.tuplet_number = True
        self.tuplet_bracket = True
        self.spanner_text = ""
        r"""The words ``\startTextSpan`` begins a line with, as last set."""
        self.next_tuplet: dict[str, bool] = {}
        r"""What ``\once`` asks of the next tuplet only."""
        self._lanes: dict[int, list[list[Event]]] = {}

    def add(self, event: Event) -> bool:
        """Add an event. Returns False when it was merged into a chord already there."""
        lanes = self._lanes.setdefault(self.number, [])
        for lane in lanes:
            placed = _place(lane, event)
            if placed is not None:
                return placed
        lanes.append([event])
        return True

    def build(self) -> Iterator[Voice]:
        """The model voices of this context: one per number and lane."""
        for number, lanes in self._lanes.items():
            for lane in lanes:
                yield Voice(number, tuple(lane))

    @property
    def empty(self) -> bool:
        """Whether nothing was written into this voice."""
        return not any(self._lanes.values())

    def event_ids(self) -> list[int]:
        """The ids of every event of this voice, in time order."""
        events = [event for lanes in self._lanes.values() for lane in lanes for event in lane]
        return [event.id for event in sorted(events, key=lambda event: (event.onset, event.id))]


def _place(lane: list[Event], event: Event) -> bool | None:
    """Put an event in a lane: True if appended, False if merged, None if it does not fit."""
    if not lane or lane[-1].end <= event.onset:
        lane.append(event)
        return True
    for index in range(len(lane) - 1, -1, -1):
        existing = lane[index]
        if existing.onset < event.onset:
            break
        if existing.onset == event.onset and _mergeable(existing, event):
            lane[index] = replace(existing, notes=existing.notes + event.notes)
            return False
    return None


def _mergeable(first: Event, second: Event) -> bool:
    return (
        first.kind is EventKind.NOTE
        and second.kind is EventKind.NOTE
        and first.length == second.length
        and first.duration == second.duration
        and first.grace == second.grace
        and first.tuplets == second.tuplets
        and first.hidden == second.hidden
    )


class _Staff:
    """A staff context: its voices, clefs and keys."""

    def __init__(self, name: str, implicit: bool = False) -> None:
        self.name = name
        self.implicit = implicit
        self.remove_empty = False
        self.remove_first = False
        self.instrument = ""
        self.short_instrument = ""
        self.sounding = 0
        self.sounding_changes: dict[Fraction, int] = {}
        self.program: int | None = None
        self.clefs: dict[Fraction, Clef] = {}
        self.keys: dict[Fraction, Key] = {}
        self.ottavas: dict[Fraction, int] = {}
        r"""The octaves ``\ottava`` prints the notes lower (1 is 8va), by where it is asked."""
        self.default = _Voice("")
        self.waiting: list[tuple[Fraction, tuple[TextMark, ...]]] = []
        r"""The words of ``\mark`` and where they stand, for the next note from there on."""
        self.voices: list[_Voice] = [self.default]
        self._named: dict[str, _Voice] = {}

    def voice(self, name: str = "", number: int | None = None) -> _Voice:
        """The voice of this name, made if it is new; a nameless call makes a new voice."""
        found = self._named.get(name) if name else None
        if found is None:
            found = _Voice(name)
            self.voices.append(found)
            if name:
                self._named[name] = found
        if number is not None:
            found.number = number
        return found

    @property
    def empty(self) -> bool:
        """Whether nothing was written on this staff."""
        return all(voice.empty for voice in self.voices)

    def named(self, name: str) -> _Voice | None:
        """The voice of this name on this staff, or None."""
        return self._named.get(name)

    def take_waiting(self, onset: Fraction) -> tuple[TextMark, ...]:
        """The words waiting for a note that starts here or later, which now has them."""
        due = tuple(text for place, texts in self.waiting if place <= onset for text in texts)
        self.waiting = [(place, texts) for place, texts in self.waiting if place > onset]
        return due

    def place_waiting(self) -> None:
        r"""Words of a ``\mark`` with no note after it go on the last note."""
        for place, texts in self.waiting:
            self.mark_last(texts=texts, position=place)
        self.waiting = []

    def mark_last(
        self,
        position: Fraction,
        articulations: tuple[str, ...] = (),
        texts: tuple[TextMark, ...] = (),
    ) -> bool:
        """Add a mark to the final note ending by a position."""
        candidates = [
            (event.end, event.onset, voice, lanes, index, event)
            for voice in self.voices
            for voice_lanes in voice._lanes.values()
            for lanes in voice_lanes
            for index, event in enumerate(lanes)
            if event.kind is EventKind.NOTE and event.end <= position
        ]
        if not candidates:
            return False
        _end, _onset, _voice, lanes, index, event = max(
            candidates, key=lambda item: (item[0] == position, item[0], item[1])
        )
        lanes[index] = replace(
            event,
            articulations=event.articulations + articulations,
            texts=event.texts + texts,
        )
        return True

    def build(self, number: int) -> Staff:
        """The model staff, numbered as it will appear in the score."""
        clefs = (
            self.clefs if Fraction(0) in self.clefs else {Fraction(0): Clef.TREBLE, **self.clefs}
        )
        keys = self.keys if Fraction(0) in self.keys else {Fraction(0): C_MAJOR, **self.keys}
        return Staff(
            number=number,
            name=self.name,
            remove_empty=self.remove_empty or self.remove_first,
            remove_first=self.remove_first,
            instrument=self.instrument,
            short_instrument=self.short_instrument,
            sounding=self.sounding,
            sounding_changes=tuple(sorted(self.sounding_changes.items())),
            program=self.program,
            voices=tuple(
                self._displaced(voice) for context in self.voices for voice in context.build()
            ),
            clefs=tuple(ClefChange(at, clef) for at, clef in sorted(clefs.items())),
            keys=tuple(KeyChange(at, key) for at, key in sorted(keys.items())),
        )

    def _displaced(self, voice: Voice) -> Voice:
        r"""A voice with each note under the ``\ottava`` in force on the staff where it starts."""
        if not self.ottavas:
            return voice
        places = sorted(self.ottavas)
        events = []
        for event in voice.events:
            found = bisect_right(places, event.onset)
            shift = self.ottavas[places[found - 1]] if found else 0
            events.append(replace(event, ottava=shift))
        return replace(voice, events=tuple(events))


@dataclass(frozen=True, slots=True)
class _Value:
    """What an event is, beyond where it stands: its kind, lengths and notes.

    Attributes:
        kind: A note, a rest or a spacer.
        length: How long it sounds, tuplets and grace applied.
        duration: The note value written.
        notes: Its pitches, for a note.
    """

    kind: EventKind
    length: Fraction
    duration: Duration
    notes: tuple[Note, ...] = ()


@dataclass(frozen=True, slots=True)
class _Where:
    """Where the walk is: the contexts and settings that apply to the music being read."""

    staff: _Staff | None = None
    voice: _Voice | None = None
    group: list[_Staff] | None = None
    mode: PitchMode = PitchMode.ABSOLUTE
    fixed_octave: int = ABSOLUTE_OCTAVE
    tuplets: tuple[Tuplet, ...] = ()
    scale: Fraction = Fraction(1)
    grace: bool = False
    grace_slash: bool = False
    grace_slur: bool = False
    transpositions: tuple[Interval, ...] = ()
    pair: int = 0
    """Inside a two-note tremolo: how many times its two notes repeat."""


class _Interpreter:
    """One run over the music of a file."""

    def __init__(self, diagnostics: list[Diagnostic]) -> None:
        self._diagnostics = diagnostics
        self._staves: list[_Staff] = []
        self._implicit: _Staff | None = None
        self._moved: dict[_Voice, _Voice] = {}
        self._groups: list[tuple[GroupKind, list[_Staff]]] = []
        self._times: dict[Fraction, TimeSignature] = {}
        self._tempos: list[TempoMark] = []
        self._pickup: Fraction | None = None
        self._barlines: dict[Fraction, Barline] = {}
        self._cadenzas: dict[Fraction, bool] = {}
        self._checks: dict[Span, Fraction] = {}
        self._repeats: list[Repeat] = []
        self._syntax: dict[int, NoteSyntax] = {}
        self._reference = RELATIVE_START
        self._last_chord: tuple[Pitch, ...] = ()
        self._next_id = 0
        self._next_tuplet = 0
        self._last_voice: _Voice | None = None
        self._lyric_requests: list[tuple[_Voice | str, LyricsNode]] = []
        self._pair_place = 0

    def run(
        self, music: Node | None, header: dict[str, str]
    ) -> tuple[Score, dict[int, NoteSyntax]]:
        if music is not None:
            self._walk(music, _Where(), Fraction(0))
        return self._assemble(header), self._syntax

    def _walk(self, node: Node, where: _Where, position: Fraction) -> Fraction:
        """Interpret a node at a position and return the position after it."""
        handler: Callable[[_Interpreter, Any, _Where, Fraction], Fraction] = _HANDLERS[type(node)]
        return handler(self, node, where, position)

    def _report(self, severity: Severity, message: str, span: Span, **values: str) -> None:
        self._diagnostics.append(Diagnostic(severity, message, tuple(values.items()), span))

    # Contexts ------------------------------------------------------------------------------

    def _staff_for(self, where: _Where) -> _Staff:
        if where.staff is not None:
            return where.staff
        if self._implicit is None:
            self._implicit = _Staff("", implicit=True)
            self._staves.append(self._implicit)
        return self._implicit

    def _home_voice(self, where: _Where) -> _Voice:
        return where.voice if where.voice is not None else self._staff_for(where).default

    def _voice_for(self, where: _Where) -> _Voice:
        """The voice music goes into: its own, or where a staff change has moved it."""
        home = self._home_voice(where)
        return self._moved.get(home, home)

    def _sequential(self, node: SequentialNode, where: _Where, position: Fraction) -> Fraction:
        for item in node.items:
            position = self._walk(item, where, position)
        return position

    def _short_instrument_name(
        self, node: ShortInstrumentNameNode, where: _Where, position: Fraction
    ) -> Fraction:
        if position == 0:
            self._staff_for(where).short_instrument = node.name
        return position

    def _octave_check(self, node: OctaveCheckNode, where: _Where, position: Fraction) -> Fraction:
        if where.mode is PitchMode.RELATIVE:
            self._reference = _absolute(node.pitch)
        return position

    def _change(self, node: ChangeNode, where: _Where, position: Fraction) -> Fraction:
        r"""``\change Staff``: from here on the voice is written on the named staff.

        Like LilyPond, the change belongs to the voice, not to the braces it is written in, so a
        shortcut such as ``cu = { \change Staff = "upper" }`` works where it is used.
        """
        if node.kind not in STAFF_CONTEXTS:
            return position
        home = self._home_voice(where)
        staff = self._staff_named(node.name, None)
        if staff is self._staff_for(where):
            self._moved.pop(home, None)
        else:
            self._moved[home] = staff.voice(home.name, home.number)
        return position

    def _simultaneous(self, node: SimultaneousNode, where: _Where, position: Fraction) -> Fraction:
        ends = [position]
        if not node.voices:
            ends += [self._walk(item, where, position) for group in node.groups for item in group]
            return max(ends)
        staff = self._staff_for(where)
        for index, group in enumerate(node.groups):
            inner = replace(where, staff=staff, voice=staff.voice(str(index + 1), index + 1))
            ends += [self._walk(item, inner, position) for item in group]
        return max(ends)

    def _context(self, node: ContextNode, where: _Where, position: Fraction) -> Fraction:
        if node.body is None:
            return position
        if node.kind in STAFF_CONTEXTS:
            staff = self._staff_named(node.name, where.group)
            staff.remove_empty = staff.remove_empty or bool(node.removal)
            staff.remove_first = staff.remove_first or node.removal == "all"
            staff.instrument = node.instrument or staff.instrument
            staff.short_instrument = node.short_instrument or staff.short_instrument
            own = program_of(node.sound)
            staff.program = staff.program if own is None else own
            return self._walk(node.body, replace(where, staff=staff, voice=staff.default), position)
        if node.kind in GROUP_CONTEXTS:
            members: list[_Staff] = []
            end = self._walk(node.body, replace(where, group=members), position)
            shared = program_of(node.sound)  # a piano's brace names the sound of both staves
            for member in members:
                member.program = shared if member.program is None else member.program
            if members:
                kind = GroupKind.BRACE if node.kind in _BRACES else GroupKind.BRACKET
                self._groups.append((kind, members))
            if where.group is not None:
                where.group.extend(members)
            return end
        if node.kind in ("Voice", "CueVoice"):
            staff = self._staff_for(where)
            voice = staff.voice(node.name)
            return self._walk(node.body, replace(where, staff=staff, voice=voice), position)
        return self._walk(node.body, where, position)

    def _staff_named(self, name: str, group: list[_Staff] | None) -> _Staff:
        """The staff of this name if there is one already, otherwise a new staff."""
        staff = next((item for item in self._staves if name and item.name == name), None)
        if staff is None:
            staff = _Staff(name)
            self._staves.append(staff)
        if group is not None and staff not in group:
            group.append(staff)  # also a staff a \change named before it was written
        return staff

    def _voice_number(self, node: VoiceNumberNode, where: _Where, position: Fraction) -> Fraction:
        self._voice_for(where).number = node.number
        return position

    def _stem(self, node: StemNode, where: _Where, position: Fraction) -> Fraction:
        self._voice_for(where).stem = node.direction
        return position

    def _hidden_notes(self, node: HiddenNotesNode, where: _Where, position: Fraction) -> Fraction:
        self._home_voice(where).hidden = node.hidden
        return position

    def _ottava(self, node: OttavaNode, where: _Where, position: Fraction) -> Fraction:
        self._staff_for(where).ottavas[position] = node.shift
        return position

    # Pitch modes and transformations ------------------------------------------------------

    def _mode(self, node: ModeNode, where: _Where, position: Fraction) -> Fraction:
        saved = self._reference
        start = _absolute(node.start) if node.start else None
        if node.mode is PitchMode.RELATIVE:
            self._reference = start or RELATIVE_START
        octave = start.octave if start else ABSOLUTE_OCTAVE
        inner = replace(where, mode=node.mode, fixed_octave=octave)
        end = self._walk(node.body, inner, position) if node.body else position
        self._reference = saved
        return end

    def _transpose(self, node: TransposeNode, where: _Where, position: Fraction) -> Fraction:
        interval = Interval.between(_absolute(node.origin), _absolute(node.target))
        inner = replace(where, transpositions=(*where.transpositions, interval))
        return self._walk(node.body, inner, position) if node.body else position

    def _tuplet(self, node: TupletNode, where: _Where, position: Fraction) -> Fraction:
        home = self._home_voice(where)
        once, home.next_tuplet = home.next_tuplet, {}
        tuplet = Tuplet(
            self._next_tuplet,
            node.numerator,
            node.denominator,
            not node.hidden and once.get("number", home.tuplet_number),
            False if node.hidden else once.get("bracket", home.tuplet_bracket),
        )
        self._next_tuplet += 1
        scale = where.scale * tuplet.ratio
        inner = replace(where, tuplets=(*where.tuplets, tuplet), scale=scale)
        return self._walk(node.body, inner, position) if node.body else position

    def _slur_side(self, node: SlurSideNode, where: _Where, position: Fraction) -> Fraction:
        self._home_voice(where).slur_side = node.side
        return position

    def _spanner_text(self, node: SpannerTextNode, where: _Where, position: Fraction) -> Fraction:
        self._home_voice(where).spanner_text = node.text.strip()
        return position

    def _tuplet_style(self, node: TupletStyleNode, where: _Where, position: Fraction) -> Fraction:
        home = self._home_voice(where)
        asked = {"number": node.number, "bracket": node.bracket}
        for name, shown in asked.items():
            if shown is None:
                continue
            if node.once:
                home.next_tuplet[name] = shown
            elif name == "number":
                home.tuplet_number = shown
            else:
                home.tuplet_bracket = shown
        return position

    def _mark(self, node: MarkNode, where: _Where, position: Fraction) -> Fraction:
        staff = self._staff_for(where)
        if node.articulations:  # a sign over the last note's end, such as a closing fermata
            staff.mark_last(position, articulations=node.articulations)
        if node.texts:  # words stand where they are written: over what comes next
            staff.waiting.append((position, node.texts))
        return position

    def _grace(self, node: GraceNode, where: _Where, position: Fraction) -> Fraction:
        if node.body is not None:
            inner = replace(where, grace=True, grace_slash=node.slashed, grace_slur=node.slurred)
            self._walk(node.body, inner, position)
        return position

    def _repeat(self, node: RepeatNode, where: _Where, position: Fraction) -> Fraction:
        if node.kind in ("unfold", "percent", "tremolo"):
            return self._unfold(node, where, position)
        body_end = self._walk(node.body, where, position) if node.body else position
        endings = []
        cursor = body_end
        for alternative in node.alternatives:
            end = self._walk(alternative, where, cursor)
            endings.append((cursor, end))
            cursor = end
        self._repeats.append(Repeat(position, body_end, tuple(endings), node.count))
        return cursor

    def _unfold(self, node: RepeatNode, where: _Where, position: Fraction) -> Fraction:
        """Write a repeat out: the body and the right ending, once per pass."""
        if node.kind == "tremolo" and _two_notes(node) is not None and not where.grace:
            self._pair_place = 0
            return self._walk(node.body, replace(where, pair=node.count), position)  # type: ignore[arg-type]
        layout = Repeat(
            position, position, tuple((position, position) for _ in node.alternatives), node.count
        )
        for number in range(layout.passes):
            if node.body is not None:
                position = self._walk(node.body, where, position)
            if node.alternatives:
                position = self._walk(node.alternatives[layout.ending_of(number)], where, position)
        return position

    # Settings ------------------------------------------------------------------------------

    def _time(self, node: TimeNode, where: _Where, position: Fraction) -> Fraction:
        self._times[position] = node.time
        return position

    def _key(self, node: KeyNode, where: _Where, position: Fraction) -> Fraction:
        self._staff_for(where).keys[position] = Key.from_tonic(_absolute(node.tonic), node.mode)
        return position

    def _transposition(
        self, node: TranspositionNode, where: _Where, position: Fraction
    ) -> Fraction:
        staff = self._staff_for(where)
        semitones = _absolute(node.pitch).midi - MIDDLE_C_MIDI
        if position == 0:
            staff.sounding = semitones
        staff.sounding_changes[position] = semitones
        return position

    def _clef(self, node: ClefNode, where: _Where, position: Fraction) -> Fraction:
        self._staff_for(where).clefs[position] = node.clef
        return position

    def _tempo(self, node: TempoNode, where: _Where, position: Fraction) -> Fraction:
        beat = node.beat or Fraction(1, 4)
        self._tempos.append(TempoMark(position, beat, node.per_minute, node.text))
        return position

    def _partial(self, node: PartialNode, where: _Where, position: Fraction) -> Fraction:
        if position == 0:
            self._pickup = node.length
        else:
            message = N_("A pickup bar is only read at the start of the piece")
            self._report(Severity.WARNING, message, node.span)
        return position

    def _bar(self, node: BarNode, where: _Where, position: Fraction) -> Fraction:
        self._barlines[position] = node.barline
        return position

    def _cadenza(self, node: CadenzaNode, where: _Where, position: Fraction) -> Fraction:
        self._cadenzas.setdefault(position, node.begins)
        return position

    def _bar_check(self, node: BarCheckNode, where: _Where, position: Fraction) -> Fraction:
        if not where.grace:
            self._checks.setdefault(node.span, position)
        return position

    # Notes and rests -----------------------------------------------------------------------

    def _note(self, node: NoteNode, where: _Where, position: Fraction) -> Fraction:
        reference = self._reference
        pitches = self._last_chord if node.repeat else self._pitches(node, where)
        if node.repeat and not pitches:
            self._report(Severity.ERROR, N_("q has no chord before it to repeat"), node.span)
        if node.chord and not node.repeat:
            self._last_chord = pitches
        length = Fraction(0) if where.grace else node.duration.length * where.scale
        shape = node.duration
        if where.pair:  # the two notes of a tremolo each last as long as all its repeats of one
            length *= where.pair
            shape = Duration.from_length(node.duration.length * where.pair) or shape
        kind = EventKind.NOTE if pitches and not node.rest else EventKind.REST
        notes = tuple(_note(pitch, node, index) for index, pitch in enumerate(pitches))
        event = self._event(node, where, position, _Value(kind, length, shape, notes))
        self._add(event, where, self._syntax_of(node, where, reference))
        return position + length

    def _rest(self, node: RestNode, where: _Where, position: Fraction) -> Fraction:
        duration = node.duration
        count = 1
        if node.kind is EventKind.MEASURE_REST and duration.multiplier.denominator == 1:
            count = int(duration.multiplier)
            duration = Duration(duration.log2, duration.dots)
        syntax = self._syntax_of(node, where, self._reference)
        for _ in range(count):
            length = Fraction(0) if where.grace else duration.length * where.scale
            value = _Value(node.kind, length, duration)
            self._add(self._event(node, where, position, value), where, syntax)
            position += length
        return position

    def _next_in_pair(self, where: _Where, value: _Value) -> int:
        """1 for the first note of a two-note tremolo, 2 for the second, 0 outside one."""
        if not where.pair or value.kind is not EventKind.NOTE:
            return 0
        self._pair_place += 1
        return self._pair_place

    def _event(
        self, node: NoteNode | RestNode, where: _Where, position: Fraction, value: _Value
    ) -> Event:
        marks = node.marks
        event = Event(
            id=self._next_id,
            kind=value.kind,
            onset=position,
            length=value.length,
            duration=value.duration,
            notes=value.notes if value.kind is EventKind.NOTE else (),
            tuplets=where.tuplets,
            grace=where.grace,
            grace_slash=where.grace_slash,
            grace_slur=where.grace_slur,
            beam=marks.beam,
            slur_starts=marks.slur_starts,
            slur_ends=marks.slur_ends,
            slur_voice=id(self._home_voice(where)),
            slur_side=self._home_voice(where).slur_side,
            articulations=marks.articulations,
            dynamic=marks.dynamic,
            hairpin_start=marks.hairpin_start,
            hairpin_end=marks.hairpin_end,
            texts=marks.texts,
            pedal=marks.pedal,
            trill_span=marks.trill_span,
            text_span=tuple(
                f"start:{self._home_voice(where).spanner_text}" if each == "start" else each
                for each in marks.text_span
            ),
            hairpin_text=marks.hairpin_text,
            tremolo=_tremolo_of(node, where, marks, value),
            tremolo_pair=self._next_in_pair(where, value),
            span=node.span,
            stem=self._voice_for(where).stem,
            hidden=self._home_voice(where).hidden,
        )
        self._next_id += 1
        return event

    def _add(self, event: Event, where: _Where, syntax: NoteSyntax) -> None:
        voice = self._voice_for(where)
        staff = self._staff_for(where)
        if staff.waiting and event.kind is not EventKind.SKIP and not event.grace:
            event = replace(event, texts=event.texts + staff.take_waiting(event.onset))
        if voice.add(event):
            self._syntax[event.id] = syntax
        self._last_voice = voice

    def _lyrics(self, node: LyricsNode, _where: _Where, position: Fraction) -> Fraction:
        """Keep a line of lyrics for its voice: named, or the one written just before."""
        target: _Voice | str | None = node.voice or self._last_voice
        if target is None:
            self._report(Severity.WARNING, N_("These lyrics have no music before them"), node.span)
        else:
            self._lyric_requests.append((target, node))
        return position

    def _named_voice(self, name: str) -> _Voice | None:
        return next((v for staff in self._staves if (v := staff.named(name)) is not None), None)

    def _sing(self, staves: list[Staff]) -> tuple[list[Staff], tuple[LyricLine, ...]]:
        """Put each line of lyrics on the notes of its voice; keep the lines for editing."""
        events = {e.id: e for staff in staves for voice in staff.voices for e in voice.events}
        sung: dict[int, list[Syllable]] = {}
        lines: list[LyricLine] = []
        verses: dict[int, int] = {}
        for target, node in self._lyric_requests:
            voice = self._named_voice(target) if isinstance(target, str) else target
            if voice is None:
                message = N_("There is no voice called {name} to sing these lyrics to")
                self._report(Severity.WARNING, message, node.span, name=str(target))
                continue
            notes = singable([events[i] for i in voice.event_ids() if i in events])
            verse = verses.get(id(voice), 0)
            verses[id(voice)] = verse + 1
            syllables = _align(node.tokens, len(notes), verse)
            lines.append(LyricLine(node.body, tuple(e.id for e in notes), syllables, verse))
            for event, syllable in zip(notes, syllables, strict=True):
                if syllable is not None:
                    sung.setdefault(event.id, []).append(syllable)
        return [_with_lyrics(staff, sung) for staff in staves], tuple(lines)

    def _syntax_of(self, node: NoteNode | RestNode, where: _Where, reference: Pitch) -> NoteSyntax:
        relative = where.mode is PitchMode.RELATIVE
        return NoteSyntax(
            span=node.span,
            pitches=node.pitches if isinstance(node, NoteNode) else (),
            duration_span=node.duration_span,
            duration=node.duration,
            mode=where.mode,
            reference=reference if relative else None,
            language=node.language,
            chord=isinstance(node, NoteNode) and node.chord,
            duration_at=node.duration_at,
            fixed_octave=where.fixed_octave,
            transpositions=where.transpositions,
        )

    def _pitches(self, node: NoteNode, where: _Where) -> tuple[Pitch, ...]:
        """The sounding pitches of a note or chord, moving the relative reference on."""
        resolved: list[Pitch] = []
        reference = self._reference
        for written in node.pitches:
            pitch = self._checked(written, self._resolve(written, where, reference))
            resolved.append(pitch)
            reference = pitch
        if where.mode is PitchMode.RELATIVE and resolved:
            self._reference = resolved[0]
        return tuple(self._transposed(pitch, where, node.span) for pitch in resolved)

    def _resolve(self, written: PitchSyntax, where: _Where, reference: Pitch) -> Pitch:
        if where.mode is PitchMode.ABSOLUTE:
            return Pitch(written.step, written.alter, ABSOLUTE_OCTAVE + written.marks)
        if where.mode is PitchMode.FIXED:
            return Pitch(written.step, written.alter, where.fixed_octave + written.marks)
        return relative_pitch(reference, written.step, written.alter, written.marks)

    def _checked(self, written: PitchSyntax, pitch: Pitch) -> Pitch:
        """The pitch after its octave check, if it has one."""
        if written.check is None or pitch.octave == ABSOLUTE_OCTAVE + written.check:
            return pitch
        self._report(Severity.WARNING, N_("Octave check failed; corrected"), written.name_span)
        return Pitch(pitch.step, pitch.alter, ABSOLUTE_OCTAVE + written.check)

    def _transposed(self, pitch: Pitch, where: _Where, span: Span) -> Pitch:
        for interval in where.transpositions:
            try:
                pitch = pitch.transposed(interval)
            except ValueError:
                message = N_("Transposing needs more than a double accidental; not transposed")
                self._report(Severity.WARNING, message, span)
        return pitch

    # The score -----------------------------------------------------------------------------

    def _assemble(self, header: dict[str, str]) -> Score:
        staves = [staff for staff in self._staves if not (staff.implicit and staff.empty)]
        for context in staves:
            context.place_waiting()
        built = [
            replace(
                staff,
                voices=tuple(
                    replace(voice, events=_close_hairpins(voice.events)) for voice in staff.voices
                ),
            )
            for staff in (context.build(number) for number, context in enumerate(staves))
        ]
        built, lyrics = self._sing(built)
        length = max(
            (event.end for staff in built for voice in staff.voices for event in voice.events),
            default=Fraction(0),
        )
        times = self._time_changes()
        sections, straight, voltas, signs = self._repeat_structure(length)
        lines = {**signs, **self._barlines}
        bars = build_bars(
            times,
            length,
            self._pickup,
            lines,
            _cadenza_spans(self._cadenzas, length, times, lines),
        )
        self._check_bars(bars, length)
        events = [event for staff in built for voice in staff.voices for event in voice.events]
        sections = with_jump(sections, straight, find_jump(events, bars, length))
        numbers = {id(staff): number for number, staff in enumerate(staves)}
        groups = tuple(
            StaffGroup(
                kind, tuple(numbers[id(member)] for member in members if id(member) in numbers)
            )
            for kind, members in self._groups
        )
        self._link_syntax(built)
        return Score(
            staves=tuple(built),
            groups=tuple(group for group in groups if group.staves),
            times=times,
            tempos=tuple(sorted(self._tempos, key=lambda mark: mark.position)),
            bars=bars,
            play_order=sections,
            voltas=voltas,
            inner_signs=_inside_bars(signs, bars),
            header=tuple(header.items()),
            lyrics=lyrics,
        )

    def _time_changes(self) -> tuple[TimeChange, ...]:
        changes = dict(self._times)
        changes.setdefault(Fraction(0), DEFAULT_TIME)
        return tuple(TimeChange(at, time) for at, time in sorted(changes.items()))

    def _repeat_structure(
        self, length: Fraction
    ) -> tuple[
        tuple[Section, ...], tuple[Section, ...], tuple[Volta, ...], dict[Fraction, Barline]
    ]:
        """The play order, the same without repeats, the volta brackets and the repeat signs."""
        sections: list[Section] = []
        straight: list[Section] = []
        voltas: list[Volta] = []
        signs: dict[Fraction, Barline] = {}
        cursor = Fraction(0)
        for repeat in self._outer_repeats():
            if repeat.start > cursor:
                sections.append(Section(cursor, repeat.start))
                straight.append(Section(cursor, repeat.start))
            sections.extend(repeat.sections())
            straight.extend(repeat.once())
            voltas.extend(repeat.voltas())
            for position, sign in repeat.barlines().items():
                signs[position] = _combined(signs.get(position), sign)
            cursor = repeat.end
        if cursor < length:
            sections.append(Section(cursor, length))
            straight.append(Section(cursor, length))
        return joined(sections), joined(straight), tuple(voltas), signs

    def _outer_repeats(self) -> list[Repeat]:
        """The repeats that are not inside another, in order. Inner ones are played once."""
        outer: list[Repeat] = []
        for repeat in sorted(set(self._repeats), key=lambda item: (item.start, -item.end)):
            if outer and repeat.start < outer[-1].end:
                continue
            outer.append(repeat)
        return outer

    def _check_bars(self, bars: tuple[Bar, ...], length: Fraction) -> None:
        lines = {bar.start for bar in bars} | {length}
        for span, position in self._checks.items():
            if position not in lines:
                message = N_("Bar check failed: the bar is not full here")
                self._report(Severity.WARNING, message, span)

    def _link_syntax(self, staves: list[Staff]) -> None:
        """Tell each event's syntax which event follows it in its voice."""
        for staff in staves:
            for voice in staff.voices:
                for event, following in zip(voice.events, voice.events[1:], strict=False):
                    if event.id in self._syntax:
                        self._syntax[event.id] = replace(
                            self._syntax[event.id], next_event=following.id
                        )


def relative_pitch(reference: Pitch, step: int, alter: int, marks: int) -> Pitch:
    """The pitch a note name means in relative mode, as LilyPond reads it.

    The octave is the one that puts the note a fourth or less from the reference, counting
    steps and ignoring accidentals; then each octave mark moves it an octave.
    """
    distance = (step - reference.step) % STEPS_PER_OCTAVE
    if distance > _NEAREST:
        distance -= STEPS_PER_OCTAVE
    target = Pitch.from_diatonic(reference.diatonic + distance)
    return Pitch(step, alter, target.octave + marks)


def _absolute(written: PitchSyntax) -> Pitch:
    return Pitch(written.step, written.alter, ABSOLUTE_OCTAVE + written.marks)


def _cadenza_spans(
    marks: dict[Fraction, bool],
    length: Fraction,
    times: Sequence[TimeChange],
    lines: Mapping[Fraction, Barline],
) -> list[tuple[Fraction, Fraction]]:
    r"""The stretches between ``\cadenzaOn`` and ``\cadenzaOff``; one left on lasts to the end.

    As in LilyPond, with no bar line asked for where a cadenza is turned off, the first bar line
    comes a whole bar later: that bar, often a spacer, belongs to the cadenza's.
    """
    spans: list[tuple[Fraction, Fraction]] = []
    began: Fraction | None = None
    for position in sorted(marks):
        if marks[position] and began is None:
            began = position
        elif not marks[position] and began is not None:
            stopped = position
            if position not in lines:
                stopped += change_at(times, position).time.bar_length
            spans.append((began, stopped))
            began = None
    if began is not None:
        spans.append((began, length))
    return spans


def _two_notes(node: RepeatNode) -> tuple[NoteNode, NoteNode] | None:
    """The two notes a tremolo repeat is made of, if they can be drawn as a tremolo of two.

    They must be plain notes or chords of one length, and each, lasting as long as all the
    repeats of it, must be a length a note can be written in.
    """
    body = node.body
    items = body.items if isinstance(body, SequentialNode) else ()
    if len(items) != 2 or not all(isinstance(item, NoteNode) and not item.rest for item in items):
        return None
    first, second = items
    assert isinstance(first, NoteNode) and isinstance(second, NoteNode)
    if first.duration.length != second.duration.length or first.repeat or second.repeat:
        return None
    if Duration.from_length(first.duration.length * node.count) is None:
        return None
    return first, second


def _tremolo_of(node: NoteNode | RestNode, where: _Where, marks: Marks, value: _Value) -> int:
    """The note value a note is trembled in: its own mark, or that of the tremolo it is in."""
    if value.kind is not EventKind.NOTE:
        return 0
    return 1 << node.duration.log2 if where.pair else marks.tremolo


def _note(pitch: Pitch, node: NoteNode, index: int) -> Note:
    if node.repeat:
        return Note(pitch, tie=node.tie)
    written = node.pitches[index]
    after = node.marks.fingers  # written after the note or chord: its pitches' in turn
    return Note(
        pitch,
        tie=node.tie or written.tie,
        forced_accidental=written.forced,
        cautionary=written.cautionary,
        span=Span(written.name_span.start, written.marks_span.end),
        finger=written.finger
        if written.finger is not None
        else (after[index] if index < len(after) else None),
    )


def _inside_bars(
    signs: dict[Fraction, Barline], bars: tuple[Bar, ...]
) -> tuple[tuple[Fraction, Barline], ...]:
    """The repeat signs that fall where no bar ends."""
    ends = {bar.end for bar in bars}
    return tuple((at, sign) for at, sign in sorted(signs.items()) if at not in ends)


def _combined(old: Barline | None, new: Barline) -> Barline:
    """One sign where a repeat ends and the next begins."""
    if {old, new} == {Barline.REPEAT_END, Barline.REPEAT_START}:
        return Barline.REPEAT_END_START
    return new


_HANDLERS: dict[type[Node], Callable[..., Fraction]] = {
    SequentialNode: _Interpreter._sequential,
    SimultaneousNode: _Interpreter._simultaneous,
    ContextNode: _Interpreter._context,
    ShortInstrumentNameNode: _Interpreter._short_instrument_name,
    ModeNode: _Interpreter._mode,
    TransposeNode: _Interpreter._transpose,
    RepeatNode: _Interpreter._repeat,
    TupletNode: _Interpreter._tuplet,
    TupletStyleNode: _Interpreter._tuplet_style,
    SpannerTextNode: _Interpreter._spanner_text,
    SlurSideNode: _Interpreter._slur_side,
    HiddenNotesNode: _Interpreter._hidden_notes,
    MarkNode: _Interpreter._mark,
    GraceNode: _Interpreter._grace,
    TimeNode: _Interpreter._time,
    KeyNode: _Interpreter._key,
    TranspositionNode: _Interpreter._transposition,
    ClefNode: _Interpreter._clef,
    TempoNode: _Interpreter._tempo,
    PartialNode: _Interpreter._partial,
    BarNode: _Interpreter._bar,
    CadenzaNode: _Interpreter._cadenza,
    BarCheckNode: _Interpreter._bar_check,
    VoiceNumberNode: _Interpreter._voice_number,
    StemNode: _Interpreter._stem,
    OttavaNode: _Interpreter._ottava,
    ChangeNode: _Interpreter._change,
    OctaveCheckNode: _Interpreter._octave_check,
    NoteNode: _Interpreter._note,
    RestNode: _Interpreter._rest,
    LyricsNode: _Interpreter._lyrics,
}


def _align(tokens: Sequence[LyricToken], count: int, verse: int) -> tuple[Syllable | None, ...]:
    """The syllable each of ``count`` notes is given by a line of lyrics; None where none is."""
    syllables: list[Syllable | None] = [None] * count
    index = 0
    last: int | None = None
    for token in tokens:
        sung = syllables[last] if last is not None else None
        if token.kind == "hyphen" and sung is not None and last is not None:
            syllables[last] = replace(sung, hyphen=True)
        elif token.kind == "extender" and sung is not None and last is not None:
            syllables[last] = replace(sung, extender=True)
        elif token.kind in ("word", "skip") and index < count:
            if token.kind == "word":
                syllables[index] = Syllable(token.text, verse)
                last = index
            index += 1
    return tuple(syllables)


def _with_lyrics(staff: Staff, sung: dict[int, list[Syllable]]) -> Staff:
    """A staff whose sung notes carry their syllables."""
    if not sung:
        return staff
    return replace(
        staff,
        voices=tuple(
            replace(
                voice,
                events=tuple(
                    replace(event, lyrics=tuple(sung[event.id])) if event.id in sung else event
                    for event in voice.events
                ),
            )
            for voice in staff.voices
        ),
    )


def _close_hairpins(events: Sequence[Event]) -> tuple[Event, ...]:
    r"""Mark where each ``\<`` or ``\>`` hairpin ends: the next ``\!``, dynamic or hairpin.

    The marks are read one note at a time, so the note that ends a hairpin only knows it
    once the voice is whole. An unterminated hairpin ends on its last event. Events are
    frozen, so the closed ones come back as copies.
    """
    running: str = ""
    closed: list[Event] = []
    for event in events:
        end = event.hairpin_end and bool(running or event.hairpin_start)  # a stray \! is dropped
        start = event.hairpin_start
        if start and running:
            end = True
            if start == running:
                start = ""
        if end:
            running = ""
        elif (event.dynamic or end) and not start and running:
            end = True
            running = ""
        if start:
            running = start
        if end != event.hairpin_end or start != event.hairpin_start:
            event = replace(event, hairpin_start=start, hairpin_end=end)
        closed.append(event)
    if running and closed:
        closed[-1] = replace(closed[-1], hairpin_end=True)
    return tuple(closed)
