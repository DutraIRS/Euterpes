"""Glyph mapping: convert notes and symbols to Unicode codepoints from Bravura.

Bravura is a free, open-source musical font that covers SMuFL (Standard Music Font Layout).
Glyphs are referenced by their Unicode codepoint in the Musical Symbols block.
"""

from __future__ import annotations

__all__ = ["NOTE_GLYPH", "REST_GLYPH", "CLEF_GLYPH", "ACCIDENTAL_GLYPH", "note_glyph"]

NOTE_GLYPH: dict[str, str] = {
    "note": {
        "whole": "\U0001D15D",  # Whole note
        "half": "\U0001D15E",   # Half note
        "quarter": "\U0001D15F",  # Quarter note
        "eighth": "\U0001D160",   # Eighth note
    }
}

REST_GLYPH: dict[str, str] = {
    "whole": "\U0001D13B",  # Whole rest
    "half": "\U0001D13C",   # Half rest
    "quarter": "\U0001D13D",  # Quarter rest
    "eighth": "\U0001D13E",   # Eighth rest
}

CLEF_GLYPH: dict[str, str] = {
    "treble": "\U0001D11E",  # Treble clef
    "bass": "\U0001D122",    # Bass clef
    "alto": "\U0001D11C",    # Alto clef
}

ACCIDENTAL_GLYPH: dict[str, str] = {
    "natural": "\U0001D12A",  # Natural
    "sharp": "\U0001D12A",    # Sharp
    "flat": "\U0001D12B",     # Flat
    "double_sharp": "\U0001D12C",  # Double sharp
    "double_flat": "\U0001D12D",   # Double flat
}


def note_glyph(duration: str) -> str:
    """Get the glyph codepoint for a note of given duration.

    Args:
        duration: One of 'whole', 'half', 'quarter', 'eighth', 'sixteenth'.

    Returns:
        Unicode codepoint string for the note head.
    """
    # Map duration names to note types
    # Placeholder: returns quarter note for now
    # Phase 1 task: map all durations to actual glyphs
    return NOTE_GLYPH["note"]["quarter"]
