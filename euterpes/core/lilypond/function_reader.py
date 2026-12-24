r"""What LilyPond's music functions take, so that none of it is read as something else.

``\offset positions #'(1 . 1) Beam c'8``, ``\footnote "*" #'(1 . 2) "words" Stem d'4``: a function
not followed is still read past exactly, the music it is given kept and in its place.
"""

from __future__ import annotations

import re
from enum import Enum

from euterpes.core.lilypond.lexer import TokenKind
from euterpes.core.lilypond.markup_reader import PATH_COMMANDS, MarkupReader


class Argument(Enum):
    """What one argument of a music function is."""

    VALUE = "value"
    """A string, a number, a markup, a Scheme value or a bare word: how, not what."""
    LABEL = "label"
    """Words that may be left out before a pair of numbers: the sign of a footnote."""
    LIST = "list"
    """A Scheme list that may be left out."""
    PATH = "path"
    """Names joined by dots: ``Voice.Beam.positions``."""
    PITCH = "pitch"
    """A pitch that is no note of the music, such as where an inversion turns."""
    CHOSEN_PITCH = "chosen pitch"
    """The same, where it may be left out."""
    ITEM = "item"
    """The name of a sign, or the music the function is about."""
    MUSIC = "music"
    """Music of the score."""
    UNSUNG = "unsung"
    """Music that is not the score's: a scale, a quotation, the second note of a trill."""


VALUE, LABEL, LIST, PATH = Argument.VALUE, Argument.LABEL, Argument.LIST, Argument.PATH
ITEM, MUSIC, UNSUNG = Argument.ITEM, Argument.MUSIC, Argument.UNSUNG
PITCH, CHOSEN_PITCH = Argument.PITCH, Argument.CHOSEN_PITCH
_VALUES = frozenset(
    {TokenKind.STRING, TokenKind.SCHEME, TokenKind.NUMBER, TokenKind.WORD, TokenKind.COMMAND}
    | {TokenKind.DIRECTION}
)
"""What a value begins with. Never a brace: one left out does not cost the music after it."""

_NAME = re.compile(r"[^\W\d][\w-]*")

SILENT_FUNCTIONS: dict[str, tuple[Argument, ...]] = {
    "once": (MUSIC,),
    "temporary": (MUSIC,),
    "undo": (MUSIC,),
    "displayMusic": (MUSIC,),
    "displayLilyMusic": (MUSIC,),
    "displayScheme": (VALUE,),
    "eventChords": (MUSIC,),
    "endSpanners": (MUSIC,),
    "void": (UNSUNG,),
    "addQuote": (VALUE, UNSUNG),
    "killCues": (MUSIC,),
    "withMusicProperty": (VALUE, VALUE, MUSIC),
    "applyContext": (VALUE,),
    "applyOutput": (PATH, VALUE),
    "chordRepeats": (LIST, MUSIC),
    "tabChordRepeats": (LIST, MUSIC),
    "label": (VALUE,),
    "bookOutputName": (VALUE,),
    "bookOutputSuffix": (VALUE,),
    "defineBarLine": (VALUE, VALUE),
    "addInstrumentDefinition": (VALUE, VALUE),
}
"""The functions that change nothing on the page by themselves."""

FUNCTIONS: dict[str, tuple[Argument, ...]] = {
    **SILENT_FUNCTIONS,
    "single": (MUSIC, MUSIC),
    "tag": (VALUE, MUSIC),
    "tweak": (PATH, VALUE, MUSIC),
    "propertyTweak": (PATH, VALUE, ITEM),
    "propertyOverride": (PATH, VALUE),
    "overrideProperty": (PATH, VALUE),
    "propertyRevert": (PATH,),
    "propertySet": (PATH, VALUE),
    "propertyUnset": (PATH,),
    "offset": (PATH, VALUE, ITEM),
    "alterBroken": (PATH, VALUE, ITEM),
    "shape": (VALUE, ITEM),
    "vshape": (VALUE, ITEM),
    "footnote": (LABEL, VALUE, VALUE, ITEM),
    "autoFootnote": (VALUE, VALUE),
    "autoFootnoteGrob": (VALUE, VALUE),
    "balloonText": (VALUE, VALUE),
    "balloonGrobText": (PATH, VALUE, VALUE),
    "parenthesize": (MUSIC,),
    "crossStaff": (MUSIC,),
    "makeClusters": (MUSIC,),
    "pitchedTrill": (MUSIC, UNSUNG),
    "magnifyMusic": (VALUE, MUSIC),
    "magnifyStaff": (VALUE,),
    "featherDurations": (VALUE, MUSIC),
    "shiftDurations": (VALUE, VALUE, MUSIC),
    "voices": (VALUE, MUSIC),
    "autoChange": (CHOSEN_PITCH, MUSIC),
    "autochange": (CHOSEN_PITCH, MUSIC),
    "quoteDuring": (VALUE, MUSIC),
    "cueDuring": (VALUE, VALUE, MUSIC),
    "cueDuringWithClef": (VALUE, VALUE, VALUE, MUSIC),
    "transposedCueDuring": (VALUE, VALUE, PITCH, MUSIC),
    "cueClef": (VALUE,),
    "applyMusic": (VALUE, MUSIC),
    "musicMap": (VALUE, MUSIC),
    "retrograde": (MUSIC,),
    "inversion": (PITCH, PITCH, MUSIC),
    "modalInversion": (PITCH, PITCH, UNSUNG, MUSIC),
    "modalTranspose": (PITCH, PITCH, UNSUNG, MUSIC),
    "invertChords": (VALUE, MUSIC),
    "dropNote": (VALUE, MUSIC),
    "raiseNote": (VALUE, MUSIC),
    "reduceChords": (MUSIC,),
    "resetRelativeOctave": (PITCH,),
    "xNote": (MUSIC,),
    "deadNote": (MUSIC,),
    "palmMute": (MUSIC,),
    "harmonicNote": (MUSIC,),
    "harmonicByFret": (VALUE, MUSIC),
    "harmonicByRatio": (VALUE, MUSIC),
    "styledNoteHeads": (VALUE, VALUE, MUSIC),
    "bendHold": (MUSIC,),
    "bendStartLevel": (VALUE, MUSIC),
    "settingsFrom": (UNSUNG,),
    "incipit": (UNSUNG,),
    "instrumentSwitch": (VALUE,),
    "staffHighlight": (VALUE,),
    "tocItem": (VALUE,),
    "overrideTimeSignatureSettings": (VALUE, VALUE, VALUE, VALUE),
    "revertTimeSignatureSettings": (VALUE,),
    "slurDashPattern": (VALUE, VALUE),
    "phrasingSlurDashPattern": (VALUE, VALUE),
    "tieDashPattern": (VALUE, VALUE),
    "bendAfter": (VALUE,),
    "finger": (VALUE,),
}
r"""What each of LilyPond's music functions takes, in order. Those with a reader of their own
(``\relative``, ``\tuplet``, ``\grace``) are not here."""

MARK_FUNCTIONS = frozenset({"bendAfter", "finger", "balloonText", "footnote", "parenthesize"})
"""The functions that make a mark or may be about one, so may follow a note with no direction
before them. One about the note after them instead takes nothing from it."""


class FunctionReader(MarkupReader):
    """Reads past the arguments of a music function that are not its music."""

    def _names_ahead(self) -> bool:
        """Whether a sign is named next (``Staff.Clef``, ``#'Slur``) and not music.

        The names of signs and of contexts begin with a capital; those of notes do not.
        """
        token = self._peek()
        if token is None:
            return False
        named = token.kind is TokenKind.WORD and token.text[0].isupper() and token.text != "R"
        return named or token.kind in (TokenKind.SCHEME, TokenKind.STRING)

    def _pitch_ahead(self) -> bool:
        """Whether a pitch comes next that is no note: one before music in braces."""
        token, ahead = self._peek(), 1
        if token is None or token.kind is not TokenKind.WORD:
            return False
        while (mark := self._peek(ahead)) is not None and mark.text in ("'", ","):
            ahead += 1
        after = self._peek(ahead)
        opening = (TokenKind.OPEN_BRACE, TokenKind.OPEN_SIMULTANEOUS, TokenKind.COMMAND)
        return after is not None and after.kind in opening

    def _skip_pitch(self) -> None:
        """Skip a pitch and its octave marks."""
        if self._accept(TokenKind.WORD):
            while self._accept(TokenKind.PUNCTUATION, "'") or self._accept(
                TokenKind.PUNCTUATION, ","
            ):
                pass

    def _skip_named(self) -> None:
        """Skip the name of a sign or of a property, in the way of any version."""
        if not self._accept(TokenKind.STRING):
            self._skip_path()

    def _skip_value(self) -> None:
        """Skip a value, if one is there."""
        token = self._peek()
        if token is not None and token.kind in _VALUES:
            self._skip_argument()

    def _names_given(self) -> frozenset[str]:
        r"""Take the names a function is given: ``#'print``, ``#'(print play)``, ``print,play``."""
        first = self._index
        if not (self._accept(TokenKind.SCHEME) or self._accept(TokenKind.STRING)):
            self._accept(TokenKind.WORD)
            while self._accept(TokenKind.PUNCTUATION, ",") or self._joined():
                self._accept(TokenKind.WORD)
        written = " ".join(token.text for token in self._tokens[first : self._index])
        return frozenset(_NAME.findall(written))

    def _skip_label(self) -> None:
        """Skip the words before a pair of numbers, if there are any."""
        token = self._peek()
        if token is not None and re.match(r"#['`]?\(", token.text) is None:
            self._skip_value()

    def _skip_function_argument(self, kind: Argument) -> bool:
        """Skip one argument that is not music; False, with nothing read, for one that is."""
        if kind in (Argument.MUSIC, Argument.UNSUNG):
            return False
        if kind is Argument.ITEM:
            if not self._names_ahead():
                return False
            self._skip_named()
        elif kind is Argument.PATH:
            self._skip_named()
        elif kind is Argument.LABEL:
            self._skip_label()
        elif kind is Argument.LIST:
            self._accept(TokenKind.SCHEME)
        elif kind is Argument.PITCH or (kind is Argument.CHOSEN_PITCH and self._pitch_ahead()):
            self._skip_pitch()
        elif kind is Argument.VALUE:
            self._skip_value()
        return True

    def _skip_before_music(self, name: str) -> bool:
        r"""Skip what a function takes before its music, its name just taken.

        Whether music, or a mark, of it is still to come: not so for ``\applyContext``, nor for
        ``\shape`` with the name of a sign.
        """
        return any(not self._skip_function_argument(kind) for kind in FUNCTIONS.get(name, ()))

    def _skip_chord_function(self) -> bool:
        r"""Skip a function or a setting before a note of a chord: ``<c \parenthesize e>``.

        False, with nothing read, for a command that is neither.
        """
        token = self._peek()
        name = token.text[1:] if token is not None and token.kind is TokenKind.COMMAND else ""
        if name not in FUNCTIONS and name not in PATH_COMMANDS:
            return False
        start = self._take().start
        if name in PATH_COMMANDS:
            self._skip_path_and_value(assigns=name in ("override", "set"), command=name)
        else:
            self._skip_before_music(name)
        if name not in SILENT_FUNCTIONS:
            self._kept(name, start)
        return True
