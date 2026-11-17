r"""Note names in the languages the reader understands.

LilyPond reads Dutch names by default (``c d e f g a b``, ``cis`` for C sharp, ``bes`` for B flat)
and English ones after ``\language "english"`` (``cs`` or ``c-sharp``, ``bf`` or ``b-flat``).
"""

from __future__ import annotations

DUTCH = "nederlands"
ENGLISH = "english"
LANGUAGES = frozenset({DUTCH, ENGLISH})
"""The note-name languages the reader understands."""

_STEPS = {letter: step for step, letter in enumerate("cdefgab")}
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
_REST_WORDS = frozenset({"r", "R", "s", "q"})


def note_name(word: str, language: str) -> tuple[int, int] | None:
    """The step and alteration a word names in a language, or None if it is not a note name.

    Steps are 0 to 6 for C to B; the alteration is in semitones.
    """
    if not word or word in _REST_WORDS or word[0] not in _STEPS:
        return None
    if language == ENGLISH:
        alter = _ENGLISH_SUFFIXES.get(word[1:])
        return None if alter is None else (_STEPS[word[0]], alter)
    if word in _DUTCH_SHORT:
        return _DUTCH_SHORT[word]
    suffix = word[1:]
    if word[0] in "ea" and suffix.startswith("e"):
        suffix = suffix[1:]  # "ees" and "aes" are accepted spellings of "es" and "as"
    alter = _DUTCH_SUFFIXES.get(suffix)
    return None if alter is None else (_STEPS[word[0]], alter)
