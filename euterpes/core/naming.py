"""How notes are named for reading: by letters (C D E), German letters (H for B) or solfège.

Only what people read changes. The score's text stays in LilyPond's own note names.
"""

from __future__ import annotations

LETTERS = "letters"
GERMAN = "german"
SOLFEGE = "solfege"
SYSTEMS = (LETTERS, GERMAN, SOLFEGE)
"""The naming systems, as kept in the settings."""

SYLLABLES = {"C": "Do", "D": "Re", "E": "Mi", "F": "Fa", "G": "Sol", "A": "La", "B": "Si"}
"""The syllable of each letter: Do is always C, whatever the key."""

FLAT = "♭"


def named(text: str, system: str) -> str:
    """A note or key name in the chosen system: ``F♯5`` is ``Fa♯5`` in solfège.

    Only the letter that begins the text is changed, so accidentals, octaves and words that
    follow it (``E♭ minor`` becoming ``Mi♭ minor``) are left as they are. In German letters B is
    H and B♭ is B, so ``B4`` reads ``H4`` and ``B♭ major`` reads ``B major``. Text that does not
    begin with a note letter, or any text in letters, comes back unchanged.
    """
    if system not in (SOLFEGE, GERMAN) or not text or text[0] not in SYLLABLES:
        return text
    if len(text) > 1 and text[1].isalpha():
        return text  # a word that happens to begin with a letter, such as "Allegro" or "Bar"
    if system == SOLFEGE:
        return SYLLABLES[text[0]] + text[1:]
    if text[0] != "B":
        return text
    rest = text[1:]
    if rest.startswith(FLAT):
        return "B" + rest[len(FLAT) :]  # B♭ is the German B
    return "H" + rest
