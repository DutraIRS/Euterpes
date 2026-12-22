"""MusicXML's names for what the program writes and reads, kept once for the importers and exporter.

Each table maps the program's own name to MusicXML's; a reader turns it round.
"""

from __future__ import annotations

NOTE_TYPES = {
    -3: "maxima",
    -2: "long",
    -1: "breve",
    0: "whole",
    1: "half",
    2: "quarter",
    3: "eighth",
    4: "16th",
    5: "32nd",
    6: "64th",
    7: "128th",
}
"""A note value's ``type``, by the power of two of its length (``Duration.log2``)."""

BEAMS_MARKED = "euterpes-beams"
"""The miscellaneous field that says a page reader wrote every beam it saw, begin and end."""

GRACE_SLURS = "euterpes-grace-slurs"
"""The miscellaneous field that says a page reader writes a grace note's slur as a slur from the
grace note to the note after it, to be read back as ``\\appoggiatura`` or ``\\acciaccatura``."""

CREATORS = {"composer": "composer", "poet": "lyricist", "arranger": "arranger"}
"""The header fields kept as MusicXML creators, by the creator type they become."""

ARTICULATIONS = {
    "staccato": "staccato",
    "staccatissimo": "staccatissimo",
    "accent": "accent",
    "tenuto": "tenuto",
    "marcato": "strong-accent",
    "portato": "detached-legato",
    "breathe": "breath-mark",
    "caesura": "caesura",
}
"""The marks written inside ``articulations``."""

ORNAMENTS = {
    "trill": "trill-mark",
    "mordent": "mordent",
    "prall": "inverted-mordent",
    "turn": "turn",
    "reverseturn": "inverted-turn",
}
"""The marks written inside ``ornaments``."""

TECHNICAL = {
    "upbow": "up-bow",
    "downbow": "down-bow",
    "flageolet": "harmonic",
    "stopped": "stopped",
    "open": "open-string",
    "snappizzicato": "snap-pizzicato",
}
"""The marks written inside ``technical``."""

TEXT_CREDIT = "text"
"""The type of a credit that is a text between the titles and the music, no title or name."""

MARGIN_CREDITS = "euterpes-"
"""What the types of the credits in the pages' margins begin with: ``euterpes-foot-first``."""

PAGE_NUMBER = "euterpes-page-number"
"""The field with the first page's number, where it stands and whether that page prints it."""
