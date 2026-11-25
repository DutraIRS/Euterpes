"""How notes are named for reading: by letters (C D E) or by solfège (Do Re Mi), fixed Do.

Only what people read changes. The score's text stays in LilyPond's own note names.
"""

from __future__ import annotations

LETTERS = "letters"
SOLFEGE = "solfege"
SYSTEMS = (LETTERS, SOLFEGE)
"""The naming systems, as kept in the settings."""

SYLLABLES = {"C": "Do", "D": "Re", "E": "Mi", "F": "Fa", "G": "Sol", "A": "La", "B": "Si"}
"""The syllable of each letter: Do is always C, whatever the key."""


def named(text: str, system: str) -> str:
    """A note or key name in the chosen system: ``F♯5`` is ``Fa♯5`` in solfège.

    Only the letter that begins the text is changed, so accidentals, octaves and words that
    follow it (``E flat minor`` becoming ``Mi flat minor``) are left as they are. Text that does
    not begin with a note letter, or any text in letters, comes back unchanged.
    """
    if system != SOLFEGE or not text or text[0] not in SYLLABLES:
        return text
    if len(text) > 1 and text[1].isalpha():
        return text  # a word that happens to begin with a letter, such as "Allegro" or "Bar"
    return SYLLABLES[text[0]] + text[1:]
