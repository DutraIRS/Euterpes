r"""The syntax tree of a LilyPond file, and the diagnostics of reading it.

The parser resolves what LilyPond itself fixes while reading the text: the note-name language,
the duration a note inherits from the one before it, and the chord that ``q`` repeats. What
depends on the music around an expression, such as a pitch in ``\relative`` mode, is left to
the interpreter.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field, fields
from enum import Enum
from fractions import Fraction

from euterpes.core.duration import Duration
from euterpes.core.model import (
    Barline,
    BeamMark,
    BeatSettings,
    Clef,
    EventKind,
    Span,
    TextMark,
    TimeSignature,
)
from euterpes.core.pitch import Interval, Pitch


class Severity(Enum):
    """How serious a diagnostic is."""

    INFO = "info"
    """Something kept as written but not understood, such as lyrics or a Scheme expression."""
    WARNING = "warning"
    """Something probably wrong that the reader worked around, such as a failed bar check."""
    ERROR = "error"
    """Something the reader could not make sense of, such as an unknown note name."""


@dataclass(frozen=True, slots=True)
class Diagnostic:
    """A message about a place in the text.

    Attributes:
        severity: How serious it is.
        message: The English template, marked for translation, with ``{name}`` placeholders.
        arguments: The values of the placeholders.
        span: Where in the text it applies.
    """

    severity: Severity
    message: str
    arguments: tuple[tuple[str, str], ...]
    span: Span

    def text(self) -> str:
        """The message in English with its values filled in."""
        return self.message.format(**dict(self.arguments))


class PitchMode(Enum):
    """How a written pitch is turned into a sounding one."""

    ABSOLUTE = "absolute"
    RELATIVE = "relative"
    FIXED = "fixed"


@dataclass(frozen=True, slots=True)
class PitchSyntax:
    r"""One written pitch.

    Attributes:
        step: 0 to 6 for C to B.
        alter: The alteration in semitones.
        marks: The octave marks: one up for each ``'``, one down for each ``,``.
        name_span: Where the name with its accidental suffix is written.
        marks_span: Where the octave marks are written. Empty, right after the name, if none.
        forced: The ``!`` after the pitch: print the accidental anyway.
        cautionary: The ``?`` after the pitch: print the accidental in brackets.
        tie: A tie after this pitch inside a chord.
        check: An octave check (``='``): the octave the note must have, in marks.
        finger: A fingering after this pitch inside a chord (``-1``).
        finger_side: How that fingering is written: ``^``, ``_`` or ``-``.
        harmonic: A ``\harmonic`` after this pitch inside a chord: a diamond head.
        head_log: ``\tweak duration-log`` before this pitch inside a chord: the head of
            another value, such as 1 for the open head of a held note.
    """

    step: int
    alter: int
    marks: int
    name_span: Span
    marks_span: Span
    forced: bool = False
    cautionary: bool = False
    tie: bool = False
    check: int | None = None
    finger: int | None = None
    finger_side: str = "-"
    harmonic: bool = False
    head_log: int | None = None
    tie_side: str = "-"


@dataclass(frozen=True, slots=True)
class Marks:
    """What is written after a note or a rest: articulations, slurs, beams and a dynamic."""

    articulations: tuple[str, ...] = ()
    dynamic: str = ""
    slur_starts: int = 0
    slur_ends: int = 0
    phrase_starts: int = 0
    phrase_ends: int = 0
    beam: BeamMark = BeamMark.AUTO
    hairpin_start: str = ""
    hairpin_end: bool = False
    texts: tuple[TextMark, ...] = ()
    pedal: tuple[str, ...] = ()
    trill_span: tuple[str, ...] = ()
    hairpin_text: bool = False
    r"""Whether the hairpin begun here is written as words: ``\\cresc``, ``\\decresc``."""
    tremolo: int = 0
    """The note value written after ``:``, which a tremolo repeats the note in; 0 for none."""
    fingers: tuple[int, ...] = ()
    """The fingerings, in text order: ``-1``."""
    text_span: tuple[str, ...] = ()
    r"""Lines of words here: ``"start"`` for ``\startTextSpan``, ``"stop"`` for its end."""
    finger_sides: tuple[str, ...] = ()
    """For each fingering, how it is written: ``^`` above, ``_`` below, ``-`` as the voice
    places it."""
    dynamic_above: bool = False
    r"""Whether the dynamic is written with ``^`` (``^\mf``): set over the staff."""
    harmonic: bool = False
    r"""Whether ``\harmonic`` is written after it: diamond heads."""
    dynamic_shift: tuple[float, float] = (0.0, 0.0)
    r"""How far the dynamic is moved, right and down, in staff spaces (``extra-offset``)."""
    forced_above: tuple[str, ...] = ()
    """Articulations written with ``^``: over the note whichever way its stem goes."""
    forced_below: tuple[str, ...] = ()
    """Those written with ``_``: under it."""
    slur_side: int = 0
    """``^(`` or ``_(``: 1 for a slur over the notes, -1 under them, 0 free."""
    hairpin_side: int = 0
    """``^\\<`` or ``_\\<``: 1 for a hairpin over the staff, -1 under it, 0 free."""
    phrase_side: int = 0
    r"""``^\(`` or ``_\(``, as :attr:`slur_side` for a phrasing slur."""
    tie_shift: tuple[float, float] = (0.0, 0.0)
    r"""How far a ``\laissezVibrer`` or ``\repeatTie`` is moved, right and down, in staff spaces."""
    offsets: tuple[tuple[str, float, float], ...] = ()
    r"""What ``\tweak`` moves, kind by kind: the LilyPond object (``Fingering``,
    ``DynamicTextSpanner``), right and down in staff spaces (``extra-offset``)."""
    tie_side: str = "-"
    """How the tie is written: ``^`` over the notes, ``_`` under them, ``-`` as they place it."""
    hairpin_words: str = ""
    r"""The words of the hairpin begun here, when it is written as words: ``\\decresc``."""
    melisma: int = 0
    r"""1 where ``\melisma`` begins holding a syllable, -1 at its ``\melismaEnd``."""


@dataclass(frozen=True, slots=True)
class Node:
    """A piece of music in the tree.

    Attributes:
        span: Where it is written.
    """

    span: Span


@dataclass(frozen=True, slots=True)
class MarkNode(Node):
    r"""A standalone ``\mark`` at the current position."""

    articulations: tuple[str, ...] = ()
    texts: tuple[TextMark, ...] = ()
    dynamic: str = ""
    """A dynamic written apart from its note: it goes to the last note before it."""
    number: int | None = None
    r"""For a mark that is counted, its number: 0 for the next one (``\mark \default``)."""
    align: str = ""
    ends: bool = False
    r"""See :class:`OverBar`: what ``\textMark`` and ``\textEndMark`` are."""


@dataclass(frozen=True, slots=True)
class MarkCountNode(Node):
    r"""How marks are counted from here on, or the number of the next one.

    ``\set Score.rehearsalMarkFormatter = #format-mark-box-letters`` and
    ``\set Score.rehearsalMark = #4``.
    """

    formatter: str = ""
    number: int | None = None


@dataclass(frozen=True, slots=True)
class MarkLookNode(Node):
    r"""``\override Score.RehearsalMark.self-alignment-X = #RIGHT`` or the like, or its revert.

    Attributes:
        name: The property, without its object.
        value: What it is set to, as written; empty for a ``\revert``.
        once: Whether it is for the next mark only.
    """

    name: str
    value: str = ""
    once: bool = False


@dataclass(frozen=True, slots=True)
class HairpinStyleNode(Node):
    r"""How crescendos or decrescendos are drawn from here on: ``\setTextCresc`` and its like.

    What is None is not said.

    Attributes:
        sign: ``cresc`` or ``dim`` for the hairpins meant; empty for both.
        as_text: Whether they are drawn as words.
        words: Those words (``\set crescendoText``).
        line: Whether a dashed line follows the words: not with ``dash-period = -1``, nor with
            ``style = #'none``.
        once: Whether it is for the next hairpin only.
    """

    sign: str = ""
    as_text: bool | None = None
    words: str | None = None
    line: bool | None = None
    once: bool = False


@dataclass(frozen=True, slots=True)
class DynamicSideNode(Node):
    r"""``\dynamicUp``, ``\dynamicDown``, ``\dynamicNeutral``: where dynamics stand from here.

    Attributes:
        side: 1 above the staff, -1 below it, 0 as usual.
    """

    side: int = 0


@dataclass(frozen=True, slots=True)
class SlurSideNode(Node):
    r"""``\slurUp``, ``\slurDown`` and their like: the side of the slurs from here on.

    Attributes:
        side: 1 above the notes, -1 below them, 0 as the stems leave room.
    """

    side: int = 0


@dataclass(frozen=True, slots=True)
class ArpeggioNode(Node):
    r"""``\arpeggioBracket`` and its like, or ``\set PianoStaff.connectArpeggios = ##t``.

    Attributes:
        shape: The sign of the arpeggios from here on in this voice, None where it says nothing
            of it: see :attr:`~euterpes.core.model.Event.arpeggio_shape`.
        joined: Whether those of the brace are one line from here on, None the same.
        once: Whether the shape is for the next chord only.
    """

    shape: str | None = None
    joined: bool | None = None
    once: bool = False


@dataclass(frozen=True, slots=True)
class SpannerTextNode(Node):
    r"""The words that lines of words begin with from here, as ``\override TextSpanner`` sets.

    With ``ends``, they are the words such lines end with.
    """

    text: str
    ends: bool = False


@dataclass(frozen=True, slots=True)
class TupletStyleNode(Node):
    r"""A ``TupletNumber`` or ``TupletBracket`` stencil setting, or the side of both."""

    number: bool | None = None
    bracket: bool | None = None
    side: int | None = None
    """1 above, -1 below, 0 as the stems go."""
    once: bool = False
    r"""Whether it was written after ``\once``: for the next tuplet only."""


@dataclass(frozen=True, slots=True)
class TupletSpanNode(Node):
    r"""``\tupletSpan 4``: how long each group a tuplet's figure is printed over lasts."""

    length: Fraction | None
    """None for one figure over all the notes in the braces."""


@dataclass(frozen=True, slots=True)
class NoteNode(Node):
    r"""A note, a chord or a pitched rest.

    Attributes:
        pitches: The written pitches.
        chord: Whether it was written as a chord (``<c e g>``), even with one pitch.
        duration: Its duration, written or inherited.
        duration_span: Where its duration is written, or None if it is inherited.
        tie: A tie after the whole note or chord.
        marks: What is written after it.
        rest: Whether it is a pitched rest (``c4\rest``).
        repeat: Whether it is ``q``, which repeats the pitches of the last chord, or a
            duration alone.
        language: The note-name language it was written in.
        duration_at: Where its duration is written, or would be if it were. For a duration
            alone this is where it starts: the pitches would be written there.
        bare: Whether it is a duration alone (``c4 8 8``), which repeats the last note or
            chord.
    """

    pitches: tuple[PitchSyntax, ...]
    chord: bool
    duration: Duration
    duration_span: Span | None
    tie: bool = False
    marks: Marks = field(default_factory=Marks)
    rest: bool = False
    repeat: bool = False
    language: str = "nederlands"
    duration_at: int = -1
    bare: bool = False


@dataclass(frozen=True, slots=True)
class RestNode(Node):
    """A rest, a skip or a bar rest.

    Attributes:
        kind: Which of the three.
        duration: Its duration, written or inherited.
        duration_span: Where its duration is written, or None if it is inherited.
        marks: What is written after it.
        language: The note-name language in force where it is written.
        duration_at: Where its duration is written, or would be if it were.
    """

    kind: EventKind
    duration: Duration
    duration_span: Span | None
    marks: Marks = field(default_factory=Marks)
    language: str = "nederlands"
    duration_at: int = -1


@dataclass(frozen=True, slots=True)
class ChordNameNode(Node):
    r"""A chord in ``\chordmode``: ``g2:m7/bes``.

    Attributes:
        root: Its root, or None for a rest, which prints as no chord.
        sort: What is written after its colon: ``m7``.
        bass: The note written after its slash, or None.
        spacer: Its duration and marks, as a rest that is not drawn.
        changes: Whether a chord the same as the one before it is not printed again
            (``chordChanges``).
        added: Whether the bass sounds under a chord that keeps all its notes (``/+``).
        tie: A tie after it.
    """

    root: PitchSyntax | None
    sort: str
    bass: PitchSyntax | None
    spacer: RestNode
    changes: bool = False
    added: bool = False
    tie: bool = False


@dataclass(frozen=True, slots=True)
class ChordModeNode(Node):
    r"""``\chordmode { ... }``: chords by their names."""

    body: Node


@dataclass(frozen=True, slots=True)
class SequentialNode(Node):
    """Music in braces: one item after the other."""

    items: tuple[Node, ...]


@dataclass(frozen=True, slots=True)
class SimultaneousNode(Node):
    r"""Music in double angle brackets: things at the same time.

    Attributes:
        groups: The items, in groups separated by ``\\``. One group means no separator.
    """

    groups: tuple[tuple[Node, ...], ...]

    @property
    def voices(self) -> bool:
        r"""Whether ``\\`` separates the items into voices."""
        return len(self.groups) > 1


@dataclass(frozen=True, slots=True)
class ContextNode(Node):
    r"""``\new Staff { ... }`` and the like.

    Attributes:
        kind: The context type, such as ``Staff`` or ``PianoStaff``.
        name: The name given with ``= "name"``, or empty.
        body: The music inside.
        removal: What its ``\with`` asks while it is empty: nothing (``""``), to be hidden from
            the second line on (``empty``), or on the first line too (``all``).
        instrument: The ``instrumentName`` its ``\with`` gives, or empty.
        sound: The ``midiInstrument`` its ``\with`` gives, or empty.
        short_instrument: The ``shortInstrumentName`` its ``\with`` gives, or empty.
        instrument_size: How much larger the name is set, in LilyPond's steps.
        hidden: The signs its ``\with`` takes off its staves: ``bar_lines``,
            ``time_signatures``.
        around: Whether it is ``\context`` with no name: the context of this type that the music
            is already in, a new one only where there is none.
        arpeggios: Whether its ``\with`` joins the arpeggios of its staves
            (``connectArpeggios``).
    """

    kind: str
    name: str
    body: Node | None
    removal: str = ""
    instrument: str = ""
    sound: str = ""
    short_instrument: str = ""
    instrument_size: float = 0.0
    hidden: frozenset[str] = frozenset()
    around: bool = False
    arpeggios: bool = False


@dataclass(frozen=True, slots=True)
class ShortInstrumentNameNode(Node):
    r"""A quoted ``\set Staff.shortInstrumentName`` within a staff."""

    name: str


@dataclass(frozen=True, slots=True)
class ModeNode(Node):
    r"""``\relative``, ``\fixed`` or ``\absolute`` and the music it applies to.

    Attributes:
        mode: Which of the three.
        start: The pitch it starts from, if one is written.
        body: The music inside.
    """

    mode: PitchMode
    start: PitchSyntax | None
    body: Node | None


@dataclass(frozen=True, slots=True)
class TransposeNode(Node):
    r"""``\transpose from to { ... }``."""

    origin: PitchSyntax
    target: PitchSyntax
    body: Node | None


@dataclass(frozen=True, slots=True)
class RepeatNode(Node):
    r"""``\repeat kind count { ... }`` with its ``\alternative`` endings.

    Attributes:
        kind: ``volta``, ``unfold``, ``percent``, ``tremolo`` or ``segno``.
        count: How many times the body is played.
        body: The repeated music.
        alternatives: The alternative endings, in order.
        passes: The passes each ending is for, as ``\volta 1,3`` says; empty to count them.
    """

    kind: str
    count: int
    body: Node | None
    alternatives: tuple[Node, ...] = ()
    passes: tuple[frozenset[int], ...] = ()


@dataclass(frozen=True, slots=True)
class AlternativeNode(Node):
    r"""``\alternative`` written inside the braces of its ``\repeat``.

    Attributes:
        endings: The alternative endings, in order.
        passes: See :attr:`RepeatNode.passes`.
    """

    endings: tuple[Node, ...]
    passes: tuple[frozenset[int], ...] = ()


@dataclass(frozen=True, slots=True)
class TupletNode(Node):
    r"""``\tuplet 3/2 { ... }``, ``\times 2/3 { ... }`` or ``\scaleDurations 2/3 { ... }``.

    Attributes:
        numerator: The number printed: 3 for a triplet.
        denominator: How many notes of the same value the group replaces: 2 for a triplet.
        body: The music inside.
        hidden: Whether only the lengths change, with no number or bracket printed.
        each: How long each group with a figure of its own lasts, as in ``\tuplet 3/2 4 { ... }``.
    """

    numerator: int
    denominator: int
    body: Node | None
    hidden: bool = False
    each: Fraction | None = None


@dataclass(frozen=True, slots=True)
class GraceNode(Node):
    r"""``\grace``, ``\acciaccatura`` or ``\appoggiatura`` and its notes.

    Attributes:
        body: The music inside.
        slashed: Whether it is drawn with a slash through its stem (an acciaccatura).
        slurred: Whether it is slurred to the note after it, as those two commands are.
    """

    body: Node | None
    slashed: bool = False
    slurred: bool = False


@dataclass(frozen=True, slots=True)
class TimeNode(Node):
    r"""``\time 3/4``, with its beats if it gives them (``\time 3,3,2 8/8``).

    Attributes:
        time: The metre.
        beats: The beats given; None for the metre's own.
        only_shown: Whether its numbers are printed and the bars stay as long as they were
            (``\set Score.timeSignatureFraction = #'(3 . 4)``).
    """

    time: TimeSignature
    beats: BeatSettings | None = None
    only_shown: bool = False


@dataclass(frozen=True, slots=True)
class KeyNode(Node):
    r"""``\key d \major``."""

    tonic: PitchSyntax
    mode: str


@dataclass(frozen=True, slots=True)
class ClefNode(Node):
    r"""``\clef bass``."""

    clef: Clef


@dataclass(frozen=True, slots=True)
class TempoNode(Node):
    r"""``\tempo "Allegro" 4 = 120``.

    Attributes:
        beat: The length of the beat it counts, or None for a word alone.
        per_minute: Beats per minute, or None for a word alone.
        text: The word, or empty.
        bold: Whether the words print bold, as they do unless ``\normal-text`` asks otherwise.
        italic: Whether the words print in italics (``\italic``).
        up_to: The other end of a range (``4 = 120-132``), or None.
        size: How many steps larger its words are set where they are all there is of it.
    """

    beat: Fraction | None
    per_minute: float | None
    text: str
    bold: bool = True
    italic: bool = False
    up_to: float | None = None
    size: float = 0.0


@dataclass(frozen=True, slots=True)
class PartialNode(Node):
    r"""``\partial 4``: the pickup bar; also ``\set Timing.measurePosition``.

    Attributes:
        length: The pickup, or with ``elapsed`` how much of the bar has gone by already.
        elapsed: Whether ``length`` is the part of the bar past (a positive measure position),
            so that the part still to come is the bar's length less it.
    """

    length: Fraction
    elapsed: bool = False


@dataclass(frozen=True, slots=True)
class MeasureLengthNode(Node):
    r"""``\set Timing.measureLength = #5/8``: bars this long from here on.

    No time signature is printed for it, the beats stay those of the time signature in force,
    and the next ``\time`` says how long the bars are.
    """

    length: Fraction


@dataclass(frozen=True, slots=True)
class BarNode(Node):
    r"""``\bar "|."``."""

    barline: Barline


@dataclass(frozen=True, slots=True)
class RepeatCommandsNode(Node):
    r"""``\set Score.repeatCommands = #'((volta "1") end-repeat)``: repeat signs set by hand.

    Attributes:
        ends: Whether a sign that ends a repeat is drawn here.
        begins: Whether one that begins a repeat is.
        volta_ends: Whether the bracket of an ending closes here.
        volta: What the bracket that opens here says; None when none does.
    """

    ends: bool
    begins: bool
    volta_ends: bool
    volta: str | None


@dataclass(frozen=True, slots=True)
class CadenzaNode(Node):
    r"""``\cadenzaOn`` or ``\cadenzaOff``: music with no bar lines of its own."""

    begins: bool


@dataclass(frozen=True, slots=True)
class BarNumberNode(Node):
    r"""``\set Score.currentBarNumber = 20``: the number of the bar from here on."""

    number: int


@dataclass(frozen=True, slots=True)
class BarCheckNode(Node):
    """``|``: the composer says a bar ends here."""


@dataclass(frozen=True, slots=True)
class OctaveCheckNode(Node):
    r"""``\octaveCheck c'``: in relative mode, the next note is measured from this pitch."""

    pitch: PitchSyntax


@dataclass(frozen=True, slots=True)
class ChangeNode(Node):
    r"""``\change Staff = "name"``: the voice goes on, written on another staff."""

    kind: str
    name: str


@dataclass(frozen=True, slots=True)
class TranspositionNode(Node):
    r"""``\transposition bes``: the pitch that sounds when the staff's c' is written."""

    pitch: PitchSyntax


@dataclass(frozen=True, slots=True)
class StemNode(Node):
    r"""``\stemUp`` (1), ``\stemDown`` (-1) or ``\stemNeutral`` (0)."""

    direction: int
    once: bool = False
    r"""Written after ``\once``: for the next note alone."""


@dataclass(frozen=True, slots=True)
class BreakNode(Node):
    r"""``\break`` (a new line here) or ``\pageBreak`` (a new page, so a new line too)."""

    page: bool


@dataclass(frozen=True, slots=True)
class LongRestsNode(Node):
    r"""``\compressEmptyMeasures``, or ``skipBars``: rests of several bars print as one, or not."""

    on: bool


@dataclass(frozen=True, slots=True)
class UnfoldNode(Node):
    r"""``\unfoldRepeats music``: the repeats of these kinds in it are written out."""

    body: Node | None
    kinds: frozenset[str]


@dataclass(frozen=True, slots=True)
class PassNode(Node):
    r"""``\volta 2 music``: music for some of the passes of the repeat around it.

    ``passes`` is None for ``\unfolded``: it is there only where the repeat is written out.
    """

    body: Node | None
    passes: frozenset[int] | None


@dataclass(frozen=True, slots=True)
class TagNode(Node):
    r"""``\tag #'print music``: a piece of music a score may keep or leave out."""

    body: Node | None
    names: frozenset[str]


@dataclass(frozen=True, slots=True)
class ChosenNode(Node):
    r"""``\keepWithTag #'print music`` and its like, what they leave out already gone."""

    body: Node | None


@dataclass(frozen=True, slots=True)
class Unheard:
    """Music that is no part of the score, held where no search for music finds it."""

    music: Node


@dataclass(frozen=True, slots=True)
class LeftOutNode(Node):
    r"""A piece left out of a ``\relative``: the note after it is still measured from it."""

    unheard: Unheard


@dataclass(frozen=True, slots=True)
class CompressedNode(Node):
    r"""``\compressMMRests music``: the rests of whole bars in this music print as one each."""

    body: Node | None


@dataclass(frozen=True, slots=True)
class TimeStyleNode(Node):
    r"""Whether this staff's 4/4 and 2/2 print as numbers, not as C and ¢.

    As ``\numericTimeSignature``, ``\defaultTimeSignature`` or ``TimeSignature.style`` asks.
    """

    numeric: bool


@dataclass(frozen=True, slots=True)
class ForceClefNode(Node):
    r"""``\set Staff.forceClef = ##t``: the next clef prints even where it changes nothing."""

    on: bool


@dataclass(frozen=True, slots=True)
class DoubleSlursNode(Node):
    r"""``\set doubleSlurs = ##t``: from here each slur is drawn twice, above and below."""

    on: bool


@dataclass(frozen=True, slots=True)
class HeadStyleNode(Node):
    r"""``\override NoteHead.style = #'harmonic``: the shape of the heads from here."""

    style: str
    """``harmonic`` for diamonds; empty for the usual heads (``\\revert``)."""
    once: bool = False
    r"""Whether it was written after ``\once``: for the next note only."""


@dataclass(frozen=True, slots=True)
class TextFontNode(Node):
    r"""``\override TextScript.font-encoding = #'fetaText``: the font of words from here on."""

    signs: bool
    """Whether it is the font of dynamics and figures, in which a digit is a fingering."""
    score: bool = False
    """Whether it was asked of the whole score, and not of one voice."""


@dataclass(frozen=True, slots=True)
class OffsetNode(Node):
    r"""``\override Fingering.extra-offset = #'(x . y)``: a kind of mark moved from here on.

    ``\revert`` of it is the same with no move.
    """

    grob: str
    """The LilyPond object, without its context: ``MetronomeMark``, ``Fingering``."""
    right: float = 0.0
    down: float = 0.0
    """The move in staff spaces; LilyPond counts y upwards, these go down the page."""
    once: bool = False
    r"""Whether it was written after ``\once``: for the next object only."""


TEMPO_SIZE = "MetronomeMark.font-size"
"""How large tempo marks are: the one :class:`PlaceNode` that is not a place."""


@dataclass(frozen=True, slots=True)
class PlaceNode(Node):
    r"""``\override Beam.positions = #'(l . r)``: where what begins from here on stands."""

    name: str
    """The LilyPond property, without its context: ``Beam.positions``."""
    numbers: tuple[float, ...] = ()
    r"""Its numbers, in staff spaces up from the middle line; none for ``\revert``."""
    once: bool = False
    r"""Whether it was written after ``\once``: for what begins at the next moment only."""


@dataclass(frozen=True, slots=True)
class FingerSideNode(Node):
    r"""``\set fingeringOrientations = #'(left)``: the side a chord's fingerings stand on."""

    side: str
    """``left``, ``right``, ``up`` or ``down``; empty when no one side is set (the fingers split
    over and under)."""
    once: bool = False
    r"""Whether it was written after ``\once``: for the next chord only."""


@dataclass(frozen=True, slots=True)
class NoBreakNode(Node):
    r"""``\noBreak``: no new line here; ``page`` would say no new page (not read yet)."""

    page: bool


@dataclass(frozen=True, slots=True)
class AutoBreaksNode(Node):
    r"""``\autoBreaksOff``: from here lines and pages break only where the file says.

    Attributes:
        on: Whether they break by themselves again from here (``\autoBreaksOn``).
        lines: Whether it is said of lines; ``\autoPageBreaksOff`` is of pages alone.
        pages: Whether it is said of pages; ``\autoLineBreaksOff`` is of lines alone.
    """

    on: bool
    lines: bool
    pages: bool


@dataclass(frozen=True, slots=True)
class StaffLinesNode(Node):
    r"""``\startStaff`` (lines drawn from here) or ``\stopStaff`` (none from here)."""

    on: bool


@dataclass(frozen=True, slots=True)
class SystemPlaceNode(Node):
    r"""``\override ...line-break-system-details``: where the line beginning here stands.

    Attributes:
        y_offset: How far below the top of the page its first staff's middle line stands, in
            staff spaces; None if not given.
        distances: The distances from each staff's middle line to the next one's, top down.
    """

    y_offset: float | None
    distances: tuple[float, ...]


@dataclass(frozen=True, slots=True)
class ExtensionNode(Node):
    r"""A call of one of Euterpes' silent commands (ADR 12): ``\euterpes-bars "12.5 30"``.

    LilyPond runs the call as a no-op; what it says is for Euterpes alone.

    Attributes:
        name: The command's name: ``euterpes-bars``.
        arguments: Its plain-string arguments, without their quotes.
    """

    name: str
    arguments: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class BeamCountNode(Node):
    r"""``\set stemRightBeamCount = 1``: how many beams leave the next note on one side.

    Attributes:
        right: Whether it is the right side, towards the following note; else the left.
        count: How many beams.
    """

    right: bool
    count: int


@dataclass(frozen=True, slots=True)
class HiddenNotesNode(Node):
    r"""``\hideNotes`` (True) or ``\unHideNotes`` (False)."""

    hidden: bool


@dataclass(frozen=True, slots=True)
class HiddenRestsNode(Node):
    r"""``\hide Rest`` or ``\omit Rest``: rests take their time and are not drawn."""

    hidden: bool
    once: bool = False
    r"""Whether it was written after ``\once``: for the next rest only."""
    whole_bars: bool = False
    """Whether it is said of the rests of whole bars (``MultiMeasureRest``), not of the others."""


@dataclass(frozen=True, slots=True)
class AutoBeamNode(Node):
    r"""``\autoBeamOn`` or ``\set autoBeaming = ##t`` (True), or its opposite (False)."""

    on: bool


@dataclass(frozen=True, slots=True)
class BeatsNode(Node):
    r"""``\set Timing.beatStructure = 1,3,1,3``: the beats that the metre's beams follow.

    Attributes:
        settings: What is set.
        context: The context named, ``Voice`` when none is.
    """

    settings: BeatSettings
    context: str


@dataclass(frozen=True, slots=True)
class OttavaNode(Node):
    r"""``\ottava #1``: the notes after it print ``shift`` octaves lower (8va) or higher."""

    shift: int


@dataclass(frozen=True, slots=True)
class OttavaWordsNode(Node):
    r"""``\set Staff.ottavation = "8"``: the words of the octave sign in force."""

    text: str


@dataclass(frozen=True, slots=True)
class VoiceNumberNode(Node):
    r"""``\voiceOne`` to ``\voiceFour``, or ``\oneVoice`` (number 0)."""

    number: int


@dataclass(frozen=True, slots=True)
class LyricToken:
    r"""One item of a line of lyrics.

    Attributes:
        kind: ``word`` (a syllable), ``hyphen`` (``--``), ``extender`` (``__``), ``skip``
            (``_``, a note sung on the syllable before) or ``none`` (a note the line is silent
            on, with nothing written for it). After ``every`` each note takes a word of its
            own, those of a slur too, and after ``usual`` no more
            (``\set ignoreMelismata = ##t``).
        text: The syllable, for a word; empty otherwise.
        span: Where it is written.
        length: How long it lasts, when a length is written after it (``lo8``, ``\skip 2``).
        scale: What a tuplet around it multiplies that by.
    """

    kind: str
    text: str
    span: Span
    length: Fraction | None = None
    scale: Fraction = Fraction(1)


@dataclass(frozen=True, slots=True)
class LyricsNode(Node):
    r"""A line of lyrics: ``\addlyrics``, ``\lyricsto "name"``, or ``\lyricmode`` kept for later.

    Attributes:
        voice: The voice it is sung to, by name; empty for the music written just before it.
        tokens: Its syllables and the hyphens, extenders and skips between them, in order.
        body: Where its braces are written, the place an edit rewrites the line.
        timed: Whether its syllables keep the lengths written after them, and so stand at their
            own times: lyrics that are neither ``\addlyrics`` nor ``\lyricsto``.
        beside: The syllables of the lines sung at the same time as a part of it, each from the
            first note on: ``<< { first words } \new Lyrics { second words } >>``.
    """

    voice: str
    tokens: tuple[LyricToken, ...]
    body: Span
    timed: bool = False
    beside: tuple[tuple[LyricToken, ...], ...] = ()


@dataclass(frozen=True, slots=True)
class PitchUse:
    r"""One reading of a written pitch, in the order LilyPond reads the music.

    A written pitch may be read more than once (a variable used twice, a repeat written out), and
    in ``\relative`` mode each reading is measured from the reading before it, which is not
    always the note before it in its voice. An edit that changes pitches needs every reading.

    Attributes:
        order: Its place among the readings.
        written: The written pitch.
        mode: The pitch mode it was read in.
        fixed_octave: In fixed mode, the octave of a name without marks.
        transpositions: The transpositions applied to it, outermost first.
        language: The note-name language it is written in.
        pitch: What it was read as, before any transposition.
        after: In relative mode, the reading it is measured from, by its ``order``.
        start: The ``\relative`` pitch it is measured from, when ``after`` is None and one is
            written.
        checks: The ``\octaveCheck`` pitches between that and this reading, in order.
    """

    order: int
    written: PitchSyntax
    mode: PitchMode
    fixed_octave: int
    transpositions: tuple[Interval, ...]
    language: str
    pitch: Pitch
    after: int | None = None
    start: PitchSyntax | None = None
    checks: tuple[PitchSyntax, ...] = ()


@dataclass(frozen=True, slots=True)
class NoteSyntax:
    """Where and how one note, chord or rest is written, for edits that change it exactly.

    Attributes:
        span: Where the whole expression is written.
        pitches: Its written pitches. Empty for a rest.
        duration_span: Where its duration is written, or None if it is inherited.
        duration: The duration in force.
        mode: The pitch mode in force.
        reference: In relative mode, the pitch its first note was measured from.
        language: The note-name language in force.
        chord: Whether it is written as a chord.
        next_event: The id of the next event of the same voice, which an edit of this one could
            disturb through its relative octave or its inherited duration. None at the end.
        duration_at: Where its duration is written, or would be if it were.
        fixed_octave: In fixed mode, the octave of a name without marks.
        transpositions: The transpositions applied to it, outermost first.
        uses: The readings that gave the event its pitches, in the order of its notes (those of
            a pitched rest too).
        copies: For ``q`` or a duration alone, the readings whose pitches it repeats.
        repeat: Whether it is ``q`` or a duration alone, with no pitch of its own written.
        bare: Whether it is a duration alone.
    """

    span: Span
    pitches: tuple[PitchSyntax, ...]
    duration_span: Span | None
    duration: Duration
    mode: PitchMode
    reference: Pitch | None
    language: str
    chord: bool
    next_event: int | None = None
    duration_at: int = -1
    fixed_octave: int = 3
    transpositions: tuple[Interval, ...] = ()
    uses: tuple[PitchUse, ...] = ()
    copies: tuple[PitchUse, ...] = ()
    repeat: bool = False
    bare: bool = False


def all_within(music: Node | None) -> Iterator[Node]:
    """Every node of a piece of music, each once however many names stand for it."""
    ahead: list[object] = [music]
    seen: set[int] = set()
    while ahead:
        item = ahead.pop()
        if isinstance(item, tuple):
            ahead += item
        elif isinstance(item, Node) and id(item) not in seen:
            seen.add(id(item))
            ahead += [getattr(item, field.name) for field in fields(item)]
            yield item


MUSIC_NODES = (
    AlternativeNode,
    ChordModeNode,
    ChordNameNode,
    ChosenNode,
    CompressedNode,
    ContextNode,
    GraceNode,
    LyricsNode,
    ModeNode,
    NoteNode,
    PassNode,
    RepeatNode,
    RestNode,
    SequentialNode,
    SimultaneousNode,
    TagNode,
    TransposeNode,
    TupletNode,
    UnfoldNode,
)
"""What is music, and no setting alone: a file's score, or a piece of one."""
