"""The score model: what the LilyPond reader produces and everything else consumes.

These are plain frozen dataclasses. Time is exact: every position and length is a fraction of a
whole note. Positions are in *written* time, the time of the page, where a repeated passage
appears once. :mod:`euterpes.core.timing` turns written time into performance time.

The model is deliberately small. It holds what the program understands of a LilyPond file, and
each note remembers where it was written (:class:`Span`), so an edit can go back to the text.
"""

from __future__ import annotations

from bisect import bisect_right
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from enum import Enum
from fractions import Fraction

from euterpes.core.duration import Duration
from euterpes.core.pitch import C_MAJOR, Key, Pitch


class EventKind(Enum):
    """What an :class:`Event` is."""

    NOTE = "note"
    """One pitch or a chord."""
    REST = "rest"
    SKIP = "skip"
    """Takes time and draws nothing (LilyPond's ``s``)."""
    MEASURE_REST = "measure-rest"
    """One or more whole bars of rest (LilyPond's ``R``)."""


class Clef(Enum):
    """The clefs the program draws."""

    TREBLE = "treble"
    BASS = "bass"
    ALTO = "alto"
    TENOR = "tenor"
    TREBLE_8VB = "treble_8"
    """A treble clef that sounds an octave lower, as tenor voices read."""
    SOPRANO = "soprano"
    """The C clef on the bottom line; on the second line it is the mezzo-soprano's, on the
    top line the baritone's."""
    MEZZOSOPRANO = "mezzosoprano"
    BARITONE = "baritone"


class Barline(Enum):
    """The line drawn at the end of a bar."""

    NORMAL = "|"
    DOUBLE = "||"
    FINAL = "|."
    REPEAT_START = ".|:"
    REPEAT_END = ":|."
    REPEAT_END_START = ":|.|:"
    REPEAT_END_START_THICK = ":..:"
    """The same repeat of both sides, its two thick lines side by side with no thin one."""
    INVISIBLE = ""


class BeamMark(Enum):
    """A beam the composer wrote by hand, with ``[`` and ``]`` in LilyPond."""

    AUTO = "auto"
    """No mark: the engraver beams by the metre."""
    OFF = "off"
    """No mark, under ``\\autoBeamOff``: the engraver does not beam it by the metre."""
    START = "start"
    END = "end"


class GroupKind(Enum):
    """How a group of staves is joined at the left."""

    BRACE = "brace"
    """A piano brace (LilyPond's ``PianoStaff`` and ``GrandStaff``)."""
    BRACKET = "bracket"
    """A bracket (LilyPond's ``StaffGroup`` and ``ChoirStaff``)."""


@dataclass(frozen=True, slots=True)
class Span:
    """A stretch of the source text, as offsets from its start. ``end`` is exclusive."""

    start: int
    end: int

    def contains(self, offset: int) -> bool:
        """Whether ``offset`` falls inside the span."""
        return self.start <= offset < self.end


@dataclass(frozen=True, slots=True)
class Note:
    r"""One pitch of an event.

    Attributes:
        pitch: The spelled pitch.
        tie: Whether a tie joins this note to the next note of the same pitch in its voice.
        forced_accidental: The composer asked for the accidental to be printed (``!``).
        cautionary: The composer asked for a cautionary accidental in brackets (``?``).
        span: Where the pitch, with its octave marks, is written.
        finger: The finger written to play it, 0 to 5, or None.
        finger_below: Whether that finger is set under the notes: written with ``_``, or
            with ``-`` in a lower voice.
        harmonic: Whether it has a diamond head (``\harmonic``, ``NoteHead.style``): a key
            held down unstruck, a string touched for a harmonic.
        finger_left: Whether that finger stands left of the head, as LilyPond's
            ``fingeringOrientations = #'(left)`` sets it.
        finger_right: Whether that finger stands right of the head, as LilyPond's
            ``fingeringOrientations = #'(right)`` sets it.
        head_log: The value whose head it is drawn with, where that is not the event's
            own (``\tweak duration-log``): 0 a whole-note head, 1 a half-note head.
    """

    pitch: Pitch
    tie: bool = False
    forced_accidental: bool = False
    cautionary: bool = False
    span: Span | None = None
    finger: int | None = None
    finger_below: bool = False
    harmonic: bool = False
    finger_left: bool = False
    finger_right: bool = False
    tie_up: bool | None = None
    """Which side its tie is drawn on when the composer chose: ``^~`` over, ``_~`` under;
    None where the engraver decides."""
    extra_fingers: tuple[tuple[int, bool], ...] = ()
    """A single note's further fingerings, as ``-1-3`` writes: the number, and whether under."""

    def stacked_fingers(self, below: bool) -> tuple[int, ...]:
        """The fingerings stacked on one side of the note, the nearest first."""
        first = (
            ()
            if self.finger is None or self.finger_left or self.finger_right
            else ((self.finger, self.finger_below),)
        )
        return tuple(number for number, under in (*first, *self.extra_fingers) if under is below)

    head_log: int | None = None


@dataclass(frozen=True, slots=True)
class Tuplet:
    r"""Membership of one tuplet level. Events that share an ``id`` sit under one bracket.

    A triplet has ``numerator=3`` and ``denominator=2``: three notes in the time of two.
    A note under nested tuplets carries one :class:`Tuplet` per level, outermost first.

    Attributes:
        id: Identifies the bracket within its score.
        numerator: The number printed over the bracket.
        denominator: How many notes of the same value the group replaces.
        number: Whether LilyPond's ``TupletNumber.stencil`` allows the numeral.
        bracket: Whether LilyPond's ``TupletBracket.stencil`` allows the bracket.
        scaled: Whether the lengths were changed with ``\scaleDurations``, which prints no
            tuplet. Euterpes numbers the passage's first group all the same, with *sim.*, so
            the page shows what they are; a reader would otherwise take them for plain notes.
    """

    id: int
    numerator: int
    denominator: int
    number: bool = True
    bracket: bool = True
    scaled: bool = False
    side: int = 0
    """1 above the notes, -1 below, 0 as the stems go."""

    @property
    def ratio(self) -> Fraction:
        """The factor the tuplet applies to each length: 2/3 for a triplet."""
        return Fraction(self.denominator, self.numerator)


@dataclass(frozen=True, slots=True)
class Syllable:
    """A syllable sung on a note.

    Attributes:
        text: What is sung.
        verse: Which line of lyrics it belongs to, from 0.
        hyphen: A hyphen joins it to the next syllable of its word.
        extender: A line holds it over the notes after it, to the next syllable.
    """

    text: str
    verse: int = 0
    hyphen: bool = False
    extender: bool = False


@dataclass(frozen=True, slots=True)
class MarkupBox:
    r"""A part of a markup whose items stand side by side.

    ``kind`` is ``text``, ``glyph`` (its LilyPond name in ``text``), ``rule`` (``amount``
    up), ``image`` (its file in ``text``, ``amount`` high), ``space`` (``amount`` lines),
    ``null``, ``row``, ``concat`` (a row with no
    gaps), ``fill``, or ``left``, ``center``
    or ``right`` for a column.
    """

    kind: str
    text: str = ""
    children: tuple[MarkupBox, ...] = ()
    bold: bool = False
    italic: bool = False
    size: float = 0.0
    amount: float = 0.0
    across: float = 0.0
    """How far to the right a rule goes, in staff spaces."""
    url: str = ""
    r"""The address its words link to (``\with-url``), or empty."""


@dataclass(frozen=True, slots=True)
class Paragraph:
    r"""Words set apart from the music, from a ``\markup`` written outside it.

    They stand under the music when written after it, above it when written before.

    Attributes:
        text: The words, as they are shown.
        italic: Whether they are set in italics.
        bold: Whether they are set in bold.
        centred: Whether each line is centred (``\fill-line``, ``\center-column``), not
            set from the left.
        url: The address of a link (``\with-url``), or empty.
        justified: Whether its lines fill the width (``\justify``, ``\justify-string``), the
            first one indented.

    Lines written as a ``\column`` come one under the other, joined here by newlines.
    """

    text: str
    italic: bool = False
    bold: bool = False
    centred: bool = False
    url: str = ""
    justified: bool = False
    line_styles: tuple[tuple[bool, bool], ...] = ()
    """For a column, each line's italics and bold, as written; empty to use the paragraph's."""
    boxed: bool = False
    r"""Whether it is framed (``\box``)."""
    size: float = 0.0
    r"""How much larger it is set, in LilyPond's steps (``\fontsize``): 6 doubles it."""
    colour: str = ""
    r"""Its colour (``\with-color``), as ``#rrggbb`` or a CSS name; empty for black."""
    before: bool = False
    """Whether it is written before the music, so it is set above it, under the titles, as
    LilyPond sets the parts of a book in the order they are written."""
    spread: float = 0.0
    r"""The width its one line is spread to, in staff spaces, as ``\override #'(line-width .
    N) \justify-line`` asks; 0 to set it as written."""
    indent: float = 0.0
    r"""The room before it, in staff spaces (``\hspace``)."""
    side: str = ""
    r"""``right`` or ``left`` for words a ``\fill-line`` sets flush against that side, an
    empty item taking the other end; empty otherwise."""
    box: MarkupBox | None = None
    r"""Columns and rules set side by side (``\fill-line``), drawn in place of :attr:`text`."""
    new_page: bool = False
    r"""Whether a ``\pageBreak`` stands before it, so it begins a page."""
    bare: bool = False
    r"""Whether it is of a ``\bookpart`` with no music, whose pages carry no header or footer."""


MARK_STEPS = 2.0
r"""How many of LilyPond's steps the words of a ``\mark`` are larger than those at a note."""


@dataclass(frozen=True, slots=True)
class OverBar:
    r"""Where a ``\mark`` stands: over the whole score, at a bar line rather than at a note.

    Attributes:
        moment: The written position it is said of.
        align: Which end of it stands there, ``left`` or ``right``, or ``centre``. Empty is
            LilyPond's way: its middle over a bar line, its left end where a line starts.
        ends: Whether it closes the music before it, as *Fine* does, and so stays at the end of
            a line when the next one starts there.
    """

    moment: Fraction
    align: str = ""
    ends: bool = False


@dataclass(frozen=True, slots=True)
class TextMark:
    """Words written at a note: a direction, an expression, a comment, an emoji.

    Attributes:
        text: The words, as they are shown.
        below: Whether they go under the staff: written with ``_``, or with ``-`` outside an
            upper voice, as LilyPond places them; otherwise above it.
        italic: Whether they are set in italics, as LilyPond's ``italic`` command asks.
        bold: Whether they are set in bold, as its ``bold`` command asks.
        boxed: Whether they are framed, as its ``box`` command asks: a rehearsal mark.
        circled: Whether that frame is a circle.
    """

    text: str
    below: bool = False
    italic: bool = False
    bold: bool = False
    boxed: bool = False
    dynamic: str = ""
    """A dynamic set in the words, on their line: ``sempre pp``; the event also has it."""
    dynamic_first: bool = False
    """Whether that dynamic stands before the words."""
    glyphs: tuple[str, ...] = ()
    """SMuFL signs stacked under the words, top to bottom: the turn with its accidentals."""
    marks: tuple[str, ...] = ()
    r"""The articulations and ornaments drawn among the words (``\musicglyph "scripts.trill"``), by
    the names the event's own have. They are kept, and drawn only where they stand alone in a
    ``\mark``: a segno, a coda."""
    neutral: bool = False
    r"""Whether they were written with ``-``, which leaves the side to the voice: above in
    ``\voiceOne`` and ``\voiceThree``, below elsewhere."""
    size: float = 0.0
    r"""How much larger they are set, in LilyPond's steps (``\fontsize``): 6 doubles them,
    ``\small`` is -1 and ``\large`` 1."""
    colour: str = ""
    r"""Their colour (``\with-color``), as ``#rrggbb`` or a CSS name; empty for black."""
    shift: tuple[float, float] = (0.0, 0.0)
    r"""How far they are moved, right and down, in staff spaces (``\translate``)."""
    hangs: bool = False
    r"""Whether they take no room (``\with-dimensions #'(0 . 0) #'(0 . 0)``): they hang from
    their place, line under line, and nothing moves for them. Lines of a ``\column`` are
    joined in :attr:`text` by newlines."""
    whiteout: bool = False
    r"""Whether the staff lines under them break around their letters (``\whiteout``)."""
    align: str = ""
    r"""How the lines of a column stand on one another: ``centre`` (``\center-column``),
    ``right`` (``\right-column``), or empty for flush left."""
    circled: bool = False
    over_bar: OverBar | None = None
    r"""Where words written with ``\mark`` stand; None for those of a note, which stand at it."""
    angle: float = 0.0
    r"""How far they are turned about their middle, in degrees anticlockwise (``\rotate``)."""
    fingering: bool = False
    r"""Whether they are a change of finger on one key, ``3-5`` (``\markup \finger "3-5"``), or
    ``3~5`` where a small tie joins the two."""


@dataclass(frozen=True, slots=True)
class BeatSettings:
    r"""What ``\set`` changes of the metre's beams; None for what stays as the metre has it.

    Attributes:
        beat: The length the beats are counted in (``beatBase``, once ``baseMoment``).
        structure: How many of them each beat of the bar holds (``beatStructure``).
        exceptions: For beams with notes no longer than a length, how many notes of that length
            each beam holds instead (``beamExceptions``), the shortest first.
    """

    beat: Fraction | None = None
    structure: tuple[int, ...] | None = None
    exceptions: tuple[tuple[Fraction, tuple[int, ...]], ...] | None = None

    def then(self, later: BeatSettings) -> BeatSettings:
        """These with what was set later in their place."""
        return BeatSettings(
            self.beat if later.beat is None else later.beat,
            self.structure if later.structure is None else later.structure,
            self.exceptions if later.exceptions is None else later.exceptions,
        )


@dataclass(frozen=True, slots=True)
class Event:
    r"""Something that happens in a voice at one moment: a note, a chord or a rest.

    Attributes:
        id: Unique within its score. It is stable for one reading of the text, not across edits.
        kind: Note, rest, skip or bar rest.
        onset: The written position, in whole notes from the start of the piece.
        length: How long it lasts, in whole notes, with tuplets and multipliers applied.
            A grace note has length 0.
        duration: The notated shape: note value, dots and multiplier.
        notes: The pitches. Empty unless ``kind`` is ``NOTE``.
        tuplets: The tuplets this event sits in, outermost first. Empty if none.
        grace: Whether this is a grace note, drawn small before the next event.
        grace_slash: Whether the grace note is drawn with a slash (an acciaccatura).
        beam: A beam written by hand.
        grace_slur: Whether the grace note is slurred to its main note without a slur of its
            own being written (an acciaccatura or appoggiatura).
        slur_starts: How many slurs begin here.
        slur_ends: How many slurs end here.
        phrase_starts: How many phrasing slurs (``\\(``) begin here.
        phrase_ends: How many phrasing slurs end here.
        slur_side: The side of the slurs that begin here, their voice's or one asked for: 1 above,
            -1 below, 0 where the stems decide.
        phrase_side: The same for the phrasing slurs that begin here.
        articulations: Names such as ``"staccato"``, ``"accent"`` and ``"fermata"``.
        dynamic: A dynamic that starts here, such as ``"p"`` or ``"mf"``. Empty if none.
        span: Where the whole event is written, duration included.
        hidden: Whether ``\hideNotes`` makes the event invisible without silencing it.
    """

    id: int
    kind: EventKind
    onset: Fraction
    length: Fraction
    duration: Duration
    notes: tuple[Note, ...] = ()
    tuplets: tuple[Tuplet, ...] = ()
    grace: bool = False
    grace_slash: bool = False
    grace_slur: bool = False
    beam: BeamMark = BeamMark.AUTO
    beats: BeatSettings | None = None
    r"""The beats its voice or staff was given (``\set beatStructure``); None for the metre's."""
    beam_left: int = -1
    r"""How many beams reach this note from the left (``\set stemLeftBeamCount``); -1 for
    as many as its value has."""
    beam_right: int = -1
    r"""How many beams leave it to the right (``\set stemRightBeamCount``); -1 for as many as
    its value has."""
    slur_starts: int = 0
    slur_ends: int = 0
    phrase_starts: int = 0
    phrase_ends: int = 0
    melisma: int = 0
    r"""1 where ``\melisma``, or a beam by hand under ``\autoBeamOff``, begins holding a syllable
    over the notes; -1 where it ends."""
    slur_voice: int = 0
    """The logical voice's identity before notes move between staves."""
    slur_side: int = 0
    phrase_side: int = 0
    articulations: tuple[str, ...] = ()
    arpeggio_shape: str = ""
    r"""The sign of its ``\arpeggio``: empty for the wavy line, ``up`` or ``down`` for one with an
    arrow, ``bracket`` or ``parenthesis`` for one that asks for the notes together."""
    arpeggio_joined: bool = False
    r"""Whether it is one line with those at its moment on the other staves of its brace, as
    ``\set PianoStaff.connectArpeggios = ##t`` asks."""
    dynamic: str = ""
    dynamic_above: bool = False
    r"""Whether the dynamic is set over the staff, as ``^\mf`` asks; else under it."""
    forced_above: tuple[str, ...] = ()
    """Articulations written with ``^``: over the note whichever way its stem goes."""
    forced_below: tuple[str, ...] = ()
    """Those written with ``_``: under it."""
    dynamic_shift: tuple[float, float] = (0.0, 0.0)
    r"""How far the dynamic is moved, right and down, in staff spaces (``extra-offset``)."""
    tie_shift: tuple[float, float] = (0.0, 0.0)
    r"""How far a ``\laissezVibrer`` or ``\repeatTie`` is moved, right and down, in staff spaces."""
    offsets: tuple[tuple[str, float, float], ...] = ()
    r"""How far each kind of mark of the event is moved, as ``extra-offset`` asks: the
    LilyPond object (``Fingering``, ``DynamicTextSpanner``), or one mark of it (``Fingering.3``,
    ``Script.accent``), right and down in staff spaces."""
    rest_pitch: Pitch | None = None
    r"""The pitch at whose height a rest is set (``g'8\\rest``); None where the voice says."""
    places: tuple[tuple[str, tuple[float, ...]], ...] = ()
    r"""Where the file itself sets what begins at the event, as LilyPond's properties do: the
    property (``Beam.positions``) and its numbers, in staff spaces up from the middle line."""
    bars: int = 1
    """How many bars a rest of whole bars stands for where it is drawn: more than one only in the
    score the engraver folds for the page (:attr:`Score.joined`)."""
    hairpin_start: str = ""
    """``"cresc"`` or ``"dim"`` when a hairpin begins on this event, empty otherwise."""
    hairpin_end: bool = False
    """Whether a hairpin ends on this event."""
    hairpin_above: bool = False
    r"""Whether the hairpin begun here is set over the staff (``^\<``, ``\dynamicUp``)."""
    hairpin_text: bool = False
    r"""Whether the hairpin begun here is words and a dashed line (``\cresc``, ``\dim``)."""
    hairpin_words: str = ""
    r"""Those words when they are not ``cresc.`` or ``dim.``: ``decresc.``, or the file's own."""
    hairpin_line: bool = True
    r"""Whether a dashed line follows them; ``dash-period = -1`` leaves the words alone."""
    ottava: int = 0
    """Octaves the note is printed below its sound (1 is 8va, -1 is 8vb); 0 as it sounds."""
    ottava_text: str = ""
    r"""The words of its octave sign when the file gives its own (``ottavation``)."""
    tremolo: int = 0
    r"""The note value a note is trembled in (``c4:32`` is 32), or 0 for none."""
    tremolo_pair: int = 0
    r"""1 for the first and 2 for the second of the two notes of a tremolo written as
    ``\repeat tremolo 4 { c16 e }``, which sound again and again in turn; 0 for neither."""
    lyrics: tuple[Syllable, ...] = ()
    """The syllables sung on this note, one per verse that gives it one."""
    texts: tuple[TextMark, ...] = ()
    """Words written at this event (``^"dolce"``, or a markup), in text order."""
    pedal: tuple[str, ...] = ()
    r"""The sustain pedal here, in text order: ``"down"`` for ``\sustainOn``, ``"up"`` for
    ``\sustainOff``; up then down is a pedal change."""
    trill_span: tuple[str, ...] = ()
    r"""Trill lines here: ``"start"`` for ``\startTrillSpan``, ``"stop"`` for ``\stopTrillSpan``."""
    text_span: tuple[str, ...] = ()
    r"""Lines of words here: ``"start:poco ritard."`` for ``\startTextSpan`` with its words,
    ``"stop"`` for ``\stopTextSpan``."""
    span: Span | None = None
    stem: int = 0
    r"""The stem direction the text asks for: 1 for ``\stemUp``, -1 for ``\stemDown``, 0 to
    let the voice and the pitch decide."""
    stem_free: bool = False
    r"""Whether ``\\stemNeutral`` has freed its stem from the side of its voice, so that the pitch
    alone decides."""
    voice_number: int | None = None
    r"""The number its voice has here, where it is not :attr:`Voice.number`: 0 in the bars a voice
    is written to have the staff to itself (``\oneVoice``)."""
    hidden: bool = False

    def __post_init__(self) -> None:
        if (self.kind is EventKind.NOTE) != bool(self.notes):
            raise ValueError("an event has notes exactly when its kind is NOTE")
        if self.length < 0:
            raise ValueError(f"length cannot be negative, got {self.length}")

    @property
    def end(self) -> Fraction:
        """The written position where the event stops."""
        return self.onset + self.length

    def offset(self, grob: str) -> tuple[float, float]:
        """How far ``extra-offset`` moves a mark of the event: right and down, in spaces.

        That of one mark (``Fingering.3``) goes before that of all of its kind.
        """
        every = grob.partition(".")[0]
        for kind, right, down in reversed(self.offsets):
            if kind in (grob, every):
                return right, down
        return 0.0, 0.0

    def place(self, name: str) -> tuple[float, ...]:
        """The numbers a property is set to at the event, or nothing: see :attr:`places`."""
        return dict(self.places).get(name, ())

    @property
    def tuplet_ratio(self) -> Fraction:
        """The product of its tuplets' ratios: 4/9 inside two nested triplets."""
        ratio = Fraction(1)
        for tuplet in self.tuplets:
            ratio *= tuplet.ratio
        return ratio


@dataclass(frozen=True, slots=True)
class Voice:
    r"""One melodic line on a staff.

    Attributes:
        number: 0 for the only voice of a passage, whose stems follow the pitch. In a passage
            with several voices, 1 and 3 point their stems up and 2 and 4 down, like LilyPond's
            ``\voiceOne`` to ``\voiceFour``. An event may have another of its own
            (:attr:`Event.voice_number`).
        events: The events in order of onset. They do not overlap.
    """

    number: int
    events: tuple[Event, ...]

    def number_at(self, event: Event) -> int:
        """The number the voice has at one of its events."""
        return self.number if event.voice_number is None else event.voice_number


def slur_pairs(events: Sequence[Event]) -> Iterator[tuple[Event, Event, bool]]:
    """Each slur of a voice as the events it runs from and to, and whether it is a phrasing one.

    ``events`` are in time order. The two kinds pair apart, so one of each may cross.
    """
    open_slurs: tuple[list[Event], list[Event]] = ([], [])
    for event in events:
        counts = ((event.slur_ends, event.slur_starts), (event.phrase_ends, event.phrase_starts))
        for phrase, (ends, starts) in enumerate(counts):
            for _ in range(min(ends, len(open_slurs[phrase]))):
                yield open_slurs[phrase].pop(), event, bool(phrase)
            open_slurs[phrase].extend([event] * starts)


def grace_slurs(events: Sequence[Event]) -> Iterator[tuple[int, int]]:
    """The ids a voice's acciaccaturas and appoggiaturas are slurred from and to.

    That is the first grace note of each group and the note after it. A group with a slur
    written is left to that one.
    """
    group: list[Event] = []
    for event in events:
        if event.grace:
            group.append(event)
            continue
        slurred = group and group[0].grace_slur and not any(g.slur_starts for g in group)
        if slurred and event.kind is EventKind.NOTE:
            yield group[0].id, event.id
        group = []


@dataclass(frozen=True, slots=True)
class TimeSignature:
    """A metre such as 3/4.

    Attributes:
        numerator: The upper number.
        denominator: The lower number: 4 for crotchets, 8 for quavers.
        whole: How long its bars are when they are not as long as the numbers say; else None.
    """

    numerator: int
    denominator: int
    whole: Fraction | None = None

    def __post_init__(self) -> None:
        if self.numerator <= 0 or self.denominator <= 0:
            raise ValueError(f"not a time signature: {self.numerator}/{self.denominator}")

    @property
    def bar_length(self) -> Fraction:
        """The length of one full bar, in whole notes."""
        return self.whole or Fraction(self.numerator, self.denominator)

    @property
    def sign(self) -> str:
        """``common`` or ``cut`` for 4/4 and 2/2, which have a sign of their own; else empty."""
        return {(4, 4): "common", (2, 2): "cut"}.get((self.numerator, self.denominator), "")


@dataclass(frozen=True, slots=True)
class ClefChange:
    r"""A clef that takes effect at a written position.

    forced: Whether it prints here even where it changes nothing (``\set Staff.forceClef``),
        as LilyPond prints the clef a study's next row starts with.
    """

    position: Fraction
    clef: Clef
    forced: bool = False


@dataclass(frozen=True, slots=True)
class KeyChange:
    """A key signature that takes effect at a written position."""

    position: Fraction
    key: Key


@dataclass(frozen=True, slots=True)
class TimeChange:
    r"""A time signature that takes effect at a written position.

    printed: Whether its numbers stand there. They do not where the bars only change their
        length (``\set Timing.measureLength``): ``time`` then has the numbers still in force.
    counted: Whether its numbers count the beats. They do not where they are only shown, over
        bars and beats that go on as before (``\set Staff.timeSignatureFraction``).
    """

    position: Fraction
    time: TimeSignature
    printed: bool = True
    counted: bool = True


@dataclass(frozen=True, slots=True)
class FieldLook:
    r"""How the words of a header field are set, in a file whose titles stand as LilyPond's.

    Attributes:
        steps: How much larger than plain words, in LilyPond's steps: 6 double the size.
        bold: Whether they are bold.
        italic: Whether they are in italics.
        lower: How far under the line of their row they stand, in staff spaces
            (``\raise #-1``: 1).
        lines: The words line by line, where they stand on several (``\column``); empty for one.
        align: How those lines stand on one another: ``left``, ``center`` or ``right``.
        line_looks: How each of those lines is set, where they are not all set as the first,
            such as a name in bold over its years; empty where they are.
    """

    steps: float = 0.0
    bold: bool = False
    italic: bool = False
    lower: float = 0.0
    lines: tuple[str, ...] = ()
    align: str = "left"
    line_looks: tuple[FieldLook, ...] = ()


@dataclass(frozen=True, slots=True)
class BarNumberLook:
    r"""How the bar numbers over the beginnings of the lines are set, in LilyPond's manner.

    Attributes:
        steps: How much larger than plain words, in LilyPond's steps: 6 double the size.
        bold: Whether they are bold.
        italic: Whether they are in italics.
        side: Which side of them is at the left end of the staff: 1 the right, so that they
            stand before it, -1 the left, 0 their middle (``self-alignment-X``).
        padding: The room between them and the staff, in staff spaces.
    """

    steps: float = -2.0
    bold: bool = False
    italic: bool = False
    side: float = 1.0
    padding: float = 1.0


@dataclass(frozen=True, slots=True)
class LyricLook:
    r"""How the syllables sung are set, in LilyPond's manner.

    Attributes:
        steps: How much larger than plain words, in LilyPond's steps: 6 double the size.
        bold: Whether they are bold.
        italic: Whether they are in italics.
        under: How far below the middle of their staff the first verse stands where there is
            room, in staff spaces (``nonstaff-relatedstaff-spacing.basic-distance``).
        apart: From one verse to the next (``nonstaff-nonstaff-spacing.minimum-distance``).
        room: How far at least they keep from what reaches below their staff
            (``nonstaff-relatedstaff-spacing.padding``).
        next_room: How far they keep from the next staff and its notes, where there is room for
            that (``nonstaff-unrelatedstaff-spacing.padding``).
    """

    steps: float = 1.0
    bold: bool = False
    italic: bool = False
    under: float = 5.5
    apart: float = 2.8
    room: float = 0.5
    next_room: float = 1.5


USUAL_LOOKS = {
    "title": FieldLook(4.0, bold=True),
    "subtitle": FieldLook(1.0, bold=True),
    "subsubtitle": FieldLook(-1.0, bold=True),
    "instrument": FieldLook(1.0, bold=True),
}
"""How LilyPond sets the header fields it does not set as plain words."""


@dataclass(frozen=True, slots=True)
class TextRun:
    r"""A piece of a line of words that is set in a way of its own.

    Attributes:
        text: Its words, with the spaces around them that belong to the line.
        size: How much larger it is set, in LilyPond's steps.
        style: ``bold``, ``italic``, both (``bold italic``) or empty.
        gap: How far after the piece before it stands (``\hspace``), in staff spaces.
        word_space: The room between its words (``word-space``), in staff spaces; 0 for the
            font's own.
    """

    text: str
    size: float = 0.0
    style: str = ""
    gap: float = 0.0
    word_space: float = 0.0

    @property
    def scale(self) -> float:
        """How many times as large as words of the plain size it is: 6 steps double them."""
        return float(2 ** (self.size / 6))


@dataclass(frozen=True, slots=True)
class FooterLine:
    r"""A line a file's page header or footer prints (``oddHeaderMarkup``, ``oddFooterMarkup``).

    Attributes:
        text: Its words.
        side: Where it stands across the page: ``left``, ``center`` or ``right``.
        first_only: Whether only the first page prints it (``\if \on-first-page``).
        size: How much larger it is set, in LilyPond's steps (``\fontsize #-1``: -1).
        spread: The width it is spread to (``\justify-line``), in staff spaces; 0 for none.
        indent: The room before it (``\hspace``), in staff spaces.
        part_first: Whether only the first page of each ``\bookpart`` prints it
            (``\if \on-first-page-of-part``).
        style: ``bold``, ``italic``, both (``bold italic``) or empty.
        later_only: Whether every page but the first prints it (``\unless \on-first-page``);
            with ``part_first``, every page but the first of its part.
        raised: How far the footer is raised from where it would stand (``\raise``), in
            staff spaces.
        beside: Whether it stands level with the line before it, as the items of one
            ``\fill-line`` do.
        last_only: Whether only the last page prints it (``\if \on-last-page``).
        gap: How far under the line before it stands at least, in staff spaces
            (``baseline-skip``); 0 for LilyPond's own 3.
        pad: How much room the column it is in leaves around itself (``\pad-markup``), in staff
            spaces.
        runs: Its pieces, where they are not all set alike; ``text`` is then all their words,
            ``size`` that of the largest and ``style`` empty.
    """

    text: str
    side: str = "left"
    first_only: bool = False
    size: float = 0.0
    spread: float = 0.0
    indent: float = 0.0
    part_first: bool = False
    style: str = ""
    beside: bool = False
    later_only: bool = False
    raised: float = 0.0
    last_only: bool = False
    gap: float = 0.0
    pad: float = 0.0
    runs: tuple[TextRun, ...] = ()


@dataclass(frozen=True, slots=True)
class SystemPlace:
    r"""Where a line of music stands, as LilyPond's ``line-break-system-details`` sets it.

    Attributes:
        position: The written position the line begins at.
        y_offset: How far below the top of the page its first staff's middle line stands, in
            staff spaces; None if not given.
        distances: The distances from each staff's middle line to the next one's, top down.
        bar_edges: Where each bar line of the line begins, in staff spaces from the left end of
            its staff lines, as ``\euterpes-bars`` gives them (ADR 12); empty if not given.
        columns: Where the notes of each bar stand, by the middle of their heads, one number for
            each moment something begins at, as ``\euterpes-places`` gives them; empty if not
            given.
    """

    position: Fraction
    y_offset: float | None
    distances: tuple[float, ...] = ()
    bar_edges: tuple[float, ...] = ()
    columns: tuple[tuple[float, ...], ...] = ()


@dataclass(frozen=True, slots=True)
class TempoMark:
    """A tempo indication such as ``Allegro`` or a crotchet at 120.

    Attributes:
        position: The written position where it applies.
        beat: The length of the beat it counts, in whole notes: 1/4 for a crotchet.
        per_minute: Beats per minute, or None for a mark that is only a word.
        text: The word, such as ``"Allegro"``. Empty if none.
        bold: Whether the words print bold, as tempo words do unless asked otherwise.
        italic: Whether the words print in italics.
    """

    position: Fraction
    beat: Fraction
    per_minute: float | None
    text: str = ""
    bold: bool = True
    italic: bool = False
    shift: tuple[float, float] = (0.0, 0.0)
    r"""How far the mark is moved, right and down, in staff spaces (``extra-offset``)."""
    up_to: float | None = None
    """The other end of a range, 132 in ``4 = 120-132``; None for one number. It is played at
    :attr:`per_minute`, as LilyPond plays it."""
    size: float = 0.0
    r"""How many of LilyPond's steps larger than usual it is set, its note too (``font-size``)."""


DEFAULT_TIME = TimeSignature(4, 4)
"""The metre of a piece that names none."""

DEFAULT_TEMPO = TempoMark(Fraction(0), Fraction(1, 4), 60.0)
"""The tempo of a piece that names none: 60 crotchets a minute, as LilyPond plays it."""


@dataclass(frozen=True, slots=True)
class Staff:
    """One staff with its voices.

    Attributes:
        number: The position of the staff in the score, from 0 at the top.
        name: The name given in the source, or empty.
        voices: The voices that have events on this staff.
        clefs: Clef changes in order. The first is at position 0.
        keys: Key changes in order. The first is at position 0.
    """

    number: int
    name: str = ""
    voices: tuple[Voice, ...] = ()
    clefs: tuple[ClefChange, ...] = (ClefChange(Fraction(0), Clef.TREBLE),)
    keys: tuple[KeyChange, ...] = (KeyChange(Fraction(0), C_MAJOR),)
    remove_empty: bool = False
    r"""Whether it is left out of a line in which it has no note (``\RemoveEmptyStaves``)."""
    remove_first: bool = False
    """Whether it is left out of the first line too while it has no note there."""
    instrument: str = ""
    """The instrument's name the source gives it (``instrumentName``), or empty."""
    sounding: int = 0
    """Semitones from a written note to the note that sounds (``\\transposition``): -2 for a
    clarinet in B flat. Playback sounds it; the staff shows what is written."""
    sounding_changes: tuple[tuple[Fraction, int], ...] = ()
    r"""Where ``\transposition`` changes later in the staff (horns going from E flat to C), as
    (written position, semitones from a written note to the note that sounds), in order."""
    program: int | None = None
    """The General MIDI sound the source asks for (``midiInstrument``), numbered from 0; None
    when it asks for none, and the chosen sound plays."""
    short_instrument: str = ""
    """The source's abbreviated instrument name (``shortInstrumentName``), or empty."""
    instrument_size: float = 0.0
    r"""How much larger the name is set, in LilyPond's steps (``\fontsize``): 6 doubles it."""
    unlined: tuple[tuple[Fraction, Fraction | None], ...] = ()
    r"""Where it is drawn without lines (``\stopStaff`` to ``\startStaff``): from, to, or
    None for to the end."""
    bar_lines: bool = True
    r"""Whether bar lines cross it; its ``\with`` may hide them (``\hide BarLine``)."""
    time_signatures: bool = True
    r"""Whether it shows time signatures; its ``\with`` may omit them."""
    rhythm: bool = False
    r"""Whether it is a staff of one line whose notes have no pitch (``RhythmicStaff``)."""
    numeric_time: bool | None = None
    r"""Whether its 4/4 and 2/2 print as numbers, its own ``\numericTimeSignature`` or
    ``TimeSignature.style`` having asked; None to print as the score asks
    (:attr:`Score.numeric_time`)."""

    def __post_init__(self) -> None:
        if not self.clefs or self.clefs[0].position != 0:
            raise ValueError("a staff needs a clef at position 0")
        if not self.keys or self.keys[0].position != 0:
            raise ValueError("a staff needs a key at position 0")

    def clef_at(self, position: Fraction) -> Clef:
        """The clef in effect at a written position."""
        return change_at(self.clefs, position).clef

    def key_at(self, position: Fraction) -> Key:
        """The key in effect at a written position."""
        return change_at(self.keys, position).key

    def sounding_at(self, position: Fraction) -> int:
        """Semitones from a written note to the note that sounds, at a written position."""
        found = self.sounding
        for at, semitones in self.sounding_changes:
            if at > position:
                break
            found = semitones
        return found


@dataclass(frozen=True, slots=True)
class StaffGroup:
    """Staves joined by a brace or a bracket.

    Attributes:
        kind: Brace or bracket.
        staves: The numbers of the staves in the group, top to bottom.
    """

    kind: GroupKind
    staves: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class Bar:
    r"""One bar of the score.

    Attributes:
        index: Its place in the score, from 0.
        number: The printed bar number. A pickup bar has number 0.
        start: The written position where it begins.
        length: Its length in whole notes. Pickup and final bars may be short.
        barline: The line at its end.
        lead: How much of the bar has gone by where it begins: more than nothing after a
            ``\partial`` written later than the start of the piece.
        goes_on: Whether it is the rest of the bar before it, which a line break cut in two.
    """

    index: int
    number: int
    start: Fraction
    length: Fraction
    barline: Barline = Barline.NORMAL
    lead: Fraction = Fraction(0)
    goes_on: bool = False

    @property
    def end(self) -> Fraction:
        """The written position where the bar stops."""
        return self.start + self.length


@dataclass(frozen=True, slots=True)
class Section:
    """A stretch of written time that is played from ``start`` to ``end`` without a jump."""

    start: Fraction
    end: Fraction


@dataclass(frozen=True, slots=True)
class Volta:
    """An alternative ending of a repeat, drawn as a bracket with a label such as ``1.``."""

    start: Fraction
    end: Fraction
    label: str


@dataclass(frozen=True, slots=True)
class LyricLine:
    """A line of lyrics as it is written, with the notes it is sung on, for editing it.

    Attributes:
        body: Where its braces are written.
        notes: The ids of the notes of its voice that can take a syllable, in order: not rests,
            grace notes, notes tied over, nor the later notes of a slur.
        syllables: The syllable on each of those notes, or None where none is sung.
        verse: Which line of the voice it is, from 0.
        places: For each of those notes, where its syllable or skip is written and where the
            ``--`` or ``__`` after its syllable is; None for what is not written.
    """

    body: Span
    notes: tuple[int, ...]
    syllables: tuple[Syllable | None, ...]
    verse: int = 0
    places: tuple[tuple[Span | None, Span | None], ...] = ()


@dataclass(frozen=True, slots=True)
class Score:
    r"""A whole piece, as far as the program understands it.

    Attributes:
        staves: The staves, top to bottom.
        groups: Braces and brackets that join staves.
        times: Time signature changes in order. The first is at position 0.
        tempos: Tempo marks in order. May be empty, which means :data:`DEFAULT_TEMPO`.
        bars: Every bar, in order, with no gaps.
        play_order: The sections in the order they are played. A piece without repeats has one
            section that covers it. A repeated passage appears twice.
        voltas: Alternative endings.
        inner_signs: Repeat signs that no bar line shows: those inside a bar, as in a piece
            with a pickup whose repeat ends before the last beat is full, and those a
            ``\bar`` is drawn in place of.
        header: The fields of the LilyPond header, such as ``("title", "Minuet")``.
        lyrics: The lines of lyrics, as written, in text order.
    """

    staves: tuple[Staff, ...] = ()
    groups: tuple[StaffGroup, ...] = ()
    times: tuple[TimeChange, ...] = (TimeChange(Fraction(0), DEFAULT_TIME),)
    tempos: tuple[TempoMark, ...] = ()
    bars: tuple[Bar, ...] = ()
    play_order: tuple[Section, ...] = ()
    voltas: tuple[Volta, ...] = ()
    inner_signs: tuple[tuple[Fraction, Barline], ...] = ()
    header: tuple[tuple[str, str], ...] = ()
    header_looks: tuple[tuple[str, FieldLook], ...] = ()
    """How the file sets the header fields it does not leave as LilyPond sets them, by name."""
    title_top: float | None = None
    r"""How far under the top margin the titles begin (``top-markup-spacing.basic-distance``),
    in staff spaces; None for the reader's choice."""
    title_padding: float | None = None
    r"""The least room between the page's header and the titles (``top-markup-spacing.padding``),
    in staff spaces, less than none where they stand beside it; None for LilyPond's own."""
    lyrics: tuple[LyricLine, ...] = ()
    paragraphs: tuple[Paragraph, ...] = ()
    """Words set apart from the music, in text order: above it those written before it."""
    paragraph_padding: float | None = None
    r"""The room between two of those paragraphs, in staff spaces, as ``\paper``'s
    ``markup-markup-spacing.padding`` asks; None for LilyPond's own."""
    accidental_style: str = ""
    r"""``piano`` or ``modern``, with or without ``-cautionary``, as ``\\accidentalStyle``
    asks for reminder accidentals; empty for the usual rule alone."""
    tempo_shown: str = "all"
    r"""How tempo marks print: ``all``, ``words`` (``\set Score.tempoHideNote = ##t``) or
    ``none`` (the metronome mark made transparent or omitted). They play all the same."""
    numeric_time: bool = False
    r"""Whether 4/4 and 2/2 print as numbers (``\numericTimeSignature``), not as C and ¢."""
    bar_numbers: bool = True
    r"""Whether each line after the first starts with its bar number; ``\omit BarNumber``
    takes them away."""
    bar_number_look: BarNumberLook = BarNumberLook()
    r"""How those numbers are set (``\override Score.BarNumber.font-size = #0``)."""
    key_room: float | None = None
    r"""How far after the clef that opens a line its key signature begins, in staff spaces
    (``\override Score.Clef.space-alist.key-signature = #'(minimum-space . 4)``); None for
    LilyPond's own."""
    lyric_look: LyricLook = LyricLook()
    r"""How the lyrics are set (``\context { \Lyrics \override LyricText.font-size = #0 }``)."""
    bar_lines: bool = True
    r"""Whether bar lines are drawn; ``\hide BarLine`` or ``\remove "Bar_engraver"`` takes them
    away, as in music written without bars."""
    time_signatures: bool = True
    r"""Whether time signatures are drawn; ``\omit TimeSignature`` or ``\remove
    "Time_signature_engraver"`` takes them away."""
    lines_at: frozenset[Fraction] = frozenset()
    r"""Where a bar line or a repeat sign was asked for, those that print nothing (``\bar ""``)
    included: the metre's beams end there, even in the middle of a bar."""
    untimed: tuple[tuple[Fraction, Fraction], ...] = ()
    r"""The stretches between ``\cadenzaOn`` and ``\cadenzaOff``, in order: no time of the bar
    passes there."""
    beats: tuple[tuple[Fraction, BeatSettings], ...] = ()
    r"""The beats set for the whole score (``\set Timing.beatStructure``), by where each begins:
    a time signature puts the metre's own back."""
    opens_with_repeat: bool = False
    r"""Whether a start repeat sign (``\bar ".|:"``) is written at the very beginning."""
    repeat_passes: tuple[tuple[Fraction, int], ...] = ()
    """For repeats without endings played more than twice: where each ends, and how often."""
    breaks: tuple[Fraction, ...] = ()
    r"""Where a new line of music must begin (``\break``, ``\pageBreak``), in order. One inside
    a bar begins with the next bar."""
    page_breaks: tuple[Fraction, ...] = ()
    r"""Where a new page must begin (``\pageBreak``), in order; each is among :attr:`breaks`."""
    held: tuple[Fraction, ...] = ()
    r"""Where no line may begin (``\noBreak``), in order: the bars there stay on the line."""
    fixed_lines: tuple[tuple[Fraction, Fraction], ...] = ()
    r"""The stretches where a line begins only where the file breaks it (``\autoBreaksOff``,
    ``\autoLineBreaksOff``), in order."""
    fixed_pages: tuple[tuple[Fraction, Fraction], ...] = ()
    r"""The stretches where a page begins only where the file says (``\autoBreaksOff``,
    ``\autoPageBreaksOff``), in order."""
    joined: tuple[tuple[int, int], ...] = ()
    r"""The rests of several bars that are printed as one with their number
    (``\compressMMRests``): the index of the first bar of each, and how many bars it is long."""
    paper_mm: tuple[float, float] | None = None
    r"""The sheet the file asks to be printed on (``\paper`` sizes, ``set-paper-size``), width
    and height in millimetres; None for the reader's choice."""
    staff_size: float | None = None
    """The staff height the file sets (``set-global-staff-size``), in points, as LilyPond
    measures it; None for the size the program picks."""
    page_staff_size: float | None = None
    r"""The page's own staff height where ``\magnifyStaff`` or ``layout-set-staff-size`` made
    this score's smaller or larger: the words of the page keep to it."""
    system_spacing: tuple[float, float] | None = None
    r"""How far apart lines of music stand, as ``system-system-spacing`` in ``\paper`` sets it:
    the distance from the middle of one line's last staff to the middle of the next one's
    first, and the least room between their ink, in staff spaces; None for the program's own
    spacing."""
    staff_spacing: float | None = None
    r"""The distance from the middle of one staff of a group to the middle of the next, as
    ``StaffGrouper.staff-staff-spacing`` sets it, in staff spaces; None for the program's own."""
    system_places: tuple[SystemPlace, ...] = ()
    """Where lines beginning at given positions stand, as the file sets them, in order."""
    blank_gaps: bool = False
    """Whether a silence no rest was written for is left blank when the score is written,
    as a scan's page leaves it: a printed rest is a rest of its own."""
    page_number_place: str | None = None
    r"""Where the file's page headers or footers put the page number (``oddHeaderMarkup``):
    ``top`` or ``bottom``, a hyphen, and ``left``, ``center``, ``right`` or ``outer`` (right on
    odd pages, left on even ones); None for the reader's choice."""
    page_number_drop: float = 0.0
    """How far the header markup lowers the page number (``\\lower``), in staff spaces."""
    head: tuple[FooterLine, ...] = ()
    """The lines the file's page header prints, top down, the page number left out."""
    footer: tuple[FooterLine, ...] = ()
    """The lines the file's page footer prints, top down; empty for the reader's choice."""
    first_page: int | None = None
    r"""The number of the first page (``first-page-number``); None for the reader's choice."""
    first_page_numbered: bool | None = None
    r"""Whether the first page carries its number (``print-first-page-number``); None for the
    reader's choice."""
    margins_mm: tuple[float, float, float, float, bool] | None = None
    r"""The margins the file's ``\paper`` sets, in mm: top, bottom, left and right, and
    whether the sheets are two-sided, when the left one is the inner margin of a right-hand
    (odd) page and the right one the outer; None for the reader's choice."""
    indents_mm: tuple[float | None, float | None] = (None, None)
    r"""How far the first line of music and the others start in from the left margin, in mm
    (``indent``, ``short-indent``); None for one the file does not set: room for the names."""
    line_width_mm: float | None = None
    r"""The ``line-width`` of the file's ``\paper`` or ``\layout`` in mm; None for the sheet's
    width less its margins. ``margins_mm`` already holds the right margin it leaves."""
    part: int = 0
    r"""Which ``\bookpart`` of the file holds the score, counted from 1; 0 for none."""
    opens_page: bool = False
    r"""Whether the score begins a page in a book of several: a ``\pageBreak`` before it or at
    the start of its music."""

    def __post_init__(self) -> None:
        if not self.times or self.times[0].position != 0:
            raise ValueError("a score needs a time signature at position 0")

    @property
    def length(self) -> Fraction:
        """The written length of the piece: the end of its last bar."""
        return self.bars[-1].end if self.bars else Fraction(0)

    @property
    def places_lines(self) -> bool:
        """Whether the file says where on the page its lines of music stand."""
        return any(place.y_offset is not None for place in self.system_places)

    @property
    def title(self) -> str:
        """The title from the header, or an empty string."""
        return self.header_field("title")

    def system_place(self, position: Fraction) -> SystemPlace | None:
        """Where the file sets the line beginning at ``position`` to stand, if it does."""
        return next((place for place in self.system_places if place.position == position), None)

    def header_field(self, name: str) -> str:
        """A header field by name, or an empty string when it is absent."""
        return next((value for key, value in self.header if key == name), "")

    def header_look(self, name: str) -> FieldLook:
        """How a header field is set: as the file asks, or as LilyPond sets that field."""
        usual = USUAL_LOOKS.get(name, FieldLook())
        return next((look for key, look in self.header_looks if key == name), usual)

    def events(self) -> Iterator[Event]:
        """Every event of every voice, staff by staff. Not sorted across voices."""
        for staff in self.staves:
            for voice in staff.voices:
                yield from voice.events

    def time_at(self, position: Fraction) -> TimeSignature:
        """The time signature in effect at a written position."""
        return change_at(self.times, position).time

    def bar_at(self, position: Fraction) -> Bar | None:
        """The bar that contains a written position, or None outside the piece."""
        # The bars are in order and touch: the one that starts last at or before the position.
        index = bisect_right(self.bars, position, key=lambda bar: bar.start) - 1
        if index >= 0 and position < self.bars[index].end:
            return self.bars[index]
        return next((bar for bar in self.bars if bar.start <= position < bar.end), None)


def change_at[T: (ClefChange, KeyChange, TimeChange)](
    changes: Sequence[T], position: Fraction
) -> T:
    """The last change at or before ``position``. ``changes`` is sorted and starts at 0."""
    if len(changes) == 1:  # most staves keep one clef and one key all through
        return changes[0]
    index = bisect_right(changes, position, key=lambda change: change.position) - 1
    return changes[max(index, 0)]
