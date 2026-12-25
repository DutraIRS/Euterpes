"""MusicXML's names for what the program writes and reads, kept once for the importers and exporter.

Each table maps the program's own name to MusicXML's; a reader turns it round.
"""

from __future__ import annotations

from collections.abc import Sequence
from xml.etree.ElementTree import Element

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

STAFF_NAMES = ("euterpes-staff-name", "euterpes-short-staff-name")
"""How the ``other-direction`` begins that names a staff at the start of its first line, and of
its other lines: a page is read as one part of many staves, and MusicXML names parts alone."""

OPEN_TIES = {"laissez-vibrer": "let-ring", "repeat-tie": "stop"}
"""The ``type`` of the ``tied`` of a tie with one end: one left to ring, and one that comes from
no note, as at a second ending, which has no ``tie`` beside it."""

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

SIDELESS = frozenset({"arpeggio", "breathe", "caesura", "glissando", *OPEN_TIES})
"""The marks of a note that stand neither over it nor under it."""

TEXT_CREDIT = "text"
"""The type of a credit that is a text between the titles and the music, no title or name."""

TEXT_UNDER_CREDIT = "text-under"
"""The type of a credit that is a text under the last music of its page."""

MARGIN_CREDITS = "euterpes-"
"""What the types of the credits in the pages' margins begin with: ``euterpes-foot-first``."""

PAGE_NUMBER = "euterpes-page-number"
"""The field with the first page's number, where it stands and whether that page prints it."""


def stand_on_side(mark: Element, *, below: bool) -> None:
    """Write whether a mark of a note is printed under it or over it."""
    if mark.tag == "fermata":
        mark.set("type", "inverted" if below else "upright")
    else:
        mark.set("placement", "below" if below else "above")


def stand_at(mark: Element, spot: Sequence[float]) -> None:
    """Write where the middle of a mark's ink is printed, when that is known.

    ``spot`` is how far it is right of the middle of the nearest head and how far under the top
    line of the staff, in staff spaces, or nothing.
    """
    if spot:
        right, under = spot
        mark.set("relative-x", f"{10 * right:.1f}")
        mark.set("default-y", f"{-10 * under:.1f}")


def side_of(mark: Element) -> str:
    """The side of its note that a mark is said to be printed on: ``above``, ``below`` or empty."""
    if mark.tag == "fermata":
        return {"inverted": "below", "upright": "above"}.get(mark.get("type", ""), "")
    side = mark.get("placement", "")
    return side if side in ("above", "below") else ""


def tell_arpeggio(mark: Element, shape: str, joined: bool) -> None:
    """Say of an ``arpeggiate`` which way its arrow points, and whether it is joined.

    Those of two staves are one line where they have the same number.
    """
    if shape in ("up", "down"):
        mark.set("direction", shape)
    if joined:
        mark.set("number", "1")


def arpeggio_of(marks: Sequence[Element]) -> tuple[str, bool]:
    """The shape of a note's arpeggio, among its ``notations``, and whether it is joined."""
    for mark in marks:
        if mark.tag == "non-arpeggiate":
            return "bracket", False
        if mark.tag == "arpeggiate":
            return mark.get("direction", ""), mark.get("number") is not None
    return "", False
