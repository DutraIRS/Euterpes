"""The law a bar of printed music holds to, asked of a page as homr writes it.

Every staff of a bar holds just what the metre in force says: from the bar's beginning to its
end some note or rest of the staff sounds at every moment, and none lasts beyond the end. A bar
where a staff says nothing for a while, or says too much, or says nothing at all, was not read
as it is printed. The law tells nothing of a bar that holds: it may be read with other pitches,
or lack a note of a chord.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence
from fractions import Fraction
from statistics import multimode
from xml.etree import ElementTree

Metres = Sequence[tuple[str, str] | None]
"""For each part of a page, the two figures of the metre it goes on in; None where not known."""

Spans = dict[str, list[tuple[Fraction, Fraction]]]
"""When each note and rest of a measure begins and ends, in quarter notes, by its staff."""


def in_doubt(page: ElementTree.Element, began_in: Metres | None = None) -> list[bool] | None:
    """For each measure of a page's MusicXML, in order, whether it does not hold.

    ``began_in`` is the metre of the page before, for a part that begins without a time
    signature; where that is not known either, the part's bars are as long as most of them are.
    One that homr worked out is none (``print-object="no"``): it says as much as the first bar
    has, and that bar would hold however it was read.
    None for a page whose parts have not as many measures each: they cannot be told off one by
    one.
    """
    parts = page.findall("part")
    counts = {len(part.findall("measure")) for part in parts}
    if len(counts) != 1:
        return None
    doubts = [False] * counts.pop()
    for at, part in enumerate(parts):
        metre = began_in[at] if began_in and at < len(began_in) else None
        for bar, doubt in enumerate(_of_part(part.findall("measure"), _length(metre))):
            doubts[bar] = doubts[bar] or doubt
    return doubts


def _length(metre: tuple[str, str] | None) -> Fraction | None:
    """How long a bar is in a metre, in quarter notes; None where its figures are no numbers."""
    try:
        return Fraction(4 * int(metre[0]), int(metre[1])) if metre else None
    except (ValueError, ZeroDivisionError):
        return None


def _of_part(measures: Sequence[ElementTree.Element], length: Fraction | None) -> list[bool]:
    """For each measure of a part, whether one of its staves does not hold."""
    divisions, staves = 1, 1
    read: list[tuple[Spans, int, Fraction | None]] = []
    for measure in measures:
        for attributes in measure.iterfind("attributes"):
            divisions = int(attributes.findtext("divisions") or divisions)
            staves = int(attributes.findtext("staves") or staves)
            time = attributes.find("time")
            if time is not None and time.get("print-object") != "no":
                length = _length((time.findtext("beats", ""), time.findtext("beat-type", "")))
        read.append((_spans(measure, divisions), staves, length))
    most = multimode(_end(spans) for spans, _staves, said in read if said is None and spans)
    usual = max(most, default=None)
    return [
        not all(_holds(spans.get(str(staff), []), said or usual) for staff in range(1, staves + 1))
        for spans, staves, said in read
    ]


def _spans(measure: ElementTree.Element, divisions: int) -> Spans:
    """When the notes and rests of a measure sound; a grace note takes no time."""
    spans: Spans = defaultdict(list)
    now = begun = Fraction(0)
    for child in measure:
        lasts = Fraction(int(child.findtext("duration") or 0), divisions)
        if child.tag == "backup":
            now -= lasts
        elif child.tag == "forward":
            now += lasts
        elif child.tag == "note" and child.find("grace") is None:
            if child.find("chord") is None:
                begun, now = now, now + lasts
            spans[child.findtext("staff", "1")].append((begun, begun + lasts))
    return spans


def _end(spans: Spans) -> Fraction:
    """When the last note or rest of a measure ends."""
    return max(end for staff in spans.values() for _start, end in staff)


def _holds(spans: Sequence[tuple[Fraction, Fraction]], length: Fraction | None) -> bool:
    """Whether a staff sounds from the beginning of its bar to its end, and no longer."""
    filled = Fraction(0)
    for start, end in sorted(spans):
        if start > filled:
            return False
        filled = max(filled, end)
    return bool(spans) and filled == length
