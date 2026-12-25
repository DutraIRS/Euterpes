"""The clefs, keys and time signatures of a bar that stays as homr read it.

A bar stays because its lengths hold (:mod:`euterpes.omr_guard`). That proves nothing of its
clef, nor of the pitches that follow from one: a bar read under a clef that is not printed holds
as well as any. So the signs are not the bar's to keep. The clefs, key signatures and time
signatures of every bar are those the mending settled, from the page, and a note of a bar that
stays is the height homr saw, spelt in the clef in force there: a sharp or flat written at it
stays, and one that came of the key signature is the key's for the note's new name.
"""

from __future__ import annotations

import math
import re
from bisect import bisect_left, bisect_right
from collections.abc import Sequence
from dataclasses import dataclass, field
from xml.etree import ElementTree

Clef = tuple[str, int, int]
"""A clef: its sign, the staff line it sits on and how many octaves it is moved."""

_SEEN = re.compile(r"\s*imgpos:\s*(-?[\d.]+),\s*(-?[\d.]+)\s*$")
"""The comment homr leaves in each note: where on the picture it saw it."""
_SIGNS = ("key", "time", "clef")
_ORDER = ("divisions", "key", "time", "staves", "part-symbol", "instruments", "clef")
"""The order MusicXML wants what a measure's attributes say in."""
_STEPS = "CDEFGAB"
_SHARPS, _FLATS = "FCGDAEB", "BEADGCF"
_ON_ITS_LINE = {"G": 4 * 7 + 4, "F": 3 * 7 + 3, "C": 4 * 7}
"""The note each clef sign names, counted in steps from the C of octave 0."""


@dataclass
class Signs:
    """The signs of one measure of the mended reading, and what is in force in it.

    Attributes:
        written: Each key, time or clef sign, with how far across the page the first note after
            it stands; None for a sign before every note of the measure.
        clefs: The clef of each staff at the measure's start, by the staff's number.
        fifths: The sharps of the key at the measure's start, flats counted below nothing.
        changes: Each clef that changes within the measure, with its staff's number and where
            the first note after it stands.
    """

    written: list[tuple[float | None, ElementTree.Element]] = field(default_factory=list)
    clefs: dict[str, Clef] = field(default_factory=dict)
    fifths: int = 0
    changes: list[tuple[float, str, Clef]] = field(default_factory=list)

    def clef_at(self, staff: str, x: float | None) -> Clef | None:
        """The clef in force on a staff at a place across the page."""
        clef = self.clefs.get(staff)
        for at, number, change in self.changes:
            if number == staff and x is not None and at <= x:
                clef = change
        return clef


def where(note: ElementTree.Element) -> tuple[float, float] | None:
    """Where on the picture homr saw a note, None where it does not say."""
    for child in note:
        seen = _SEEN.match(child.text or "") if callable(child.tag) else None  # a comment's is
        if seen:
            return float(seen[1]), float(seen[2])
    return None


def at_heads(as_read: ElementTree.Element, mended: ElementTree.Element, space: float) -> None:
    """Have each note of a page as homr read it say where its head is.

    homr sees a note a little beside its head, and the mended page says each note at the head
    found for it. A note read within a staff space of one says that place, so that what is
    followed on the page from a note, a curve or a dot or a figure, is followed from where it is,
    and the two readings know which notes they share. Of two notes read by one head, the nearer
    is the head's.
    """
    heads = sorted(
        place
        for note in mended.iter("note")
        if note.find("rest") is None and (place := where(note)) is not None
    )
    across = [x for x, _y in heads]
    nearest: dict[tuple[float, float], tuple[float, ElementTree.Element]] = {}
    for note in as_read.iter("note"):
        seen = where(note)
        if seen is None or note.find("rest") is not None:
            continue
        near = heads[bisect_left(across, seen[0] - space) : bisect_right(across, seen[0] + space)]
        head = min(near, key=lambda head: math.dist(head, seen), default=None)
        far = math.dist(head, seen) if head is not None else math.inf
        if head is not None and far <= min(space, nearest.get(head, (math.inf, note))[0]):
            nearest[head] = far, note
    for head, (_far, note) in nearest.items():
        for child in note:
            if callable(child.tag) and _SEEN.match(child.text or ""):
                child.text = f" imgpos: {head[0]}, {head[1]} "
                break


def signs_of(measures: Sequence[ElementTree.Element]) -> list[Signs]:
    """The signs of each measure of a part."""
    found: list[Signs] = []
    clefs: dict[str, Clef] = {}
    fifths = 0
    for measure in measures:
        signs = Signs(clefs=dict(clefs), fifths=fifths)
        for x, sign in _placed(measure):
            signs.written.append((x, sign))
            staff = sign.get("number", "1")
            if sign.tag == "key":
                fifths = int(sign.findtext("fifths") or 0)
            elif sign.tag == "clef":
                clefs[staff] = _clef(sign)
            if x is None:
                signs.clefs, signs.fifths = dict(clefs), fifths
            elif sign.tag == "clef" and x != math.inf:
                signs.changes.append((x, staff, _clef(sign)))
        found.append(signs)
    return found


def _placed(measure: ElementTree.Element) -> list[tuple[float | None, ElementTree.Element]]:
    """Each sign of a measure with how far across the first note after it stands.

    None for a sign before every note, and no end for one after the last or before a note that
    does not say where it is.
    """
    placed: list[tuple[float | None, ElementTree.Element]] = []
    waiting: list[ElementTree.Element] = []
    begun = False
    for child in measure:
        if child.tag == "attributes":
            waiting += [sign for sign in child if sign.tag in _SIGNS]
        elif child.tag == "note":
            place = where(child)
            x = (place[0] if place else math.inf) if begun else None
            placed += [(x, sign) for sign in waiting]
            waiting, begun = [], True
    return placed + [(math.inf if begun else None, sign) for sign in waiting]


def clefs_read(measures: Sequence[ElementTree.Element]) -> dict[int, Clef]:
    """The clef each note of a part was read under, by the note's ``id``.

    A clef within a bar holds from where it stands across the page, as in the mended reading
    (:class:`Signs`), not from where it is written among the bar's voices: the notes of a staff
    written after it that stand left of it are under the clef before.
    """
    under: dict[int, Clef] = {}
    for measure, signs in zip(measures, signs_of(measures), strict=True):
        for note in measure.iterfind("note"):
            place = where(note)
            clef = signs.clef_at(note.findtext("staff", "1"), place[0] if place else None)
            if clef is not None:
                under[id(note)] = clef
    return under


def _clef(sign: ElementTree.Element) -> Clef:
    return (
        sign.findtext("sign", "G"),
        int(sign.findtext("line") or 2),
        int(sign.findtext("clef-octave-change") or 0),
    )


def settle(measure: ElementTree.Element, signs: Signs, read: dict[int, Clef]) -> None:
    """Give a measure that stays as read the signs the mending settled, and spell it in them.

    ``read`` is the clef homr read each of its notes under (:func:`clefs_read`).
    """
    for attributes in measure.findall("attributes"):
        for sign in [each for each in attributes if each.tag in _SIGNS]:
            attributes.remove(sign)
        if len(attributes) == 0:
            measure.remove(attributes)
    _spell(measure, signs, read)
    for x, sign in signs.written:
        _write(measure, x, sign)


def _write(measure: ElementTree.Element, x: float | None, sign: ElementTree.Element) -> None:
    """Write a sign into a measure before the first note that stands at ``x`` or after it.

    One before every note stands before the wait of a voice that begins late, too.
    """
    at = len(measure)
    for index, child in enumerate(measure):
        place = where(child) if child.tag == "note" else None
        is_after = place is not None and x is not None and place[0] >= x
        if is_after or (x is None and child.tag in ("note", "forward")):
            at = index
            break
    before = measure[at - 1] if at else None
    if before is None or before.tag != "attributes":
        before = ElementTree.Element("attributes")
        measure.insert(at, before)
    earlier = _ORDER[: 1 + _ORDER.index(sign.tag)]
    after = [index for index, each in enumerate(before) if each.tag in earlier]
    before.insert(after[-1] + 1 if after else 0, sign)


def _spell(measure: ElementTree.Element, signs: Signs, read: dict[int, Clef]) -> None:
    """Spell the notes of a measure in the clefs in force, each as high as homr saw it."""
    marked: dict[tuple[str, int], str] = {}
    for note in measure.iterfind("note"):
        pitch, staff = note.find("pitch"), note.findtext("staff", "1")
        place = where(note)
        clef = signs.clef_at(staff, place[0] if place else None)
        was = read.get(id(note))
        if pitch is None or clef is None or was is None or _bottom(clef) is None:
            continue
        moved = (_bottom(clef) or 0) - (_bottom(was) or 0)
        height = int(pitch.findtext("octave") or 4) * 7 + _STEPS.index(pitch.findtext("step", "C"))
        height += moved
        if note.find("accidental") is not None:
            marked[staff, height] = pitch.findtext("alter") or "0"
        if not moved:
            continue
        step = _STEPS[height % 7]
        alter = marked.get((staff, height), str(_in_key(step, signs.fifths)))
        _say(pitch, step, alter, height // 7)


def _bottom(clef: Clef) -> int | None:
    """The note on a staff's lowest line under a clef, in steps from the C of octave 0."""
    sign, line, octaves = clef
    if sign not in _ON_ITS_LINE:
        return None
    return _ON_ITS_LINE[sign] - 2 * (line - 1) + 7 * octaves


def _in_key(step: str, fifths: int) -> int:
    """How a key signature alters a note: a sharp is 1, a flat -1."""
    if step in _SHARPS[: max(fifths, 0)]:
        return 1
    return -1 if step in _FLATS[: max(-fifths, 0)] else 0


def _say(pitch: ElementTree.Element, step: str, alter: str, octave: int) -> None:
    """Write a note's name into its pitch."""
    for child in list(pitch):
        pitch.remove(child)
    ElementTree.SubElement(pitch, "step").text = step
    if alter not in ("0", ""):
        ElementTree.SubElement(pitch, "alter").text = alter
    ElementTree.SubElement(pitch, "octave").text = str(octave)
