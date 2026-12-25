r"""Note names in every language LilyPond reads, and the spelling of a pitch in each.

LilyPond reads Dutch names by default (``c d e f g a b``, ``cis`` for C sharp, ``bes`` for B
flat). ``\language "english"`` switches to English ones (``cs`` or ``c-sharp``, ``bf``), and so
does the older ``\include "english.ly"``. German names call B flat ``b`` and B natural ``h``;
Italian, French, Spanish, Portuguese, Catalan and Flemish ones use solfège (``do re mi``).
"""

from __future__ import annotations

DUTCH = "nederlands"
ENGLISH = "english"
GERMAN = "deutsch"

_LETTERS = {letter: step for step, letter in enumerate("cdefgab")}
_DUTCH_SUFFIXES = {"": 0, "is": 1, "isis": 2, "es": -1, "eses": -2}
_DUTCH_SHORT = {"es": (2, -1), "eses": (2, -2), "as": (5, -1), "ases": (5, -2)}
_ENGLISH_SUFFIXES = {
    "": 0,
    "s": 1,
    "ss": 2,
    "x": 2,
    "f": -1,
    "ff": -2,
    "-sharp": 1,
    "-sharpsharp": 2,
    "-flat": -1,
    "-flatflat": -2,
}
_GERMAN_LETTERS = {"c": 0, "d": 1, "e": 2, "f": 3, "g": 4, "a": 5, "h": 6}
_GERMAN_SHORT = {"b": (6, -1), "heses": (6, -2), **_DUTCH_SHORT}
_NORDIC_SUFFIXES = {"": 0, "iss": 1, "ississ": 2, "ess": -1, "essess": -2, **_DUTCH_SUFFIXES}
_NORDIC_SHORT = {"bes": (6, -2), "bess": (6, -2), "ess": (2, -1), "ass": (5, -1), **_GERMAN_SHORT}
_SOLFEGE = {"do": 0, "re": 1, "ré": 1, "mi": 2, "fa": 3, "sol": 4, "la": 5, "si": 6}
_SOLFEGE_SUFFIXES = {
    "italiano": {"": 0, "d": 1, "dd": 2, "b": -1, "bb": -2},
    "francais": {"": 0, "d": 1, "dd": 2, "x": 2, "b": -1, "bb": -2},
    "espanol": {"": 0, "s": 1, "ss": 2, "x": 2, "b": -1, "bb": -2},
    "portugues": {"": 0, "s": 1, "ss": 2, "b": -1, "bb": -2},
    "catalan": {"": 0, "d": 1, "dd": 2, "s": 1, "ss": 2, "b": -1, "bb": -2},
    "vlaams": {"": 0, "k": 1, "kk": 2, "b": -1, "bb": -2},
}
_LETTER_QUARTERS = {"ih": 0, "eh": 0, "isih": 1, "eseh": -1}
_SHORT_QUARTERS = {"eseh": (2, -1), "aseh": (5, -1)}
_ENGLISH_QUARTERS = {"qs": 0, "qf": 0, "tqs": 1, "tqf": -1}
_SOLFEGE_QUARTERS = {
    "italiano": {"sd": 0, "sb": 0, "dsd": 1, "bsb": -1},
    "francais": {"sd": 0, "sb": 0, "dsd": 1, "bsb": -1},
    "espanol": {"cs": 0, "cb": 0, "tcs": 1, "tcb": -1},
    "portugues": {"sqt": 0, "bqt": 0, "stqt": 1, "btqt": -1},
    "catalan": {"qs": 0, "qd": 0, "qb": 0, "tqs": 1, "tqd": 1, "tqb": -1},
    "vlaams": {"hk": 0, "hb": 0, "khk": 1, "bhb": -1},
}
_LETTER_LANGUAGES = {DUTCH, ENGLISH, GERMAN, "norsk", "svenska", "suomi"}
_ALIASES = {
    "español": "espanol",
    "français": "francais",
    "português": "portugues",
    "català": "catalan",
}
_NAMED_AS = {"arabic": "italiano", "hel-arabic": "italiano"}
r"""The files of LilyPond's whose notes have the names of a language: ``\include "arabic.ly"``."""

LANGUAGES = frozenset(_LETTER_LANGUAGES | set(_SOLFEGE_SUFFIXES))
"""The note-name languages the reader understands."""

_REST_WORDS = frozenset({"r", "R", "s", "q"})


def language_named(name: str) -> str | None:
    r"""The language a ``\language`` argument names, or None if LilyPond has no such language."""
    language = _ALIASES.get(name, name)
    return language if language in LANGUAGES else None


def language_of_include(path: str) -> str | None:
    r"""The language an ``\include`` of a file like ``"english.ly"`` switches to, if it does."""
    name = path.replace("\\", "/").rsplit("/", 1)[-1]
    if not name.endswith(".ly"):
        return None
    base = name.removesuffix(".ly")
    return _NAMED_AS.get(base) or language_named(base)


def note_name(word: str, language: str) -> tuple[int, int] | None:
    """The step and alteration a word names in a language, or None if it is not a note name.

    Steps are 0 to 6 for C to B; the alteration is in semitones.
    """
    if not word or word in _REST_WORDS:
        return None
    if language in _SOLFEGE_SUFFIXES:
        return _solfege(word, _SOLFEGE_SUFFIXES[language])
    if language == ENGLISH:
        alter = _ENGLISH_SUFFIXES.get(word[1:])
        return None if alter is None or word[0] not in _LETTERS else (_LETTERS[word[0]], alter)
    if language == GERMAN or language == "suomi":
        return _letters(word, _GERMAN_LETTERS, _GERMAN_SHORT, _DUTCH_SUFFIXES)
    if language in ("norsk", "svenska"):
        return _letters(word, _GERMAN_LETTERS, _NORDIC_SHORT, _NORDIC_SUFFIXES)
    return _letters(word, _LETTERS, _DUTCH_SHORT, _DUTCH_SUFFIXES)


def quarter_tone(word: str, language: str) -> tuple[int, int] | None:
    """The step and alteration nearest a quarter tone, or None if a word names none.

    There is no sign for one here yet: a half sharp is shown as the natural, three quarters of
    a tone up as the sharp, so the note keeps its line.
    """
    if not word:
        return None
    if language in _SOLFEGE_QUARTERS:
        return _solfege(word, _SOLFEGE_QUARTERS[language])
    if language == ENGLISH:
        alter = _ENGLISH_QUARTERS.get(word[1:])
        return None if alter is None or word[0] not in _LETTERS else (_LETTERS[word[0]], alter)
    letters = _LETTERS if language == DUTCH else _GERMAN_LETTERS
    short = _SHORT_QUARTERS if language == DUTCH else {**_SHORT_QUARTERS, "beh": (6, -1)}
    return _letters(word, letters, short, _LETTER_QUARTERS)


def _letters(
    word: str,
    letters: dict[str, int],
    short: dict[str, tuple[int, int]],
    suffixes: dict[str, int],
) -> tuple[int, int] | None:
    """A name made of a letter and a suffix, where ``e`` and ``a`` may drop the suffix's ``e``."""
    if word in short:
        return short[word]
    if word[0] not in letters:
        return None
    suffix = word[1:]
    alter = suffixes.get(suffix)
    if alter is None and word[0] in "ea" and suffix.startswith("e"):
        alter = suffixes.get(suffix[1:])  # "ees" and "aes" are spellings of "es" and "as"
    return None if alter is None else (letters[word[0]], alter)


def _solfege(word: str, suffixes: dict[str, int]) -> tuple[int, int] | None:
    for base in sorted(_SOLFEGE, key=len, reverse=True):
        if word.startswith(base) and word[len(base) :] in suffixes:
            return _SOLFEGE[base], suffixes[word[len(base) :]]
    return None


def spell(step: int, alter: int, language: str = DUTCH) -> str:
    """How a step and an alteration are written in a language: ``bes``, ``bf``, ``b``, ``sib``."""
    if language in _SOLFEGE_SUFFIXES:
        base = ("do", "re", "mi", "fa", "sol", "la", "si")[step]
        written = {value: key for key, value in reversed(_SOLFEGE_SUFFIXES[language].items())}
        return base + written[alter]
    if language == ENGLISH:
        return "cdefgab"[step] + {0: "", 1: "s", 2: "ss", -1: "f", -2: "ff"}[alter]
    if language in _LETTER_LANGUAGES - {DUTCH}:
        if step == 6:
            return {0: "h", 1: "his", 2: "hisis", -1: "b", -2: "heses"}[alter]
        return _dutch(step, alter)
    return _dutch(step, alter)


def _dutch(step: int, alter: int) -> str:
    short = {(2, -1): "es", (2, -2): "eses", (5, -1): "as", (5, -2): "ases"}
    suffix = {0: "", 1: "is", 2: "isis", -1: "es", -2: "eses"}[alter]
    return short.get((step, alter)) or "cdefgab"[step] + suffix
