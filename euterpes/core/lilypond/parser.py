"""A tolerant parser for the part of LilyPond the program understands.

It never raises. What it cannot make sense of becomes a diagnostic, and reading goes on after
the token that confused it. What LilyPond fixes while reading is fixed here too: the note-name
language, the duration a note inherits from the note before it, and the value of variables,
which must be defined before they are used. The result is one tree of music: the first score
of the file.

This module reads the file and its music. It builds on the readers of values
(:mod:`.value_reader`), markup (:mod:`.markup_reader`), the marks after notes
(:mod:`.mark_reader`) and lyrics (:mod:`.lyric_reader`).
"""

from __future__ import annotations

import os
import posixpath
import re
from collections.abc import Callable, Sequence
from copy import copy
from dataclasses import dataclass, fields, replace
from fractions import Fraction
from pathlib import Path
from typing import Any

from euterpes.core.lilypond import arpeggios, bar_number_look, key_room, lyric_look
from euterpes.core.lilypond.beat_settings import beats_of, metre_of_parts, structure_of
from euterpes.core.lilypond.extensions import COMMANDS, SPACE, numbers
from euterpes.core.lilypond.function_reader import FUNCTIONS, SILENT_FUNCTIONS, Argument
from euterpes.core.lilypond.header_fields import MOVES, HeaderBlock, look_of, usual_look
from euterpes.core.lilypond.lexer import Token, TokenKind, significant, tokenize
from euterpes.core.lilypond.lyric_reader import LyricReader
from euterpes.core.lilypond.mark_names import is_formatter
from euterpes.core.lilypond.mark_reader import (
    ARTICULATIONS,
    DYNAMICS,
    MarkCollector,
    MarkReader,
    MarkupRead,
    text_mark,
)
from euterpes.core.lilypond.markup_boxes import markup_boxes
from euterpes.core.lilypond.markup_reader import (
    PATH_COMMANDS,
    MarkupText,
    image_of,
    unquoted,
    url_of,
)
from euterpes.core.lilypond.mutopia import copyright_lines
from euterpes.core.lilypond.names import DUTCH, language_named, language_of_include
from euterpes.core.lilypond.page_markup import (
    SPREAD,
    footer_lines,
    markup_settings,
    page_number_drop,
    page_number_side,
)
from euterpes.core.lilypond.paper import (
    SYSTEM_DISTANCE,
    SYSTEM_PADDING,
    first_page_number,
    indents,
    line_width,
    margin_scale,
    margin_settings,
    margins,
    numbers_first_page,
    numbers_pages,
    paper_size,
    spacing,
    staff_size,
    system_details,
)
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
    LongRestsNode,
    MarkCountNode,
    MarkLookNode,
    MarkNode,
    Marks,
    MeasureLengthNode,
    ModeNode,
    NoBreakNode,
    Node,
    NoteNode,
    OctaveCheckNode,
    OffsetNode,
    OttavaNode,
    OttavaWordsNode,
    PartialNode,
    PassNode,
    PitchMode,
    PitchSyntax,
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
)
from euterpes.core.lilypond.tags import TagAddition, TagChoice, changed
from euterpes.core.lilypond.token_reader import (
    INCLUDED_AT,
    LILYPOND_FILES,
    ONCE,
    ParsedFile,
    on_network,
)
from euterpes.core.lilypond.value_reader import LONG_DURATIONS, SHORTEST_VALUE, ValueReader
from euterpes.core.lilypond.written_functions import (
    WrittenFunction,
    arguments_asked,
    filled,
    function_written,
)
from euterpes.core.model import (
    Barline,
    Clef,
    EventKind,
    MarkupBox,
    Paragraph,
    Span,
    TextMark,
    TimeSignature,
)
from euterpes.core.text import N_

DEFINED_FUNCTION = re.compile(r"\(define-(?:void|music|scheme)-function\s+([A-Za-z][\w-]*)")
r"""The old spelling of a function definition, its name inside: ``#(define-void-function f ...``."""

MEASURE_POSITION = re.compile(
    r"(?:Score\.)?Timing\.measurePosition=#\(ly:make-moment\s+(-?)(\d+)(?:\s+|/)(\d+)\)"
)
r"""``\set Timing.measurePosition = #(ly:make-moment -1 4)``: sign, and the moment's two numbers."""

MEASURE_LENGTH = re.compile(
    r"(?:Score|Timing)\.measureLength=#(?:"
    r"\(\s*ly:make-moment\s+([1-9]\d*)(?:(?:\s+|/)([1-9]\d*))?\s*\)"
    r"|\(\s*/\s+([1-9]\d*)\s+([1-9]\d*)\s*\)"
    r"|([1-9]\d*)(?:/([1-9]\d*))?)"
)
r"""``\set Timing.measureLength = #5/8``: the one or two numbers of the length.

LilyPond 2.26 takes a number, ``#5/8`` or ``#(/ 5 8)``; up to 2.24 it was a moment,
``#(ly:make-moment 5/8)`` or ``#(ly:make-moment 5 8)``. Both are read, whatever the file's
version. Set on a staff or a voice it does nothing, as in LilyPond, whose bars are the score's.
"""

_BAR_NUMBER = re.compile(r"(?:Score\.|Timing\.)*currentBarNumber=#?(\d+)")
r"""``\set Score.currentBarNumber = #20``: the number set."""

TUPLET_SPAN = re.compile(
    r"(?:\w+\.)?tupletSpannerDuration=#\(ly:make-moment\s+(\d+)(?:\s+|/)(\d+)\)"
)
r"""``\set tupletSpannerDuration = #(ly:make-moment 1 4)``: the moment's two numbers."""
_RESTS = re.compile(r"(?:Voice\.|Staff\.)?(MultiMeasure)?Rest")
r"""The rests that ``\hide`` and ``\omit`` take out of sight."""
_RESTS_SHOWN = re.compile(
    _RESTS.pattern + r"(?:\.|#')(?:(transparent=##[tf]|stencil=##f)|transparent|stencil)"
)
r"""``Rest.transparent = ##t`` as overridden, or ``Rest.transparent`` as reverted."""
_REPEAT_COMMANDS = re.compile(r"(?:Score\.)?repeatCommands=#?['`]?(\(.*\))")
_VOLTA_COMMAND = re.compile(r"\(\s*volta\s*(?:\"([^\"]*)\"|(#f))\s*\)")
r"""``(volta "1.")``, which opens the bracket of an ending, or ``(volta #f)``, which closes it."""
_MARK_FORMATTER = re.compile(r"(?:rehearsalMarkF|markF)ormatter=#'?([\w-]+)")
r"""``Score.rehearsalMarkFormatter = #format-mark-box-letters``, tokens joined."""
_MARK_NUMBER = re.compile(r"(?:Score\.)?rehearsalMark=#?(\d+)")
_MARK_LOOK = re.compile(
    r"(?:Score\.)?RehearsalMark(?:\.|#')"
    r"(self-alignment-X|direction|break-visibility|extra-offset|font-size)(?:=(.+))?"
)
r"""``Score.RehearsalMark.self-alignment-X = #RIGHT``, or its ``\revert``."""
_TEXT_MARKS = {
    "textMark": ("left", False, -1.5),
    "textEndMark": ("right", True, -1.5),
    "sectionLabel": ("left", False, -0.5),
}
r"""The commands of words over a bar line: the end of them that stands there, whether they close
what came before, and how much larger they are set than those of ``\mark``."""
_SIGN_MARKS = {"segnoMark": ("segno", -4.4), "codaMark": ("coda", -2.0)}
r"""The commands of a sign over a bar line, and how much larger it is than in a ``\mark``."""
_SKIP_BARS = re.compile(r"(?:Score\.)?skipBars=##([tf])")
SHOWN_TIME = re.compile(
    r"(?:Score|Timing)\.timeSignature(?:Fraction)?="
    r"(?:#'\(([1-9]\d*)\s*\.\s*([1-9]\d*)\)|([1-9]\d*)/([1-9]\d*))"
)
r"""``\set Score.timeSignatureFraction = 4/4``: the numbers a time signature prints.

Also written ``#'(4 . 4)``, and ``timeSignature`` from LilyPond 2.26 on. Set on a voice it
prints nothing, as in LilyPond. Set on one staff alone it is not read: a score has one time
signature for all its staves here.
"""

FUNCTION_BODY = re.compile(r"\(define-(?:void|music|scheme)-function\b")
r"""Whether a Scheme value defines a no-op function: ``name = #(define-void-function ...``."""

_SPAN_EVENT = re.compile(r"^#\s*\(\s*make-span-event\s+'(\w+)Event\s+(START|STOP)\s*\)$")
r"""A mark made in Scheme, as LilyPond makes its own: ``startTextSpan = #(make-span-event ...``."""

_SPAN_COMMANDS = {
    ("TextSpan", "START"): "startTextSpan",
    ("TextSpan", "STOP"): "stopTextSpan",
    ("TrillSpan", "START"): "startTrillSpan",
    ("TrillSpan", "STOP"): "stopTrillSpan",
    ("Sustain", "START"): "sustainOn",
    ("Sustain", "STOP"): "sustainOff",
}
"""The command whose mark each of them is; the others are after a note and show nothing."""

_ARTICULATION = re.compile(r"\(\s*make-articulation\s+['\"]?([A-Za-z]+)\"?\s*\)")
r"""An articulation made in Scheme, as LilyPond makes its own, also one changed after it is made:
``#(let ((m (make-articulation "tenuto"))) ... m)``."""

INSTRUMENT_NAME = re.compile(r'instrumentName=#?"((?:[^"\\]|\\.)*)"')
r"""``instrumentName = "Violin"`` in a ``\with``, as its tokens read joined together."""

SHORT_INSTRUMENT_NAME = re.compile(r'shortInstrumentName=#?"((?:[^"\\]|\\.)*)"')
r"""``shortInstrumentName = "Vln."`` in a ``\with``."""
OTTAVATION = re.compile(r'ottavation=#?("(?:[^"\\]|\\.)*")')
r"""``\set Staff.ottavation = "8"``: the words of the octave sign in force."""
SET_OCTAVATION = re.compile(r"#\(set-octavation (-?[0-2])\)")
r"""``#(set-octavation 1)``: what ``\ottava #1`` was before LilyPond 2.12."""

BEAM_COUNT = re.compile(r"(?:Voice\.)?stem(Left|Right)BeamCount=#?(\d)")
r"""``\set stemRightBeamCount = 1``, as its tokens read joined together."""

AUTO_BEAMING = re.compile(r"(?:Voice\.|Staff\.)?autoBeaming=##([tf])")
r"""``\set autoBeaming = ##f``: what ``\autoBeamOff`` is short for."""

MIDI_INSTRUMENT = re.compile(r'midiInstrument=#?"((?:[^"\\]|\\.)*)"')
r"""``midiInstrument = "violin"`` in a ``\with``, as its tokens read joined together."""

# Commands that switch a state on or off: the node each makes, and whether it is the "on".
_SWITCH_NODES = (
    type[CadenzaNode]
    | type[AutoBeamNode]
    | type[HiddenNotesNode]
    | type[BreakNode]
    | type[StaffLinesNode]
    | type[NoBreakNode]
    | type[LongRestsNode]
)
_SWITCHES: dict[str, tuple[_SWITCH_NODES, bool]] = {
    "startStaff": (StaffLinesNode, True),
    "stopStaff": (StaffLinesNode, False),
    "cadenzaOn": (CadenzaNode, True),
    "cadenzaOff": (CadenzaNode, False),
    "autoBeamOn": (AutoBeamNode, True),
    "autoBeamOff": (AutoBeamNode, False),
    "hideNotes": (HiddenNotesNode, True),
    "unHideNotes": (HiddenNotesNode, False),
    "break": (BreakNode, False),
    "pageBreak": (BreakNode, True),
    "noBreak": (NoBreakNode, False),
    "compressEmptyMeasures": (LongRestsNode, True),
    "compressFullBarRests": (LongRestsNode, True),
    "expandEmptyMeasures": (LongRestsNode, False),
    "expandFullBarRests": (LongRestsNode, False),
}
_AUTO_BREAKS = re.compile("auto(Line|Page|)Breaks(On|Off)")
_HAIRPIN_STYLES: dict[str, tuple[str, str]] = {
    **dict.fromkeys(("setTextCresc", "crescTextCresc"), ("cresc", "cresc.")),
    **dict.fromkeys(("setTextDim", "dimTextDim"), ("dim", "dim.")),
    **dict.fromkeys(("setTextDecresc", "dimTextDecresc"), ("dim", "decresc.")),
    **dict.fromkeys(("setTextDecr", "dimTextDecr"), ("dim", "decr.")),
    **dict.fromkeys(("setHairpinCresc", "crescHairpin"), ("cresc", "")),
    **dict.fromkeys(("setHairpinDecresc", "setHairpinDim", "dimHairpin"), ("dim", "")),
}
"""The commands that say how hairpins are drawn: the hairpin and its words; none for lines."""
_HAIRPIN_SETTING = re.compile(r"(de)?crescendo(Text|Spanner)=(.*)", re.DOTALL)
r"""``crescendoText = \markup { \italic "cresc." }`` or ``crescendoSpanner = #'text``."""
_CHORD_SORT = frozenset(
    {TokenKind.WORD, TokenKind.NUMBER, TokenKind.DIRECTION, TokenKind.PUNCTUATION}
)
"""What the sort of a chord is written with: the ``m7.5-`` of ``c:m7.5-``."""
_HAIRPINS_STAY_SET = (2, 12)
"""Before this version, what a ``crescendoText`` or ``crescendoSpanner`` set was used up by
the next hairpin: LilyPond cleared the property as it drew the words."""
_HAIRPIN_LINE = re.compile(
    r"DynamicTextSpanner(?:\.|#')(?:(dash-period)(?:=\D*?(-?[\d.]+))?|(style)(?:=#'([\w-]+))?)"
)
r"""``DynamicTextSpanner.dash-period = #-1.0`` or ``.style = #'none``, or its ``\revert``."""
_TUPLET_SIDES = {"tupletUp": 1, "tupletDown": -1, "tupletNeutral": 0}
_TUPLET_PARTS = {"TupletNumber": "number", "TupletBracket": "bracket"}
_OLD_TUPLET_HIDING = re.compile(
    r"Tuplet(Number|Bracket)#'(transparent|number|bracket)(?:-visibility)?=##([tf])$"
)
r"""LilyPond before 2.18 hid a tuplet's figure or bracket by ``#'transparent = ##t`` or
``#'number-visibility = ##f`` (its tokens joined); a bracket's ``'if-no-beam`` is not one."""
_SPANNER_TEXT = re.compile(
    r"""(?<!Dynamic)TextSpanner[.# '(]*bound-details[.# ']*(left|right)[.# ']*text\)?=(.*)""",
    re.DOTALL,
)
r"""The words a line of words begins or ends with, as an ``\override`` gives them, in the way of
any version: ``TextSpanner.bound-details.left.text = "rit."``, ``#'(bound-details left text)``."""

SCHEME_PAIR = re.compile(r"\(\s*(\d+)\s+\.\s+(\d+)\s*\)")
"""A fraction written as a Scheme pair, ``#'(4 . 5)``."""

IMAGE_FIELD = "image:"
r"""The header key that holds a header field's picture: ``image:dedication`` for a dedication
written ``\markup \image #Y #16 "file.png"``. Its value is ``axis size file``."""

TOO_DEEP = N_("The music is nested too deeply to be read")
"""The problem said of braces or commands inside one another past what can be followed."""

STAFF_CONTEXTS = frozenset({"Staff", "RhythmicStaff", "TabStaff", "DrumStaff"})
GROUP_CONTEXTS = frozenset({"PianoStaff", "GrandStaff", "StaffGroup", "ChoirStaff"})
MUSIC_CONTEXTS = (
    STAFF_CONTEXTS | GROUP_CONTEXTS | {"Voice", "Score", "CueVoice", "Dynamics", "ChordNames"}
)

CLEFS = {
    "treble": Clef.TREBLE,
    "violin": Clef.TREBLE,
    "G": Clef.TREBLE,
    "bass": Clef.BASS,
    "F": Clef.BASS,
    "alto": Clef.ALTO,
    "C": Clef.ALTO,
    "tenor": Clef.TENOR,
    "treble_8": Clef.TREBLE_8VB,
    "G_8": Clef.TREBLE_8VB,
    "violin_8": Clef.TREBLE_8VB,
    "tenorG": Clef.TREBLE_8VB,
    "G2": Clef.TREBLE,
    "F4": Clef.BASS,
    "C3": Clef.ALTO,
    "C4": Clef.TENOR,
    "soprano": Clef.SOPRANO,
    "mezzosoprano": Clef.MEZZOSOPRANO,
    "baritone": Clef.BARITONE,
    "baritonevarC": Clef.BARITONE,
    "varC": Clef.ALTO,
    "altovarC": Clef.ALTO,
    "tenorvarC": Clef.TENOR,
}
BARLINES = {
    "|": Barline.NORMAL,
    "||": Barline.DOUBLE,
    "|.": Barline.FINAL,
    ".|:": Barline.REPEAT_START,
    ":|.": Barline.REPEAT_END,
    "|:": Barline.REPEAT_START,
    ":|": Barline.REPEAT_END,
    ":|:": Barline.REPEAT_END_START_THICK,  # an old file's: LilyPond prints it as ":..:"
    ":|.|:": Barline.REPEAT_END_START,
    ":..:": Barline.REPEAT_END_START_THICK,
    ":|.:": Barline.REPEAT_END_START,
    "": Barline.INVISIBLE,
}
NOTHING_TO_SHOW = frozenset(
    {"pointAndClickOff", "pointAndClickOn", "default", "once", "temporary", "undo"}
    | {"major", "minor", "newSpacingSection", "noPageBreak", "noPageTurn", "pageTurn"}
    # Read as marks after a note (mark_reader.py); only a stray one on its own is dropped here.
    | {"breathe", "caesura", "arpeggio", "segno", "coda", "sustainOn", "sustainOff"}
    | {"sustainDown", "sustainUp"}
    # Read before this set is consulted (_other_command).
    | {"defaultTimeSignature"}
)
"""Commands that ask for nothing a reader of the page could miss: no note is made."""
NOT_FOLLOWED = frozenset(
    {"tieUp", "tieDown", "tieNeutral", "slurDashed", "slurDotted", "slurSolid"}
    | {"fine", "voiceNeutralStyle"}
    | {"shiftOn", "shiftOff", "shiftOnn", "shiftOnnn"}
    | {"mergeDifferentlyHeadedOn", "mergeDifferentlyDottedOn"}
    | {"crescTextCresc", "dimTextDim", "crescHairpin", "dimHairpin"}
    | {"textSpannerUp", "textSpannerDown", "textSpannerNeutral"}
    | {"teeny", "tiny", "small", "normalsize", "large", "huge"}
    | {"textLengthOn", "textLengthOff", "showStaffSwitch", "hideStaffSwitch", "markLengthOn"}
)
"""Commands whose wish is not yet followed: each is noted as kept but not shown."""
LAYOUT_ONLY = NOTHING_TO_SHOW | NOT_FOLLOWED
KEPT_BLOCKS = frozenset(
    {"lyricmode", "lyrics", "addlyrics", "chordmode", "chords", "drummode", "drums"}
    | {"figuremode", "figures", "notemode", "markuplist"}
)
ONE_ARGUMENT = frozenset({"mark", "jump", "barNumberCheck"})
REPEATS = frozenset({"volta", "segno", "percent", "tremolo"})
"""The kinds of repeat ``\\unfoldRepeats`` writes out."""
NUMBER_TAKERS = frozenset({"after", "enablePolymeter"})
"""Commands not read here that are followed by numbers, which are not durations of notes."""
REMINDER_STYLES = frozenset({"piano", "piano-cautionary", "modern", "modern-cautionary"})
r"""The ``\accidentalStyle`` names that print reminders; the others are left to the usual rule."""
VOICE_NUMBERS = {"oneVoice": 0, "voiceOne": 1, "voiceTwo": 2, "voiceThree": 3, "voiceFour": 4}
STEMS = {"stemUp": 1, "stemDown": -1, "stemNeutral": 0}
"""The commands that point the stems of the notes after them, and which way."""
SLUR_SIDES = {
    f"{kind}{word}": side
    for kind in ("slur", "phrasingSlur")
    for word, side in (("Up", 1), ("Down", -1), ("Neutral", 0))
}
"""The commands that put the slurs after them on one side; slurs and phrasing slurs alike."""
DIRECTIONS: dict[str, tuple[type[StemNode] | type[SlurSideNode] | type[DynamicSideNode], int]] = {
    **{name: (StemNode, way) for name, way in STEMS.items()},
    **{name: (SlurSideNode, way) for name, way in SLUR_SIDES.items()},
    "dynamicUp": (DynamicSideNode, 1),
    "dynamicDown": (DynamicSideNode, -1),
    "dynamicNeutral": (DynamicSideNode, 0),
}
"""The commands that say which way things point, with the node each one makes."""
MODES = frozenset(
    {"major", "minor", "ionian", "dorian", "phrygian", "lydian", "mixolydian", "aeolian"}
    | {"locrian"}
)
GRACES = frozenset({"grace", "acciaccatura", "appoggiatura", "slashedGrace"})
SLASHED_GRACES = frozenset({"acciaccatura", "slashedGrace"})
"""The grace kinds drawn with a slash through their stem."""
SLURRED_GRACES = frozenset({"acciaccatura", "appoggiatura"})
"""The grace kinds slurred to the note after them."""
SILENT_BLOCKS = frozenset({"layout", "midi", "paper"})
_PLAIN_NAME = re.compile(r'"[A-Za-z]+(?:[-_][A-Za-z]+)*"')
r"""A name in quotes that is the same as without them; ``\"violin 1"`` needs its own."""
_KEPT_AS_WRITTEN = (*sorted(SILENT_BLOCKS), "header", "score", "book", "bookpart", "with")
r"""The blocks a name may be given to: ``wide = \layout { ... }``."""

_INDENT = re.compile(r"(?:\\line\{)?\\hspace#?(\d+(?:\.\d+)?)")
r"""An ``\hspace`` that opens a markup, tokens joined: ``\line { \hspace #3 ...``."""

_FILL_RIGHT = re.compile(r'\\fill-line\{(?:""|\\null(?![\w-]))(?!\})')
_FILL_LEFT = re.compile(r'\\fill-line\{(?!"").*[^{]""\}$')


def _name(written: str) -> str:
    r"""The name of a variable as it is assigned or called, in quotes only if it needs them."""
    return unquoted(written) if _PLAIN_NAME.fullmatch(written) else written


def _mark_made(token: Token) -> MarkCollector | None:
    """The mark a Scheme value makes as LilyPond makes its own, or None.

    The end of a line (``#(make-span-event 'SustainEvent STOP)``) or an articulation
    (``#(make-articulation "tenuto")``).
    """
    if token.kind is not TokenKind.SCHEME or FUNCTION_BODY.search(token.text):
        return None
    collected = MarkCollector()
    line, sign = _SPAN_EVENT.match(token.text), _ARTICULATION.search(token.text)
    if line is not None:
        if (line[1], line[2]) in _SPAN_COMMANDS:
            collected.line_mark(_SPAN_COMMANDS[line[1], line[2]])
    elif sign is not None and sign[1] in ARTICULATIONS:
        collected.articulated(sign[1])
    else:
        return None
    return collected


def _words_of(value: str) -> str:
    r"""The words of a setting's value: ``"rit."`` or ``\markup { \italic "rit." }``."""
    if re.fullmatch(r"##[tf]|#'\(\)", value.strip()):
        return ""
    quoted = re.findall(r'"((?:[^"\\]|\\.)*)"', value)
    words = " ".join(quoted) if quoted else re.sub(r"\\[\w-]+|[{}#]", " ", value)
    return " ".join(words.split())


def _fill_side(written: str) -> str:
    r"""Where a ``\fill-line`` of two items, one of them empty, sets the other, tokens joined.

    ``\fill-line { "" "words" }`` sets them flush right, as the empty item takes the left end
    (``\null`` as ``""``);
    ``\fill-line { "words" "" }`` flush left; empty for centred.
    """
    if _FILL_RIGHT.search(written):
        return "right"
    if _FILL_LEFT.search(written.rstrip()):
        return "left"
    return ""


_MAGNIFY = re.compile(r"\\magnifyStaff#?(\d+(?:\.\d+)?)(?:/(\d+))?")
_NEW_STAFF = re.compile(r"\\(?:new|context)\s*(?:Drum|Tab|Rhythmic)?Staff(?![A-Za-z])")

_HEADERS = ("oddHeaderMarkup", "evenHeaderMarkup")
_FOOTERS = ("oddFooterMarkup", "evenFooterMarkup")

_EXTRA_OFFSET = re.compile(
    r"(?:\w+\.)*?(\w+)\.extra-offset(?:=#?'?\(\s*(-?[\d.]+)\s*\.\s*(-?[\d.]+)\s*\))?"
)
r"""``Score.MetronomeMark.extra-offset=#'(6 . 4)`` or its ``\revert``: the object, x and y."""

_PLACED = {
    "Beam.positions": 2,
    "Rest.staff-position": 1,
    "MultiMeasureRest.staff-position": 1,
    "MultiMeasureRest.expand-limit": 1,
    "DynamicLineSpanner.Y-offset": 1,
    TEMPO_SIZE: 1,
}
"""The properties that say where something stands, each with how many numbers it takes; the size
of tempo marks too."""
_PLACE = re.compile(r"(?:\w+\.)?(\w+)(?:\.|#')([A-Za-z-]+)(?:=(#?'?[-\d.\s()]+))?")
r"""``Beam.positions=#'(1 . 2.5)``, ``Rest#'staff-position=#-2`` or the like of a ``\revert``."""
_NUMBERS = re.compile(r"-?(?:\d+\.?\d*|\.\d+)")


def _one_way(sides: str) -> str:
    """``up`` or ``down`` for ``fingeringOrientations`` that name only that one; else empty."""
    if "up" in sides and "down" not in sides:
        return "up"
    return "down" if "down" in sides and "up" not in sides else ""


_TEXT_FONT = re.compile(
    r"(Score\.)?(?:\w+\.)*TextScript(?:\.|#')font-encoding(?:=#'(?:(feta\w+)|[\w-]+))?"
)
r"""``TextScript.font-encoding=#'fetaText`` or its ``\revert``: the whole score's, the font."""

_MOVABLE = frozenset({"MetronomeMark", "Fingering", "Script", "DynamicTextSpanner"})
"""The objects whose ``\\override`` of ``extra-offset`` is read. Not yet ``TextScript`` and
``DynamicText``: the library's golden pieces set those and would draw differently."""
_PARAGRAPH_PADDING = re.compile(
    r"markup-markup-spacing(?:\.padding=#?|=#?'?\(.*?\(padding\.)(?P<value>-?\d+(?:\.\d+)?)"
)
"""``markup-markup-spacing.padding = #2`` or its padding in the alist form, tokens joined."""

_LONG_RESTS = frozenset({"\\compressEmptyMeasures", "\\compressFullBarRests"})
_BAR_NUMBERS_HIDDEN = re.compile(
    r"\\(?:omit|hide)(?:Score\.)?BarNumber(?![.\w])"
    r"|BarNumber\.(?:stencil=##f|transparent=##t)"
)
r"""``\omit BarNumber`` in a layout's ``\context { \Score }``, or the like, tokens joined."""
_BAR_LINES_HIDDEN = re.compile(
    r"\\(?:omit|hide)(?:Score\.|Staff\.)?BarLine(?![.\w])"
    r"|BarLine\.(?:stencil=##f|transparent=##t)|\\remove\"?Bar_engraver\b"
)
r"""``\hide BarLine`` or ``\remove "Bar_engraver"`` in a layout, tokens joined."""
_TIME_HIDDEN = re.compile(
    r"\\(?:omit|hide)(?:Score\.|Staff\.)?TimeSignature(?![.\w])"
    r"|TimeSignature\.(?:stencil=##f|transparent=##t)|\\remove\"?Time_signature_engraver\b"
)
r"""``\omit TimeSignature`` or ``\remove "Time_signature_engraver"`` in a layout, joined."""


@dataclass(frozen=True, slots=True)
class _ContextOptions:
    r"""What follows a context type before its music: ``= "name"`` and ``\with { }``.

    Attributes:
        name: The name given with ``=``, or empty.
        removal: Whether it hides while empty: ``""``, ``empty`` (``\RemoveEmptyStaves``:
            from the second line on) or ``all`` (``\RemoveAllEmptyStaves``, or ``\override
            VerticalAxisGroup.remove-first = ##t``: on the first line too).
        instrument: The ``instrumentName``, or empty.
        sound: The ``midiInstrument``, or empty.
        short_instrument: The ``shortInstrumentName``, or empty.
    """

    name: str
    removal: str
    instrument: str
    sound: str
    short_instrument: str
    instrument_size: float = 0.0
    r"""How much larger the name is set, in LilyPond's steps (``\fontsize``)."""
    hidden: frozenset[str] = frozenset()
    """The signs its ``\\with`` takes off its staves; see :func:`_hidden_signs`."""
    arpeggios: bool = False
    """Whether the arpeggios of its staves are one line."""


def _hidden_signs(words: str) -> frozenset[str]:
    r"""The signs a ``\with``, its tokens joined, takes away from its staves."""
    taken = (("bar_lines", _BAR_LINES_HIDDEN), ("time_signatures", _TIME_HIDDEN))
    return frozenset(name for name, pattern in taken if pattern.search(words))


_HIDES_EMPTY = frozenset({"\\RemoveEmptyStaves", "\\RemoveEmptyStaffContext"})
r"""What hides empty staves: the second is its name in LilyPond before 2.13."""


def _removal(words: str) -> str:
    r"""What a context's ``\with``, its tokens joined, asks of it while empty."""
    if "\\RemoveAllEmptyStaves" in words or "remove-first=##t" in words.replace(" ", ""):
        return "all"
    return "empty" if "\\RemoveEmptyStaves" in words else ""


def parse_tokens(tokens: Sequence[Token], folder: Path | None = None) -> ParsedFile:
    r"""Parse the meaningful tokens of a file (no whitespace or comments).

    The first score is read, with every word outside the music.

    ``folder`` is where the file is: an ``\include`` of a file there is read in its place.
    Without one, an include is kept as written, as a file of LilyPond's own is.
    """
    return _Parser(tokens, folder).parse_file()[0]


def parse_scores(tokens: Sequence[Token], folder: Path | None = None) -> list[ParsedFile]:
    r"""Every score of a file that holds several, as a book prints them, read in one pass.

    Each comes with the settings of the whole file and its own, and with the words written
    between it and the score before (the last also with those after it). ``folder`` is as for
    :func:`parse_tokens`. A file with no score gives one reading with no music.
    """
    return _Parser(tokens, folder, every=True).parse_file()


MAX_INCLUDED = 50
r"""How many files ``\include`` reads in for one score, those they include counted."""

MAX_INCLUDED_BYTES = 4 << 20
"""The largest file an include reads in: a score's notes, not anything that happens to be
named."""


MAX_WRITTEN_OUT = 200_000
"""How many tokens of the blocks a file has named are put in their places: names that hold
names twice over would be without end."""


def _chords_only_change(tokens: Sequence[Token]) -> bool:
    r"""Whether the file sets ``chordChanges = ##t``, in the music or in its ``\layout``."""
    return any(
        token.text == "chordChanges" and "".join(each.text for each in after) == "=##t"
        for token, *after in zip(tokens, tokens[1:], tokens[2:], strict=False)
    )


class _Parser(MarkReader, LyricReader, ValueReader):
    """The reader of one file. Its state is what LilyPond keeps while reading."""

    def __init__(
        self, tokens: Sequence[Token], folder: Path | None = None, every: bool = False
    ) -> None:
        super().__init__(tokens)
        self._folder = folder
        r"""Where the score is, which an ``\include`` is read from; None to read none."""
        self._every = every
        """Whether every score is read, as a book prints them, or the first alone."""
        self._offered = 0
        """How many scores have been read past."""
        self._scores_read = {0: replace(self.result)}
        """A reading for each score asked for, by its place: the settings of the whole file and
        its own. The one at :attr:`_offered` is of the score still to come."""
        self._file_header = HeaderBlock(self.result.header, self.result.header_looks)
        self._score_headers: dict[int, HeaderBlock] = {}
        self._part_headers: dict[int, HeaderBlock] = {}
        r"""The fields each ``\bookpart`` says for itself, by its number."""
        self._score_papers: list[tuple[str, Sequence[Token]]] = []
        r"""The ``\paper`` blocks written inside the score to come, in a ``\bookpart``."""
        self._page_next = False
        r"""Whether a ``\pageBreak`` stands since the last score, so the next begins a page."""
        self._break_words = False
        r"""Whether a ``\pageBreak`` stands since the last words, so the next begin a page."""
        self._parts = 0
        r"""How many ``\bookpart`` blocks have begun."""
        self._part = 0
        r"""Which ``\bookpart`` the reader is inside, counted from 1; 0 outside any."""
        self._loose_part: int | None = 0
        r"""The part of scores outside any ``\bookpart``; ``None`` until one follows a part."""
        self._part_papers: list[tuple[str, Sequence[Token]]] = []
        r"""The ``\paper`` blocks of the part the reader is inside: joined, and as tokens."""
        self._placed: list[tuple[int, Paragraph]] = []
        """The words outside the music, each with how many scores stand before it."""
        self._included_files: dict[int, Path] = {}
        """Each file read in, by where its text was placed: its own includes are looked for
        beside it first, and one of the files around them is not read again."""
        self._depth = 0
        self._naming = False
        r"""Whether the notes here are the names of chords (``\chordmode``)."""
        self._chord_changes = _chords_only_change(tokens)
        r"""Whether a chord is named only where it changes (``chordChanges = ##t``)."""
        """How many braces or ``<< >>`` of music the reader is inside."""
        self._repeating = 0
        r"""How many ``\repeat`` bodies the reader is inside."""
        self._tag_groups: list[frozenset[str]] = []
        r"""The tags each ``\tagGroup`` so far has put together."""
        self._defined = {
            match.group(1)
            for token in self._tokens
            if token.kind is TokenKind.SCHEME
            for match in DEFINED_FUNCTION.finditer(token.text)
        }
        """The no-op functions the file defines for itself (ADR 10): called, kept, ignored."""
        self._blocks: dict[str, list[Token]] = {}
        r"""What names given to a ``\score``, ``\layout`` or ``\with`` stand for, as written."""
        self._functions: dict[str, WrittenFunction] = {}
        """The music functions the file writes in LilyPond code."""
        self._asked: dict[str, tuple[Argument, ...]] = {}
        """What each function the file defines takes, where its definition says so one by one."""
        self._calling: set[str] = set()
        """Those a call of which is being read."""
        self._openings: dict[str, list[Token]] = {}
        r"""What names stand for that begin a command to be gone on with (``\etc``)."""
        self._written = 0
        """How many tokens of all these have been put in their places."""
        self._unknown = False
        """Whether a command not known was read since this was last set."""
        self._in_score: bool | None = None
        r"""None outside a score's music; inside, whether ``\numericTimeSignature`` was read
        in it, which numbers that score's 4/4 and 2/2 only."""

    # The file ------------------------------------------------------------------------------

    def _readings(self) -> tuple[ParsedFile, ...]:
        """The readings a setting written here holds for.

        Written in a score, that score's own, and none when it is not asked for; written outside
        every score, the file's and every score's.
        """
        if self._in_score is None:
            return (self.result, *self._scores_read.values())
        own = self._scores_read.get(self._offered)
        return () if own is None else (own,)

    def parse_file(self) -> list[ParsedFile]:
        """Read the whole file: settings, variables and scores. A reading of each asked for."""
        try:
            while self._peek() is not None:
                self._top_level_item()
        except RecursionError:  # braces or commands inside one another, thousands deep
            token = self._tokens[min(self._index, len(self._tokens) - 1)]
            self._report(Severity.ERROR, TOO_DEEP, token.span)
        if self._every and self._offered:
            self._scores_read.pop(self._offered, None)  # no score came after the last
        self.result.scores = self._offered
        printed = self.result.printed

        def under(before: int) -> int:
            """The printed score words go with: the next one, or the last for those after all."""
            after = printed[-1] if printed else before
            return next((index for index in printed if index >= before), after)

        for index, reading in self._scores_read.items():
            part, own = self._part_headers.get(reading.part), self._score_headers.get(index)
            blocks = [self._file_header, *(block for block in (part, own) if block is not None)]
            reading.header = {k: v for block in blocks for k, v in block.fields.items()}
            reading.header_looks = {k: v for block in blocks for k, v in block.looks.items()}
            reading.language = self._language
            reading.scores = self._offered
            reading.paragraphs = [
                replace(paragraph, before=paragraph.before and before <= index)
                for before, paragraph in self._placed
                if not self._every or under(before) == index
            ]
        return [reading for _index, reading in sorted(self._scores_read.items())]

    def _top_level_item(self) -> None:
        token = self._peek()
        assert token is not None
        if token.kind in (TokenKind.WORD, TokenKind.STRING) and self._word_assigns():
            self._assignment()
        elif self._block_ahead():
            self._written_out()
        elif token.kind is TokenKind.COMMAND and token.text[1:] in _FILE_COMMANDS:
            _FILE_COMMANDS[token.text[1:]](self)
        elif token.kind is TokenKind.SCHEME and (
            staff_size(token.text) is not None or paper_size(token.text) is not None
        ):
            self._page_setting(self._take().text)
        else:
            start = token.start
            self._in_score = False
            try:
                music = self._music()
                self._number_time()
            finally:
                self._in_score = None
            if isinstance(music, BreakNode):  # between scores: the next begins a line or page
                self._page_next = self._page_next or music.page
                if music.page:
                    self._close_page()
                    self._break_words = True
            elif isinstance(music, ExtensionNode):
                self._page_room(music, start)
            elif isinstance(music, MUSIC_NODES):  # a setting alone makes no page
                self._offer_score(music, self._end(start))

    def _page_room(self, call: ExtensionNode, start: int) -> None:
        r"""``\euterpes-space`` between scores; other silent commands have no line out here."""
        given = numbers(call.arguments[0]) if call.name == SPACE and call.arguments else None
        if given is None or len(given) != 1:
            self._kept(call.name, start)
            return
        room = MarkupBox("space", amount=given[0] / 2)  # a box counts in line spaces
        self._paragraph_here(Paragraph("", before=True, box=room))

    def _page_setting(self, words: str) -> None:
        """Apply a top-level ``set-global-staff-size`` or ``set-default-paper-size``."""
        size = staff_size(words)
        for reading in self._readings():
            if size is None:
                self._sheet(reading, words)
            else:
                reading.staff_size = size

    def _close_page(self) -> None:
        r"""Give the words since the last score to it, set under its music.

        A ``\pageBreak`` after them ends their page: a footnote written after a score ends
        the page that score ends on, and does not move on with the next.
        """
        if self._offered:
            self._placed = [
                (before - 1, replace(paragraph, before=False))
                if before == self._offered
                else (before, paragraph)
                for before, paragraph in self._placed
            ]

    def _number_time(self) -> None:
        r"""Number the 4/4 and 2/2 of the score whose music held ``\numericTimeSignature``."""
        if self._in_score:
            for reading in self._readings():
                reading.numeric_time = True

    def _offer_score(self, music: Node, span: Span) -> None:
        own = self._scores_read.get(self._offered)
        if own is not None:
            own.music = music
            own.opens_page = self._page_next
            own.part = self._part or self._loose()
            # Its part's settings, read before it, then those written in it.
            for words, tokens in (*self._part_papers, *self._score_papers):
                self._paper(own, words)
                self._page_markups(own, tokens)
        if self._offered and not self._every:
            self._report(Severity.INFO, N_("Only the first score is shown; this one is kept"), span)
        self._offered += 1
        self._page_next = self._break_words = False
        self._score_papers = []
        if self._every:
            self._scores_read[self._offered] = replace(self.result)

    def _word_assigns(self) -> bool:
        """Whether the word ahead starts an assignment: ``name =``, hyphens included."""
        following = self._peek(self._name_length())
        return following is not None and following.text == "="

    def _assignment(self) -> None:
        start = self._peek()
        assert start is not None
        name = _name(self._joined_word() or self._take().text)  # "violin 1" = { ... }
        self._take()  # '='
        token = self._peek()
        if token is None:
            self._report(Severity.ERROR, N_("{name} is given no value"), start.span, name=name)
            return
        made = _mark_made(token)
        if (opening := self._opening_ahead()) is not None:
            self._forget(name)
            self._openings[name] = opening
        elif self._number_ahead():
            self._skip_quantity()
            self._forget(name)
        elif made is not None or self._marks_ahead(token):
            marks = self._marks_kept(made)
            self._forget(name)
            self._variables.pop(name)
            self._mark_variables[name] = marks
        elif self._at_command(*_KEPT_AS_WRITTEN):
            block = self._block_written()
            self._forget(name)
            self._blocks[name] = block
        elif self._at_command("markup"):
            self._give_markup(name)
        elif token.kind in (TokenKind.STRING, TokenKind.SCHEME) or self._is_plain_word(token):
            self._give_words(name)
        else:
            music = self._value_music()
            self._forget(name)
            self._variables[name] = music

    def _forget(self, name: str) -> None:
        """Let go of what a name stood for, before it is given something else, not music."""
        held: tuple[dict[str, Any], ...] = (self._mark_variables, self._markup_variables)
        kept = (self._strings, self._blocks, self._functions, self._asked, self._openings)
        for kind in (*held, *kept):
            kind.pop(name, None)
        self._defined.discard(name)
        self._variables[name] = None

    def _opening_ahead(self) -> list[Token] | None:
        r"""Take a command that ends in ``\etc``, given in part: ``\tuplet 3/2 \etc``; or None."""
        if not self._at(TokenKind.COMMAND) or self._at_command("markup", "tweak"):
            return None
        depth = 0
        for at in range(self._index, len(self._tokens)):
            token = self._tokens[at]
            depth += token.kind in (TokenKind.OPEN_BRACE, TokenKind.OPEN_SIMULTANEOUS)
            depth -= token.kind in (TokenKind.CLOSE_BRACE, TokenKind.CLOSE_SIMULTANEOUS)
            if depth:
                continue
            if token.text == "\\etc":
                opening = self._tokens[self._index : at]
                self._index = at + 1
                return opening
            named = token.kind in (TokenKind.WORD, TokenKind.STRING)
            before = self._tokens[at - 1].text
            if named and before != "." and before[1:] not in PATH_COMMANDS:
                following = self._tokens[at + 1 : at + 2]
                if following and following[0].text == "=":
                    return None
        return None

    def _gone_on_with(self, name: str) -> Node | None:
        """A command begun by a name and gone on with here."""
        opening = self._openings[name]
        at = self._index
        self._take_command()
        self._written += len(opening)
        if self._written > MAX_WRITTEN_OUT:
            self._kept(name, self._tokens[at].start)
            return None
        self._tokens[at : self._index] = opening
        self._index = at
        return self._music()

    def _call(self, name: str) -> Node | None:
        """A call of a music function of the file's, read as what it stands for."""
        function = self._functions[name]
        at = self._index
        start = self._tokens[at].start
        self._take_command()
        given = [self._given(kind) for kind in function.kinds]
        end = self._end(start).end
        code = filled(function, given)
        self._written += len(code)
        if name in self._calling or self._written > MAX_WRITTEN_OUT:
            self._kept(name, start)
            return None
        opening = Token(TokenKind.OPEN_BRACE, "{", start, start)
        closing = Token(TokenKind.CLOSE_BRACE, "}", end, end)
        self._tokens[at : self._index] = [opening, *code, closing]
        self._index = at
        self._calling.add(name)
        music = self._music()
        self._calling.discard(name)
        return music

    def _given(self, kind: Argument) -> list[Token]:
        """Take the tokens of an argument of a call."""
        first = self._index
        if self._skip_function_argument(kind):
            return self._tokens[first : self._index]
        # Music is read by a reader of its own, to see how far it goes, and again in its place.
        aside = copy(self)
        aside._tokens, aside._index = self._tokens[first:], 0
        aside.result = replace(self.result, diagnostics=[])
        aside._body()
        self._written = aside._written
        self._index = len(self._tokens) - (len(aside._tokens) - aside._index)
        return aside._tokens[: aside._index]

    def _give_markup(self, name: str) -> None:
        r"""``words = \markup { ... }``, or a markup function of the file's own."""
        self._take()
        first = self._index
        read = self._read_markup()
        self._index = first
        self._skip_markup()
        self._forget(name)
        self._markup_variables[name] = read
        if self._tokens[self._index - 1].text == "\\etc":  # a markup function: \name "x"
            self._markup_commands[name] = (tuple(self._tokens[first : self._index - 1]), True)

    def _give_words(self, name: str) -> None:
        """Words, quoted or one alone (``Piano``), or a Scheme value."""
        token = self._take()
        self._forget(name)
        if token.kind is not TokenKind.SCHEME:
            self._strings[name] = unquoted(token.text)
            return
        if FUNCTION_BODY.search(token.text):
            self._defined.add(name)  # a no-op function Euterpes must keep, not run
            written = function_written(token)
            if written is not None:
                self._functions[name] = written
            asked = arguments_asked(token)
            if asked is not None:
                self._asked[name] = asked
        self._variables[name] = self._old_ottava(token)

    def _value_music(self) -> Node | None:
        r"""The music a name is given.

        After a command not known, what stands before the next thing of the file is what the
        command takes, and no score of its own.
        """
        self._unknown = False
        music = self._music()
        while music is None and self._unknown and not self._thing_begins():
            music = self._music()
        return music

    def _thing_begins(self) -> bool:
        """Whether the value of a name is over: the file ends, or names or sets another thing."""
        token = self._peek()
        if token is None or (token.kind is TokenKind.COMMAND and token.text[1:] in _FILE_COMMANDS):
            return True
        return token.kind in (TokenKind.WORD, TokenKind.STRING) and self._word_assigns()

    def _number_ahead(self) -> bool:
        """Whether the value ahead is a number, below zero or not."""
        after = self._peek(1)
        below = self._at(TokenKind.DIRECTION, "-") and after is not None
        return self._at(TokenKind.NUMBER) or (
            below and after is not None and after.kind is TokenKind.NUMBER
        )

    def _skip_quantity(self) -> None:
        r"""Skip a number and what is reckoned with it: ``5.5\mm``, ``2 * 3\cm - 1``."""
        self._skip_number()
        while self._peek() is not None and (
            self._at_command("mm", "cm", "in", "pt", "bp") or self._reckons_on()
        ):
            self._take()
            if self._number_ahead():
                self._skip_number()

    def _reckons_on(self) -> bool:
        """Whether a sign of arithmetic is ahead with a number after it."""
        token, after = self._peek(), self._peek(1)
        if token is None or after is None or token.text not in ("+", "-", "*", "/"):
            return False
        return after.kind in (TokenKind.NUMBER, TokenKind.COMMAND)

    def _marks_ahead(self, ahead: Token) -> bool:
        r"""Whether a value is marks: ``-\markup ...``, ``\p``, ``\tweak color #red \p``."""
        first = self._index
        while self._at_command("tweak"):
            self._take()
            self._skip_tweak()
        token = self._peek() or ahead
        self._index = first
        return token.kind is TokenKind.DIRECTION or self._is_mark_command(token)

    def _is_plain_word(self, token: Token) -> bool:
        """Whether a token is words and no note, rest or chord of the language in force."""
        if token.kind is not TokenKind.WORD or token.text in ("r", "R", "s", "q"):
            return False
        return self._named(token.text) is None

    def _block_written(self) -> list[Token]:
        r"""Take a block kept for where its name is written, ``\layout { ... }``, as its tokens."""
        first = self._index
        self._take()
        self._open_names()
        self._skip_block()
        return self._tokens[first : self._index]

    def _block_ahead(self) -> bool:
        r"""Whether a name is ahead that stands for a ``\score``, a ``\layout`` or the like."""
        return self._at_command(*self._blocks)

    def _written_out(self) -> None:
        """Put what a name stands for in its place, to be read there as if written there."""
        self._tokens[self._index : self._index] = self._named_block(self._take())

    def _named_block(self, name: Token) -> list[Token]:
        """The block a name stands for, empty once the file has had more than its fill of them."""
        held = self._blocks[name.text[1:]]
        self._written += len(held)
        return held if self._written <= MAX_WRITTEN_OUT else [*held[:2], held[-1]]

    def _open_names(self) -> None:
        r"""In the braces ahead, put what is in a named block for its name: ``\with { \x }``."""
        first = self._index
        self._skip_block()
        opened: list[Token] = []
        for token in self._tokens[first : self._index]:
            named = token.kind is TokenKind.COMMAND and token.text[1:] in self._blocks
            opened += self._named_block(token)[2:-1] if named else [token]
        self._tokens[first : self._index] = opened
        self._index = first

    def _marks_kept(self, made: MarkCollector | None) -> MarkCollector:
        r"""Marks a variable keeps to put after notes: ``sf = \sustainOff``, or made in Scheme."""
        if made is not None:
            self._take()
            return made
        collected = MarkCollector()
        while self._peek() is not None and self._mark(collected):
            pass
        return collected

    def _version(self) -> None:
        self._take()
        token = self._accept(TokenKind.STRING)
        numbers = re.findall(r"\d+", token.text)[:2] if token else []
        if len(numbers) == 2:
            self._version_number = (int(numbers[0]), int(numbers[1]))

    def _language_command(self) -> None:
        command = self._take()
        token = self._accept(TokenKind.STRING)
        language = language_named(token.text.strip('"')) if token else None
        if language is None:
            message = N_("This note-name language is not understood; reading Dutch names")
            self._report(Severity.WARNING, message, self._end(command.start))
        self._language = language or DUTCH

    def _parallel_music(self) -> None:
        r"""``\parallelMusic a,b { ... }``: bars dealt in turn to the named variables.

        The names are written ``#'(a b)``, too.
        """
        start = self._take().start
        first = self._index
        self._names_given()
        words = " ".join(token.text for token in self._tokens[first : self._index])
        names = re.findall(r"[^\s#'`(),\"]+", words)
        music = self._music() if self._peek() is not None else None  # the file may stop here
        if not names or not isinstance(music, SequentialNode):
            message = N_("\\parallelMusic needs a list of names and music in braces")
            self._report(Severity.ERROR, message, self._end(start))
            return
        segments: list[list[Node]] = [[]]
        for item in music.items:
            segments[-1].append(item)
            if isinstance(item, BarCheckNode):
                segments.append([])
        for index, name in enumerate(names):
            dealt = [item for segment in segments[index :: len(names)] for item in segment]
            self._variables[name] = SequentialNode(music.span, tuple(dealt))

    def _include(self) -> None:
        r"""``\include``: a note-name language, a file read in its place, or one kept as is.

        A language is ``"english.ly"`` and the like; a file beside the score is read where the
        include stands; one of LilyPond's own, or one not found, is kept as written.
        """
        start = self._take().start
        token = self._accept(TokenKind.STRING)
        language = language_of_include(token.text.strip('"')) if token else None
        if language is not None:
            self._language = language
            return
        found = self._file_to_include(unquoted(token.text), start) if token else None
        if found is None:
            self._kept("include", start)
            if token:
                self._note_missing(unquoted(token.text), start)
            return
        try:
            text = found.read_text(encoding="utf-8-sig", errors="replace")
        except OSError:
            self._kept("include", start)
            return
        self._place_included(text, self._end(start), found)

    def _file_to_include(self, name: str, at: int) -> Path | None:
        r"""The file an ``\include`` names, beside the file it is written in, or None.

        None if there is none, it is on another computer, it is one of the files the include is
        written inside, or too many have been read.
        """
        if self._folder is None or not name or len(self.result.included) >= MAX_INCLUDED:
            return None
        if on_network(name):
            return None
        around = self._files_around(at)
        folder = around[0].parent if around else self._folder
        for candidate in (folder / name, self._folder / name):
            try:
                path = candidate.resolve()
                if path.is_file() and path.stat().st_size <= MAX_INCLUDED_BYTES:
                    return None if path in around else path
            except OSError:
                continue
        return None

    def _note_missing(self, name: str, at: int) -> None:
        r"""Keep where a file an ``\include`` names was looked for, for what can fetch it.

        Not one of LilyPond's own, one on another computer, or one that is there but not read
        (written inside itself, or past the most read).
        """
        if not name or name in LILYPOND_FILES or on_network(name) or Path(name).is_absolute():
            return
        places = [posixpath.normpath(name)]
        around = self._files_around(at)
        if self._folder is not None:
            if around:  # beside the file it is written in, first, as it is read
                beside = Path(os.path.relpath(around[0].parent, self._folder.resolve()))
                places.insert(0, posixpath.normpath(posixpath.join(beside.as_posix(), name)))
            if any(os.path.isfile(self._folder / place) for place in places):
                return
        self.result.missing[name] = tuple(dict.fromkeys(places))

    def _files_around(self, at: int) -> list[Path]:
        r"""The files read in that ``at`` is written inside, the innermost first."""
        around = []
        for start, end, span in reversed(self.result.included):
            if start <= at < end:
                around.append(self._included_files[start])
                at = span.start
        return around

    def _place_included(self, text: str, span: Span, path: Path) -> None:
        """Read an included file's tokens next, as LilyPond does, placed past the score's text."""
        start = self.result.included[-1][1] + 1 if self.result.included else INCLUDED_AT
        tokens = tuple(
            Token(token.kind, token.text, token.start + start, token.end + start)
            for token in significant(tokenize(text))
        )
        self.result.included.append((start, start + len(text) + 1, span))
        self._included_files[start] = path
        self._defined |= {
            match.group(1)
            for token in tokens
            if token.kind is TokenKind.SCHEME
            for match in DEFINED_FUNCTION.finditer(token.text)
        }
        here = self._index
        self._tokens[here:here] = tokens

    def _header(self, into: HeaderBlock | None = None) -> None:
        self._take()
        target = self._file_header if into is None else into
        if into is None and self._part:
            target = self._part_headers.setdefault(self._part, HeaderBlock())
        self._open_names()
        if not self._accept(TokenKind.OPEN_BRACE):
            return
        while self._peek() is not None and not self._accept(TokenKind.CLOSE_BRACE):
            self._header_field(target)

    def _header_field(self, header: HeaderBlock) -> None:
        name = self._joined_word()
        if name is None or not self._accept(TokenKind.PUNCTUATION, "="):
            self._unexpected()
            return
        target = header.fields
        header.looks[name] = usual = usual_look(name)
        value = self._accept(TokenKind.STRING)
        if value is not None:
            target[name] = unquoted(value.text) + self._joined_strings(target)
        elif self._at_command("markup"):
            self._take()
            start = self._index
            self._skip_markup()
            end = self._index
            image = image_of(self._tokens[start:end])
            if image:
                target[IMAGE_FIELD + name] = image
            self._index = start  # read it again for its words: "Seikilos" under a picture
            self._undrawn |= {t.start for t in self._tokens[start:end] if t.text in MOVES}
            found = self._markup_words(usual.steps)
            lines = self._column_lines(start, end, usual.steps)
            self._index = end
            if found is not None:
                header.looks[name] = look_of(name, found, lines)
                mutopia = copyright_lines(
                    found.text, target.get("maintainer", ""), target.get("footer", "")
                )
                target[name] = mutopia or found.text
        elif self._peek() is not None and self._take().text == "##f":
            target[name] = ""  # none here, whatever the header around this one says

    def _joined_strings(self, target: dict[str, str]) -> str:
        r"""The rest of ``"words" + \footer + "more"``: strings joined, a field by its value."""
        joined = ""
        while self._accept(TokenKind.PUNCTUATION, "+"):
            part = self._accept(TokenKind.STRING)
            if part is not None:
                joined += unquoted(part.text)
            elif self._at(TokenKind.COMMAND):
                joined += target.get(self._take().text[1:], "")
        return joined

    def _silent_block(self) -> None:
        block = self._take().text
        self._open_names()
        start = self._index
        self._skip_block()
        tokens = self._tokens[start : self._index]
        commands = {token.text for token in tokens}
        words = "".join(token.text for token in tokens)
        if block == "\\paper":
            self._paper_block(words, tokens)
        elif block == "\\layout":  # a score's own indents win over the \paper's
            first, later = indents(words)
            wide = line_width(words)
            for reading in self._readings():
                if wide is not None:
                    reading.line_width_mm = wide
                    self._set_margins(reading)
                old_first, old_later = reading.indents_mm
                reading.indents_mm = (
                    old_first if first is None else first,
                    old_later if later is None else later,
                )
        size = staff_size(words)
        grouped = spacing(words, "staff-staff-spacing").get("basic-distance")
        padding = _PARAGRAPH_PADDING.search(words.replace(" ", ""))
        for reading in self._readings():
            if size is not None:  # of the staves alone: titles and paragraphs keep the page's
                reading.page_staff_size = reading.page_staff_size or reading.staff_size or 20.0
                reading.staff_size = size
            reading.staff_spacing = grouped or reading.staff_spacing
            if padding is not None:
                reading.paragraph_padding = float(padding["value"])
            self._block_switches(reading, words, commands)

    def _paper_block(self, words: str, tokens: Sequence[Token]) -> None:
        r"""A ``\paper`` block's sheet, numbers and markups, for the scores it holds for."""
        if not self._part:
            readings = self._readings()
        elif self._in_score is None:  # a part's own: for its scores only, some read already
            self._part_papers.append((words, tokens))
            readings = tuple(r for r in self._scores_read.values() if r.part == self._part)
        else:  # a score's own in a part: set after the part's, when the score is offered
            self._score_papers.append((words, tokens))
            readings = ()
        for reading in readings:
            self._paper(reading, words)
            self._page_markups(reading, tokens)

    def _block_switches(self, reading: ParsedFile, words: str, commands: set[str]) -> None:
        r"""What a ``\layout`` turns on or off: bar numbers, bar lines, signs, empty staves."""
        if _BAR_NUMBERS_HIDDEN.search(words):
            reading.bar_numbers = False
        joined = words.replace(" ", "")
        reading.arpeggios_joined |= arpeggios.joins(joined)
        reading.bar_number_look = bar_number_look.with_settings(reading.bar_number_look, joined)
        reading.key_room = key_room.with_settings(reading.key_room, joined)
        reading.lyric_look = lyric_look.with_layout(reading.lyric_look, joined)
        if _BAR_LINES_HIDDEN.search(words):
            reading.bar_lines = False
        if _TIME_HIDDEN.search(words):
            reading.time_signatures = False
        if _LONG_RESTS & commands or "skipBars=##t" in joined:
            reading.long_rests = True
        formatter = _MARK_FORMATTER.search(joined)
        if formatter is not None:
            reading.mark_formatter = formatter[1]
        if "\\numericTimeSignature" in commands:  # in a \layout: its score's, or every one's
            reading.numeric_time = True
        if "\\RemoveAllEmptyStaves" in commands:
            reading.remove_empty = "all"
        elif _HIDES_EMPTY & commands and not reading.remove_empty:
            first = "remove-first=##t" in joined
            reading.remove_empty = "all" if first else "empty"

    def _sheet(self, result: ParsedFile, words: str) -> None:
        r"""The sheet ``words`` ask for, and how it scales LilyPond's margins."""
        result.paper_mm = paper_size(words) or result.paper_mm
        result.margin_scale = margin_scale(words) or result.margin_scale
        self._set_margins(result)

    @staticmethod
    def _set_margins(result: ParsedFile) -> None:
        """The margins the settings read so far leave, the line's width among them."""
        result.margins_mm = margins(
            result.margin_settings,
            result.margin_scale,
            result.line_width_mm,
            (result.paper_mm or (210.0, 297.0))[0],
        )

    def _paper(self, result: ParsedFile, words: str) -> None:
        r"""The sheet and page numbers a ``\paper`` block, its tokens joined, asks for."""
        self._sheet(result, words)
        result.margin_settings = {**result.margin_settings, **margin_settings(words)}
        result.line_width_mm = line_width(words) or result.line_width_mm
        self._set_margins(result)
        first, later = indents(words)
        old_first, old_later = result.indents_mm
        result.indents_mm = (
            old_first if first is None else first,
            old_later if later is None else later,
        )
        found = first_page_number(words)
        result.first_page = result.first_page if found is None else found
        numbered = numbers_first_page(words)
        if numbered is not None:
            result.first_page_numbered = numbered
        counted = numbers_pages(words)
        if counted is not None:
            result.pages_numbered = counted
        over = spacing(words, "top-markup-spacing")
        result.title_top = over.get("basic-distance", result.title_top)
        result.title_padding = over.get("padding", result.title_padding)
        between = spacing(words, "system-system-spacing")
        if "basic-distance" in between or "padding" in between:
            basic, padding = result.system_spacing or (SYSTEM_DISTANCE, SYSTEM_PADDING)
            result.system_spacing = (
                between.get("basic-distance", basic),
                between.get("padding", padding),
            )

    def _page_markups(self, reading: ParsedFile, tokens: Sequence[Token]) -> None:
        r"""Where a ``\paper`` block's headers and footers put the page number; the footer."""
        markups = markup_settings(tokens)
        if not markups.keys() & {*_HEADERS, *_FOOTERS}:
            return
        # Headers of its own without a number print none; a footer alone leaves the default.
        place = "off" if markups.keys() & set(_HEADERS) else None
        for edge, (odd_name, even_name) in (("top", _HEADERS), ("bottom", _FOOTERS)):
            odd = page_number_side(markups.get(odd_name, []))
            even = page_number_side(markups.get(even_name, [])) if even_name in markups else odd
            if odd is not None:
                side = "outer" if (odd, even) == ("right", "left") else odd
                place = f"{edge}-{side}"
                break
        reading.page_number_place = place or reading.page_number_place
        for name in (*_HEADERS, *_FOOTERS):
            if drop := page_number_drop(markups.get(name, [])):
                reading.page_number_drop = drop
                break
        head = markups.get(_HEADERS[0]) or markups.get(_HEADERS[1])
        if head is not None:
            reading.head = footer_lines(head)
        footer = markups.get(_FOOTERS[0]) or markups.get(_FOOTERS[1])
        if footer is not None:
            reading.footer = footer_lines(footer)

    def _score(self) -> None:
        start = self._take().start
        if not self._accept(TokenKind.OPEN_BRACE):
            self._report(Severity.ERROR, N_("A score needs braces"), self._end(start))
            return
        music: Node | None = None
        asked = self._offered in self._scores_read
        header = HeaderBlock()
        if asked:
            header = self._score_headers.setdefault(self._offered, header)
        blocks: set[str] = set()
        self._in_score = False
        begin = self._index
        try:
            while (token := self._peek()) is not None and not self._accept(TokenKind.CLOSE_BRACE):
                if self._block_ahead():
                    self._written_out()
                elif self._at_command("header"):
                    self._header(header)
                elif self._at_command(*SILENT_BLOCKS):
                    blocks.add(token.text)
                    self._score_block(asked)
                else:
                    found = self._music()
                    music = music or found
            self._number_time()
            self._magnify(asked, begin)  # while _readings() is this score's alone
        finally:
            self._in_score = None
        if music is not None:
            if "\\midi" in blocks and "\\layout" not in blocks:
                self.result.midi_only.add(self._offered)  # LilyPond prints no music for it
            self._offer_score(music, self._end(start))

    def _magnify(self, asked: bool, begin: int) -> None:
        r"""``\magnifyStaff`` in a score of one staff sets that whole score's size."""
        if not asked:
            return
        written = "".join(t.text for t in self._tokens[begin : self._index])
        found = _MAGNIFY.findall(written)
        if len(found) != 1 or len(_NEW_STAFF.findall(written)) != 1:
            return
        over, under = found[0]
        for reading in self._readings():
            reading.page_staff_size = reading.staff_size or 20.0
            reading.staff_size = reading.page_staff_size * float(over) / float(under or 1)

    def _score_block(self, asked: bool) -> None:
        r"""A ``\layout``, ``\midi`` or ``\paper`` in a score: read for a score asked for."""
        if asked:
            self._silent_block()
        else:
            self._take()
            self._skip_block()

    def _book(self) -> None:
        r"""``\book`` or ``\bookpart``: the scores inside, read as at the top level.

        A part begins a page, and its own ``\paper`` (a footer of its own) holds for its
        scores only.
        """
        part = self._take().text == "\\bookpart"
        if part:
            self._parts += 1
            self._part, self._part_papers, self._score_papers = self._parts, [], []
            self._page_next = self._page_next or self._offered > 0
        offered, placed = self._offered, len(self._placed)
        if self._accept(TokenKind.OPEN_BRACE):
            while self._peek() is not None and not self._accept(TokenKind.CLOSE_BRACE):
                self._top_level_item()
        if part and self._offered == offered and len(self._placed) > placed:
            self._words_alone(placed)
        if part:  # what follows outside any part is a part of its own, as LilyPond makes it
            self._part, self._part_papers, self._score_papers = 0, [], []
            self._loose_part = None

    def _loose(self) -> int:
        r"""The number of the part that scores outside any ``\bookpart`` belong to."""
        if self._loose_part is None:
            self._parts += 1
            self._loose_part = self._parts
        return self._loose_part

    def _words_alone(self, placed: int) -> None:
        r"""A ``\bookpart`` of words only: its pages are its own, without header or footer."""
        self._placed[placed:] = [
            (before, replace(paragraph, bare=True)) for before, paragraph in self._placed[placed:]
        ]
        self._break_words = True

    def _paragraph_here(self, paragraph: Paragraph) -> None:
        """Keep words written outside the music where they stand among the scores."""
        self._placed.append((self._offered, replace(paragraph, new_page=self._break_words)))
        self._break_words = False

    def _kept_markup(self) -> None:
        r"""A ``\markup`` outside the music: words set under it, a link kept with them."""
        start = self._take().start
        if self._at(TokenKind.WORD) and self._word_assigns():
            self._markup_definition()
            return
        first = self._index
        self._skip_markup()
        end = self._index
        tokens = self._tokens[first:end]
        self._index = first
        found = self._markup_words()
        self._index = end
        boxes = markup_boxes(tokens)
        if found is None and boxes is not None:  # room, or rules with no words
            self._paragraph_here(Paragraph("", before=True, box=boxes))
            return
        if found is None:
            self._kept("markup", start)
            return
        if found.angle:
            self._kept("\\rotate", start)  # outside the music words are set level: say so
        names = {t.text for t in tokens if t.kind is TokenKind.COMMAND}
        centred = bool(names & {"\\fill", "\\center", "\\centre"})
        text = found.text
        lines = self._column_lines(first, end)
        if lines:
            text = "\n".join(line.text for line in lines)
        styles = tuple((line.italic, line.bold) for line in lines)
        written = "".join(token.text for token in tokens)
        side = _fill_side(written) if centred else ""
        centred = centred and not side
        spread = SPREAD.search(written) if "\\justify-line" in written else None
        justified = "\\justify" in names and spread is None
        indent = None if centred or side or boxes else _INDENT.match(written)
        self._paragraph_here(
            Paragraph(
                text,
                found.italic,
                found.bold,
                centred,
                url_of(tokens),
                justified,
                styles,
                found.boxed,
                0.0 if boxes else found.size,  # a box's words carry their own sizes
                found.colour,
                before=True,  # over the music of the scores after it: see parse_file
                spread=float(spread[1]) if spread else 0.0,
                indent=float(indent[1]) if indent else 0.0,
                side=side,
                box=boxes,
            )
        )

    def _markup_definition(self) -> None:
        r"""``\markup name = \markup \bold \italic \etc``: a markup command of the file's own.

        LilyPond's way to make one without Scheme. A call, ``\name "words"``, is read as the
        commands it stands for with the words after them; the definition stays as written.
        """
        name = self._joined_word()
        assert name is not None
        self._take()  # '='
        if not self._at_command("markup"):
            self._unexpected()
            return
        self._take()
        first = self._index
        self._skip_markup()
        end = self._index
        takes = self._tokens[end - 1].text == "\\etc"
        self._markup_commands[name] = (tuple(self._tokens[first : end - takes]), takes)

    # Music ---------------------------------------------------------------------------------

    def _music(self) -> Node | None:
        """One music expression, or None after reporting or skipping what is not music.

        Always takes at least one token, so loops over it always end.
        """
        token = self._peek()
        assert token is not None
        handler = _MUSIC_BY_KIND.get(token.kind)
        if handler is not None:
            music = handler(self)
            # ``music \addlyrics { ... }`` is one expression: the lyrics go with that music.
            while music is not None and self._at_command("addlyrics"):
                lyrics = self._addlyrics()
                assert lyrics is not None
                music = SequentialNode(Span(music.span.start, lyrics.span.end), (music, lyrics))
            return music
        if token.kind is TokenKind.SCHEME:
            self._take()
            ottava = self._old_ottava(token)
            if ottava is None:
                self._kept("Scheme", token.start)
            return ottava
        self._unexpected()
        return None

    def _sequential(self) -> Node:
        start = self._take().start
        self._depth += 1
        items = self._items_until(TokenKind.CLOSE_BRACE)
        self._depth -= 1
        if not self._accept(TokenKind.CLOSE_BRACE):
            self._report(Severity.ERROR, N_("A brace is not closed"), Span(start, start + 1))
        return SequentialNode(self._end(start), tuple(items))

    def _items_until(self, closer: TokenKind) -> list[Node]:
        items: list[Node] = []
        while self._peek() is not None and not self._at(closer):
            item = self._music()
            if item is not None:
                items.append(item)
        return items

    def _simultaneous(self) -> Node:
        start = self._take().start
        return self._simultaneous_groups(start, TokenKind.CLOSE_SIMULTANEOUS)

    def _simultaneous_groups(self, start: int, closer: TokenKind) -> Node:
        r"""The voices of ``<< >>`` or ``\simultaneous { }`` up to ``closer``, split at ``\\``."""
        groups: list[list[Node]] = [[]]
        self._depth += 1
        while self._peek() is not None and not self._at(closer):
            if self._at_command("\\"):
                self._take()
                groups.append([])
                continue
            item = self._music()
            if item is not None:
                groups[-1].append(item)
        self._depth -= 1
        if not self._accept(closer):
            if closer is TokenKind.CLOSE_BRACE:
                self._report(Severity.ERROR, N_("A brace is not closed"), Span(start, start + 1))
            else:
                self._report(Severity.ERROR, N_("A << is not closed"), Span(start, start + 2))
        return SimultaneousNode(self._end(start), tuple(tuple(group) for group in groups))

    def _simultaneous_command(self) -> Node:
        r"""``\simultaneous { ... }``: the same as ``<< ... >>``."""
        start = self._take().start
        if not self._at(TokenKind.OPEN_BRACE):
            self._report(Severity.ERROR, N_("A brace is not closed"), self._end(start))
            return SimultaneousNode(self._end(start), ((),))
        self._take()
        return self._simultaneous_groups(start, TokenKind.CLOSE_BRACE)

    def _bar_check(self) -> Node:
        return BarCheckNode(self._take().span)

    def _word(self) -> Node | None:
        token = self._peek()
        assert token is not None
        if self._naming and (token.text == "r" or self._named(token.text)):
            return self._named_chord()
        if token.text in ("r", "R", "s"):
            return self._rest(_REST_KINDS[token.text])
        if token.text == "q":
            return self._chord_repeat()
        if self._named(token.text) is not None:
            return self._note()
        self._take()
        self._report(Severity.ERROR, N_("{word} is not a note name"), token.span, word=token.text)
        return None

    def _note(self) -> Node:
        start = self._index
        pitch = self._pitch()
        assert pitch is not None
        duration, written = self._duration_or_inherited()
        marks, tie, rest = self._marks()
        return NoteNode(
            self._end(self._tokens[start].start),
            (pitch,),
            False,
            duration,
            written,
            tie,
            marks,
            rest,
            language=self._language,
            duration_at=self._duration_at,
        )

    def _chord_mode(self) -> Node | None:
        r"""``\chordmode { c1 g:7 }``, or ``\chords``, which is that in a context of its own.

        One that holds what is not understood is only kept. A file may have a variable of its
        own named ``chords``.
        """
        if self._at_command("chords") and "chords" in self._variables:
            return self._named_command("chords")
        start = self._take()
        first, known, before = self._index, len(self.result.diagnostics), self._naming
        self._naming = True
        body = self._body()
        self._naming = before
        told = self.result.diagnostics[known:]
        if body is None or any(each.severity is not Severity.INFO for each in told):
            del self.result.diagnostics[known:]
            self._index = first
            self._skip_block()
            self._kept(start.text[1:], start.start)
            return None
        node = ChordModeNode(self._end(start.start), body)
        alone = start.text == "\\chords"
        return ContextNode(node.span, "ChordNames", "", node) if alone else node

    def _named_chord(self) -> Node:
        r"""One chord of ``\chordmode``: ``g2:m7/bes``, or a rest, which is no chord."""
        start = self._index
        root = None if self._accept(TokenKind.WORD, "r") else self._pitch()
        duration, written = self._duration_or_inherited()
        at = self._duration_at
        sort = self._chord_sort() if self._accept(TokenKind.PUNCTUATION, ":") else ""
        bass, added = None, False
        if self._accept(TokenKind.PUNCTUATION, "/"):
            added = self._accept(TokenKind.PUNCTUATION, "+") is not None
            bass = self._pitch()
        marks, tie, _rest = self._marks()
        span = self._end(self._tokens[start].start)
        spacer = RestNode(span, EventKind.SKIP, duration, written, marks, self._language, at)
        return ChordNameNode(span, root, sort, bass, spacer, self._chord_changes, added, tie)

    def _chord_sort(self) -> str:
        """What sort of chord it is: all that is written close after the colon, ``m7.5-``."""
        end, parts = self._tokens[self._index - 1].end, []
        while (token := self._peek()) is not None and token.start == end:
            if token.kind not in _CHORD_SORT or token.text == "/":
                break
            parts.append(self._take().text)
            end = token.end
        return "".join(parts)

    def _empty_chord(self, start: int) -> Node | None:
        r"""``<>\f``: a chord of no notes and no length, which carries its marks to the next note.

        Marks of nothing at all are kept but not shown; so are those left with no note after.
        """
        marks, _tie, _rest = self._marks()
        ahead = self._peek()
        if marks == Marks() or ahead is None:
            return None
        if ahead.kind not in (TokenKind.WORD, TokenKind.OPEN_CHORD):
            self._kept("<>", start)
            return None
        following = self._music()
        if isinstance(following, NoteNode | RestNode):
            return replace(following, marks=_merged_marks(marks, following.marks))
        self._kept("<>", start)
        return following

    def _chord(self) -> Node | None:
        start = self._take().start
        pitches: list[PitchSyntax] = []
        head_log: int | None = None  # set by a \tweak before the note it belongs to
        moved: list[tuple[str, float, float]] = []  # the moves of the notes' own \tweak
        within = Marks()  # articulations written after a note of the chord: <c e->
        while self._peek() is not None and not self._at(TokenKind.CLOSE_CHORD):
            if self._at_command("tweak"):
                head_log = self._chord_tweak()
                continue
            if self._skip_chord_function():
                continue
            pitch = self._pitch()
            if pitch is None:
                self._unexpected()
                continue
            self._in_chord = True  # a \tweak here belongs to the next note
            own, tie, _rest = self._marks()  # a chord note may carry a tie or a fingering
            self._in_chord = False
            moved.extend(own.offsets)
            within = replace(
                within,
                articulations=within.articulations + own.articulations,
                forced_above=within.forced_above + own.forced_above,
                forced_below=within.forced_below + own.forced_below,
            )
            finger = own.fingers[0] if own.fingers else None
            if tie or finger is not None or own.harmonic:
                side = own.finger_sides[0] if own.finger_sides else "-"
                pitch = replace(
                    pitch,
                    tie=tie,
                    finger=finger,
                    finger_side=side,
                    harmonic=own.harmonic,
                    tie_side=own.tie_side,
                )
            if head_log is not None:
                pitch, head_log = replace(pitch, head_log=head_log), None
            pitches.append(pitch)
        if not self._accept(TokenKind.CLOSE_CHORD):
            self._report(Severity.ERROR, N_("A chord is not closed"), Span(start, start + 1))
        if not pitches and not self._at(TokenKind.NUMBER):
            return self._empty_chord(start)
        duration, written = self._duration_or_inherited()
        marks, tie, _rest = self._marks()
        marks = _merged_marks(within, marks)
        if moved:
            marks = replace(marks, offsets=(*moved, *marks.offsets))
        span = self._end(start)
        return NoteNode(
            span,
            tuple(pitches),
            True,
            duration,
            written,
            tie,
            marks,
            language=self._language,
            duration_at=self._duration_at,
        )

    def _chord_tweak(self) -> int | None:
        r"""Read a ``\tweak`` before a chord note: the head ``duration-log`` asks for.

        Any other tweak is read over and changes nothing.
        """
        self._take()
        first = self._index
        self._skip_path()
        path = "".join(token.text for token in self._tokens[first : self._index]).strip()
        value = self._index
        self._skip_argument()
        written = "".join(token.text for token in self._tokens[value : self._index])
        number = written.strip().lstrip("#")
        return int(number) if path.endswith("duration-log") and number.isdigit() else None

    def _number(self) -> Node | None:
        """A number where music is expected: a duration alone, or a stray number."""
        if self._depth and self._duration_alone():
            return self._bare()
        self._unexpected()
        return None

    def _duration_alone(self) -> bool:
        """Whether the number or long value ahead can only be a note value of its own."""
        token = self._peek()
        assert token is not None
        if token.kind is TokenKind.NUMBER:
            value = int(token.text)
            if not (0 < value <= SHORTEST_VALUE and value & (value - 1) == 0):
                return False
        before = self._tokens[self._index - 1].text if self._index else ""
        after = self._peek(1)
        if before in ("/", "=", "*", ","):  # part of a fraction, a setting or a list
            return False
        if before in ("'", "\\"):  # stray characters: LilyPond rejects them, number and all
            return False
        return after is None or after.text not in ("/", "=", ",")

    def _bare(self) -> Node:
        """``c4 8``: a duration alone, which repeats the note or chord before it."""
        token = self._peek()
        assert token is not None
        start = token.start
        written = self._duration()
        assert written is not None
        self._inherited = written[0]
        marks, tie, rest = self._marks()
        return NoteNode(
            self._end(start),
            (),
            False,
            written[0],
            written[1],
            tie,
            marks,
            rest,
            repeat=True,
            language=self._language,
            duration_at=start,
            bare=True,
        )

    def _chord_repeat(self) -> Node:
        start = self._take().start
        duration, written = self._duration_or_inherited()
        marks, tie, _rest = self._marks()
        span = self._end(start)
        return NoteNode(
            span,
            (),
            True,
            duration,
            written,
            tie,
            marks,
            repeat=True,
            language=self._language,
            duration_at=self._duration_at,
        )

    def _rest(self, kind: EventKind) -> Node:
        start = self._take().start
        duration, written = self._duration_or_inherited()
        marks, _tie, _rest = self._marks()
        return RestNode(
            self._end(start), kind, duration, written, marks, self._language, self._duration_at
        )

    # Commands ------------------------------------------------------------------------------

    def _command(self) -> Node | None:
        token = self._peek()
        assert token is not None
        base = token.text[1:]
        # \breve, \longa and \maxima alone in music are durations of their own.
        alone = _Parser._bare if base in LONG_DURATIONS and self._depth else None
        handler = _MUSIC_COMMANDS.get(base, alone)
        if handler is not None:
            return handler(self)
        name = self._joined_command()
        if name in COMMANDS or name in self._defined or name in self._variables:
            return self._named_command(name)
        return self._based_command(base, name)

    def _named_command(self, name: str) -> Node | None:
        """A call of an extension command, of a no-op function the file defines, or a variable."""
        if name in COMMANDS:
            return self._extension(name)
        if name in self._functions:
            return self._call(name)
        if name in self._openings:
            return self._gone_on_with(name)
        if name in self._defined:
            return self._skip_call(name)
        self._take_command()
        return self._variables[name]

    def _based_command(self, base: str, name: str) -> Node | None:
        """A command known by its first word: a voice number, a direction, a grace, a mark."""
        if base in VOICE_NUMBERS:
            return VoiceNumberNode(self._take().span, VOICE_NUMBERS[base])
        if base in DIRECTIONS:
            return self._direction(base)
        if base in GRACES:
            return self._grace(base in SLASHED_GRACES, base in SLURRED_GRACES)
        if name in FUNCTIONS:
            return self._undo() if name == "undo" else self._function(name)
        if base == "ottava":
            return self._ottava()
        if base == "mark" or base in DYNAMICS:
            return self._standalone_mark()
        if name in _TEXT_MARKS or name in _SIGN_MARKS:
            return self._text_mark_command(name)
        return self._other_command(name)

    def _function(self, name: str) -> Node | None:
        """A music function not followed: its music in its place, all else it takes read past."""
        return self._music_given(name, self._take().start, FUNCTIONS[name])

    def _music_given(self, name: str, start: int, asked: Sequence[Argument]) -> Node | None:
        """The music among what a function takes, its name just taken; the rest is read past."""
        noted = name in SILENT_FUNCTIONS
        kept: list[Node] = []
        for kind in asked:
            if self._skip_function_argument(kind):
                continue
            if not noted:
                self._kept(name, start)
                noted = True
            music = self._argument_music()
            if music is not None and kind is not Argument.UNSUNG:
                kept.append(music)
        if not noted:
            self._kept(name, start)
        if len(kept) > 1:
            return SequentialNode(self._end(start), tuple(kept))
        return kept[0] if kept else None

    def _argument_music(self) -> Node | None:
        """The music a function is given, or None where what is around it closes first."""
        token = self._peek()
        return None if token is None or token.kind in _CLOSERS else self._music()

    def _undo(self) -> Node | None:
        r"""``\undo \omit TupletNumber``: the setting after it, turned round."""
        music = self._function("undo")
        if isinstance(music, HiddenRestsNode | HiddenNotesNode):
            return replace(music, hidden=not music.hidden)
        if isinstance(music, TupletStyleNode):
            number, bracket = (None if s is None else not s for s in (music.number, music.bracket))
            return replace(music, number=number, bracket=bracket)
        return music

    def _extension(self, name: str) -> ExtensionNode:
        r"""A call of one of Euterpes' silent commands, ``\euterpes-bars "22 44"`` (ADR 12).

        Its plain-string arguments are read; LilyPond runs it as a no-op, if the block that
        defines it is in the file. Without the block LilyPond could not run the file at all, so
        that is a warning, as a bar check that fails is.
        """
        token = self._peek()
        assert token is not None
        start = token.start
        self._take_command()
        arguments = []
        while self._at(TokenKind.STRING):
            arguments.append(unquoted(self._take().text))
        span = self._end(start)
        if name not in self._defined:
            message = N_(
                "LilyPond could not run this file: the block that defines {name} is missing"
            )
            self._report(Severity.WARNING, message, span, name=f"\\{name}")
        return ExtensionNode(span, name, tuple(arguments))

    def _skip_call(self, name: str) -> Node | None:
        """A call of a function the file defines for itself in Scheme (ADR 10): kept, not run.

        Its definition says what each thing it takes must be: all of it is read past but its
        music, which stays in its place. Of one that does not say so, the plain strings.
        """
        token = self._peek()
        assert token is not None
        start = token.start
        self._take_command()
        if name in self._asked:
            return self._music_given(name, start, self._asked[name])
        while self._at(TokenKind.STRING):
            self._take()  # the call's plain-string arguments; music reads on
        self._kept(name, start)
        return None

    def _joined_command(self) -> str:
        r"""The name of the command ahead, its hyphenated parts joined: ``euterpes-note``."""
        token = self._peek()
        assert token is not None
        parts = self._tokens[self._index + 1 : self._index + self._name_length()]
        return _name(token.text[1:] + "".join(part.text for part in parts))

    def _take_command(self) -> None:
        r"""Take the command ahead and its hyphenated parts (see :meth:`_joined_command`)."""
        self._index += self._name_length()

    def _direction(self, base: str) -> Node:
        r"""``\stemUp``, ``\slurDown`` and their like."""
        node, way = DIRECTIONS[base]
        if node is StemNode:
            once = self._after_once()
            return StemNode(self._take().span, way, once)
        return node(self._take().span, way)

    def _after_once(self) -> bool:
        r"""Whether the command about to be taken was written after ``\once``."""
        return self._index > 0 and self._tokens[self._index - 1].text in ONCE

    def _other_command(self, name: str) -> Node | None:
        token = self._peek()
        assert token is not None
        start = token.start
        once = self._after_once()
        self._take_command()
        switch = _SWITCHES.get(name)
        if switch is not None:
            node, on = switch
            return node(self._end(start), on)
        breaks = _AUTO_BREAKS.fullmatch(name)
        if breaks is not None:
            of, state = breaks.groups()
            return AutoBreaksNode(self._end(start), state == "On", of != "Page", of != "Line")
        if name in ("numericTimeSignature", "defaultTimeSignature"):
            return self._time_style_command(name, start)
        if name in _HAIRPIN_STYLES:
            return self._hairpin_style(name, start, once)
        if name in arpeggios.SHAPES:
            return ArpeggioNode(self._end(start), arpeggios.SHAPES[name], once=once)
        if name == "breathe" or self._is_breath(name):  # music of its own: << ... >> \breathe
            return MarkNode(self._end(start), articulations=("breathe",))
        return self._kept_command(name, start, once)

    def _hairpin_style(self, name: str, start: int, once: bool) -> HairpinStyleNode:
        r"""``\setTextCresc`` and its like, which older versions follow for one hairpin only."""
        sign, words = _HAIRPIN_STYLES[name]
        once = once or self._version_number < _HAIRPINS_STAY_SET
        return HairpinStyleNode(self._end(start), sign, bool(words), words, once=once)

    def _kept_command(self, name: str, start: int, once: bool) -> Node | None:
        """A command about how the page is laid out, or one that is only kept."""
        if name in LAYOUT_ONLY:
            if name in NOT_FOLLOWED:
                self._kept(name, start)
            return None
        if name in ("override", "revert", *_TUPLET_SIDES):
            return self._grob_setting(name, start, once)
        argument = self._index
        if self._skip_arguments(name):
            return self._skipped(name, argument, start, once)
        elif name == "\\":
            self._report(
                Severity.ERROR, N_("\\\\ separates voices only inside << >>"), self._end(start)
            )
        else:
            self._unknown = True
            message = N_("Unknown command \\{name}, read as taking no arguments")
            self._report(Severity.INFO, message, self._end(start), name=name)
            if name in NUMBER_TAKERS:
                self._skip_numbers()
        return None

    def _is_breath(self, name: str) -> bool:
        r"""Whether a name the file gave stands for ``\breathe`` alone."""
        kept = self._mark_variables.get(name)
        return kept is not None and kept.marks() == MarkCollector(["breathe"]).marks()

    def _time_style_command(self, name: str, start: int) -> TimeStyleNode | None:
        r"""``\numericTimeSignature`` and ``\defaultTimeSignature``: this staff's 4/4 and 2/2.

        Outside any score, ``\numericTimeSignature`` asks it of every score there is.
        """
        if name == "defaultTimeSignature":
            return TimeStyleNode(self._end(start), False)
        if self._in_score is None:
            for reading in self._readings():
                reading.numeric_time = True
            return None
        self._in_score = True
        return TimeStyleNode(self._end(start), True)

    def _grob_setting(self, name: str, start: int, once: bool) -> Node | None:
        r"""``\override``, ``\revert``, and ``\tupletUp`` with its like, which are overrides."""
        if name in _TUPLET_SIDES:
            return TupletStyleNode(self._end(start), side=_TUPLET_SIDES[name], once=once)
        return self._override(name, start, once)

    def _skipped(self, name: str, argument: int, start: int, once: bool) -> Node | None:
        r"""A command whose arguments were passed over: kept, but for omitting a tuplet's part."""
        written = "".join(token.text for token in self._tokens[argument : self._index]).strip()
        rests = _RESTS.fullmatch(written)
        if name in ("hide", "omit") and rests is not None:
            return HiddenRestsNode(self._end(start), True, once, whole_bars=bool(rests[1]))
        part = _TUPLET_PARTS.get(written.rsplit(".", 1)[-1])
        if name != "omit" or part is None:
            self._kept(name, start)
            return None
        return TupletStyleNode(self._end(start), once=once, **{part: False})

    def _override(self, name: str, start: int, once: bool) -> Node | None:
        r"""``\override`` or ``\revert``: only what shows tuplets and spanner words is read."""
        argument = self._index
        self._skip_path_and_value(assigns=name == "override", command=name)
        written = "".join(token.text for token in self._tokens[argument : self._index])
        node = self._tuplet_override(written, start, once)
        if node is None:
            node = self._override_of(name, written, start, once)
        if node is None:
            self._kept(name, start)
        return node

    def _tuplet_override(self, written: str, start: int, once: bool) -> Node | None:
        """What an override says of the tuplet number and bracket: their side, their showing."""
        shown = not written.endswith("##f")
        if "TupletNumber.direction" in written or "TupletBracket.direction" in written:
            up, down = written.endswith(("#UP", "#1")), written.endswith(("#DOWN", "#-1"))
            return TupletStyleNode(self._end(start), side=int(up) - int(down), once=once)
        if "TupletNumber.stencil" in written:
            return TupletStyleNode(self._end(start), number=shown, once=once)
        if "TupletBracket.stencil" in written:
            return TupletStyleNode(self._end(start), bracket=shown, once=once)
        old = _OLD_TUPLET_HIDING.search(written)
        if old is None:
            return None
        part = "number" if old[2] == "number" or old[1] == "Number" else "bracket"
        hides = old[2] == "transparent"
        return TupletStyleNode(self._end(start), once=once, **{part: (old[3] == "f") == hides})

    def _override_of(self, name: str, written: str, start: int, once: bool) -> Node | None:
        """What an override says of spanner words, system places, heads, offsets and the clock."""
        rests = _RESTS_SHOWN.fullmatch(written)
        if rests is not None and (name == "revert") == (rests[2] is None):
            hides = rests[2] in ("transparent=##t", "stencil=##f")
            return HiddenRestsNode(self._end(start), hides, once, whole_bars=bool(rests[1]))
        spanner = _SPANNER_TEXT.search(written) if name == "override" else None
        if spanner is not None:
            words = _words_of(self._value_since(start))
            return SpannerTextNode(self._end(start), words, ends=spanner[1] == "right")
        if name == "override" and "line-break-system-details" in written:
            found = system_details(written)
            if found is not None:
                return SystemPlaceNode(self._end(start), *found)
        if written.removeprefix("Voice.").startswith("NoteHead.style"):
            harmonic = name == "override" and written.endswith("#'harmonic")
            return HeadStyleNode(self._end(start), "harmonic" if harmonic else "", once=once)
        font = _TEXT_FONT.fullmatch(written)
        if font is not None:
            return TextFontNode(self._end(start), bool(font[2]), bool(font[1]))
        dashes = _HAIRPIN_LINE.fullmatch(written.removeprefix("Voice.").removeprefix("Staff."))
        if dashes is not None:
            line = not (dashes[2] or "").startswith("-") and dashes[4] != "none"
            return HairpinStyleNode(self._end(start), line=line, once=once)
        path = written.removeprefix("Voice.").removeprefix("Staff.")
        if path.startswith("TimeSignature.style"):
            return TimeStyleNode(self._end(start), "numbered" in written)
        return self._placing(name, written, start, once)

    def _placing(self, name: str, written: str, start: int, once: bool) -> Node | None:
        """What an override says of where marks stand: how far they are moved, or the place."""
        look = _MARK_LOOK.fullmatch(written)
        if look is not None and (name == "override") == (look[2] is not None):
            return MarkLookNode(self._end(start), look[1], look[2] or "", once)
        moved = _EXTRA_OFFSET.fullmatch(written)
        if moved is not None and moved[1] in _MOVABLE:
            across, rise = (float(moved[2]), float(moved[3])) if moved[2] else (0.0, 0.0)
            return OffsetNode(self._end(start), moved[1], across, 0.0 - rise, once)
        place = _PLACE.fullmatch(written)
        if place is not None:
            property_name = f"{place[1]}.{place[2]}"
            numbers = tuple(float(number) for number in _NUMBERS.findall(place[3] or ""))
            if len(numbers) == (_PLACED.get(property_name) if name == "override" else 0):
                return PlaceNode(self._end(start), property_name, numbers, once)
        return None

    def _skip_numbers(self) -> None:
        """Skip the numbers after a command: ``0.63``, ``1,2``, ``4.``, ``1 0``."""
        while self._at(TokenKind.NUMBER) or (
            self._at(TokenKind.PUNCTUATION) and self._peek().text in ",./"  # type: ignore[union-attr]
        ):
            self._take()

    def _set(
        self,
    ) -> (
        ArpeggioNode
        | AutoBeamNode
        | BarNumberNode
        | HairpinStyleNode
        | ShortInstrumentNameNode
        | BeamCountNode
        | BeatsNode
        | FingerSideNode
        | ForceClefNode
        | DoubleSlursNode
        | LongRestsNode
        | MarkCountNode
        | MeasureLengthNode
        | OttavaWordsNode
        | PartialNode
        | RepeatCommandsNode
        | TupletSpanNode
        | TimeNode
        | None
    ):
        once = self._after_once()
        start = self._take().start
        argument = self._index
        self._skip_path_and_value(assigns=True, command="set")
        value = self._index
        if self._tokens[value - 1].text == "\\beamExceptions":
            self._skip_block()  # beams written out as notes, which are no music of the score
        written = "".join(token.text for token in self._tokens[argument:value])
        written += " ".join(token.text for token in self._tokens[value : self._index])
        path = written.removeprefix("Staff.").removeprefix("Voice.")
        if path.startswith("forceClef") or arpeggios.JOINING.match(written):
            return self._switch_setting(start, written)
        hairpin = _HAIRPIN_SETTING.fullmatch(path)
        if hairpin is not None:
            return self._hairpin_setting(hairpin, start, once)
        if path.startswith("fingeringOrientations="):
            sides = written.partition("=")[2]
            plain = "up" not in sides and "down" not in sides
            side = ("left" if "left" in sides else "right") if plain else _one_way(sides)
            return FingerSideNode(self._end(start), side, once)
        said, bar = self._bar_setting(start, written)
        if said:
            return bar
        short = SHORT_INSTRUMENT_NAME.fullmatch(written.removeprefix("Staff."))
        words = OTTAVATION.fullmatch(written.removeprefix("Staff."))
        if words:
            return OttavaWordsNode(self._end(start), unquoted(words.group(1)))
        if short:
            return ShortInstrumentNameNode(self._end(start), unquoted(f'"{short.group(1)}"'))
        other = self._sign_setting(start, written) or self._beam_setting(start, written)
        if other is None:
            self._kept("set", start)
        return other

    def _bar_setting(
        self, start: int, written: str
    ) -> tuple[bool, PartialNode | MeasureLengthNode | None]:
        r"""What a ``\set`` says of the bar: how far into it the music is, or how long bars are.

        Whether it says either, and the node, which is None for a position of nothing.
        """
        placed = MEASURE_POSITION.fullmatch(written)
        if placed is not None:
            sign, numerator, denominator = placed.groups()
            length = Fraction(int(numerator), int(denominator or 1))
            if length == 0 and sign == "-":  # a position of nothing: the bar starts here
                return True, None
            return True, PartialNode(self._end(start), length, elapsed=sign != "-")
        long = MEASURE_LENGTH.fullmatch(written)
        if long is not None:
            numbers = [int(number) for number in long.groups() if number]
            return True, MeasureLengthNode(self._end(start), Fraction(*numbers))
        return False, None

    def _switch_setting(self, start: int, written: str) -> ArpeggioNode | ForceClefNode:
        r"""What is on or off from here: a clef at every line, the arpeggios of a brace joined."""
        on = "##t" in written
        if "connectArpeggios" in written:
            return ArpeggioNode(self._end(start), joined=on)
        return ForceClefNode(self._end(start), on)

    def _sign_setting(
        self, start: int, written: str
    ) -> (
        BarNumberNode
        | DoubleSlursNode
        | LongRestsNode
        | MarkCountNode
        | RepeatCommandsNode
        | TimeNode
        | None
    ):
        r"""What a ``\set`` says of slurs, repeat signs, bar numbers or the time signature's."""
        repeats = _REPEAT_COMMANDS.fullmatch(written)
        if repeats is not None:
            told = repeats[1]
            voltas = _VOLTA_COMMAND.findall(told)
            opened = [label for label, closed in voltas if not closed]
            return RepeatCommandsNode(
                self._end(start),
                ends="end-repeat" in told,
                begins="start-repeat" in told,
                volta_ends=len(opened) < len(voltas),
                volta=opened[-1] if opened else None,
            )
        if written.removeprefix("Staff.").removeprefix("Voice.").startswith("doubleSlurs"):
            return DoubleSlursNode(self._end(start), "##t" in written)
        number = _BAR_NUMBER.fullmatch(written)
        if number is not None:
            return BarNumberNode(self._end(start), int(number[1]))
        joins = _SKIP_BARS.fullmatch(written)
        if joins is not None:
            return LongRestsNode(self._end(start), joins[1] == "t")
        formatter = _MARK_FORMATTER.search(written)
        if formatter is not None and is_formatter(formatter[1]):
            return MarkCountNode(self._end(start), formatter=formatter[1])
        next_mark = _MARK_NUMBER.fullmatch(written)
        if next_mark is not None:
            return MarkCountNode(self._end(start), number=int(next_mark[1]))
        shown = SHOWN_TIME.fullmatch(written)
        if shown is None:
            return None
        over, under = (int(number) for number in shown.groups() if number)
        return TimeNode(self._end(start), TimeSignature(over, under), only_shown=True)

    def _beam_setting(
        self, start: int, written: str
    ) -> AutoBeamNode | BeamCountNode | BeatsNode | TupletSpanNode | None:
        r"""What a ``\set`` says of beams (whether, how many, at which beats) or of tuplets."""
        span = TUPLET_SPAN.fullmatch(written)
        if span:
            return TupletSpanNode(self._end(start), Fraction(int(span[1]), int(span[2])))
        beaming = AUTO_BEAMING.fullmatch(written)
        if beaming:
            return AutoBeamNode(self._end(start), beaming[1] == "t")
        beams = BEAM_COUNT.fullmatch(written)
        if beams:
            return BeamCountNode(self._end(start), beams[1] == "Right", int(beams[2]))
        beats = beats_of(written)
        return BeatsNode(self._end(start), beats[1], beats[0]) if beats else None

    def _value_since(self, start: int) -> str:
        r"""What the setting that begins at ``start`` gives its property, words apart as written."""
        first = self._index
        while first and self._tokens[first - 1].start >= start:
            first -= 1
        text, end = "", start
        for token in self._tokens[first : self._index]:
            text += " " * (token.start > end) + token.text
            end = token.end
        return text.partition("=")[2]

    def _hairpin_setting(self, found: re.Match[str], start: int, once: bool) -> HairpinStyleNode:
        r"""``\set crescendoText`` or ``crescendoSpanner``, and those of the decrescendo."""
        sign, value = "dim" if found[1] else "cresc", found[3]
        once = once or self._version_number < _HAIRPINS_STAY_SET
        if found[2] == "Spanner":
            drawn = value.lstrip("#'") in ("text", "dashed-line", "line")
            return HairpinStyleNode(self._end(start), sign, as_text=drawn, once=once)
        words = _words_of(self._value_since(start))
        return HairpinStyleNode(self._end(start), sign, words=words, once=once)

    def _standalone_mark(self) -> MarkNode | None:
        r"""Read ``\mark``: a fermata over the last note's end, words or a sign, or a count.

        A dynamic here, parted from its note by an override, goes to the note before it.
        """
        token = self._peek()
        if token is not None and token.text[1:] in DYNAMICS:
            return MarkNode(self._take().span, dynamic=token.text[1:])
        start = self._take().start
        if self._at_command("markup"):
            self._take()
            glyph = self._markup_command_string("musicglyph")
            if glyph in ("scripts.ufermata", "scripts.dfermata"):
                self._skip_markup()
                return MarkNode(self._end(start), articulations=("fermata",))
            return self._mark_of(self._mark_words(self._read_markup()), start)
        if self._at_command("default"):
            self._take()
            return MarkNode(self._end(start), number=0)
        number = self._accept(TokenKind.NUMBER) or self._accept(TokenKind.SCHEME)
        if number is not None and number.text.strip("# ").isdigit():
            return MarkNode(self._end(start), number=int(number.text.strip("# ")))
        if number is not None:
            self._kept("mark", start)
            return None
        return self._mark_of(self._plain_mark(), start)

    def _mark_of(self, text: TextMark | None, start: int) -> MarkNode | None:
        r"""A ``\mark`` of these words; None, and noted as kept, where none were read."""
        if text is None:
            self._kept("mark", start)
            return None
        return MarkNode(self._end(start), texts=(text,))

    @staticmethod
    def _mark_words(read: MarkupRead) -> TextMark | None:
        """The words of a markup, or the one sign it is, such as a segno; None for neither."""
        if not read.text.text and len(read.marks) != 1:
            return None
        return replace(text_mark(read.text.text, read.text), marks=read.marks)

    def _plain_mark(self) -> TextMark | None:
        r"""The words of a ``\mark`` without ``\markup``: a string, or what a name stands for."""
        token = self._accept(TokenKind.STRING) or self._accept(TokenKind.WORD)
        if token is not None and token.text not in self._markup_variables:
            return TextMark(unquoted(token.text))
        named = token or self._accept(TokenKind.COMMAND)
        if named is None:
            self._skip_argument()
            return None
        name = named.text.removeprefix("\\")
        if name in self._markup_variables:
            return self._mark_words(self._markup_variables[name])
        return TextMark(self._strings[name]) if name in self._strings else None

    def _text_mark_command(self, name: str) -> MarkNode | None:
        r"""``\textMark "Trio"``, ``\sectionLabel "Coda"``, ``\segnoMark \default`` or the like."""
        start = self._take().start
        if name in _SIGN_MARKS:
            self._skip_argument()
            sign, step = _SIGN_MARKS[name]
            return MarkNode(self._end(start), texts=(TextMark("", marks=(sign,), size=step),))
        align, ends, step = _TEXT_MARKS[name]
        if self._at_command("markup"):
            self._take()
            text = self._mark_words(self._read_markup())
        else:
            text = self._plain_mark()
        if text is None:
            self._kept(name, start)
            return None
        text = replace(text, size=text.size + step)
        return MarkNode(self._end(start), texts=(text,), align=align, ends=ends)

    def _skip_arguments(self, name: str) -> bool:
        """Skip what a command that is only kept takes. False for a command not known."""
        if name in KEPT_BLOCKS:
            self._skip_block()
        elif name == "lyricsto":
            self._accept(TokenKind.STRING) or self._accept(TokenKind.WORD)
            self._skip_block()
        elif name in PATH_COMMANDS:
            self._skip_path_and_value(assigns=name in ("override", "set"), command=name)
        elif name in ONE_ARGUMENT:
            self._skip_argument()
        elif name == "accidentalStyle":
            self._accidental_style()
        elif name == "markup":
            self._skip_markup()
        else:
            return False
        return True

    def _accidental_style(self) -> None:
        r"""``\accidentalStyle Score.piano``: keep a style with reminders.

        The others, such as ``forget`` around a single note, change nothing here.
        """
        start = self._index
        quoted = self._accept(TokenKind.STRING)  # \accidentalStyle "modern-cautionary"
        if quoted is None:
            self._skip_path()
        written = "".join(token.text for token in self._tokens[start : self._index])
        style = unquoted(written).split(".")[-1]
        if style in REMINDER_STYLES:
            for reading in self._readings():
                reading.accidental_style = style

    def _file_accidental_style(self) -> None:
        r"""``\accidentalStyle`` outside every score: for each of them."""
        self._take()
        self._accidental_style()

    def _old_ottava(self, token: Token) -> OttavaNode | None:
        r"""The octave sign ``token``, just taken, asks for: ``#(set-octavation 1)``, or None."""
        octaves = SET_OCTAVATION.fullmatch(token.text)
        return OttavaNode(self._end(token.start), int(octaves[1])) if octaves else None

    def _ottava(self) -> Node:
        r"""``\ottava #1``: how many octaves lower the notes after it are printed."""
        start = self._take().start
        shift = 0
        below = self._accept(TokenKind.DIRECTION, "-")  # \ottava -1
        token = self._accept(TokenKind.SCHEME) or self._accept(TokenKind.NUMBER)
        if token is not None:
            number = token.text.lstrip("# \t\r\n")
            shift = int(number) if number.lstrip("-").isdigit() else 0
            shift = -shift if below else shift
        return OttavaNode(self._end(start), max(-2, min(shift, 2)))

    def _relative(self) -> Node:
        start = self._take().start
        pitch = self._pitch()
        body = self._body()
        return ModeNode(self._end(start), PitchMode.RELATIVE, pitch, body)

    def _fixed(self) -> Node:
        start = self._take().start
        pitch = self._pitch()
        if pitch is None:
            self._report(Severity.ERROR, N_("\\fixed needs a pitch"), self._end(start))
        return ModeNode(self._end(start), PitchMode.FIXED, pitch, self._body())

    def _absolute(self) -> Node:
        start = self._take().start
        return ModeNode(self._end(start), PitchMode.ABSOLUTE, None, self._body())

    def _transpose(self) -> Node | None:
        start = self._take().start
        origin, target = self._pitch(), self._pitch()
        body = self._body()
        if origin is None or target is None:
            self._report(Severity.ERROR, N_("\\transpose needs two pitches"), self._end(start))
            return body
        return TransposeNode(self._end(start), origin, target, body)

    def _body(self) -> Node | None:
        """The music a command applies to, or None at the end of the file."""
        return self._music() if self._peek() is not None else None

    def _partcombine(self) -> Node | None:
        r"""``\partCombine one two``: drawn as the two parts in two voices of one staff.

        LilyPond also merges the notes the parts share and sets ``a2`` and ``Solo`` words;
        that is not done here, which is said.
        """
        command = self._take()
        self._accept(TokenKind.SCHEME)  # how far apart the parts may be on one stem
        first = self._body()
        second = self._body() if first is not None else None
        self._kept(command.text, command.start)
        parts = tuple((part,) for part in (first, second) if part is not None)
        return SimultaneousNode(self._end(command.start), parts) if parts else None

    def _parallel_music_here(self) -> Node | None:
        r"""``\parallelMusic`` written inside music: it defines the variables, and is no music."""
        self._parallel_music()
        return None

    def _compress_rests(self) -> CompressedNode:
        start = self._take().start
        body = self._body()
        return CompressedNode(self._end(start), body)

    def _unfold_repeats(self) -> UnfoldNode:
        r"""``\unfoldRepeats music``: the repeats in it, or those of some kinds, written out."""
        start = self._take().start
        token = self._peek()
        kinds = REPEATS
        if token is not None and (token.kind is TokenKind.SCHEME or token.text in REPEATS):
            kinds = REPEATS & self._names_given() or REPEATS
        body = self._body()
        return UnfoldNode(self._end(start), body, kinds)

    def _tag(self) -> TagNode:
        r"""``\tag #'print music``."""
        start = self._take().start
        names = self._names_given()
        body = self._body()
        return TagNode(self._end(start), body, names)

    def _tag_group(self) -> None:
        r"""``\tagGroup #'(print screen)``: tags of which one is kept at a time."""
        self._take()
        self._tag_groups.append(self._names_given())

    def _with_tags(self) -> ChosenNode:
        r"""``\keepWithTag #'print music`` or ``\removeWithTag``: the music without the rest."""
        token = self._take()
        names = self._names_given()
        choice = TagChoice(token.text == "\\keepWithTag", names, tuple(self._tag_groups))
        body = self._body()
        chosen = None if body is None else changed(body, choice)
        return ChosenNode(self._end(token.start), chosen)

    def _add_to_tag(self) -> ChosenNode:
        r"""``\pushToTag #'print { ... } music`` or ``\appendToTag``: more in what has the tag.

        A sign alone goes on the note that has the tag: ``\pushToTag #'accents -> ...``.
        """
        token = self._take()
        names = self._names_given()
        sign = self._sign_alone()
        more, body = sign or self._body(), self._body()
        if more is not None and body is not None:
            last = token.text == "\\appendToTag"
            body = changed(body, TagAddition(names, more, last, sign is not None))
        return ChosenNode(self._end(token.start), body)

    def _sign_alone(self) -> MarkNode | None:
        """The articulations written with their side where music is asked for, or None."""
        token = self._peek()
        if token is None or token.kind is not TokenKind.DIRECTION:
            return None
        collected = MarkCollector()
        self._mark(collected)
        return MarkNode(self._end(token.start), articulations=tuple(collected.articulations))

    def _context(self) -> Node | None:
        command = self._take()
        start = command.start
        kind = self._accept(TokenKind.WORD)
        if kind is None:
            self._report(Severity.ERROR, N_("A context type is missing"), self._end(start))
            return None
        options = self._context_options()
        if kind.text in MUSIC_CONTEXTS:
            body = self._body()
            return ContextNode(
                self._end(start),
                kind.text,
                options.name,
                body,
                options.removal,
                options.instrument,
                options.sound,
                options.short_instrument,
                options.instrument_size,
                options.hidden,
                around=command.text == "\\context" and not options.name,
                arpeggios=options.arpeggios,
            )
        if kind.text == "Lyrics":
            return self._lyrics_context(start)
        self._skip_foreign_body()
        self._kept(kind.text, start)
        return None

    def _octave_check(self) -> Node | None:
        start = self._take().start
        pitch = self._pitch()
        if pitch is None:
            self._report(Severity.ERROR, N_("\\octaveCheck needs a pitch"), self._end(start))
            return None
        return OctaveCheckNode(self._end(start), pitch)

    def _change(self) -> Node | None:
        start = self._take().start
        kind = self._accept(TokenKind.WORD)
        name = self._context_name() if kind is not None else ""
        if kind is None or not name:
            message = N_("\\change needs a staff and its name")
            self._report(Severity.ERROR, message, self._end(start))
            return None
        return ChangeNode(self._end(start), kind.text, name)

    def _skip_foreign_body(self) -> None:
        """Skip what a lyrics, chord-name or other context holds: a command and its block."""
        if self._at(TokenKind.COMMAND):
            if self._take().text[1:] in self._variables:
                return  # the variable is all the context holds
            if not self._accept(TokenKind.STRING):
                self._accept(TokenKind.WORD)
        self._skip_block()

    def _context_name(self) -> str:
        r"""The optional ``= "name"`` and ``\with { }`` after a context type, in either order."""
        return self._context_options().name

    def _context_options(self) -> _ContextOptions:
        r"""The context's name, and what its ``\with`` asks of it."""
        name = removal = instrument = sound = short_instrument = ""
        size = 0.0
        joined = False
        hidden: frozenset[str] = frozenset()
        for _ in range(2):
            if self._accept(TokenKind.PUNCTUATION, "="):
                token = self._accept(TokenKind.STRING) or self._accept(TokenKind.WORD)
                name = unquoted(token.text) if token else ""
            elif self._at_command("with"):
                self._take()
                if self._block_ahead():  # \with \small, the name of a \with { ... }
                    self._written_out()
                    self._take()
                self._open_names()
                start = self._index
                self._skip_block()
                words = "".join(t.text for t in self._tokens[start : self._index])
                removal = _removal(words) or removal
                hidden |= _hidden_signs(words)
                joined = joined or arpeggios.joins(words)
                found = INSTRUMENT_NAME.search(words)
                instrument = unquoted(f'"{found.group(1)}"') if found else instrument
                marked = self._name_markup("instrumentName", start)
                if marked is not None:
                    instrument, size = marked.text, marked.size
                short = SHORT_INSTRUMENT_NAME.search(words)
                short_instrument = unquoted(f'"{short.group(1)}"') if short else short_instrument
                short_marked = self._name_markup("shortInstrumentName", start)
                if short_marked is not None:
                    short_instrument = short_marked.text
                played = MIDI_INSTRUMENT.search(words)
                sound = played.group(1) if played else sound
                grouped = spacing(words, "staff-staff-spacing").get("basic-distance")
                if grouped:
                    for reading in self._readings():
                        reading.staff_spacing = grouped
        return _ContextOptions(
            name, removal, instrument, sound, short_instrument, size, hidden, joined
        )

    def _name_markup(self, setting: str, start: int) -> MarkupText | None:
        r"""A name written as a markup: ``instrumentName = \markup ...``, words and size.

        Looked for in the ``\with`` just read from ``start``; None when not written so, or
        when the markup has no words.
        """
        end = self._index
        for at in range(start, end - 2):
            name, equals, markup = self._tokens[at : at + 3]
            if name.text == setting and equals.text == "=" and markup.text == "\\markup":
                self._index = at + 3
                try:
                    found = self._markup_words()
                finally:
                    self._index = end
                return found if found is not None and found.text else None
        return None

    def _repeat(self) -> Node | None:
        start = self._take().start
        kind = self._accept(TokenKind.WORD) or self._accept(TokenKind.STRING)
        given = self._accept(TokenKind.NUMBER) or self._accept(TokenKind.SCHEME)
        count = re.search(r"\d+", given.text) if given else None
        self._repeating += 1
        body = self._body()
        self._repeating -= 1
        alternatives: tuple[Node, ...] = ()
        passes: tuple[frozenset[int], ...] = ()
        if self._at_command("alternative"):
            self._take()
            alternatives, passes = self._endings()
        written = kind.text.strip('"') if kind else "volta"
        if written == "percent":
            self._report(Severity.INFO, N_("This repeat is shown written out"), self._end(start))
        times = max(int(count[0]), 1) if count else 2
        return RepeatNode(self._end(start), written, times, body, alternatives, passes)

    def _endings(self) -> tuple[tuple[Node, ...], tuple[frozenset[int], ...]]:
        r"""The endings in the braces after ``\alternative``, and the passes said to take each."""
        if not self._accept(TokenKind.OPEN_BRACE):
            return (), ()
        self._depth += 1
        read = self._items_until(TokenKind.CLOSE_BRACE)
        self._depth -= 1
        self._accept(TokenKind.CLOSE_BRACE)
        said = [item for item in read if isinstance(item, PassNode) and item.passes]
        passes = tuple(item.passes or frozenset() for item in said) if said == read else ()
        endings = [item.body if isinstance(item, PassNode) else item for item in read]
        return tuple(ending for ending in endings if ending is not None), passes

    def _alternative(self) -> Node | None:
        start = self._take().start
        if self._repeating:  # inside the braces of its repeat, as LilyPond 2.24 allows
            endings, passes = self._endings()
            return AlternativeNode(self._end(start), endings, passes)
        self._skip_block()
        self._report(Severity.ERROR, N_("\\alternative must follow a \\repeat"), self._end(start))
        return None

    def _volta(self) -> PassNode:
        r"""``\volta 1,2 music``, or ``\unfolded music``: the passes it is for."""
        token = self._take()
        if token.text == "\\unfolded":
            body = self._body()
            return PassNode(self._end(token.start), body, None)
        first = self._index
        if not self._accept(TokenKind.SCHEME):
            self._skip_numbers()
        written = " ".join(each.text for each in self._tokens[first : self._index])
        passes = frozenset(int(number) for number in re.findall(r"\d+", written))
        body = self._body()
        return PassNode(self._end(token.start), body, passes)

    def _tuplet(self) -> Node | None:
        start = self._take().start
        fraction = self._fraction()
        span = self._duration() if self._at(TokenKind.NUMBER) else None
        body = self._body()
        if fraction is None or 0 in fraction:
            self._report(
                Severity.ERROR, N_("A tuplet needs a fraction such as 3/2"), self._end(start)
            )
            return body
        length = span[0].length if span is not None else None
        return TupletNode(self._end(start), fraction[0], fraction[1], body, each=length)

    def _tuplet_span(self) -> TupletSpanNode:
        r"""``\tupletSpan 4`` or ``\tupletSpan \default``."""
        start = self._take().start
        if not self._at(TokenKind.NUMBER):
            self._skip_argument()
            return TupletSpanNode(self._end(start), None)
        written = self._duration()
        return TupletSpanNode(self._end(start), written[0].length if written else None)

    def _times(self) -> Node | None:
        start = self._take().start
        fraction = self._fraction()
        body = self._body()
        if fraction is None or 0 in fraction:
            self._report(
                Severity.ERROR, N_("\\times needs a fraction such as 2/3"), self._end(start)
            )
            return body
        return TupletNode(self._end(start), fraction[1], fraction[0], body)

    def _scale_durations(self) -> Node | None:
        r"""``\scaleDurations #'(4 . 5)`` or ``4/5``: a tuplet that is not marked as one."""
        start = self._take().start
        token = self._accept(TokenKind.SCHEME)
        if token is None:
            fraction = self._fraction()
        else:
            pair = SCHEME_PAIR.search(token.text)
            fraction = (int(pair[1]), int(pair[2])) if pair else None
        body = self._body()
        if fraction is None or 0 in fraction:
            self._report(
                Severity.ERROR,
                N_("\\scaleDurations needs a fraction such as 2/3"),
                self._end(start),
            )
            return body
        return TupletNode(self._end(start), fraction[1], fraction[0], body, hidden=True)

    def _grace(self, slashed: bool = False, slurred: bool = False) -> Node | None:
        start = self._take().start
        body = self._body()
        if body is None:
            return None
        return GraceNode(self._end(start), body, slashed, slurred)

    def _after_grace(self) -> Node | None:
        start = self._take().start
        if self._at(TokenKind.NUMBER):
            self._fraction()  # how late the grace notes come: only for printing
        self._accept(TokenKind.SCHEME)
        main = self._body()
        grace = self._body()
        items = [item for item in (main, GraceNode(grace.span, grace) if grace else None) if item]
        return SequentialNode(self._end(start), tuple(items))

    def _time(self) -> Node | None:
        start = self._take().start
        scheme = self._accept(TokenKind.SCHEME)  # a beat structure written as Scheme: #'(2 3)
        listed = scheme.text if scheme else ""
        if " . " in listed:
            return self._metre_of_parts(start, listed)
        while self._at(TokenKind.NUMBER) and (following := self._peek(1)) and following.text == ",":
            listed += self._take().text + ","
            self._take()  # a beat structure such as 2,2,3 before 7/8
        if listed.endswith(",") and (last := self._accept(TokenKind.NUMBER)):
            listed += last.text
        fraction = self._fraction()
        if fraction is None or 0 in fraction:
            self._report(
                Severity.ERROR, N_("\\time needs a fraction such as 3/4"), self._end(start)
            )
            return None
        return TimeNode(self._end(start), TimeSignature(*fraction), structure_of(listed))

    def _metre_of_parts(self, start: int, written: str, old: bool = False) -> Node | None:
        """A metre of several parts, as 3+2 over 8: read as their sum, which its bars last."""
        found = metre_of_parts(written, old)
        if found is None:
            message = N_("\\time needs a fraction such as 3/4")
            self._report(Severity.ERROR, message, self._end(start))
            return None
        self._kept("\\time", start)
        return TimeNode(self._end(start), *found)

    def _compound_meter(self) -> Node | None:
        start = self._take().start
        scheme = self._accept(TokenKind.SCHEME)
        return self._metre_of_parts(start, scheme.text if scheme else "", old=True)

    def _transposition(self) -> Node | None:
        start = self._take().start
        pitch = self._pitch()
        if pitch is None:
            self._report(Severity.ERROR, N_("\\transposition needs a pitch"), self._end(start))
            return None
        return TranspositionNode(self._end(start), pitch)

    def _key(self) -> Node | None:
        start = self._take().start
        tonic = self._pitch()
        mode = self._peek()
        if mode is not None and mode.kind is TokenKind.COMMAND and mode.text[1:] in MODES:
            self._take()
            name = mode.text[1:]
        else:
            name = "major"
        if tonic is None:
            self._report(Severity.ERROR, N_("\\key needs a pitch and a mode"), self._end(start))
            return None
        return KeyNode(self._end(start), tonic, name)

    def _clef(self) -> Node | None:
        start = self._take().start
        token = self._accept(TokenKind.STRING) or self._accept(TokenKind.WORD)
        name = token.text.strip('"') if token else ""
        if token is not None and token.kind is TokenKind.WORD:  # treble_8, written bare
            sign = self._attached(TokenKind.DIRECTION, "_") or self._attached(
                TokenKind.DIRECTION, "^"
            )
            if sign is not None:
                octave = self._attached(TokenKind.NUMBER)
                name += sign.text + (octave.text if octave else "")
        if name not in CLEFS:
            self._report(Severity.WARNING, N_("Unknown clef {name}"), self._end(start), name=name)
            return None
        return ClefNode(self._end(start), CLEFS[name])

    def _tempo(self) -> Node:
        start = self._take().start
        text = ""
        bold, italic, size = True, False, 0.0
        if self._at(TokenKind.STRING):
            text = unquoted(self._take().text)
        elif self._at_command("markup"):
            self._take()
            found = self._markup_words()
            if found is not None:
                text, bold, italic = found.text, not found.plain or found.bold, found.italic
                size = found.size
        elif self._at(TokenKind.WORD):
            text = self._take().text  # \tempo Adagio: LilyPond reads a bare word as a string
        elif (token := self._peek()) is not None and token.kind is TokenKind.COMMAND:
            text, bold, italic = self._named_words()
        beat, per_minute, up_to = self._metronome_mark()
        size = size if per_minute is None else 0.0
        return TempoNode(self._end(start), beat, per_minute, text, bold, italic, up_to, size)

    def _named_words(self) -> tuple[str, bool, bool]:
        r"""The words a file gave a name, ``\tempo \pasVite``: whether bold, whether italic."""
        token = self._peek()
        name = token.text[1:] if token is not None else ""
        if name in self._strings:
            self._take()
            return self._strings[name], True, False
        if name in self._markup_variables:
            self._take()
            found = self._markup_variables[name].text
            return found.text, not found.plain or found.bold, found.italic
        return "", True, False

    def _metronome_mark(self) -> tuple[Fraction | None, float | None, float | None]:
        """The ``4 = 120`` of a tempo mark: its beat, its number and the end of a range."""
        timed = self._at(TokenKind.NUMBER) or any(map(self._at_command, LONG_DURATIONS))
        written = self._duration() if timed else None
        if written is None or not self._accept(TokenKind.PUNCTUATION, "="):
            return None, None, None
        number = self._accept(TokenKind.NUMBER)
        # 60 - 72, or 60 ~ 72 before LilyPond 2.18
        ranged = self._accept(TokenKind.DIRECTION, "-") or self._accept(TokenKind.TIE)
        last = self._accept(TokenKind.NUMBER) if ranged else None
        if number is None or int(number.text) == 0:
            return None, None, None
        return written[0].length, float(number.text), float(last.text) if last else None

    def _partial(self) -> Node | None:
        start = self._take().start
        written = self._duration()
        if written is None:
            self._report(Severity.ERROR, N_("\\partial needs a duration"), self._end(start))
            return None
        return PartialNode(self._end(start), written[0].length)

    def _bar(self) -> Node | None:
        start = self._take().start
        token = self._accept(TokenKind.STRING)
        kind = token.text[1:-1] if token else None
        if kind not in BARLINES:
            self._report(
                Severity.INFO, N_("This bar line is shown as a plain one"), self._end(start)
            )
            return BarNode(self._end(start), Barline.NORMAL)
        return BarNode(self._end(start), BARLINES[kind])

    def _skip_command(self) -> Node | None:
        start = self._take().start
        written = self._duration()
        if written is None:
            self._report(Severity.ERROR, N_("\\skip needs a duration"), self._end(start))
            return None
        return RestNode(
            self._end(start), EventKind.SKIP, written[0], written[1], language=self._language
        )


def _merged_marks(first: Marks, second: Marks) -> Marks:
    """The marks of an empty chord and of the note after it, as the one note has them."""
    empty = Marks()
    changes: dict[str, object] = {}
    for field in fields(Marks):
        before, after = getattr(first, field.name), getattr(second, field.name)
        joins = getattr(empty, field.name) == () and isinstance(after, tuple)
        if joins or type(before) is int:  # slur and phrase counts add; a bool is not one
            changes[field.name] = before + after
        else:
            changes[field.name] = after if after != getattr(empty, field.name) else before
    return Marks(**changes)  # type: ignore[arg-type]


_CLOSERS = frozenset(
    {TokenKind.CLOSE_BRACE, TokenKind.CLOSE_SIMULTANEOUS, TokenKind.CLOSE_CHORD}
    | {TokenKind.BAR_CHECK}
)
"""What ends the music around, where a function has none of its own."""

_REST_KINDS = {"r": EventKind.REST, "R": EventKind.MEASURE_REST, "s": EventKind.SKIP}

_MUSIC_BY_KIND: dict[TokenKind, Callable[[_Parser], Node | None]] = {
    TokenKind.OPEN_BRACE: _Parser._sequential,
    TokenKind.OPEN_SIMULTANEOUS: _Parser._simultaneous,
    TokenKind.OPEN_CHORD: _Parser._chord,
    TokenKind.WORD: _Parser._word,
    TokenKind.COMMAND: _Parser._command,
    TokenKind.BAR_CHECK: _Parser._bar_check,
    TokenKind.NUMBER: _Parser._number,
}

_MUSIC_COMMANDS: dict[str, Callable[[_Parser], Node | None]] = {
    "chordmode": _Parser._chord_mode,
    "chords": _Parser._chord_mode,
    "relative": _Parser._relative,
    "fixed": _Parser._fixed,
    "absolute": _Parser._absolute,
    "transpose": _Parser._transpose,
    "new": _Parser._context,
    "context": _Parser._context,
    "repeat": _Parser._repeat,
    "unfoldRepeats": _Parser._unfold_repeats,
    "unfoldrepeats": _Parser._unfold_repeats,  # its name before LilyPond 2.4
    "compressMMRests": _Parser._compress_rests,
    "partcombine": _Parser._partcombine,
    "partcombineUp": _Parser._partcombine,
    "partcombineDown": _Parser._partcombine,
    "partCombine": _Parser._partcombine,
    "partCombineUp": _Parser._partcombine,
    "partCombineDown": _Parser._partcombine,
    "parallelMusic": _Parser._parallel_music_here,
    "simultaneous": _Parser._simultaneous_command,
    "alternative": _Parser._alternative,
    "volta": _Parser._volta,
    "unfolded": _Parser._volta,
    "tag": _Parser._tag,
    "tagGroup": lambda parser: parser._tag_group(),
    "keepWithTag": _Parser._with_tags,
    "removeWithTag": _Parser._with_tags,
    "pushToTag": _Parser._add_to_tag,
    "appendToTag": _Parser._add_to_tag,
    "tuplet": _Parser._tuplet,
    "tupletSpan": _Parser._tuplet_span,
    "times": _Parser._times,
    "scaleDurations": _Parser._scale_durations,
    "afterGrace": _Parser._after_grace,
    "time": _Parser._time,
    "compoundMeter": _Parser._compound_meter,
    "key": _Parser._key,
    "transposition": _Parser._transposition,
    "clef": _Parser._clef,
    "tempo": _Parser._tempo,
    "partial": _Parser._partial,
    "bar": _Parser._bar,
    "section": lambda parser: BarNode(parser._take().span, Barline.DOUBLE),
    "skip": _Parser._skip_command,
    "change": _Parser._change,
    "set": _Parser._set,
    "octaveCheck": _Parser._octave_check,
    "include": lambda parser: parser._include(),
    "language": lambda parser: parser._language_command(),
    "addlyrics": _Parser._addlyrics,
    "lyricmode": _Parser._lyricmode,
    "lyrics": _Parser._lyricmode,
    "lyricsto": _Parser._lyricsto,
}

_FILE_COMMANDS: dict[str, Callable[[_Parser], None]] = {
    "version": _Parser._version,
    "language": _Parser._language_command,
    "include": _Parser._include,
    "parallelMusic": _Parser._parallel_music,
    "header": lambda parser: parser._header(),
    "score": _Parser._score,
    "book": _Parser._book,
    "bookpart": _Parser._book,
    "markup": _Parser._kept_markup,
    "layout": _Parser._silent_block,
    "midi": _Parser._silent_block,
    "paper": _Parser._silent_block,
    "accidentalStyle": _Parser._file_accidental_style,
}
