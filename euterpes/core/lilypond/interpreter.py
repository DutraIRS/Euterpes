r"""From the syntax tree to the score model.

The interpreter walks the music with a running position and a description of where it is:
which staff and voice, which pitch mode, inside which tuplets and transpositions. It decides
what LilyPond decides while it runs the music: the octave of a note in ``\relative`` mode,
which voice a note belongs to, where repeats and bars fall.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass, replace
from fractions import Fraction
from typing import Any

from euterpes.core.bars import build_bars
from euterpes.core.duration import Duration
from euterpes.core.jumps import find_jump, with_jump
from euterpes.core.lilypond.parser import GROUP_CONTEXTS, STAFF_CONTEXTS, ParsedFile
from euterpes.core.lilypond.syntax import (
    BarCheckNode,
    BarNode,
    ChangeNode,
    ClefNode,
    ContextNode,
    Diagnostic,
    GraceNode,
    KeyNode,
    LyricsNode,
    LyricToken,
    ModeNode,
    Node,
    NoteNode,
    NoteSyntax,
    OctaveCheckNode,
    PartialNode,
    PitchMode,
    PitchSyntax,
    RepeatNode,
    RestNode,
    SequentialNode,
    Severity,
    SimultaneousNode,
    StemNode,
    TempoNode,
    TimeNode,
    TransposeNode,
    TranspositionNode,
    TupletNode,
    VoiceNumberNode,
)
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
    TimeChange,
    TimeSignature,
    Tuplet,
    Voice,
    Volta,
)
from euterpes.core.pitch import C_MAJOR, STEPS_PER_OCTAVE, Interval, Key, Pitch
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
    )


class _Staff:
    """A staff context: its voices, clefs and keys."""

    def __init__(self, name: str, implicit: bool = False) -> None:
        self.name = name
        self.implicit = implicit
        self.remove_empty = False
        self.remove_first = False
        self.instrument = ""
        self.sounding = 0
        self.clefs: dict[Fraction, Clef] = {}
        self.keys: dict[Fraction, Key] = {}
        self.default = _Voice("")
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
            sounding=self.sounding,
            voices=tuple(voice for context in self.voices for voice in context.build()),
            clefs=tuple(ClefChange(at, clef) for at, clef in sorted(clefs.items())),
            keys=tuple(KeyChange(at, key) for at, key in sorted(keys.items())),
        )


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
    transpositions: tuple[Interval, ...] = ()


@dataclass(frozen=True, slots=True)
class _Repeat:
    """A repeat written once and played several times."""

    start: Fraction
    body_end: Fraction
    endings: tuple[tuple[Fraction, Fraction], ...]
    count: int

    @property
    def end(self) -> Fraction:
        """Where the written repeat stops: after its last ending."""
        return self.endings[-1][1] if self.endings else self.body_end

    @property
    def passes(self) -> int:
        """How many times the body is played: at least once per ending."""
        return max(self.count, len(self.endings))

    def ending_of(self, number: int) -> int:
        """Which ending the pass with this number (from 0) takes.

        With more passes than endings, the first ending is taken by the extra passes.
        """
        spare = self.passes - len(self.endings)
        return min(max(number - spare, 0), len(self.endings) - 1)

    def once(self) -> list[Section]:
        """The sections played when the repeat is not taken, after a da capo: the last ending."""
        last = [Section(*self.endings[-1])] if self.endings else []
        return [Section(self.start, self.body_end), *last]

    def sections(self) -> list[Section]:
        """The sections this repeat plays, in order."""
        played: list[Section] = []
        for number in range(self.passes):
            played.append(Section(self.start, self.body_end))
            if self.endings:
                played.append(Section(*self.endings[self.ending_of(number)]))
        return played

    def voltas(self) -> list[Volta]:
        """The brackets over the endings, labelled with the passes that take them."""
        found = []
        for index, (start, end) in enumerate(self.endings):
            numbers = [n + 1 for n in range(self.passes) if self.ending_of(n) == index]
            label = f"{numbers[0]}." if len(numbers) == 1 else f"{numbers[0]}.–{numbers[-1]}."
            found.append(Volta(start, end, label))
        return found

    def barlines(self) -> dict[Fraction, Barline]:
        """The repeat signs: a start sign before the body and an end sign before each jump."""
        signs: dict[Fraction, Barline] = {}
        if self.start > 0:
            signs[self.start] = Barline.REPEAT_START
        jumps = [end for _, end in self.endings[:-1]] if self.endings else [self.body_end]
        for position in jumps:
            signs[position] = Barline.REPEAT_END
        return signs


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
        self._checks: dict[Span, Fraction] = {}
        self._repeats: list[_Repeat] = []
        self._syntax: dict[int, NoteSyntax] = {}
        self._reference = RELATIVE_START
        self._last_chord: tuple[Pitch, ...] = ()
        self._next_id = 0
        self._next_tuplet = 0
        self._last_voice: _Voice | None = None
        self._lyric_requests: list[tuple[_Voice | str, LyricsNode]] = []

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
            return self._walk(node.body, replace(where, staff=staff, voice=staff.default), position)
        if node.kind in GROUP_CONTEXTS:
            members: list[_Staff] = []
            end = self._walk(node.body, replace(where, group=members), position)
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
        tuplet = Tuplet(self._next_tuplet, node.numerator, node.denominator)
        self._next_tuplet += 1
        scale = where.scale * tuplet.ratio
        inner = replace(where, tuplets=(*where.tuplets, tuplet), scale=scale)
        return self._walk(node.body, inner, position) if node.body else position

    def _grace(self, node: GraceNode, where: _Where, position: Fraction) -> Fraction:
        if node.body is not None:
            self._walk(node.body, replace(where, grace=True, grace_slash=node.slashed), position)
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
        self._repeats.append(_Repeat(position, body_end, tuple(endings), node.count))
        return cursor

    def _unfold(self, node: RepeatNode, where: _Where, position: Fraction) -> Fraction:
        """Write a repeat out: the body and the right ending, once per pass."""
        layout = _Repeat(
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
        self._staff_for(where).sounding = _absolute(node.pitch).midi - MIDDLE_C_MIDI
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
        kind = EventKind.NOTE if pitches and not node.rest else EventKind.REST
        notes = tuple(_note(pitch, node, index) for index, pitch in enumerate(pitches))
        event = self._event(node, where, position, kind, length, node.duration, notes)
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
            self._add(
                self._event(node, where, position, node.kind, length, duration, ()), where, syntax
            )
            position += length
        return position

    def _event(
        self,
        node: NoteNode | RestNode,
        where: _Where,
        position: Fraction,
        kind: EventKind,
        length: Fraction,
        duration: Duration,
        notes: tuple[Note, ...],
    ) -> Event:
        marks = node.marks
        event = Event(
            id=self._next_id,
            kind=kind,
            onset=position,
            length=length,
            duration=duration,
            notes=notes if kind is EventKind.NOTE else (),
            tuplets=where.tuplets,
            grace=where.grace,
            grace_slash=where.grace_slash,
            beam=marks.beam,
            slur_starts=marks.slur_starts,
            slur_ends=marks.slur_ends,
            articulations=marks.articulations,
            dynamic=marks.dynamic,
            hairpin_start=marks.hairpin_start,
            hairpin_end=marks.hairpin_end,
            texts=marks.texts,
            pedal=marks.pedal,
            trill_span=marks.trill_span,
            span=node.span,
            stem=self._voice_for(where).stem,
        )
        self._next_id += 1
        return event

    def _add(self, event: Event, where: _Where, syntax: NoteSyntax) -> None:
        voice = self._voice_for(where)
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
        bars = build_bars(times, length, self._pickup, {**signs, **self._barlines})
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
        return _joined(sections), _joined(straight), tuple(voltas), signs

    def _outer_repeats(self) -> list[_Repeat]:
        """The repeats that are not inside another, in order. Inner ones are played once."""
        outer: list[_Repeat] = []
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


def _note(pitch: Pitch, node: NoteNode, index: int) -> Note:
    if node.repeat:
        return Note(pitch, tie=node.tie)
    written = node.pitches[index]
    return Note(
        pitch,
        tie=node.tie or written.tie,
        forced_accidental=written.forced,
        cautionary=written.cautionary,
        span=Span(written.name_span.start, written.marks_span.end),
    )


def _combined(old: Barline | None, new: Barline) -> Barline:
    """One sign where a repeat ends and the next begins."""
    if {old, new} == {Barline.REPEAT_END, Barline.REPEAT_START}:
        return Barline.REPEAT_END_START
    return new


def _joined(sections: list[Section]) -> tuple[Section, ...]:
    """The sections with each one that continues the one before merged into it."""
    joined: list[Section] = []
    for section in sections:
        if section.end <= section.start:
            continue
        if joined and joined[-1].end == section.start:
            joined[-1] = Section(joined[-1].start, section.end)
        else:
            joined.append(section)
    return tuple(joined)


_HANDLERS: dict[type[Node], Callable[..., Fraction]] = {
    SequentialNode: _Interpreter._sequential,
    SimultaneousNode: _Interpreter._simultaneous,
    ContextNode: _Interpreter._context,
    ModeNode: _Interpreter._mode,
    TransposeNode: _Interpreter._transpose,
    RepeatNode: _Interpreter._repeat,
    TupletNode: _Interpreter._tuplet,
    GraceNode: _Interpreter._grace,
    TimeNode: _Interpreter._time,
    KeyNode: _Interpreter._key,
    TranspositionNode: _Interpreter._transposition,
    ClefNode: _Interpreter._clef,
    TempoNode: _Interpreter._tempo,
    PartialNode: _Interpreter._partial,
    BarNode: _Interpreter._bar,
    BarCheckNode: _Interpreter._bar_check,
    VoiceNumberNode: _Interpreter._voice_number,
    StemNode: _Interpreter._stem,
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
        end = event.hairpin_end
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
