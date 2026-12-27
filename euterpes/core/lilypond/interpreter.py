r"""From the syntax tree to the score model.

The interpreter walks the music with a running position and a description of where it is:
which staff and voice, which pitch mode, inside which tuplets and transpositions. It decides
what LilyPond decides while it runs the music: the octave of a note in ``\relative`` mode,
which voice a note belongs to, where repeats and bars fall.
"""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field, replace
from fractions import Fraction
from itertools import pairwise
from typing import Any, NamedTuple

from euterpes.core.bars import build_bars, joined_bars, renumbered, split_bars
from euterpes.core.duration import Duration
from euterpes.core.general_midi import program_of
from euterpes.core.jumps import find_jump, is_jump, with_jump
from euterpes.core.lilypond.arpeggios import with_joined as with_joined_arpeggios
from euterpes.core.lilypond.chord_names import NO_CHORD, chord_name, chord_pitches
from euterpes.core.lilypond.extensions import BARS, PLACES, numbers, numbers_by_bar
from euterpes.core.lilypond.header_fields import usual_look
from euterpes.core.lilypond.mark_names import DEFAULT_FORMATTER, looked, names_of, with_name
from euterpes.core.lilypond.mark_reader import DYNAMICS
from euterpes.core.lilypond.markup_reader import finger_row
from euterpes.core.lilypond.parser import GROUP_CONTEXTS, STAFF_CONTEXTS, TOO_DEEP
from euterpes.core.lilypond.syntax import (
    MUSIC_NODES,
    TEMPO_SIZE,
    AlternativeNode,
    ArpeggioNode,
    AutoBeamNode,
    AutoBreaksNode,
    BarCheckNode,
    BarNode,
    BarNumberNode,
    BeamCountNode,
    BeatsNode,
    BreakNode,
    CadenzaNode,
    ChangeNode,
    ChordModeNode,
    ChordNameNode,
    ChosenNode,
    ClefNode,
    CompressedNode,
    ContextNode,
    Diagnostic,
    DoubleSlursNode,
    DynamicSideNode,
    ExtensionNode,
    FingerSideNode,
    ForceClefNode,
    GraceNode,
    HairpinStyleNode,
    HeadStyleNode,
    HiddenNotesNode,
    HiddenRestsNode,
    KeyNode,
    LeftOutNode,
    LongRestsNode,
    LyricsNode,
    LyricToken,
    MarkCountNode,
    MarkLookNode,
    MarkNode,
    Marks,
    MeasureLengthNode,
    ModeNode,
    NoBreakNode,
    Node,
    NoteNode,
    NoteSyntax,
    OctaveCheckNode,
    OffsetNode,
    OttavaNode,
    OttavaWordsNode,
    PartialNode,
    PassNode,
    PitchMode,
    PitchSyntax,
    PitchUse,
    PlaceNode,
    RepeatCommandsNode,
    RepeatNode,
    RestNode,
    SequentialNode,
    Severity,
    ShortInstrumentNameNode,
    SimultaneousNode,
    SlurSideNode,
    SpannerTextNode,
    StaffLinesNode,
    StemNode,
    SystemPlaceNode,
    TagNode,
    TempoNode,
    TextFontNode,
    TimeNode,
    TimeStyleNode,
    TransposeNode,
    TranspositionNode,
    TupletNode,
    TupletSpanNode,
    TupletStyleNode,
    UnfoldNode,
    VoiceNumberNode,
    all_within,
)
from euterpes.core.lilypond.token_reader import ParsedFile
from euterpes.core.lilypond.words import as_duration
from euterpes.core.lyrics import singable
from euterpes.core.model import (
    DEFAULT_TIME,
    Bar,
    Barline,
    BeamMark,
    BeatSettings,
    Clef,
    ClefChange,
    Event,
    EventKind,
    GroupKind,
    KeyChange,
    LyricLine,
    Note,
    OverBar,
    Score,
    Section,
    Span,
    Staff,
    StaffGroup,
    Syllable,
    SystemPlace,
    TempoMark,
    TextMark,
    TimeChange,
    Tuplet,
    Voice,
    Volta,
    change_at,
)
from euterpes.core.pitch import C_MAJOR, STEPS_PER_OCTAVE, Interval, Key, Pitch
from euterpes.core.repeats import Repeat, joined, repeat_signs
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
    try:
        score, syntax = _Interpreter(parsed.diagnostics).run(
            parsed.music, parsed.header, parsed.long_rests, parsed.mark_formatter
        )
    except RecursionError:  # variables inside one another can nest what no braces show
        assert parsed.music is not None
        span = parsed.music.span
        parsed.diagnostics.append(Diagnostic(Severity.ERROR, TOO_DEEP, (), span))
        score, syntax = _Interpreter(parsed.diagnostics).run(None, parsed.header)
    shown = replace(
        score,
        paragraphs=tuple(parsed.paragraphs),
        paragraph_padding=parsed.paragraph_padding,
        tempo_shown=parsed.tempo_shown,
        accidental_style=parsed.accidental_style,
        numeric_time=parsed.numeric_time,
        bar_numbers=parsed.bar_numbers,
        bar_number_look=parsed.bar_number_look,
        key_room=parsed.key_room,
        lyric_look=parsed.lyric_look,
        # Taken off every staff, a sign takes no room, as taken off the whole score.
        bar_lines=parsed.bar_lines and (not score.staves or any(s.bar_lines for s in score.staves)),
        time_signatures=parsed.time_signatures
        and (not score.staves or any(s.time_signatures for s in score.staves)),
        opens_page=score.opens_page or parsed.opens_page,
        paper_mm=parsed.paper_mm,
        staff_size=parsed.staff_size,
        page_staff_size=parsed.page_staff_size,
        system_spacing=parsed.system_spacing,
        staff_spacing=parsed.staff_spacing,
        page_number_place=parsed.page_number_place if parsed.pages_numbered else "off",
        page_number_drop=parsed.page_number_drop,
        header_looks=tuple(
            (name, look) for name, look in parsed.header_looks.items() if look != usual_look(name)
        ),
        title_top=parsed.title_top,
        title_padding=parsed.title_padding,
        head=parsed.head,
        footer=parsed.footer,
        first_page=parsed.first_page,
        first_page_numbered=parsed.first_page_numbered,
        margins_mm=parsed.margins_mm,
        indents_mm=parsed.indents_mm,
        line_width_mm=parsed.line_width_mm,
        part=parsed.part,
    )
    if parsed.arpeggios_joined:
        joining = ({staff.number for staff in shown.staves}, Fraction(0), True)
        shown = replace(shown, staves=tuple(with_joined_arpeggios(shown.staves, [joining])))
    if parsed.remove_empty:
        first = parsed.remove_empty == "all"
        staves = tuple(
            replace(staff, remove_empty=True, remove_first=staff.remove_first or first)
            for staff in shown.staves
        )
        shown = replace(shown, staves=staves)
    return _in_its_own_spaces(shown), syntax


def _in_its_own_spaces(score: Score) -> Score:
    r"""A score set smaller or larger than its page, its distances in its own staff spaces.

    LilyPond counts what a file says of lines and staves, their places and the room between them,
    in the staff spaces of the page, with ``\magnifyStaff`` or ``layout-set-staff-size`` too. The
    engraver counts each score in its own.
    """
    if not score.page_staff_size or not score.staff_size:
        return score
    ratio = score.page_staff_size / score.staff_size
    if ratio == 1.0:
        return score
    basic, padding = score.system_spacing or (0.0, 0.0)
    places = tuple(
        replace(
            place,
            y_offset=None if place.y_offset is None else place.y_offset * ratio,
            distances=tuple(distance * ratio for distance in place.distances),
        )
        for place in score.system_places
    )
    return replace(
        score,
        system_spacing=score.system_spacing and (basic * ratio, padding * ratio),
        staff_spacing=score.staff_spacing and score.staff_spacing * ratio,
        system_places=places,
    )


class _Voice:
    """A voice context: the events written into it, in lanes that never overlap.

    Notes that start together with the same length are merged into a chord, as LilyPond does
    for simultaneous notes in one voice. Anything else that overlaps goes to a further lane.
    """

    def __init__(self, name: str) -> None:
        self.name = name
        self._lanes: list[list[Event]] = []
        self._numbers: dict[int, int] = {}
        r"""The number the voice had at each event (``\voiceOne``), by the event's id."""
        self.renew()

    def renew(self) -> None:
        """Forget every setting: the voice is as one just made, but for the notes it has."""
        self.number = 0
        self.stem = 0
        r"""The stem direction asked for by ``\stemUp`` or ``\stemDown``; 0 when free."""
        self.stem_free = False
        r"""Whether ``\stemNeutral`` has freed the stems from the side of the voice."""
        self.dynamic_side = 0
        r"""The side asked for by ``\dynamicUp`` or ``\dynamicDown``; 0 when free."""
        self.slur_side = 0
        r"""The side of the voice, or that of ``\slurUp`` or ``\slurDown``; 0 when free."""
        self.double_slurs = False
        """Whether the slurs that begin from here are drawn twice, above and below."""
        self.doubled = 0
        """How many such slurs are open."""
        self.slur_open = False
        self.phrase_open = False
        """Whether a slur, and a phrasing slur, has begun and not ended yet."""
        self.hidden = False
        self.hidden_rests: set[EventKind] = set()
        """The kinds of rests that are out of sight, and that of the next one alone."""
        self.next_rest_hidden: EventKind | None = None
        self.beam_off = False
        r"""Whether ``\autoBeamOff`` is in force: notes are beamed only by hand."""
        self.beam_holds = False
        r"""Whether the beam open holds a syllable: one by hand, begun under ``\autoBeamOff``."""
        self.hairpin_text = {"cresc": False, "dim": False}
        r"""Whether ``\<`` and ``\>`` are drawn as words (``\setTextCresc``)."""
        self.hairpin_words = {"cresc": "", "dim": ""}
        r"""Those words, when they are the file's own."""
        self.hairpin_line = True
        r"""Whether a dashed line follows a hairpin's words."""
        self.next_hairpin: dict[str, HairpinStyleNode] = {}
        r"""What ``\once`` asks of the next ``cresc`` or ``dim`` only, or (empty) of either."""
        self.beats: BeatSettings | None = None
        r"""The beats ``\set beatStructure`` and its like gave this voice."""
        self.above = False
        r"""Its dynamics and words stand over the staff: a ``Dynamics`` line written before it."""
        r"""Whether ``\hideNotes`` is in force: the notes sound but are not drawn."""
        self.chord = ""
        r"""The name of the last chord, in a voice of chord names."""
        self.tuplet_number = True
        self.tuplet_bracket = True
        self.tuplet_side = 0
        self.tuplet_span: Fraction | None = None
        r"""How long each group under a figure of its own lasts, as ``\tupletSpan`` sets."""
        self.spanner_text = self.spanner_end = ""
        r"""The words ``\startTextSpan`` begins a line with, and those it ends with, as last set."""
        self.next_tuplet: dict[str, int] = {}
        r"""What ``\once`` asks of the next tuplet only."""
        self.beam_counts: dict[bool, int] = {}
        r"""The beams ``\set stemRightBeamCount`` (True) and ``stemLeftBeamCount`` (False) ask
        of the next note only."""
        self.arpeggio = ""
        self.next_arpeggio: str | None = None
        r"""The arpeggios' sign (``\arpeggioBracket`` and its like), and that of the next one
        alone; see :attr:`Event.arpeggio_shape`."""
        self.head_style = ""
        r"""The heads' shape ``NoteHead.style`` sets: ``harmonic`` for diamonds, else usual."""
        self.next_stem: int | None = None
        r"""What ``\once`` asks of the next note's stem only; None for nothing."""
        self.next_head: str | None = None
        r"""What ``\once`` asks of the next note's heads only; None for nothing."""
        self.fingers_beside = ""
        r"""The side ``fingeringOrientations`` sets a chord's fingerings on: ``left`` or
        ``right``; empty when none is (they split over and under)."""
        self.next_fingers_beside: str | None = None
        r"""What ``\once \set fingeringOrientations`` asks of the next chord only."""
        self.sign_texts: bool | None = None
        r"""Whether ``TextScript.font-encoding`` sets this voice's words in the font of figures;
        None where the score's own setting holds."""
        self.offsets: dict[str, tuple[float, float]] = {}
        r"""How far ``\override X.extra-offset`` moves each kind of mark, right and down."""
        self.next_offsets: dict[str, tuple[float, float]] = {}
        r"""What ``\once \override X.extra-offset`` moves on the next event only."""
        self.places: dict[str, tuple[float, ...]] = {}
        """Where overrides set what begins on this voice, by property: ``Beam.positions``."""
        self.next_places: dict[str, tuple[float, ...]] = {}
        r"""The same after ``\once``: for the next event only."""

    def take_side(self, number: int) -> None:
        r"""``\voiceOne`` and its like, or ``\oneVoice`` (0): the sides set before are undone."""
        self.number = number
        self.stem = 0
        self.stem_free = False
        self.tuplet_side = 0
        self.slur_side = 0 if number == 0 else (1 if number % 2 else -1)

    def add(self, event: Event) -> int:
        """Add an event. Returns the id of the event holding it: its own, or the chord's."""
        self._numbers[event.id] = self.number
        for lane in self._lanes:
            placed = self._place(lane, event)
            if placed is not None:
                return placed
        self._lanes.append([event])
        return event.id

    def _place(self, lane: list[Event], event: Event) -> int | None:
        """Put an event in a lane; the id of the event holding it, or None if it does not fit."""
        if not lane or lane[-1].end <= event.onset:
            lane.append(event)
            return event.id
        for index in range(len(lane) - 1, -1, -1):
            existing = lane[index]
            if existing.onset < event.onset:
                break
            alike = self._numbers[existing.id] == self.number and _mergeable(existing, event)
            if existing.onset == event.onset and alike:
                lane[index] = _as_chord(existing, event)
                return existing.id
        return None

    def build(self) -> Iterator[Voice]:
        """The model voices of this context, one per lane.

        A voice's number is the first of several it is given; where it has another, the event says.
        """
        _rejoin_graces(self._lanes)
        for lane in self._lanes:
            if not lane:
                continue
            given = [self._numbers[event.id] for event in lane]
            number = next(filter(None, given), 0)
            yield Voice(
                number,
                tuple(
                    event if own == number else replace(event, voice_number=own)
                    for event, own in zip(lane, given, strict=True)
                ),
            )

    @property
    def empty(self) -> bool:
        """Whether nothing was written into this voice."""
        return not any(self._lanes)

    def event_ids(self) -> list[int]:
        """The ids of every event of this voice, in time order."""
        events = [event for lane in self._lanes for event in lane]
        return [event.id for event in sorted(events, key=lambda event: (event.onset, event.id))]


_LISTS = ("texts", "pedal", "trill_span", "text_span")
_ONCE = ("articulations", "forced_above", "forced_below")
_COUNTS = ("slur_starts", "slur_ends", "phrase_starts", "phrase_ends")
_SIDES = ("slur_side", "phrase_side", "dynamic", "hairpin_start", "hairpin_words", "tremolo")


def _as_chord(first: Event, second: Event) -> Event:
    r"""Two notes of one voice at one moment, ``<< c2\startTrillSpan e2\f >>``: a chord.

    It has the marks of both. A sign on each, such as a staccato, is printed once.
    """
    marks: dict[str, Any] = {name: getattr(first, name) + getattr(second, name) for name in _LISTS}
    for name in _ONCE:
        marks[name] = tuple(dict.fromkeys(getattr(first, name) + getattr(second, name)))
    for name in _COUNTS:
        marks[name] = max(getattr(first, name), getattr(second, name))
    for name in _SIDES:
        marks[name] = getattr(first, name) or getattr(second, name)
    if not first.hairpin_start:
        for name in ("hairpin_text", "hairpin_line", "hairpin_above"):
            marks[name] = getattr(second, name)
    ends = first.hairpin_end or second.hairpin_end
    above = first.dynamic_above or second.dynamic_above
    return replace(
        first, notes=first.notes + second.notes, hairpin_end=ends, dynamic_above=above, **marks
    )


def _rejoin_graces(lanes: list[list[Event]]) -> None:
    """Move the grace notes of a note that joined a chord of another lane to before that chord."""
    for lane in lanes[1:]:
        for at in sorted({event.onset for event in lane if event.grace}):
            here = [event for event in lane if event.onset == at]
            led_to = any(event.kind is EventKind.NOTE and not event.grace for event in here)
            chord = None if led_to else _bare_chord(lanes, at)
            if chord is not None:
                other, index = chord
                graces = [event for event in here if event.grace]
                other[index:index] = graces
                lane[:] = [event for event in lane if event not in graces]


def _bare_chord(lanes: list[list[Event]], at: Fraction) -> tuple[list[Event], int] | None:
    """The first lane with a note at a time and no grace notes before it, and its place there."""
    for lane in lanes:
        index = next((n for n, event in enumerate(lane) if event.onset == at), None)
        if index is not None and lane[index].kind is EventKind.NOTE and not lane[index].grace:
            return lane, index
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


def _unlined(switches: dict[Fraction, bool]) -> tuple[tuple[Fraction, Fraction | None], ...]:
    r"""Where a staff has no lines, from its ``\stopStaff`` and ``\startStaff``: (from, to)."""
    spans: list[tuple[Fraction, Fraction | None]] = []
    stopped: Fraction | None = None
    for at, on in sorted(switches.items()):
        if not on and stopped is None:
            stopped = at
        elif on and stopped is not None:
            spans.append((stopped, at))
            stopped = None
    if stopped is not None:
        spans.append((stopped, None))
    return tuple(spans)


class _Staff:
    """A staff context: its voices, clefs and keys."""

    def __init__(self, name: str, implicit: bool = False) -> None:
        self.name = name
        self.implicit = implicit
        self.remove_empty = False
        self.remove_first = False
        self.instrument = ""
        self.short_instrument = ""
        self.instrument_size = 0.0
        self.hidden: set[str] = set()
        r"""The signs its ``\with``, or its group's, takes off it."""
        self.rhythm = False
        r"""Whether it is a ``RhythmicStaff``: one line, notes without pitch."""
        self.numeric_time: bool | None = None
        r"""Whether its 4/4 and 2/2 print as numbers, its own ``\numericTimeSignature`` or
        ``TimeSignature.style`` having asked; None to print as the score asks."""
        self.force_clef = False
        r"""Whether ``\set Staff.forceClef`` asks the next clef to print, however it changes."""
        self.forced_clefs: set[Fraction] = set()
        r"""The positions of the clefs ``\set Staff.forceClef`` asked to print."""
        self.line_switches: dict[Fraction, bool] = {}
        r"""Where its lines stop (``\stopStaff``, False) or start again (True)."""
        self.sounding = 0
        self.sounding_changes: dict[Fraction, int] = {}
        self.program: int | None = None
        self.clefs: dict[Fraction, Clef] = {}
        self.keys: dict[Fraction, Key] = {}
        self.beats: dict[Fraction, BeatSettings] = {}
        r"""The beats ``\set Staff.beatStructure`` and its like gave the staff, by where."""
        self.ottavas: dict[Fraction, int] = {}
        r"""The octaves ``\ottava`` prints the notes lower (1 is 8va), by where it is asked."""
        self.ottava_words: dict[Fraction, str] = {}
        r"""The words ``\set Staff.ottavation`` gives the octave sign in force, by where."""
        self.default = _Voice("")
        self.waiting: list[tuple[Fraction, tuple[TextMark, ...]]] = []
        r"""The words of ``\mark`` and where they stand, for the next note from there on."""
        self.voices: list[_Voice] = [self.default]
        self._named: dict[str, _Voice] = {}

    def side(self, number: int, around: _Voice) -> _Voice:
        r"""The voice of one side of ``<< … \\ … >>``: each time a new one, but for its name.

        One inside a side of the same number is that side, and keeps its settings.
        """
        voice = self.voice(str(number))
        if voice is not around:
            voice.renew()
            voice.fingers_beside = self.default.fingers_beside
        voice.take_side(number)
        return voice

    def voice(self, name: str = "", number: int | None = None) -> _Voice:
        """The voice of this name, made if it is new; a nameless call makes a new voice."""
        found = self._named.get(name) if name else None
        if found is None:
            found = _Voice(name)
            found.fingers_beside = self.default.fingers_beside  # a \set on the staff holds here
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
        """The words waiting for a note that starts here or later, which now has them.

        ``Fine`` and its like go on waiting: they are said of what came before them.
        """
        due = [each for each in self.waiting if each[0] <= onset and not _is_jump(each)]
        self.waiting = [each for each in self.waiting if each not in due]
        return tuple(text for _place, texts in due for text in texts)

    def place_waiting(self) -> list[tuple[Fraction, tuple[TextMark, ...]]]:
        r"""Words of a ``\mark`` with no note after it, or a jump, go on the note before it.

        Returns those of a staff that has no such note either.
        """
        waiting, self.waiting = self.waiting, []
        return [each for each in waiting if not self.mark_last(each[0], texts=each[1])]

    def mark_next(self, position: Fraction, texts: tuple[TextMark, ...]) -> bool:
        """Add words to the first note or rest that begins at a position or after it."""
        candidates = [
            (event.onset, number, index, lane)
            for number, lane in enumerate(lane for voice in self.voices for lane in voice._lanes)
            for index, event in enumerate(lane)
            if event.kind is not EventKind.SKIP and not event.grace and event.onset >= position
        ]
        if not candidates:
            return False
        _onset, _number, index, lane = min(candidates, key=lambda item: item[:3])
        lane[index] = replace(lane[index], texts=lane[index].texts + texts)
        return True

    def mark_last(
        self,
        position: Fraction,
        articulations: tuple[str, ...] = (),
        texts: tuple[TextMark, ...] = (),
        dynamic: str = "",
    ) -> bool:
        """Add a mark to the final note ending by a position."""
        candidates = [
            (event.end, event.onset, voice, lane, index, event)
            for voice in self.voices
            for lane in voice._lanes
            for index, event in enumerate(lane)
            if event.kind is EventKind.NOTE and event.end <= position
        ]
        if not candidates:
            return False
        _end, _onset, _voice, lane, index, event = max(
            candidates, key=lambda item: (item[0] == position, item[0], item[1])
        )
        lane[index] = replace(
            event,
            articulations=event.articulations + articulations,
            texts=event.texts + texts,
            dynamic=dynamic or event.dynamic,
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
            instrument_size=self.instrument_size,
            bar_lines="bar_lines" not in self.hidden,
            rhythm=self.rhythm,
            time_signatures="time_signatures" not in self.hidden,
            numeric_time=self.numeric_time,
            unlined=_unlined(self.line_switches),
            sounding=self.sounding,
            sounding_changes=tuple(sorted(self.sounding_changes.items())),
            program=self.program,
            voices=tuple(
                self._beaten(self._displaced(voice))
                for context in self.voices
                for voice in context.build()
            ),
            clefs=tuple(
                ClefChange(at, clef, at in self.forced_clefs) for at, clef in sorted(clefs.items())
            ),
            keys=tuple(KeyChange(at, key) for at, key in sorted(keys.items())),
        )

    def _beaten(self, voice: Voice) -> Voice:
        r"""A voice with each note under the beats ``\set Staff.beatStructure`` gave the staff."""
        if not self.beats:
            return voice
        settings = _beats_within(tuple(self.beats.items()))
        places = [at for at, _beats in settings]
        events = []
        for event in voice.events:
            found = bisect_right(places, event.onset)
            beats = settings[found - 1][1] if found else BeatSettings()
            events.append(replace(event, beats=beats.then(event.beats or BeatSettings())))
        return replace(voice, events=tuple(events))

    def _displaced(self, voice: Voice) -> Voice:
        r"""A voice with each note under the ``\ottava`` in force on the staff where it starts."""
        if not self.ottavas:
            return voice
        places = sorted(self.ottavas)
        named = sorted(self.ottava_words)
        events = []
        for event in voice.events:
            found = bisect_right(places, event.onset)
            shift = self.ottavas[places[found - 1]] if found else 0
            words = ""
            if shift:  # the last words given since this sign began
                said = named[: bisect_right(named, event.onset)]
                if said and said[-1] >= places[found - 1]:
                    words = self.ottava_words[said[-1]]
            events.append(replace(event, ottava=shift, ottava_text=words))
        return replace(voice, events=tuple(events))


def _beats_within(
    settings: Sequence[tuple[Fraction, BeatSettings | None]],
) -> tuple[tuple[Fraction, BeatSettings], ...]:
    """What is set of the beats from each place on, given each change; None undoes them all."""
    held: dict[Fraction, BeatSettings] = {}
    now = BeatSettings()
    for at, change in sorted(settings, key=lambda each: each[0]):
        now = BeatSettings() if change is None else now.then(change)
        held[at] = now
    return tuple(held.items())


# These three are tuples because new ones are made for every note read.


class _Relative(NamedTuple):
    r"""What the next relative note is measured from, and where that came from.

    The attributes after the pitch are those of :class:`PitchUse`: an edit that changes the
    notes before needs to know them.
    """

    pitch: Pitch = RELATIVE_START
    after: int | None = None
    start: PitchSyntax | None = None
    checks: tuple[PitchSyntax, ...] = ()


class _Heard(NamedTuple):
    """The sounding pitches of a note or chord, and the readings that gave them."""

    pitches: tuple[Pitch, ...] = ()
    uses: tuple[PitchUse, ...] = ()


class _Memory(NamedTuple):
    """What a note takes from the music before it."""

    relative: _Relative
    chord: _Heard
    """The last chord, which ``q`` repeats."""
    note: _Heard
    """The last note or chord, which a duration alone repeats."""


@dataclass
class _Frame:
    r"""A repeat being read, for an ``\alternative`` written inside its braces."""

    count: int
    number: int | None = None
    """The pass being written out, from 0; None for a repeat that is not written out."""
    start: Fraction | None = None
    """Where the endings begin."""
    endings: list[tuple[Fraction, Fraction]] = field(default_factory=list)
    passes: tuple[frozenset[int], ...] = ()
    """The passes the endings are for, where that is said."""
    ends: dict[int, _Memory] = field(default_factory=dict)
    """What each ending written out left for the next one to be measured from."""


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


def _all_in_voices(body: Node | None) -> bool:
    r"""Whether a tuplet's music is nothing but voices parted by ``\\``.

    Its figure and bracket belong to the voice around them, which then has no note for them to
    stand over: LilyPond prints neither.
    """
    if isinstance(body, SequentialNode):
        return len(body.items) == 1 and _all_in_voices(body.items[0])
    return isinstance(body, SimultaneousNode) and body.voices


def _is_all_skips(body: Node | None) -> bool:
    """Whether a tuplet's music is nothing but skips, as under a dynamic set at a triplet's note.

    Its figure and bracket have nothing to stand over: LilyPond prints neither.
    """
    if isinstance(body, SequentialNode):
        return bool(body.items) and all(_is_all_skips(item) for item in body.items)
    if isinstance(body, TupletNode):
        return _is_all_skips(body.body)
    return isinstance(body, RestNode) and body.kind is EventKind.SKIP


@dataclass(frozen=True, slots=True)
class _TupletSpan:
    """A tuplet whose notes stand in several groups, each under a figure of its own."""

    start: Fraction
    length: Fraction
    """How long a group lasts."""
    groups: dict[int, Tuplet]
    """The groups met so far, by their place."""


@dataclass(slots=True)
class _Unmade:
    """The staff of music written in none: made when something of it first needs a staff."""

    staff: _Staff | None = None


@dataclass(frozen=True, slots=True)
class _Where:
    """Where the walk is: the contexts and settings that apply to the music being read."""

    staff: _Staff | None = None
    voice: _Voice | None = None
    unmade: _Unmade | None = None
    """In music with no staff around it: the one it makes when it needs one."""
    group: list[_Staff] | None = None
    mode: PitchMode = PitchMode.ABSOLUTE
    fixed_octave: int = ABSOLUTE_OCTAVE
    tuplets: tuple[Tuplet, ...] = ()
    scale: Fraction = Fraction(1)
    grace: bool = False
    grace_slash: bool = False
    grace_slur: bool = False
    transpositions: tuple[Interval, ...] = ()
    chords: bool = False
    """Among chord names: what is written as notes is not drawn on the staff."""
    named: bool = False
    r"""In a ``\chordmode`` on a staff, whose notes are not written each on its own."""
    dynamics: bool = False
    """In a line of dynamics: a note only says when, as a spacer does."""
    pair: int = 0
    """Inside a two-note tremolo: how many times its two notes repeat."""
    struck: int = 0
    """Inside a tremolo of one note: how many times it is struck."""
    joined: bool = False
    r"""Inside ``\compressMMRests``: each rest of whole bars prints as one."""
    settled: bool = False
    """Whether the music has gone into a voice, so that a new one beside it is only a visit."""
    unfolded: frozenset[str] = frozenset()
    r"""The kinds of repeat an ``\unfoldRepeats`` around it writes out."""


class _Interpreter:
    """One run over the music of a file."""

    def __init__(self, diagnostics: list[Diagnostic]) -> None:
        self._diagnostics = diagnostics
        self._staves: list[_Staff] = []
        self._implicit = _Unmade()
        self._asides: list[tuple[ContextNode, _Where, Fraction, _Staff | None]] = []
        r"""The ``Dynamics`` and ``ChordNames`` contexts, each with the staff it is written
        under, if any yet."""
        self._opened: tuple[_Staff, _Voice] | None = None
        """The staff and voice the music just read opened, for what follows in its braces."""
        self._moved: dict[_Voice, _Voice] = {}
        self._music: Node | None = None
        self._written_staves: frozenset[str] | None = None
        r"""The names of the staves, once a ``\change`` has asked for them."""
        self._parts_away: dict[tuple[_Voice, _Staff], _Voice] = {}
        self._groups: list[tuple[GroupKind, list[_Staff]]] = []
        self._arpeggio_joins: list[tuple[list[_Staff], Fraction, bool]] = []
        r"""Which group's arpeggios are one line from where, or no more (``connectArpeggios``)."""
        self._times: dict[Fraction, TimeChange] = {}
        r"""The metre from each place where the file changes it: a ``\time``, numbers that are
        only shown (``timeSignatureFraction``) or bars of another length (``measureLength``)."""
        self._beats: list[tuple[Fraction, BeatSettings | None]] = []
        r"""The beats set for the whole score, in text order; None where a ``\time`` undoes them."""
        self._tempos: list[TempoMark] = []
        self._marked: set[tuple[Fraction, str]] = set()
        r"""Where a ``\mark`` is printed already, and which end of its words stands there."""
        self._mark_numbers: dict[Fraction, int] = {}
        """The marks that are counted, by where they stand: the number given, or 0."""
        self._mark_counts: dict[Fraction, int] = {}
        r"""The numbers ``\set Score.rehearsalMark`` gives the next mark, by where it is asked."""
        self._mark_formatters: dict[Fraction, str] = {Fraction(0): DEFAULT_FORMATTER}
        """How the marks that are counted print, by where it is asked."""
        self._mark_looks: dict[str, str] = {}
        self._next_mark_looks: dict[str, str] = {}
        r"""The overrides of ``RehearsalMark`` in force, and those for the next one alone."""
        self._tempo_shift = (0.0, 0.0)
        self._sign_texts: dict[Fraction, bool] = {}
        """Whether the whole score's words are set in the font of figures, by where it is asked."""
        self._next_tempo_shift: tuple[float, float] | None = None
        self._tempo_size = 0.0
        self._next_tempo_size: float | None = None
        self._pickup: Fraction | None = None
        self._bar_numbers: dict[Fraction, int] = {}
        r"""The bar numbers ``\set Score.currentBarNumber`` sets, by where."""
        self._partials: dict[Fraction, Fraction] = {}
        self._barlines: dict[Fraction, Barline] = {}
        self._hand_voltas: dict[Fraction, str] = {}
        self._volta_ends: set[Fraction] = set()
        r"""The brackets of ``repeatCommands``: where each opens and what it says, and the ends."""
        self._places: dict[Fraction, SystemPlace] = {}
        self._edge_spans: dict[Fraction, Span] = {}
        r"""Where each ``\euterpes-bars`` is written, by the position of the line it speaks of."""
        self._breaks: dict[Fraction, bool] = {}
        r"""Where ``\break`` (False) or ``\pageBreak`` (True) stands."""
        self._held: set[Fraction] = set()
        r"""Where ``\noBreak`` stands: no line begins there."""
        self._fixed_lines: dict[Fraction, bool] = {}
        r"""From where lines break only by hand (``\autoLineBreaksOff``), True, or not, False."""
        self._fixed_pages: dict[Fraction, bool] = {}
        """The same of pages."""
        self._long_rests: dict[Fraction, bool] = {}
        r"""From where rests of several bars print as one (``\compressEmptyMeasures``), or not."""
        self._joined: set[Fraction] = set()
        r"""Where the rests of whole bars within ``\compressMMRests`` begin."""
        self._moments: set[Fraction] = set()
        """Where anything written begins or ends, a rest of several bars as one thing."""
        self._cadenzas: dict[Fraction, bool] = {}
        self._checks: dict[Span, Fraction] = {}
        self._repeats: list[Repeat] = []
        self._endings: dict[Fraction, Fraction] = {}
        """Where each ending after the first of its repeat begins, and where that first does."""
        self._frames: list[_Frame] = []
        self._syntax: dict[int, NoteSyntax] = {}
        self._memory = _Memory(_Relative(), _Heard(), _Heard())
        self._next_use = 0
        self._next_id = 0
        self._next_tuplet = 0
        self._spans: dict[int, _TupletSpan] = {}
        """The tuplets whose figure is printed over each of several groups, by their number."""
        self._last_voice: _Voice | None = None
        self._lyric_requests: list[tuple[_Voice | str, LyricsNode, Fraction]] = []
        self._pair_place = 0

    def run(
        self,
        music: Node | None,
        header: dict[str, str],
        long_rests: bool = False,
        mark_formatter: str = "",
    ) -> tuple[Score, dict[int, NoteSyntax]]:
        self._long_rests[Fraction(0)] = long_rests
        if mark_formatter:
            self._mark_formatters[Fraction(0)] = mark_formatter
        self._music = music
        if music is not None:
            self._walk(music, _Where(), Fraction(0))
            self._read_asides()
        return self._assemble(header), self._syntax

    def _walk(self, node: Node, where: _Where, position: Fraction) -> Fraction:
        """Interpret a node at a position and return the position after it."""
        if where.chords and isinstance(node, NoteNode):
            return position + node.duration.length * where.scale
        if where.dynamics and isinstance(node, NoteNode):  # LilyPond draws no head there
            node = _skip_of(node)
        handler: Callable[[_Interpreter, Any, _Where, Fraction], Fraction] = _HANDLERS[type(node)]
        return handler(self, node, where, position)

    def _report(self, severity: Severity, message: str, span: Span, **values: str) -> None:
        self._diagnostics.append(Diagnostic(severity, message, tuple(values.items()), span))

    # Contexts ------------------------------------------------------------------------------

    def _staff_for(self, where: _Where) -> _Staff:
        if where.staff is not None:
            return where.staff
        unmade = where.unmade or self._implicit
        if unmade.staff is None:
            unmade.staff = _Staff("", implicit=True)
            self._staves.append(unmade.staff)
            if where.group is not None:
                where.group.append(unmade.staff)
        return unmade.staff

    def _apart(self, where: _Where) -> _Where:
        r"""Where one part of ``<< ... >>`` goes: to a staff of its own when none is made yet.

        So LilyPond sets ``<< \new Voice { ... } \new Voice { ... } >>`` on two staves when they
        are in no staff, and on one after a note or a clef has made it.
        """
        if where.staff is not None or (where.unmade or self._implicit).staff is not None:
            return where
        return replace(where, unmade=_Unmade())

    def _home_voice(self, where: _Where) -> _Voice:
        return where.voice if where.voice is not None else self._staff_for(where).default

    def _voice_for(self, where: _Where) -> _Voice:
        """The voice music goes into: its own, or where a staff change has moved it."""
        home = self._home_voice(where)
        return self._moved.get(home, home)

    def _sequential(self, node: SequentialNode, where: _Where, position: Fraction) -> Fraction:
        r"""Music in a row. If it opens with ``\new Voice``, what follows goes on in that voice.

        So LilyPond reads ``{ \new Voice \voiceOne \soprano }``, where the voice has only the
        setting for its music. The same is true of a staff: the music after the braces of
        ``{ \new Staff { \clef bass } \cello }`` is on it.
        """
        opened: tuple[_Staff, _Voice] | None = None
        for item in node.items:
            began, self._opened = position, None
            position = self._walk(item, where, position)
            if where.settled:
                continue
            if self._opened is not None:
                opened = self._opened
                where = replace(where, staff=opened[0], voice=opened[1], settled=True)
            elif position != began:
                where = replace(where, settled=True)
        self._opened = opened
        return position

    def _short_instrument_name(
        self, node: ShortInstrumentNameNode, where: _Where, position: Fraction
    ) -> Fraction:
        if position == 0:
            self._staff_for(where).short_instrument = node.name
        return position

    def _octave_check(self, node: OctaveCheckNode, where: _Where, position: Fraction) -> Fraction:
        r"""``\octaveCheck``: the note measured from moves by the octaves the check is out."""
        if where.mode is not PitchMode.RELATIVE:
            return position
        measured = self._memory.relative
        pitch = checked_reference(measured.pitch, _absolute(node.pitch))
        if pitch != measured.pitch:
            self._report(Severity.WARNING, N_("Octave check failed; corrected"), node.span)
        measured = measured._replace(pitch=pitch, checks=(*measured.checks, node.pitch))
        self._memory = self._memory._replace(relative=measured)
        return position

    def _change(self, node: ChangeNode, where: _Where, position: Fraction) -> Fraction:
        r"""``\change Staff``: from here on the voice is written on the named staff.

        Like LilyPond, the change belongs to the voice, not to the braces it is written in, so a
        shortcut such as ``cu = { \change Staff = "upper" }`` works where it is used.
        """
        if node.kind not in STAFF_CONTEXTS:
            return position
        if node.name not in self._staff_names():  # LilyPond stays where it is, and warns
            what = N_("Kept as written but not shown: {what}")
            self._report(Severity.INFO, what, node.span, what="\\change")
            return position
        home = self._home_voice(where)
        staff = self._staff_named(node.name, None)
        if staff is self._staff_for(where):
            self._moved.pop(home, None)
        else:
            self._moved[home] = self._away(home, staff)
        return position

    def _staff_names(self) -> frozenset[str]:
        """The names of the staves written anywhere in the score."""
        if self._written_staves is None:
            self._written_staves = frozenset(
                node.name
                for node in all_within(self._music)
                if isinstance(node, ContextNode) and node.kind in STAFF_CONTEXTS
            )
        return self._written_staves

    def _away(self, home: _Voice, staff: _Staff) -> _Voice:
        """The part of a voice that is written on a staff it was moved to.

        It takes no name there: a voice of that staff's own by the same name is another one.
        """
        if (home, staff) not in self._parts_away:
            self._parts_away[home, staff] = staff.voice(number=home.number)
        return self._parts_away[home, staff]

    def _staff_now(self, where: _Where) -> _Staff:
        r"""The staff the music stands on: its own, or the one ``\change Staff`` moved it to."""
        away = self._moved.get(self._home_voice(where))
        for (_home, staff), voice in self._parts_away.items():
            if voice is away:
                return staff
        return self._staff_for(where)

    def _simultaneous(self, node: SimultaneousNode, where: _Where, position: Fraction) -> Fraction:
        ends = [position]
        if not node.voices:
            items = [item for group in node.groups for item in group]
            # In << { music } \new Voice { more } >> the first part stays in the voice around
            # it, and lyrics written after the whole belong to that voice, not to the new one.
            beside = any(isinstance(i, ContextNode) and i.kind == "Voice" for i in items)
            home = None
            parts = [self._apart(where) for _item in items]
            for item, part in zip(items, parts, strict=True):
                ends.append(self._walk(item, part, position))
                if beside and isinstance(item, SequentialNode):
                    home = self._last_voice
            self._last_voice = home or self._last_voice
            self._opened = None
            return max(ends)
        staff = self._staff_for(where)
        for index, group in enumerate(node.groups):
            side = staff.side(index + 1, self._home_voice(where))
            inner = replace(where, staff=staff, voice=side)
            inner = replace(inner, settled=True)
            ends += [self._walk(item, inner, position) for item in group]
        self._opened = None
        return max(ends)

    def _context(self, node: ContextNode, where: _Where, position: Fraction) -> Fraction:
        if node.body is None:
            return position
        if node.kind in ("Dynamics", "ChordNames"):  # read once the staves around it are made
            made = self._staves if where.group is None else where.group
            self._asides.append((node, where, position, made[-1] if made else None))
            return position
        if node.kind in STAFF_CONTEXTS:
            return self._staff_context(node, node.body, where, position)
        if node.kind in GROUP_CONTEXTS:
            return self._group_context(node, node.body, where, position)
        if node.kind in ("Voice", "CueVoice"):
            staff = self._staff_of_voice(node.name, where)
            voice = staff.voice(node.name)
            inside = replace(where, staff=staff, voice=voice, settled=True)
            position = self._walk(node.body, inside, position)
            self._opened = staff, voice
            return position
        return self._walk(node.body, where, position)

    def _group_context(
        self, node: ContextNode, body: Node, where: _Where, position: Fraction
    ) -> Fraction:
        """Music on staves a brace or a bracket joins."""
        members: list[_Staff] = []
        inside = replace(where, group=members)
        if where.staff is not None:  # its music is on staves of its own
            inside = replace(inside, staff=None, voice=None, unmade=_Unmade(), settled=False)
        if node.arpeggios:
            self._arpeggio_joins.append((members, position, True))
        end = self._walk(body, inside, position)
        shared = program_of(node.sound)  # a piano's brace names the sound of both staves
        for member in members:
            member.program = shared if member.program is None else member.program
            member.hidden |= node.hidden
        if members:
            kind = GroupKind.BRACE if node.kind in _BRACES else GroupKind.BRACKET
            self._groups.append((kind, members))
            self._group_name(node, kind, members)
        if where.group is not None:
            where.group.extend(members)
        return end

    def _staff_context(
        self, node: ContextNode, body: Node, where: _Where, position: Fraction
    ) -> Fraction:
        """Music on a staff made or named for it."""
        around = where.staff if node.around else None
        first = where.staff is None and (where.unmade or self._implicit).staff is None
        staff = around or self._staff_named(node.name, where.group)
        staff.remove_empty = staff.remove_empty or bool(node.removal)
        staff.remove_first = staff.remove_first or node.removal == "all"
        if node.instrument:
            staff.instrument, staff.instrument_size = node.instrument, node.instrument_size
        staff.short_instrument = node.short_instrument or staff.short_instrument
        staff.hidden |= node.hidden
        staff.rhythm = staff.rhythm or node.kind == "RhythmicStaff"
        own = program_of(node.sound)
        staff.program = staff.program if own is None else own
        inside = replace(where, staff=staff, voice=staff.default, settled=False)
        self._opened = None
        position = self._walk(body, inside, position)
        self._opened = (self._opened or (staff, staff.default)) if first else None
        return position

    def _staff_of_voice(self, name: str, where: _Where) -> _Staff:
        """The staff a voice goes on; one in no staff goes on with the voice of its name."""
        if name and where.staff is None and (where.unmade or self._implicit).staff is None:
            for staff in self._staves:
                if staff.implicit and staff.named(name) is not None:
                    return staff
        return self._staff_for(where)

    def _read_asides(self) -> None:
        r"""Give each line of dynamics or chord names to a voice of spacers on its staff.

        That is the staff written before it, under which it stands; one written before every
        staff of its group stands over the first.
        """
        for node, where, position, under in self._asides:
            group = self._staves if where.group is None else where.group
            staff = under or (group[0] if group else None)
            if staff is None or node.body is None:
                continue
            voice = staff.voice()
            voice.above = under is None
            inner = replace(where, staff=staff, voice=voice, chords=node.kind == "ChordNames")
            inner = replace(inner, dynamics=node.kind == "Dynamics")
            self._walk(node.body, inner, position)

    def _chord_mode(self, node: ChordModeNode, where: _Where, position: Fraction) -> Fraction:
        r"""``\chordmode``: names over the staff in a ``ChordNames``, and elsewhere notes.

        They are as high as they are written, also in ``\relative``.
        """
        if not where.chords:
            mode = PitchMode.ABSOLUTE if where.mode is PitchMode.RELATIVE else where.mode
            where = replace(where, named=True, mode=mode)
        return self._walk(node.body, where, position)

    def _chord_name(self, node: ChordNameNode, where: _Where, position: Fraction) -> Fraction:
        """A chord's name as words at its moment, unless the one before it is the same."""
        if not where.chords:
            return self._walk(_chord_of(node), where, position)
        voice = self._home_voice(where)
        name = NO_CHORD
        if node.root is not None:
            root, bass = (
                None if each is None else self._transposed(_absolute(each), where, node.span)
                for each in (node.root, node.bass)
            )
            assert root is not None
            name = chord_name(root, node.sort, bass)
        shown = not (node.changes and name == voice.chord)
        voice.chord = name
        texts = (TextMark(name, below=not voice.above),) if shown else ()
        return self._rest(replace(node.spacer, marks=Marks(texts=texts)), where, position)

    def _group_name(self, node: ContextNode, kind: GroupKind, members: list[_Staff]) -> None:
        r"""Give a piano's name (its ``\with { instrumentName }``) to its first staff.

        A name there stands in the middle of the braced staves, as LilyPond sets the
        group's. A group whose staves have names of their own, or a bracketed group, keeps
        its name as written but does not show it yet.
        """
        if not (node.instrument or node.short_instrument):
            return
        named = any(member.instrument or member.short_instrument for member in members)
        if kind is not GroupKind.BRACE or named:
            message = N_("Kept as written but not shown: {what}")
            self._report(Severity.INFO, message, node.span, what="instrumentName")
            return
        members[0].instrument = node.instrument
        members[0].instrument_size = node.instrument_size
        members[0].short_instrument = node.short_instrument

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
        self._home_voice(where).take_side(node.number)
        self._voice_for(where).number = node.number
        return position

    def _stem(self, node: StemNode, where: _Where, position: Fraction) -> Fraction:
        home = self._home_voice(where)  # it goes with the voice to another staff
        if node.once:
            home.next_stem = node.direction
        else:
            home.stem = node.direction
            home.stem_free = not node.direction
        return position

    def _stem_now(self, where: _Where) -> tuple[int, bool]:
        r"""The stem direction of the note being made, and whether its voice has no say in it.

        A ``\once`` one is used up by it.
        """
        home = self._home_voice(where)
        once, home.next_stem = home.next_stem, None
        return (home.stem, home.stem_free) if once is None else (once, not once)

    def _break(self, node: BreakNode, _where: _Where, position: Fraction) -> Fraction:
        self._breaks[position] = self._breaks.get(position, False) or node.page
        return position

    def _no_break(self, node: NoBreakNode, _where: _Where, position: Fraction) -> Fraction:
        if not node.page:
            self._held.add(position)
        return position

    def _auto_breaks(self, node: AutoBreaksNode, _where: _Where, position: Fraction) -> Fraction:
        for said, fixed in ((node.lines, self._fixed_lines), (node.pages, self._fixed_pages)):
            if said:
                fixed[position] = not node.on
        return position

    def _switch_long_rests(
        self, node: LongRestsNode, _where: _Where, position: Fraction
    ) -> Fraction:
        self._long_rests[position] = node.on
        return position

    def _compressed(self, node: CompressedNode, where: _Where, position: Fraction) -> Fraction:
        inner = replace(where, joined=True)
        return self._walk(node.body, inner, position) if node.body else position

    def _joins(self, position: Fraction) -> bool:
        """Whether the rests of several bars that begin at a position print as one."""
        said = [at for at in self._long_rests if at <= position]
        return position in self._joined or (bool(said) and self._long_rests[max(said)])

    def _printed_as_one(self, bars: tuple[Bar, ...]) -> tuple[tuple[int, int], ...]:
        """See :attr:`Score.joined`."""
        if not self._joined and not any(self._long_rests.values()):
            return ()
        return joined_bars(bars, self._moments, self._joins)

    def _staff_lines(self, node: StaffLinesNode, where: _Where, position: Fraction) -> Fraction:
        self._staff_for(where).line_switches[position] = node.on
        return position

    def _system_place(self, node: SystemPlaceNode, _where: _Where, position: Fraction) -> Fraction:
        known = self._places.get(position) or SystemPlace(position, None)
        self._places[position] = replace(known, y_offset=node.y_offset, distances=node.distances)
        return position

    def _extension(self, node: ExtensionNode, _where: _Where, position: Fraction) -> Fraction:
        """One of Euterpes' silent commands (ADR 12), at the position it is written."""
        if node.name == BARS:
            self._bar_edges(node, position)
        elif node.name == PLACES:
            self._note_places(node, position)
        return position

    def _bar_edges(self, node: ExtensionNode, position: Fraction) -> None:
        r"""``\euterpes-bars``: where the bar lines of the line beginning here stand."""
        edges = numbers(node.arguments[0]) if len(node.arguments) == 1 else None
        if not edges or edges[0] <= 0 or any(a >= b for a, b in pairwise(edges)):
            message = N_("{name} needs one number for each bar line, growing from left to right")
            self._report(Severity.WARNING, message, node.span, name=f"\\{node.name}")
            return
        known = self._places.get(position) or SystemPlace(position, None)
        self._places[position] = replace(known, bar_edges=edges)
        self._edge_spans[position] = node.span

    def _note_places(self, node: ExtensionNode, position: Fraction) -> None:
        r"""``\euterpes-places``: where the notes of the line beginning here stand."""
        bars = numbers_by_bar(node.arguments[0]) if len(node.arguments) == 1 else None
        if bars is None or any(a >= b for a, b in pairwise(x for bar in bars for x in bar)):
            message = N_("{name} needs numbers growing from left to right, with | between bars")
            self._report(Severity.WARNING, message, node.span, name=f"\\{node.name}")
            return
        known = self._places.get(position) or SystemPlace(position, None)
        self._places[position] = replace(known, columns=bars)

    def _beam_count(self, node: BeamCountNode, where: _Where, position: Fraction) -> Fraction:
        self._home_voice(where).beam_counts[node.right] = node.count
        return position

    def _auto_beam(self, node: AutoBeamNode, where: _Where, position: Fraction) -> Fraction:
        self._home_voice(where).beam_off = not node.on
        return position

    def _set_beats(self, node: BeatsNode, where: _Where, position: Fraction) -> Fraction:
        if node.context == "Voice":
            voice = self._home_voice(where)
            voice.beats = (voice.beats or BeatSettings()).then(node.settings)
        elif node.context == "Staff":
            beats = self._staff_for(where).beats
            beats[position] = beats.get(position, BeatSettings()).then(node.settings)
        else:
            self._beats.append((position, node.settings))
        return position

    def _hidden_notes(self, node: HiddenNotesNode, where: _Where, position: Fraction) -> Fraction:
        self._home_voice(where).hidden = node.hidden
        return position

    def _hidden_rests(self, node: HiddenRestsNode, where: _Where, position: Fraction) -> Fraction:
        voice = self._home_voice(where)
        kind = EventKind.MEASURE_REST if node.whole_bars else EventKind.REST
        if node.once:
            voice.next_rest_hidden = kind if node.hidden else None
        elif node.hidden:
            voice.hidden_rests.add(kind)
        else:
            voice.hidden_rests.discard(kind)
        return position

    def _is_hidden(self, where: _Where, kind: EventKind) -> bool:
        r"""Whether an event about to be read is out of sight; a ``\once`` lasts to this moment."""
        voice = self._home_voice(where)
        once, voice.next_rest_hidden = voice.next_rest_hidden, None
        return voice.hidden or kind is once or kind in voice.hidden_rests

    def _ottava(self, node: OttavaNode, where: _Where, position: Fraction) -> Fraction:
        staff = self._staff_now(where)
        staff.ottavas[position] = node.shift
        staff.ottava_words.pop(position, None)  # \ottava sets its own words
        return position

    def _ottava_words(self, node: OttavaWordsNode, where: _Where, position: Fraction) -> Fraction:
        self._staff_now(where).ottava_words[position] = node.text
        return position

    # Pitch modes and transformations ------------------------------------------------------

    def _mode(self, node: ModeNode, where: _Where, position: Fraction) -> Fraction:
        saved = self._memory.relative
        start = _absolute(node.start) if node.start else None
        if node.mode is PitchMode.RELATIVE:
            measured = _Relative(start or RELATIVE_START, start=node.start)
            self._memory = self._memory._replace(relative=measured)
        octave = start.octave if start else ABSOLUTE_OCTAVE
        inner = replace(where, mode=node.mode, fixed_octave=octave)
        end = self._walk(node.body, inner, position) if node.body else position
        self._memory = self._memory._replace(relative=saved)
        return end

    def _transpose(self, node: TransposeNode, where: _Where, position: Fraction) -> Fraction:
        interval = Interval.between(_absolute(node.origin), _absolute(node.target))
        inner = replace(where, transpositions=(*where.transpositions, interval))
        if where.mode is PitchMode.RELATIVE:  # \relative leaves the inside of \transpose alone
            inner = replace(inner, mode=PitchMode.ABSOLUTE)
        return self._walk(node.body, inner, position) if node.body else position

    def _tuplet(self, node: TupletNode, where: _Where, position: Fraction) -> Fraction:
        # What the braces begin by setting, \tupletUp and the like, shapes this tuplet too:
        # LilyPond makes its number and bracket after reading them.
        if isinstance(node.body, SequentialNode):
            for item in node.body.items:
                if not isinstance(item, TupletStyleNode):
                    break
                self._tuplet_style(item, where, position)
        home = self._home_voice(where)
        once, home.next_tuplet = home.next_tuplet, {}
        hidden = node.hidden or _all_in_voices(node.body) or _is_all_skips(node.body)
        tuplet = Tuplet(
            self._next_tuplet,
            node.numerator,
            node.denominator,
            not hidden and bool(once.get("number", home.tuplet_number)),
            False if hidden else bool(once.get("bracket", home.tuplet_bracket)),
            node.hidden,
            side=once.get("side", home.tuplet_side),
        )
        self._next_tuplet += 1
        length = node.each or home.tuplet_span
        if length and not hidden:
            self._spans[tuplet.id] = _TupletSpan(position, length, {0: tuplet})
        scale = where.scale * tuplet.ratio
        inner = replace(where, tuplets=(*where.tuplets, tuplet), scale=scale)
        return self._walk(node.body, inner, position) if node.body else position

    def _tuplets_at(self, where: _Where, position: Fraction) -> tuple[Tuplet, ...]:
        """The tuplets of a note: of one with several figures, the group the note is in."""
        return tuple(
            self._group(tuplet, self._spans[tuplet.id], where, position)
            if tuplet.id in self._spans
            else tuplet
            for tuplet in where.tuplets
        )

    def _group(
        self, tuplet: Tuplet, span: _TupletSpan, where: _Where, position: Fraction
    ) -> Tuplet:
        """The group of a tuplet that a time is in, shown as the settings then in force say."""
        number = (position - span.start) // span.length
        if number not in span.groups:
            home = self._home_voice(where)
            span.groups[number] = replace(
                tuplet,
                id=self._next_tuplet,
                number=home.tuplet_number,
                bracket=home.tuplet_bracket,
                side=home.tuplet_side,
            )
            self._next_tuplet += 1
        return span.groups[number]

    def _tuplet_span(self, node: TupletSpanNode, where: _Where, position: Fraction) -> Fraction:
        self._home_voice(where).tuplet_span = node.length
        return position

    def _dynamic_side(self, node: DynamicSideNode, where: _Where, position: Fraction) -> Fraction:
        self._home_voice(where).dynamic_side = node.side
        return position

    def _hairpin_style(self, node: HairpinStyleNode, where: _Where, position: Fraction) -> Fraction:
        voice = self._home_voice(where)
        if node.once:
            asked = voice.next_hairpin.get(node.sign, node)
            voice.next_hairpin[node.sign] = HairpinStyleNode(
                node.span,
                node.sign,
                asked.as_text if node.as_text is None else node.as_text,
                asked.words if node.words is None else node.words,
                asked.line if node.line is None else node.line,
            )
            return position
        for sign in (node.sign,) if node.sign else ():
            if node.as_text is not None:
                voice.hairpin_text[sign] = node.as_text
            if node.words is not None:
                voice.hairpin_words[sign] = node.words
        if node.line is not None:
            voice.hairpin_line = node.line
        return position

    def _hairpin_drawn(self, marks: Marks, where: _Where) -> tuple[bool, str, bool]:
        """How the hairpin begun at a note is drawn: whether as words, those, and their line."""
        voice, sign = self._home_voice(where), marks.hairpin_start
        if not sign:
            return marks.hairpin_text, "", True
        as_text, words = marks.hairpin_text, marks.hairpin_words
        if not as_text:
            as_text, words = voice.hairpin_text[sign], voice.hairpin_words[sign]
        line = voice.hairpin_line
        for once in (voice.next_hairpin.pop("", None), voice.next_hairpin.pop(sign, None)):
            if once is None:
                continue
            as_text = as_text if once.as_text is None else once.as_text
            words = words if once.words is None else once.words
            line = line if once.line is None else once.line
        usual = "cresc." if sign == "cresc" else "dim."
        return as_text, words if as_text and words != usual else "", line or not as_text

    def _slur_side(self, node: SlurSideNode, where: _Where, position: Fraction) -> Fraction:
        self._home_voice(where).slur_side = node.side
        return position

    def _double_slurs(self, node: DoubleSlursNode, where: _Where, position: Fraction) -> Fraction:
        self._home_voice(where).double_slurs = node.on
        return position

    def _spanner_text(self, node: SpannerTextNode, where: _Where, position: Fraction) -> Fraction:
        home = self._home_voice(where)
        if node.ends:
            home.spanner_end = node.text.strip()
        else:
            home.spanner_text = node.text.strip()
        return position

    def _spanner_dynamic(self, marks: Marks, where: _Where) -> str:
        """The dynamic printed at the end of a line of words that ends here: ``dim. - - - f``."""
        ends = self._home_voice(where).spanner_end if "stop" in marks.text_span else ""
        return ends if ends in DYNAMICS else ""

    def _head_style(self, node: HeadStyleNode, where: _Where, position: Fraction) -> Fraction:
        home = self._home_voice(where)
        if node.once:
            home.next_head = node.style
        else:
            home.head_style = node.style
        return position

    def _text_font(self, node: TextFontNode, where: _Where, position: Fraction) -> Fraction:
        if node.score:
            self._sign_texts[position] = node.signs
        else:
            self._home_voice(where).sign_texts = node.signs
        return position

    def _with_finger_words(self, event: Event, where: _Where) -> Event:
        """An event whose words are digits in the font of figures: they are its fingerings."""
        signs = self._home_voice(where).sign_texts
        if signs is None:
            asked = [at for at in self._sign_texts if at <= event.onset]
            signs = bool(asked) and self._sign_texts[max(asked)]
        if not signs or not event.texts:
            return event
        texts = []
        fingers: list[tuple[int, bool]] = []
        for text in event.texts:
            row = finger_row(text.text)
            if len(row) == 1 and event.notes:
                fingers.append((int(row), text.below))
            else:
                texts.append(replace(text, text=row, fingering=True) if row else text)
        if not fingers:
            return replace(event, texts=tuple(texts))
        *before, last = event.notes
        if last.finger is None:
            (finger, below), *fingers = fingers
            last = replace(last, finger=finger, finger_below=below)
        last = replace(last, extra_fingers=(*last.extra_fingers, *fingers))
        return replace(event, texts=tuple(texts), notes=(*before, last))

    def _finger_side(self, node: FingerSideNode, where: _Where, position: Fraction) -> Fraction:
        home = self._home_voice(where)
        if node.once:
            home.next_fingers_beside = node.side
        else:
            home.fingers_beside = node.side
        return position

    def _time_style(self, node: TimeStyleNode, where: _Where, position: Fraction) -> Fraction:
        r"""``\numericTimeSignature`` and its like: this staff's 4/4 and 2/2, from here on."""
        self._staff_for(where).numeric_time = node.numeric
        return position

    def _tuplet_style(self, node: TupletStyleNode, where: _Where, position: Fraction) -> Fraction:
        home = self._home_voice(where)
        asked = {"number": node.number, "bracket": node.bracket, "side": node.side}
        for name, value in asked.items():
            if value is None:
                continue
            if node.once:
                home.next_tuplet[name] = value
            else:
                setattr(home, f"tuplet_{name}", value)
        return position

    def _mark(self, node: MarkNode, where: _Where, position: Fraction) -> Fraction:
        r"""A ``\mark``: one is printed at a moment, over the score, however many parts write it."""
        staff = self._staff_for(where)
        if node.articulations:  # a sign over the last note's end, such as a closing fermata
            staff.mark_last(position, articulations=node.articulations)
        if node.dynamic:
            staff.mark_last(position, dynamic=node.dynamic)
        texts = node.texts if node.number is None else (TextMark(""),)
        if texts:
            looks = {**self._mark_looks, **self._next_mark_looks}
            self._next_mark_looks = {}
            over = OverBar(position, node.align, node.ends)
            if (position, node.align) not in self._marked:
                self._marked.add((position, node.align))
                if node.number is not None:
                    self._mark_numbers[position] = node.number
                staff.waiting.append((position, tuple(looked(t, over, looks) for t in texts)))
        return position

    def _mark_count(self, node: MarkCountNode, _where: _Where, position: Fraction) -> Fraction:
        if node.formatter:
            self._mark_formatters[position] = node.formatter
        if node.number is not None:
            self._mark_counts[position] = node.number
        return position

    def _mark_look(self, node: MarkLookNode, _where: _Where, position: Fraction) -> Fraction:
        (self._next_mark_looks if node.once else self._mark_looks)[node.name] = node.value
        return position

    def _named_marks(self, staves: list[Staff], bars: tuple[Bar, ...]) -> list[Staff]:
        r"""The staves with every mark that is counted given its letter or its number.

        They are counted in the order they are printed, whichever parts write them.
        """
        if not self._mark_numbers:
            return staves
        names = names_of(self._mark_numbers, self._mark_counts, self._mark_formatters, bars)
        return [
            replace(
                staff,
                voices=tuple(
                    replace(voice, events=tuple(with_name(event, names) for event in voice.events))
                    for voice in staff.voices
                ),
            )
            for staff in staves
        ]

    def _grace(self, node: GraceNode, where: _Where, position: Fraction) -> Fraction:
        if node.body is not None:
            inner = replace(where, grace=True, grace_slash=node.slashed, grace_slur=node.slurred)
            self._walk(node.body, inner, position)
        return position

    def _unfold_repeats(self, node: UnfoldNode, where: _Where, position: Fraction) -> Fraction:
        inner = replace(where, unfolded=where.unfolded | node.kinds)
        return self._walk(node.body, inner, position) if node.body else position

    def _pass(self, node: PassNode, where: _Where, position: Fraction) -> Fraction:
        r"""``\volta 2 music`` and ``\unfolded music``: in the passes that are written out."""
        number = self._frames[-1].number if self._frames else None
        if node.passes is None:
            heard = number is not None
        else:
            heard = number is None or number + 1 in node.passes
        if node.body is None:
            return position
        if heard:
            return self._walk(node.body, where, position)
        return self._unheard(node.body, where, position)

    def _tagged(self, node: TagNode | ChosenNode, where: _Where, position: Fraction) -> Fraction:
        return self._walk(node.body, where, position) if node.body else position

    def _left_out(self, node: LeftOutNode, where: _Where, position: Fraction) -> Fraction:
        return self._unheard(node.unheard.music, where, position)

    def _unheard(self, music: Node, where: _Where, position: Fraction) -> Fraction:
        """Pass over music that is not in the score: the next note is measured from its last."""
        aside = _Interpreter([])
        aside._memory = self._memory
        aside._walk(music, _Where(mode=where.mode, fixed_octave=where.fixed_octave), position)
        self._memory = aside._memory
        return position

    def _repeat(self, node: RepeatNode, where: _Where, position: Fraction) -> Fraction:
        if node.kind in where.unfolded:
            return self._unfold(replace(node, kind="unfold"), where, position)
        if node.kind in ("unfold", "percent", "tremolo"):
            return self._unfold(node, where, position)
        frame = _Frame(node.count)
        self._frames.append(frame)
        body_end = self._walk(node.body, where, position) if node.body else position
        self._frames.pop()
        endings: list[tuple[Fraction, Fraction]] = []
        cursor = body_end
        for alternative in node.alternatives:
            end = self._walk(alternative, where, cursor)
            endings.append((cursor, end))
            self._endings.setdefault(cursor, body_end)
            cursor = end
        passes = node.passes
        if frame.start is not None and not endings:  # the endings stood inside the braces
            body_end, endings, passes = frame.start, frame.endings, frame.passes
        taken = _taken(passes, node.count)
        self._repeats.append(Repeat(position, body_end, tuple(endings), node.count, taken))
        return cursor

    def _alternative(self, node: AlternativeNode, where: _Where, position: Fraction) -> Fraction:
        r"""``\alternative`` inside the braces of its repeat."""
        frame = self._frames[-1] if self._frames else None
        if frame is None or frame.number is None:
            start = position
            if frame is not None:
                frame.start, frame.passes = position, node.passes
            for ending in node.endings:
                end = self._walk(ending, where, position)
                if frame is not None:
                    frame.endings.append((position, end))
                    self._endings.setdefault(position, start)
                position = end
            return position
        if not node.endings:
            return position
        spare = tuple((position, position) for _ in node.endings)
        said = _taken(node.passes, frame.count)
        taken = Repeat(position, position, spare, frame.count, said).ending_of(frame.number)
        self._memory = frame.ends.get(taken - 1, self._memory)
        position = self._walk(node.endings[taken], where, position)
        frame.ends.setdefault(taken, self._memory)
        return position

    def _unfold(self, node: RepeatNode, where: _Where, position: Fraction) -> Fraction:
        """Write a repeat out: the body and the right ending, once per pass."""
        if node.kind == "tremolo" and _two_notes(node) is not None and not where.grace:
            self._pair_place = 0
            return self._walk(node.body, replace(where, pair=node.count), position)  # type: ignore[arg-type]
        if node.kind == "tremolo" and _one_note(node) and not where.grace:
            return self._walk(node.body, replace(where, struck=node.count), position)  # type: ignore[arg-type]
        spare = tuple((position, position) for _ in node.alternatives)
        taken = _taken(node.passes, node.count)
        layout = Repeat(position, position, spare, node.count, taken)
        # LilyPond reads the music once: every pass sounds what the first one did, and each
        # ending is measured from the one written before it.
        before = self._memory
        ends: dict[int, _Memory] = {}
        frame = _Frame(node.count)
        self._frames.append(frame)
        for number in range(layout.passes):
            self._memory = before
            frame.number = number
            if node.body is not None:
                position = self._walk(node.body, where, position)
            if node.alternatives:
                ending = layout.ending_of(number)
                self._memory = ends.get(ending - 1, self._memory)
                position = self._walk(node.alternatives[ending], where, position)
                ends.setdefault(ending, self._memory)
        self._frames.pop()
        if ends:
            self._memory = ends[max(ends)]
        return position

    # Settings ------------------------------------------------------------------------------

    def _time(self, node: TimeNode, where: _Where, position: Fraction) -> Fraction:
        whole = self._bar_at(position) if node.only_shown else None
        time = replace(node.time, whole=whole)
        self._times[position] = TimeChange(position, time, counted=not node.only_shown)
        self._beats.append((position, None))
        if node.beats is not None:
            self._beats.append((position, node.beats))
        return position

    def _measure_length(
        self, node: MeasureLengthNode, where: _Where, position: Fraction
    ) -> Fraction:
        r"""Bars as long as told from here, under the numbers in force, which print nothing.

        ``\time`` sets the length of the bars with its numbers; this sets it alone. The beats
        stay those of the numbers, so a ``\time`` at the same moment keeps its own and prints.
        """
        before = self._metre_at(position) or TimeChange(position, DEFAULT_TIME, printed=False)
        numbers = Fraction(before.time.numerator, before.time.denominator)
        time = replace(before.time, whole=None if node.length == numbers else node.length)
        printed = before.printed and before.position == position
        self._times[position] = replace(before, position=position, time=time, printed=printed)
        return position

    def _metre_at(self, position: Fraction) -> TimeChange | None:
        """The change of metre in force at a position, if the file has written one by then."""
        written = [at for at in self._times if at <= position]
        return self._times[max(written)] if written else None

    def _bar_at(self, position: Fraction) -> Fraction:
        """How long the bars are at a position, by the metre in force there."""
        metre = self._metre_at(position)
        return metre.time.bar_length if metre is not None else Fraction(1)

    def _key(self, node: KeyNode, where: _Where, position: Fraction) -> Fraction:
        tonic = self._transposed(_absolute(node.tonic), where, node.span)
        self._staff_now(where).keys[position] = Key.from_tonic(tonic, node.mode)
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
        staff = self._staff_now(where)
        staff.clefs[position] = node.clef
        if staff.force_clef:  # print this clef even where it changes nothing, as LilyPond does
            staff.forced_clefs.add(position)
            staff.force_clef = False
        return position

    def _arpeggio(self, node: ArpeggioNode, where: _Where, position: Fraction) -> Fraction:
        """The sign of the arpeggios after it, or whether those of its brace are one line."""
        if node.joined is not None:
            if where.group is not None:
                self._arpeggio_joins.append((where.group, position, node.joined))
        elif node.once:
            self._home_voice(where).next_arpeggio = node.shape
        else:
            self._home_voice(where).arpeggio = node.shape or ""
        return position

    def _arpeggio_now(self, marks: Marks, where: _Where) -> str:
        """The sign of the arpeggio at the event being made, if it has one."""
        voice = self._home_voice(where)
        shape = voice.arpeggio if voice.next_arpeggio is None else voice.next_arpeggio
        voice.next_arpeggio = None
        return shape if "arpeggio" in marks.articulations else ""

    def _force_clef(self, node: ForceClefNode, where: _Where, position: Fraction) -> Fraction:
        self._staff_now(where).force_clef = node.on
        return position

    def _tempo(self, node: TempoNode, where: _Where, position: Fraction) -> Fraction:
        r"""A ``\tempo``, which is printed once over the score when several parts write it."""
        beat = node.beat or Fraction(1, 4)
        shift, self._next_tempo_shift = self._next_tempo_shift or self._tempo_shift, None
        size = self._tempo_size if self._next_tempo_size is None else self._next_tempo_size
        self._next_tempo_size = None
        mark = TempoMark(
            position,
            beat,
            node.per_minute,
            node.text,
            node.bold,
            node.italic,
            shift,
            node.up_to,
            size + node.size,
        )
        if mark not in self._tempos:
            self._tempos.append(mark)
        return position

    def _offset(self, node: OffsetNode, where: _Where, position: Fraction) -> Fraction:
        r"""``\override X.extra-offset``: the next mark of that kind, or all from here, moves."""
        move = (node.right, node.down)
        if node.grob == "MetronomeMark":
            if node.once:
                self._next_tempo_shift = move
            else:
                self._tempo_shift = move
            return position
        home = self._home_voice(where)
        (home.next_offsets if node.once else home.offsets)[node.grob] = move
        return position

    def _place(self, node: PlaceNode, where: _Where, position: Fraction) -> Fraction:
        r"""``\override Beam.positions``: the next beam, or all from here, stands where told."""
        if node.name == TEMPO_SIZE:
            size = node.numbers[0] if node.numbers else 0.0
            if node.once:
                self._next_tempo_size = size
            else:
                self._tempo_size = size
            return position
        home = self._home_voice(where)
        (home.next_places if node.once else home.places)[node.name] = node.numbers
        return position

    def _places_of(self, where: _Where) -> tuple[tuple[str, tuple[float, ...]], ...]:
        r"""Where the voice's overrides set what begins at its next event; ends a ``\once``."""
        home = self._home_voice(where)
        once, home.next_places = home.next_places, {}
        return tuple(each for each in {**home.places, **once}.items() if each[1])

    def _offsets_of(self, where: _Where, marks: Marks) -> dict[str, tuple[float, float]]:
        r"""What moves an event's marks: the voice's overrides (a ``\once`` is used up), tweaks."""
        home = self._home_voice(where)
        once, home.next_offsets = home.next_offsets, {}
        found = {**home.offsets, **once}
        for kind, right, down in marks.offsets:
            found[kind] = (right, down)
        return found

    def _partial(self, node: PartialNode, where: _Where, position: Fraction) -> Fraction:
        length = node.length
        if node.elapsed:  # a measure position: the bar's rest is what is still to come
            length = self._bar_at(position) - length
        if position == 0:
            self._pickup = length
        else:  # later on it says how much of the bar is still to come
            self._partials[position] = length
        return position

    def _bar(self, node: BarNode, where: _Where, position: Fraction) -> Fraction:
        self._barlines[position] = node.barline
        return position

    def _repeat_commands(
        self, node: RepeatCommandsNode, where: _Where, position: Fraction
    ) -> Fraction:
        """Repeat signs and ending brackets set by hand, which are drawn and repeat nothing."""
        if node.ends or node.begins:
            both = node.ends and node.begins
            single = Barline.REPEAT_END if node.ends else Barline.REPEAT_START
            self._barlines[position] = Barline.REPEAT_END_START if both else single
        if node.volta_ends:
            self._volta_ends.add(position)
        if node.volta is not None:
            self._hand_voltas[position] = node.volta
        return position

    def _voltas_by_hand(self, length: Fraction) -> tuple[Volta, ...]:
        ends = sorted({*self._volta_ends, *self._hand_voltas, length})
        return tuple(
            Volta(start, next(end for end in ends if end > start), label)
            for start, label in sorted(self._hand_voltas.items())
            if start < length
        )

    def _cadenza(self, node: CadenzaNode, where: _Where, position: Fraction) -> Fraction:
        self._cadenzas.setdefault(position, node.begins)
        return position

    def _bar_number(self, node: BarNumberNode, where: _Where, position: Fraction) -> Fraction:
        self._bar_numbers[position] = node.number
        return position

    def _bar_check(self, node: BarCheckNode, where: _Where, position: Fraction) -> Fraction:
        if not where.grace:
            self._checks.setdefault(node.span, position)
        return position

    # Notes and rests -----------------------------------------------------------------------

    def _note(self, node: NoteNode, where: _Where, position: Fraction) -> Fraction:
        reference = self._memory.relative.pitch
        if node.repeat:
            heard = self._memory.note if node.bare else self._memory.chord
            uses: tuple[PitchUse, ...] = ()
            copies = heard.uses
            if not heard.pitches:
                message = (
                    N_("A duration alone has no note before it to repeat")
                    if node.bare
                    else N_("q has no chord before it to repeat")
                )
                self._report(Severity.ERROR, message, node.span)
        else:
            heard = self._pitches(node, where)
            uses, copies = heard.uses, ()
        pitches = heard.pitches
        if node.chord and not node.repeat:
            self._memory = self._memory._replace(chord=heard)
        length = Fraction(0) if where.grace else node.duration.length * where.scale
        shape = node.duration
        if where.pair or where.struck:  # a note of a tremolo lasts as long as all its repeats
            times = where.pair or where.struck
            length *= times
            shape = Duration.from_length(node.duration.length * times) or shape
        kind = EventKind.NOTE if pitches and not node.rest else EventKind.REST
        if kind is EventKind.NOTE:
            self._memory = self._memory._replace(note=heard)
        number = self._voice_for(where).number  # fingers go below in \voiceTwo and \voiceFour
        upper = number == 0 or number % 2 == 1
        home = self._home_voice(where)
        style = home.head_style if home.next_head is None else home.next_head
        home.next_head = None
        left = home.fingers_beside if home.next_fingers_beside is None else home.next_fingers_beside
        home.next_fingers_beside = None
        diamond = style == "harmonic" or node.marks.harmonic
        notes = tuple(
            _looking(
                _note(pitch, node, index, upper),
                diamond or _written_harmonic(node, index),
                left == "left" and _chord_finger(node, index),
                left == "right" and _chord_finger(node, index),
                None if node.repeat or index >= len(node.pitches) else node.pitches[index].head_log,
            )
            for index, pitch in enumerate(pitches)
        )
        if left in ("up", "down"):  # every digit of the chord on that side
            notes = tuple(
                replace(note, finger_below=left == "down") if _chord_finger(node, index) else note
                for index, note in enumerate(notes)
            )
        elif number == 0 and not left:
            notes = _fingers_split(node, notes)
        event = self._event(node, where, position, _Value(kind, length, shape, notes))
        if node.rest and pitches:
            event = replace(event, rest_pitch=pitches[0])
        self._add(event, where, self._syntax_of(node, where, reference, (uses, copies)))
        return position + length

    def _rest(self, node: RestNode, where: _Where, position: Fraction) -> Fraction:
        duration, start = node.duration, position
        count = 1
        if node.kind is EventKind.MEASURE_REST and duration.multiplier.denominator == 1:
            count, duration = self._rested_bars(duration, position)
        syntax = self._syntax_of(node, where, self._memory.relative.pitch)
        for _ in range(count):
            length = Fraction(0) if where.grace else duration.length * where.scale
            value = _Value(node.kind, length, duration)
            self._add(self._event(node, where, position, value), where, syntax)
            position += length
        if node.kind is EventKind.MEASURE_REST:
            self._moments.update((start, position))
            if where.joined:
                self._joined.add(start)
        return position

    def _rested_bars(self, duration: Duration, position: Fraction) -> tuple[int, Duration]:
        """How many bars a rest of whole bars is for, and how each of them is written.

        ``R1*2`` rests two bars of 4/4. ``R4*5`` is a bar of 5/4 and not five of a quarter.
        """
        unit = Duration(duration.log2, duration.dots)
        metre = self._metre_at(position)
        measure = metre.time.bar_length if metre is not None else unit.length
        if measure == unit.length or duration.length % measure:
            return int(duration.multiplier), unit
        count = int(duration.length / measure)
        return count, duration if count == 1 else as_duration(measure)

    def _next_in_pair(self, where: _Where, value: _Value) -> int:
        """1 for the first note of a two-note tremolo, 2 for the second, 0 outside one."""
        if not where.pair or value.kind is not EventKind.NOTE:
            return 0
        self._pair_place += 1
        return self._pair_place

    def _event(
        self, node: NoteNode | RestNode, where: _Where, position: Fraction, value: _Value
    ) -> Event:
        home = self._home_voice(where)
        marks = _with_doubled_slurs(_one_slur_at_a_time(node.marks, home), home)
        placed = self._offsets_of(where, marks)
        counts = self._home_voice(where).beam_counts if value.kind is EventKind.NOTE else {}
        as_text, words, line = self._hairpin_drawn(marks, where)
        stem, stem_free = self._stem_now(where)
        event = Event(
            id=self._next_id,
            kind=value.kind,
            onset=position,
            length=value.length,
            duration=value.duration,
            notes=value.notes if value.kind is EventKind.NOTE else (),
            tuplets=self._tuplets_at(where, position),
            grace=where.grace,
            grace_slash=where.grace_slash,
            grace_slur=where.grace_slur,
            beam=BeamMark.OFF
            if marks.beam is BeamMark.AUTO and self._home_voice(where).beam_off
            else marks.beam,
            beats=self._home_voice(where).beats,
            beam_left=counts.pop(False, -1),
            beam_right=counts.pop(True, -1),
            slur_starts=marks.slur_starts,
            slur_ends=marks.slur_ends,
            phrase_starts=marks.phrase_starts,
            phrase_ends=marks.phrase_ends,
            melisma=marks.melisma + self._beam_held(marks, where),
            slur_voice=id(self._home_voice(where)),
            slur_side=marks.slur_side or self._home_voice(where).slur_side,
            phrase_side=marks.phrase_side or self._home_voice(where).slur_side,
            articulations=marks.articulations,
            arpeggio_shape=self._arpeggio_now(marks, where),
            forced_above=marks.forced_above,
            forced_below=marks.forced_below,
            dynamic=marks.dynamic or self._spanner_dynamic(marks, where),
            dynamic_above=self._home_voice(where).above
            or marks.dynamic_above
            or (bool(marks.dynamic) and self._home_voice(where).dynamic_side > 0),
            hairpin_above=(marks.hairpin_side or self._home_voice(where).dynamic_side) > 0,
            dynamic_shift=placed.get("DynamicText", marks.dynamic_shift),
            tie_shift=marks.tie_shift,
            offsets=tuple((kind, *move) for kind, move in placed.items()),
            places=self._places_of(where),
            hairpin_start=marks.hairpin_start,
            hairpin_end=marks.hairpin_end,
            texts=self._sided(_moved(_texts(marks, value), placed, marks), where),
            pedal=marks.pedal,
            trill_span=marks.trill_span,
            text_span=tuple(
                f"start:{self._home_voice(where).spanner_text}" if each == "start" else each
                for each in marks.text_span
            ),
            hairpin_text=as_text,
            hairpin_words=words,
            hairpin_line=line,
            tremolo=_tremolo_of(node, where, marks, value),
            tremolo_pair=self._next_in_pair(where, value),
            span=node.span,
            stem=stem,
            stem_free=stem_free,
            hidden=self._is_hidden(where, value.kind),
        )
        self._next_id += 1
        return self._with_finger_words(event, where)

    def _beam_held(self, marks: Marks, where: _Where) -> int:
        """1 where a beam that holds a syllable begins, -1 where it ends, 0 elsewhere."""
        voice = self._home_voice(where)
        if where.grace and marks.beam is not BeamMark.END:
            return 0  # grace notes are beamed apart, but the end of any beam is the syllable's
        if marks.beam is BeamMark.START and voice.beam_off and not voice.beam_holds:
            voice.beam_holds = True
            return 1
        if marks.beam is BeamMark.END and voice.beam_holds:
            voice.beam_holds = False
            return -1
        return 0

    def _sided(self, texts: tuple[TextMark, ...], where: _Where) -> tuple[TextMark, ...]:
        r"""Words written with ``-`` go above in ``\voiceOne`` and ``\voiceThree``, else below."""
        voice = self._voice_for(where)
        upper = voice.number % 2 == 1 or voice.above
        return tuple(
            replace(text, below=not upper) if text.neutral and text.below == upper else text
            for text in texts
        )

    def _add(self, event: Event, where: _Where, syntax: NoteSyntax) -> None:
        voice = self._voice_for(where)
        staff = self._staff_for(where)
        if staff.waiting and event.kind is not EventKind.SKIP and not event.grace:
            event = replace(event, texts=event.texts + staff.take_waiting(event.onset))
        if event.kind is not EventKind.MEASURE_REST:
            self._moments.update((event.onset, event.end))
        held = voice.add(event)
        if where.named:  # an edit could not write one note of it otherwise
            self._syntax.pop(held, None)
        elif held == event.id:
            self._syntax[event.id] = syntax
        elif held in self._syntax:  # merged into a chord: its readings go with the chord's
            chord = self._syntax[held]
            self._syntax[held] = replace(
                chord, uses=chord.uses + syntax.uses, copies=chord.copies + syntax.copies
            )
        self._last_voice = voice

    def _lyrics(self, node: LyricsNode, _where: _Where, position: Fraction) -> Fraction:
        """Keep a line of lyrics for its voice: named, or the one written just before."""
        target: _Voice | str | None = node.voice or self._last_voice
        if target is None:
            self._report(Severity.WARNING, N_("These lyrics have no music before them"), node.span)
        else:
            for words in (node.tokens, *node.beside):
                line = replace(node, tokens=words, beside=())
                self._lyric_requests.append((target, line, position))
        return position

    def _named_voice(self, name: str) -> _Voice | None:
        return next((v for staff in self._staves if (v := staff.named(name)) is not None), None)

    def _sing(self, staves: list[Staff]) -> tuple[list[Staff], tuple[LyricLine, ...]]:
        """Put each line of lyrics on the notes of its voice; keep the lines for editing."""
        events = {e.id: e for staff in staves for voice in staff.voices for e in voice.events}
        sung: dict[int, list[Syllable]] = {}
        lines: list[LyricLine] = []
        verses: dict[int, int] = {}
        for target, node, position in self._lyric_requests:
            voice = self._named_voice(target) if isinstance(target, str) else target
            if voice is None:
                message = N_("There is no voice called {name} to sing these lyrics to")
                self._report(Severity.WARNING, message, node.span, name=str(target))
                continue
            own = [events[i] for i in voice.event_ids() if i in events]
            notes = singable(own)
            verse = verses.get(id(voice), 0)
            verses[id(voice)] = verse + 1
            tokens = node.tokens
            if node.timed:
                notes, tokens = _by_time(tokens, own, notes, position)
            elif any(token.kind == "every" for token in tokens):
                notes, tokens = _over_slurs(tokens, own, notes)
            syllables, places = _align(tokens, len(notes), verse)
            ids = tuple(e.id for e in notes)
            lines.append(LyricLine(node.body, ids, syllables, verse, places))
            for event, syllable in zip(notes, syllables, strict=True):
                if syllable is not None:
                    sung.setdefault(event.id, []).append(syllable)
        return [_with_lyrics(staff, sung) for staff in staves], tuple(lines)

    def _syntax_of(
        self,
        node: NoteNode | RestNode,
        where: _Where,
        reference: Pitch,
        read: tuple[tuple[PitchUse, ...], tuple[PitchUse, ...]] = ((), ()),
    ) -> NoteSyntax:
        """How an event is written; ``read`` holds its own readings and those it copies."""
        relative = where.mode is PitchMode.RELATIVE
        return NoteSyntax(
            uses=read[0],
            copies=read[1],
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
            repeat=isinstance(node, NoteNode) and node.repeat,
            bare=isinstance(node, NoteNode) and node.bare,
        )

    def _pitches(self, node: NoteNode, where: _Where) -> _Heard:
        """The sounding pitches of a note or chord, moving the relative reference on."""
        uses: list[PitchUse] = []
        measured = self._memory.relative
        for written in node.pitches:
            pitch = self._checked(written, self._resolve(written, where, measured.pitch))
            uses.append(
                PitchUse(
                    self._next_use,
                    written,
                    where.mode,
                    where.fixed_octave,
                    where.transpositions,
                    node.language,
                    pitch,
                    measured.after,
                    measured.start,
                    measured.checks,
                )
            )
            measured = _Relative(pitch, self._next_use)
            self._next_use += 1
        if where.mode is PitchMode.RELATIVE and uses:
            first = _Relative(uses[0].pitch, uses[0].order)
            self._memory = self._memory._replace(relative=first)
        sounding = tuple(self._transposed(use.pitch, where, node.span) for use in uses)
        return _Heard(sounding, tuple(uses))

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

    def _place_marks(self, staves: list[_Staff]) -> None:
        r"""Every ``\mark`` with no note after it: on its staff, or else on the first that has one.

        It is the whole score's, so one written beside an empty staff is not lost.
        """
        lost = [each for context in self._staves for each in context.place_waiting()]
        for position, texts in lost:
            for context in staves:
                if context.mark_next(position, texts) or context.mark_last(position, texts=texts):
                    break

    def _assemble(self, header: dict[str, str]) -> Score:
        staves = [staff for staff in self._staves if not (staff.implicit and staff.empty)]
        self._place_marks(staves)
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
            self._partials,
            {at: first for at, first in self._endings.items() if at > first},
        )
        self._check_bars(bars, length)
        bars = renumbered(split_bars(bars, self._breaks, lines), self._bar_numbers)
        joined = self._printed_as_one(bars)
        self._check_edges(bars, joined)
        built = self._named_marks(built, bars)
        events = [event for staff in built for voice in staff.voices for event in voice.events]
        sections = with_jump(sections, straight, find_jump(events, bars, length))
        numbers = {id(staff): number for number, staff in enumerate(staves)}
        joinings = [
            ({numbers[id(each)] for each in members if id(each) in numbers}, at, on)
            for members, at, on in self._arpeggio_joins
        ]
        built = with_joined_arpeggios(built, joinings)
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
            voltas=(*voltas, *self._voltas_by_hand(length)),
            inner_signs=_unwritten_signs(signs, self._barlines, bars),
            repeat_passes=tuple(
                (repeat.body_end, repeat.passes)
                for repeat in self._outer_repeats()
                if not repeat.endings and repeat.passes > 2
            ),
            header=tuple(header.items()),
            lyrics=lyrics,
            breaks=tuple(sorted(at for at in self._breaks if 0 < at < length)),
            page_breaks=tuple(
                sorted(at for at, page in self._breaks.items() if page and 0 < at < length)
            ),
            opens_page=self._breaks.get(Fraction(0), False),
            lines_at=frozenset(lines),
            untimed=_stretches(self._cadenzas, length),
            beats=_beats_within(self._beats) if any(given for _at, given in self._beats) else (),
            opens_with_repeat=self._barlines.get(Fraction(0)) is Barline.REPEAT_START,
            held=tuple(sorted(at for at in self._held - set(self._breaks) if 0 < at < length)),
            fixed_lines=_stretches(self._fixed_lines, length),
            fixed_pages=_stretches(self._fixed_pages, length),
            joined=joined,
            system_places=tuple(place for _at, place in sorted(self._places.items())),
        )

    def _time_changes(self) -> tuple[TimeChange, ...]:
        changes = dict(self._times)
        first = changes.get(Fraction(0), TimeChange(Fraction(0), DEFAULT_TIME))
        changes[first.position] = replace(first, printed=True)  # a piece begins with its numbers
        return tuple(change for _at, change in sorted(changes.items()))

    def _repeat_structure(
        self, length: Fraction
    ) -> tuple[
        tuple[Section, ...], tuple[Section, ...], tuple[Volta, ...], dict[Fraction, Barline]
    ]:
        """The play order, the same without repeats, the volta brackets and the repeat signs.

        A repeat inside another is played once, but its signs are printed like any other's.
        """
        sections: list[Section] = []
        straight: list[Section] = []
        voltas: list[Volta] = []
        repeats = self._outer_repeats()
        cursor = Fraction(0)
        for repeat in repeats:
            if repeat.start > cursor:
                sections.append(Section(cursor, repeat.start))
                straight.append(Section(cursor, repeat.start))
            sections.extend(repeat.sections())
            straight.extend(repeat.once())
            voltas.extend(repeat.voltas())
            cursor = repeat.end
        if cursor < length:
            sections.append(Section(cursor, length))
            straight.append(Section(cursor, length))
        signs = repeat_signs(sorted(set(self._repeats), key=lambda item: (item.start, item.end)))
        return joined(sections), joined(straight), tuple(voltas), signs

    def _outer_repeats(self) -> list[Repeat]:
        """The repeats that are not inside another, in order. Inner ones are played once."""
        outer: list[Repeat] = []
        for repeat in sorted(set(self._repeats), key=lambda item: (item.start, -item.end)):
            if outer and repeat.start < outer[-1].end:
                continue
            outer.append(repeat)
        return outer

    def _check_edges(
        self, bars: tuple[Bar, ...], printed_as_one: tuple[tuple[int, int], ...]
    ) -> None:
        r"""Report a ``\euterpes-bars`` with other than one number per bar of its line.

        Only a score that breaks its lines by hand has lines to count: each runs from the
        command to the next ``\break`` or to the end. Elsewhere the engraver decides the lines,
        and leaves a count that is not its own unused. Bars of rest that print as one are one.
        """
        if not self._breaks:
            return
        inside = {n for first, count in printed_as_one for n in range(first + 1, first + count)}
        starts = [bar.start for bar in bars if bar.index not in inside]
        for position, span in self._edge_spans.items():
            given = len(self._places[position].bar_edges)
            ahead = [at for at in self._breaks if at > position]
            end = bisect_left(starts, min(ahead)) if ahead else len(starts)
            count = end - bisect_left(starts, position)
            if count != given:
                message = N_("{name}: bar lines given: {given}; bars on the line: {bars}")
                values = {"name": f"\\{BARS}", "given": str(given), "bars": str(count)}
                self._report(Severity.WARNING, message, span, **values)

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


def checked_reference(reference: Pitch, check: Pitch) -> Pitch:
    r"""What a relative note is measured from after ``\octaveCheck``, as LilyPond reads it.

    The note measured from stays, moved by as many octaves as the checked pitch, read from it,
    is away from the octave the check says.
    """
    read = relative_pitch(reference, check.step, check.alter, 0)
    return Pitch(reference.step, reference.alter, reference.octave + check.octave - read.octave)


def _absolute(written: PitchSyntax) -> Pitch:
    return Pitch(written.step, written.alter, ABSOLUTE_OCTAVE + written.marks)


def _chord_of(node: ChordNameNode) -> Node:
    """The notes a named chord stands for, or the rest. Its root is an octave above a note's."""
    if node.root is None:
        return replace(node.spacer, kind=EventKind.REST)
    root, bass = _absolute(node.root), None if node.bass is None else _absolute(node.bass)
    up = 1 - ABSOLUTE_OCTAVE
    pitches = tuple(
        replace(node.root, step=each.step, alter=each.alter, marks=each.octave + up)
        for each in chord_pitches(root, node.sort, bass, added=node.added)
    )
    spacer = node.spacer
    return NoteNode(
        node.span,
        pitches,
        True,
        spacer.duration,
        spacer.duration_span,
        node.tie,
        spacer.marks,
        language=spacer.language,
        duration_at=spacer.duration_at,
    )


def _stretches(
    marks: dict[Fraction, bool], length: Fraction
) -> tuple[tuple[Fraction, Fraction], ...]:
    r"""The stretches from each mark that is on to the one after it that is off, or to the end.

    So ``\cadenzaOn`` goes as far as ``\cadenzaOff``.
    """
    spans: list[tuple[Fraction, Fraction]] = []
    began: Fraction | None = None
    for position in sorted(marks):
        if marks[position]:
            began = position if began is None else began
        elif began is not None:
            spans.append((began, position))
            began = None
    return (*spans, (began, length)) if began is not None else tuple(spans)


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


def _taken(passes: tuple[frozenset[int], ...], count: int) -> tuple[int, ...]:
    r"""The ending each pass takes, as ``\volta 1,3`` says; empty unless each pass has one."""
    found = [[at for at, of in enumerate(passes) if n in of] for n in range(1, count + 1)]
    return tuple(ending[0] for ending in found) if all(found) else ()


def _skip_of(node: NoteNode) -> RestNode:
    """A spacer as long as a note, with its marks."""
    written = (node.duration, node.duration_span, node.marks, node.language, node.duration_at)
    return RestNode(node.span, EventKind.SKIP, *written)


def _struck_music(node: RepeatNode) -> list[Node]:
    r"""The music a tremolo repeat is made of, without the settings among it.

    ``{ \stemUp c16 \stemDown e }`` is two notes. Notes on two staves are none: a tremolo from
    one to the other is not drawn yet, and is written out.
    """
    found: list[Node] = []
    ahead = [node.body]
    while ahead:
        item = ahead.pop()
        if isinstance(item, SequentialNode):
            ahead += reversed(item.items)
        elif isinstance(item, ChangeNode) and found:
            return []
        elif isinstance(item, MUSIC_NODES):
            found.append(item)
    return found


def _two_notes(node: RepeatNode) -> tuple[NoteNode, NoteNode] | None:
    """The two notes a tremolo repeat is made of, if they can be drawn as a tremolo of two.

    They must be plain notes or chords of one length, and each, lasting as long as all the
    repeats of it, must be a length a note can be written in.
    """
    items = _struck_music(node)
    if len(items) != 2 or not all(isinstance(item, NoteNode) and not item.rest for item in items):
        return None
    first, second = items
    assert isinstance(first, NoteNode) and isinstance(second, NoteNode)
    if first.duration.length != second.duration.length or first.repeat or second.repeat:
        return None
    if Duration.from_length(first.duration.length * node.count) is None:
        return None
    return first, second


def _one_note(node: RepeatNode) -> bool:
    r"""Whether a tremolo repeat strikes one note again: it is drawn as that note, with strokes.

    ``\repeat tremolo 6 c8`` prints a dotted minim with one stroke. The note must be plain and
    shorter than a crotchet, and all its repeats must last as long as one note can be written.
    """
    items = _struck_music(node)
    note = items[0] if len(items) == 1 else None
    if not isinstance(note, NoteNode) or note.rest or note.repeat:
        return False
    plain = note.duration.dots == 0 and note.duration.log2 >= 3
    return plain and Duration.from_length(note.duration.length * node.count) is not None


def _tremolo_of(node: NoteNode | RestNode, where: _Where, marks: Marks, value: _Value) -> int:
    """The note value a note is trembled in: its own mark, or that of the tremolo it is in."""
    if value.kind is not EventKind.NOTE:
        return 0
    return 1 << node.duration.log2 if where.pair or where.struck else marks.tremolo


def _written_harmonic(node: NoteNode, index: int) -> bool:
    r"""Whether a ``\harmonic`` is written after a chord's pitch ``index``."""
    return not node.repeat and index < len(node.pitches) and node.pitches[index].harmonic


def _chord_finger(node: NoteNode, index: int) -> bool:
    r"""Whether pitch ``index`` has a fingering written inside the chord's ``< >``.

    Those are the only ones ``fingeringOrientations`` sets, as in LilyPond.
    """
    if node.repeat or index >= len(node.pitches):
        return False
    written = node.pitches[index]  # one written ^1 or _1 keeps the side it asks for
    return written.finger is not None and written.finger_side not in ("^", "_")


def _is_jump(waiting: tuple[Fraction, tuple[TextMark, ...]]) -> bool:
    """Whether words that wait for a note send the player elsewhere, after some music."""
    place, texts = waiting
    return place > 0 and all(is_jump(text.text) for text in texts)


def _fingers_split(node: NoteNode, notes: tuple[Note, ...]) -> tuple[Note, ...]:
    r"""A chord's fingerings written in its ``< >`` with ``-``, split as LilyPond sets them.

    In a voice that sets no side, ``fingeringOrientations`` is ``'(up down)``: the lower half
    go under the chord, the rest over it, the odd one over. One alone stays over.
    """
    neutral = [index for index in range(len(notes)) if _chord_finger(node, index)]
    if len(neutral) < 2:
        return notes
    lowest = sorted(neutral, key=lambda index: notes[index].pitch.diatonic)[: len(neutral) // 2]
    return tuple(
        replace(note, finger_below=index in lowest) if index in neutral else note
        for index, note in enumerate(notes)
    )


def _texts(marks: Marks, value: _Value) -> tuple[TextMark, ...]:
    """An event's words; the fingerings of a rest, which has no head to take them, are words."""
    if value.kind is EventKind.NOTE:
        return marks.texts
    fingers = zip(marks.fingers, marks.finger_sides, strict=True)
    return (
        *marks.texts,
        *(TextMark(str(f), way != "^", neutral=way == "-", fingering=True) for f, way in fingers),
    )


def _moved(
    texts: tuple[TextMark, ...], placed: dict[str, tuple[float, float]], marks: Marks
) -> tuple[TextMark, ...]:
    r"""The words moved by an ``\override TextScript.extra-offset`` of the voice (tweaks are in)."""
    own = any(kind == "TextScript" for kind, _right, _down in marks.offsets)
    right, down = placed.get("TextScript", (0.0, 0.0))
    if own or not (right or down):
        return texts
    return tuple(
        replace(text, shift=(text.shift[0] + right, text.shift[1] + down)) for text in texts
    )


def _tie_up(side: str) -> bool | None:
    """Which side a tie was written to go to: over (True), under (False), or left free."""
    return {"^": True, "_": False}.get(side)


def _note(pitch: Pitch, node: NoteNode, index: int, upper: bool = True) -> Note:
    """One pitch of a note or chord; ``upper`` is whether its voice sets fingers above."""
    if node.repeat:
        return Note(pitch, tie=node.tie)
    written = node.pitches[index]
    finger, side = written.finger, written.finger_side
    # Those written after the note or chord go to its pitches with none, in turn.
    after = tuple(zip(node.marks.fingers, node.marks.finger_sides, strict=True))
    turn = sum(1 for before in node.pitches[:index] if before.finger is None)
    if finger is None:
        if turn < len(after):
            finger, side = after[turn]
        turn += 1
    extra: tuple[tuple[int, bool], ...] = ()
    if index == len(node.pitches) - 1:  # the last takes every one that is left
        extra = tuple(
            (number, way == "_" or (way == "-" and not upper)) for number, way in after[turn:]
        )
    return Note(
        pitch,
        tie=node.tie or written.tie,
        tie_up=_tie_up(written.tie_side if written.tie else node.marks.tie_side),
        forced_accidental=written.forced,
        cautionary=written.cautionary,
        span=Span(written.name_span.start, written.marks_span.end),
        finger=finger,
        finger_below=side == "_" or (side == "-" and not upper),
        extra_fingers=extra,
    )


def _looking(note: Note, harmonic: bool, left: bool, right: bool, head_log: int | None) -> Note:
    """A note of :func:`_note` with the shape of its head and the side its finger stands on.

    Nearly every note has none of them and is handed back as it is: no copy is made.
    """
    if not (harmonic or left or right) and head_log is None:
        return note
    return replace(note, harmonic=harmonic, finger_left=left, finger_right=right, head_log=head_log)


def _unwritten_signs(
    signs: dict[Fraction, Barline], asked: dict[Fraction, Barline], bars: tuple[Bar, ...]
) -> tuple[tuple[Fraction, Barline], ...]:
    r"""The signs (repeat signs and ``\bar`` lines) that no bar line shows.

    Those that fall where no bar ends, in the middle of a measure or of a cadenza, and those a
    ``\bar`` is drawn in place of. A line asked to be invisible shows nothing and is left out.
    """
    lines = {bar.end: bar.barline for bar in bars}
    inside = {at: sign for at, sign in asked.items() if at not in lines}
    return tuple(
        (at, sign)
        for at, sign in sorted({**signs, **inside}.items())
        if lines.get(at) is not sign and sign is not Barline.INVISIBLE
    )


_HANDLERS: dict[type[Node], Callable[..., Fraction]] = {
    ChordModeNode: _Interpreter._chord_mode,
    ChordNameNode: _Interpreter._chord_name,
    SequentialNode: _Interpreter._sequential,
    SimultaneousNode: _Interpreter._simultaneous,
    ContextNode: _Interpreter._context,
    ShortInstrumentNameNode: _Interpreter._short_instrument_name,
    ModeNode: _Interpreter._mode,
    TransposeNode: _Interpreter._transpose,
    RepeatNode: _Interpreter._repeat,
    AlternativeNode: _Interpreter._alternative,
    TupletNode: _Interpreter._tuplet,
    TupletSpanNode: _Interpreter._tuplet_span,
    TupletStyleNode: _Interpreter._tuplet_style,
    HeadStyleNode: _Interpreter._head_style,
    FingerSideNode: _Interpreter._finger_side,
    TimeStyleNode: _Interpreter._time_style,
    ForceClefNode: _Interpreter._force_clef,
    SpannerTextNode: _Interpreter._spanner_text,
    TextFontNode: _Interpreter._text_font,
    SlurSideNode: _Interpreter._slur_side,
    DoubleSlursNode: _Interpreter._double_slurs,
    ArpeggioNode: _Interpreter._arpeggio,
    DynamicSideNode: _Interpreter._dynamic_side,
    HairpinStyleNode: _Interpreter._hairpin_style,
    AutoBeamNode: _Interpreter._auto_beam,
    BeatsNode: _Interpreter._set_beats,
    HiddenNotesNode: _Interpreter._hidden_notes,
    HiddenRestsNode: _Interpreter._hidden_rests,
    MarkNode: _Interpreter._mark,
    MarkCountNode: _Interpreter._mark_count,
    MarkLookNode: _Interpreter._mark_look,
    OffsetNode: _Interpreter._offset,
    PlaceNode: _Interpreter._place,
    GraceNode: _Interpreter._grace,
    TimeNode: _Interpreter._time,
    KeyNode: _Interpreter._key,
    TranspositionNode: _Interpreter._transposition,
    ClefNode: _Interpreter._clef,
    TempoNode: _Interpreter._tempo,
    PartialNode: _Interpreter._partial,
    MeasureLengthNode: _Interpreter._measure_length,
    BarNode: _Interpreter._bar,
    RepeatCommandsNode: _Interpreter._repeat_commands,
    BarNumberNode: _Interpreter._bar_number,
    CadenzaNode: _Interpreter._cadenza,
    BarCheckNode: _Interpreter._bar_check,
    VoiceNumberNode: _Interpreter._voice_number,
    StemNode: _Interpreter._stem,
    BeamCountNode: _Interpreter._beam_count,
    BreakNode: _Interpreter._break,
    NoBreakNode: _Interpreter._no_break,
    AutoBreaksNode: _Interpreter._auto_breaks,
    SystemPlaceNode: _Interpreter._system_place,
    ExtensionNode: _Interpreter._extension,
    StaffLinesNode: _Interpreter._staff_lines,
    LongRestsNode: _Interpreter._switch_long_rests,
    CompressedNode: _Interpreter._compressed,
    UnfoldNode: _Interpreter._unfold_repeats,
    PassNode: _Interpreter._pass,
    TagNode: _Interpreter._tagged,
    ChosenNode: _Interpreter._tagged,
    LeftOutNode: _Interpreter._left_out,
    OttavaNode: _Interpreter._ottava,
    OttavaWordsNode: _Interpreter._ottava_words,
    ChangeNode: _Interpreter._change,
    OctaveCheckNode: _Interpreter._octave_check,
    NoteNode: _Interpreter._note,
    RestNode: _Interpreter._rest,
    LyricsNode: _Interpreter._lyrics,
}


def _by_time(
    tokens: Sequence[LyricToken], events: Sequence[Event], notes: Sequence[Event], start: Fraction
) -> tuple[list[Event], tuple[LyricToken, ...]]:
    """The notes a line of lyrics with its own lengths is sung to, and a token for each of them.

    Each syllable goes to the note sounding at its time, whether a slur is over it or not. A
    length holds for the syllables after it until another is written, as a note's does. The
    ``notes`` that would take a syllable by the usual rule stay in the line, with none.
    """
    sounding = [e for e in events if e.kind is EventKind.NOTE and not e.grace]
    given: dict[int, list[LyricToken]] = {}
    at, length = start, Fraction(1, 4)
    last: int | None = None
    for token in tokens:
        if token.kind in ("hyphen", "extender"):
            if last is not None:
                given[last].append(token)
            continue
        note = next((e for e in reversed(sounding) if e.onset <= at < e.onset + e.length), None)
        if token.kind == "word":
            last = note.id if note is not None and note.id not in given else None
            if last is not None:
                given[last] = [token]
            length = token.length or length
        at += (token.length or length) * token.scale
    return _given_notes(given, sounding, notes)


def _over_slurs(
    tokens: Sequence[LyricToken], events: Sequence[Event], notes: Sequence[Event]
) -> tuple[list[Event], tuple[LyricToken, ...]]:
    r"""The notes a line is sung to that in places gives each note a word, slurred or not.

    From ``\set ignoreMelismata = ##t`` to ``\unset ignoreMelismata``, each heard only after
    the next syllable, as in LilyPond. The ``notes`` that would take a syllable by the usual
    rule stay in the line, if with none.
    """
    sounding = [e for e in events if e.kind is EventKind.NOTE and not e.grace]
    usual = {note.id for note in notes}
    given: dict[int, list[LyricToken]] = {}
    every = asked = False
    ahead = iter(sounding)
    last: list[LyricToken] = []
    for token in tokens:
        if token.kind in ("every", "usual"):
            asked = token.kind == "every"
        elif token.kind in ("hyphen", "extender"):
            last.append(token)
        else:
            note = next((e for e in ahead if every or e.id in usual), None)
            every, last = asked, [token]
            if note is not None:
                given[note.id] = last
    return _given_notes(given, sounding, notes)


def _given_notes(
    given: dict[int, list[LyricToken]], sounding: Sequence[Event], notes: Sequence[Event]
) -> tuple[list[Event], tuple[LyricToken, ...]]:
    """The notes of a line, those given nothing but usually sung too, and the tokens of each."""
    wanted = {*given, *(note.id for note in notes)}
    sung = [event for event in sounding if event.id in wanted]
    empty = [LyricToken("none", "", Span(0, 0))]
    return sung, tuple(token for event in sung for token in given.get(event.id, empty))


def _align(
    tokens: Sequence[LyricToken], count: int, verse: int
) -> tuple[tuple[Syllable | None, ...], tuple[tuple[Span | None, Span | None], ...]]:
    """The syllable each of ``count`` notes is given by a line of lyrics; None where none is.

    Also where each is written, as :attr:`LyricLine.places`.
    """
    syllables: list[Syllable | None] = [None] * count
    written: list[Span | None] = [None] * count
    marks: list[Span | None] = [None] * count
    index = 0
    last: int | None = None
    for token in tokens:
        sung = syllables[last] if last is not None else None
        if token.kind in ("hyphen", "extender"):
            if sung is not None and last is not None:
                hyphen = token.kind == "hyphen"
                more = replace(sung, hyphen=True) if hyphen else replace(sung, extender=True)
                syllables[last] = more
                marks[last] = marks[last] or token.span
        elif token.kind in ("word", "skip", "none") and index < count:
            if token.kind == "word":
                syllables[index] = Syllable(token.text, verse)
                last = index
            written[index] = token.span if token.kind != "none" else None
            index += 1
    return tuple(syllables), tuple(zip(written, marks, strict=True))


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


def _one_slur_at_a_time(marks: Marks, voice: _Voice) -> Marks:
    r"""The marks of a note without the slurs that LilyPond ignores: "already have slur".

    A voice has one slur open at a time, and one phrasing slur. A ``(`` or ``\(`` before the
    last one of its kind has ended is not drawn, and the one that is open goes on. Nor is the
    second of ``((``.
    """
    if marks.slur_starts > 1 or marks.phrase_starts > 1:  # else as they are: no copy to make
        marks = replace(
            marks, slur_starts=min(marks.slur_starts, 1), phrase_starts=min(marks.phrase_starts, 1)
        )
    slur_goes_on = voice.slur_open and not marks.slur_ends
    phrase_goes_on = voice.phrase_open and not marks.phrase_ends
    if slur_goes_on and marks.slur_starts:
        marks = replace(marks, slur_starts=0)
    if phrase_goes_on and marks.phrase_starts:
        marks = replace(marks, phrase_starts=0)
    voice.slur_open = slur_goes_on or marks.slur_starts > 0
    voice.phrase_open = phrase_goes_on or marks.phrase_starts > 0
    return marks


def _with_doubled_slurs(marks: Marks, voice: _Voice) -> Marks:
    r"""The marks of a note, a slur doubled by ``doubleSlurs`` a second time as a phrasing slur.

    The slur goes above the notes and the phrasing slur below them, as LilyPond draws the two.
    """
    ending = min(marks.slur_ends, voice.doubled)
    starting = marks.slur_starts if voice.double_slurs else 0
    voice.doubled += starting - ending
    if ending:
        marks = replace(marks, phrase_ends=marks.phrase_ends + ending)
    if starting:
        begun = marks.phrase_starts + starting
        marks = replace(marks, phrase_starts=begun, slur_side=1, phrase_side=-1)
    return marks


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
