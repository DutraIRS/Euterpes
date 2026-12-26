"""A bar that homr read whole stays as it read it; the mending is for the bars it did not.

The readers here mend what homr reads: the heads, the lengths, the voices, the rests, the tuplets.
They were written for what it gets wrong, and on a bar it got right they can only lose. Whether a
bar is right is not known, but printed music says when one is surely not: every staff of a bar
holds just what the metre says, and no moment of it is without a note or a rest. So each bar is
judged twice, as homr read it and as it is mended, by that law alone:

- a bar that holds as homr read it stays as homr read it;
- a bar that does not is taken as mended, if it holds so, or if homr read nothing in one of its
  staves;
- a bar that holds neither way stays as homr read it.

Whether a bar holds is :func:`euterpes.omr_guard_law.in_doubt`. What the page shows beside the
notes (words, fingerings, hairpins, dynamics) is written onto both readings before, so a bar
keeps it either way.

The law proves a bar's lengths, and what it does not prove a bar does not keep. A bar that holds
with fewer notes than the mending shows at the page's heads lacks one, and is taken as mended
where that holds. The clefs, keys and time signatures are the mending's everywhere, and a bar
that stays is spelt in them (:mod:`euterpes.omr_guard_signs`).

A slur or a tie from a bar that stays into one that is mended follows the bar that stays: it ends
on the note of the mended bar that stands where homr saw its end, and one that homr did not read
is not begun or ended in the mended bar alone.

A bar that stays is written so that it is read as it holds: marked as timed, and with each voice
one note after another (:mod:`euterpes.omr_guard_voices`). And a slur the mending followed on
the page between two heads homr read too, where homr read none, is added to those it read,
never put in their place (:func:`_as_seen`). A tie is found on the page more surely than homr reads
it, as a slur from a note to itself for the most part: one found between two heads it read is
written, for its slur between the two.
"""

from __future__ import annotations

import copy
import math
from collections.abc import Collection, Iterator, Sequence
from xml.etree import ElementTree

from euterpes.core.importers.musicxml import TIMED
from euterpes.omr_guard_law import Metres, in_doubt
from euterpes.omr_guard_signs import clefs_read, settle, signs_of, where
from euterpes.omr_guard_voices import voices_apart
from euterpes.omr_ties import alter_as, pitch_of


def staying(
    mended: ElementTree.Element, as_read: ElementTree.Element, began_in: Metres | None = None
) -> list[int]:
    """The measures, counted from 0, that stay as homr read them.

    None of them where the two readings do not have the same measures, part by part, or homr's
    cannot be judged: the page is left as mended.
    """
    theirs = in_doubt(as_read, began_in)
    if theirs is None or _numbers(mended) != _numbers(as_read):
        return []
    ours = in_doubt(mended, began_in) or [True] * len(theirs)
    unread, lacking = _unread(as_read), _lacking(as_read, mended)
    return [
        at
        for at, doubt in enumerate(theirs)
        if not (doubt or lacking[at]) or (ours[at] and not unread[at])
    ]


def _unread(page: ElementTree.Element) -> list[bool]:
    """For each measure of a page, whether one of its parts has neither a note nor a rest."""
    parts = [part.findall("measure") for part in page.findall("part")]
    return [
        any(measure.find("note") is None for measure in together)
        for together in zip(*parts, strict=True)
    ]


def _lacking(as_read: ElementTree.Element, mended: ElementTree.Element) -> list[bool]:
    """For each measure, whether homr read fewer notes in a part of it than the mending shows.

    A bar may hold and lack a note all the same: one of a chord, or a voice of its own that
    homr passed over. The mending puts a note at each head it finds without one, so a bar it
    has more notes in is not whole as homr read it.
    """
    return [
        any(read < shown for read, shown in zip(theirs, ours, strict=True))
        for theirs, ours in zip(_notes_in(as_read), _notes_in(mended), strict=True)
    ]


def _notes_in(page: ElementTree.Element) -> list[tuple[int, ...]]:
    """For each measure of a page, how many notes each of its parts has, rests left out."""
    parts = [
        [len(measure.findall("note/pitch")) for measure in part.findall("measure")]
        for part in page.findall("part")
    ]
    return list(zip(*parts, strict=True))


def _numbers(page: ElementTree.Element) -> list[list[str]]:
    """The numbers of each part's measures."""
    return [
        [measure.get("number", "") for measure in part.findall("measure")]
        for part in page.findall("part")
    ]


def put_back(
    mended: ElementTree.Element, as_read: ElementTree.Element, which: Collection[int]
) -> None:
    """Give the measures ``which`` of ``mended``, counted from 0, the content they have as read.

    Each reading counts its lengths in divisions of its own, so a measure says the divisions it
    is written in wherever the one before it is written in others. What is drawn from a bar that
    stays into one that does not follows the one that stays (:func:`_follow`).
    """
    for part, other in zip(mended.findall("part"), as_read.findall("part"), strict=True):
        ours, theirs = part.findall("measure"), other.findall("measure")
        drawn = {kind: (_curves(ours, kind), _curves(theirs, kind)) for kind in ("slur", "tied")}
        crossing = [
            ([each for each in mine if _crosses(each)], [each for each in read if _crosses(each)])
            for mine, read in drawn.values()
        ]
        twins = [(note, twin) for at, note, twin in _twins(ours, theirs) if at in which]
        written = _divisions(ours), _divisions(theirs)
        signs, read = signs_of(ours), clefs_read(theirs)
        for at in which:
            ours[at][:] = list(theirs[at])
            ours[at].attrib = dict(theirs[at].attrib)
            ours[at].set(TIMED, "yes")  # it holds: nothing made up is left in it to undo
            voices_apart(ours[at])
            settle(ours[at], signs[at], read)
        _say_where_they_change(ours, written, which)
        for (mine, theirs_too), kind in zip(crossing, ("slur", "tied"), strict=True):
            _follow(ours, mine, theirs_too, which, kind)
        _as_seen(ours, drawn, twins, which)


def _say_where_they_change(
    measures: Sequence[ElementTree.Element],
    written: tuple[list[int], list[int]],
    which: Collection[int],
) -> None:
    """Have each measure say its divisions where the one before is written in others."""
    said = 1
    for at, measure in enumerate(measures):
        needed = written[at in which][at]
        said = int(measure.findtext("attributes/divisions") or said)
        if said != needed:
            _say_divisions(measure, needed)
            said = needed


def _as_seen(
    measures: Sequence[ElementTree.Element],
    drawn: dict[str, tuple[list[tuple[End, End]], list[tuple[End, End]]]],
    twins: Sequence[tuple[ElementTree.Element, ElementTree.Element]],
    which: Collection[int],
) -> None:
    """Add to the bars that stay the ties and slurs found on the page at notes homr read.

    homr's own curves stay, but for a slur that is a tie by the page; a slur followed on the page
    where it read none is drawn.
    """
    back = {id(twin): note for note, twin in twins}
    _ties_as_found(drawn["tied"][0], measures, back, which)
    _slur_as_followed(drawn["slur"][0], measures, back, which)


def _twins(
    ours: Sequence[ElementTree.Element], theirs: Sequence[ElementTree.Element]
) -> list[tuple[int, ElementTree.Element, ElementTree.Element]]:
    """The notes the two readings share: each of homr's with the mended one at the same head.

    With the measure homr's is in, counted from 0.
    """
    heads = {
        place: note
        for measure in ours
        for note in measure.iterfind("note")
        if note.find("pitch") is not None and (place := where(note)) is not None
    }
    return [
        (at, note, heads[place])
        for at, measure in enumerate(theirs)
        for note in measure.iterfind("note")
        if note.find("pitch") is not None and (place := where(note)) in heads
    ]


def _ties_as_found(
    ties: Sequence[tuple[End, End]],
    measures: Sequence[ElementTree.Element],
    back: dict[int, ElementTree.Element],
    which: Collection[int],
) -> None:
    """Write the ties found on the page from or to a note of a bar that stays.

    homr's slur from the one note to the other goes. The second note sounds as the first: over a
    bar line its sharp or flat is not printed again.
    """
    slurs = {(id(two[0][1]), id(two[1][1])): two for two in _curves(measures, "slur")}
    for start, stop in ties:
        if not {start[0], stop[0]} & set(which):
            continue
        first, second = (
            back.get(id(note)) if at in which else note for at, note, _mark in (start, stop)
        )
        if first is None or second is None or pitch_of(first) != pitch_of(second):
            continue
        for end in slurs.get((id(first), id(second)), ()):
            _take_off(end, "slur")
        _put_on(first, start[2], "tied")
        _put_on(second, stop[2], "tied")
        alter_as(first, second)


def _slur_as_followed(
    slurs: Sequence[tuple[End, End]],
    measures: Sequence[ElementTree.Element],
    back: dict[int, ElementTree.Element],
    which: Collection[int],
) -> None:
    """Add the slurs followed on the page between notes of bars that stay where homr read none.

    A slur of the mending's from a note to another, both read by homr too and neither the end of
    a slur of its own, is drawn; under a number no slur over the same notes has.
    """
    order = {id(note): at for at, (_bar, note) in enumerate(_notes(measures))}
    spans = [
        (order[id(start[1])], order[id(stop[1])], mark.get("number", "1"))
        for start, stop in _curves(measures, "slur")
        for mark in [start[2]]
    ]
    ended = {id(end[1]) for pair in _curves(measures, "slur") for end in pair}
    ended |= {
        id(note) for _bar, note in _notes(measures) if note.find("notations/slur") is not None
    }
    for start, stop in slurs:
        first, second = back.get(id(start[1])), back.get(id(stop[1]))
        if first is None or second is None or not {start[0], stop[0]} <= set(which):
            continue
        if id(first) in ended or id(second) in ended or first is second:
            continue
        low, high = sorted((order[id(first)], order[id(second)]))
        taken = {number for begin, end, number in spans if begin <= high and end >= low}
        number = next(str(n) for n in range(1, 99) if str(n) not in taken)
        for note, mark in ((first, start[2]), (second, stop[2])):
            numbered = copy.deepcopy(mark)
            numbered.set("number", number)
            _put_on(note, numbered, "slur")
            ended.add(id(note))
        spans.append((low, high, number))


def _divisions(measures: list[ElementTree.Element]) -> list[int]:
    """The divisions each measure of a part is written in."""
    found, said = [], 1
    for measure in measures:
        said = int(measure.findtext("attributes/divisions") or said)
        found.append(said)
    return found


def _say_divisions(measure: ElementTree.Element, divisions: int) -> None:
    """Have a measure begin by saying the divisions it is written in."""
    stated = measure.find("attributes/divisions")
    if stated is not None:
        stated.text = str(divisions)
        return
    attributes = ElementTree.Element("attributes")
    ElementTree.SubElement(attributes, "divisions").text = str(divisions)
    measure.insert(0, attributes)


End = tuple[int, ElementTree.Element, ElementTree.Element]
"""One end of a slur or a tie: its measure, counted from 0, its note and its mark there."""


def _crosses(curve: tuple[End, End]) -> bool:
    """Whether a slur or a tie begins in one measure and ends in another."""
    return curve[0][0] != curve[1][0]


def _curves(measures: Sequence[ElementTree.Element], kind: str) -> list[tuple[End, End]]:
    """The slurs or the ties (``kind``) of a part, each as its two ends."""
    open_ones: dict[str, End] = {}
    found = []
    for at, note in _notes(measures):
        for mark in note.iterfind(f"notations/{kind}"):
            number = mark.get("number", "1") if kind == "slur" else _pitch(note)
            if mark.get("type") == "stop" and number in open_ones:
                found.append((open_ones.pop(number), (at, note, mark)))
        for mark in note.iterfind(f"notations/{kind}"):
            if mark.get("type") == "start":
                number = mark.get("number", "1") if kind == "slur" else _pitch(note)
                open_ones[number] = (at, note, mark)
    return found


def _notes(measures: Sequence[ElementTree.Element]) -> Iterator[tuple[int, ElementTree.Element]]:
    """The notes of a part in the order written, each with its measure counted from 0."""
    for at, measure in enumerate(measures):
        for note in measure.iterfind("note"):
            yield at, note


def _pitch(note: ElementTree.Element) -> str:
    """What a note sounds, as it is written."""
    return "/".join(note.findtext(f"pitch/{each}", "") for each in ("step", "alter", "octave"))


def _follow(
    measures: Sequence[ElementTree.Element],
    mended: Sequence[tuple[End, End]],
    as_read: Sequence[tuple[End, End]],
    which: Collection[int],
    kind: str,
) -> None:
    """Have what crosses between a measure that stays and one that does not follow the first.

    ``mended`` and ``as_read`` are the slurs or ties (``kind``) that cross a bar line in each
    reading, and ``which`` the measures that stay as read. The end that the mended reading has in
    a measure of its own, of one whose other end was in a measure that stays, is taken off; the
    end that homr read in a measure now mended is put on the note standing where it saw it.
    """
    for start, stop in mended:
        if (start[0] in which) != (stop[0] in which):
            _take_off(stop if start[0] in which else start, kind)
    for start, stop in as_read:
        if (start[0] in which) == (stop[0] in which):
            continue
        mine, other = (start, stop) if start[0] in which else (stop, start)
        place = where(other[1])
        near = [
            (math.dist(place, seen), note)
            for note in measures[other[0]].iterfind("note")
            for seen in [where(note)]
            if place and seen and (kind == "slur" or _pitch(note) == _pitch(other[1]))
        ]
        if near:
            _put_on(min(near, key=lambda each: each[0])[1], other[2], kind)
        else:
            _take_off(mine, kind)


def _take_off(end: End, kind: str) -> None:
    """Take one end of a slur or a tie off its note."""
    _at, note, mark = end
    for notations in note.findall("notations"):
        if mark in list(notations):
            notations.remove(mark)
            if len(notations) == 0:
                note.remove(notations)
    if kind == "tied":
        for tie in note.findall("tie"):
            if tie.get("type") == mark.get("type"):
                note.remove(tie)


def _put_on(note: ElementTree.Element, mark: ElementTree.Element, kind: str) -> None:
    """Put a copy of one end of a slur or a tie on a note, unless it has one like it."""
    notations = note.find("notations")
    if notations is None:
        notations = ElementTree.SubElement(note, "notations")
    if any(
        each.get("type") == mark.get("type") and each.get("number") == mark.get("number")
        for each in notations.iterfind(kind)
    ):
        return
    notations.append(copy.deepcopy(mark))
    kinds = [tie.get("type") for tie in note.findall("tie")]
    if kind == "tied" and mark.get("type") not in kinds:
        tie = ElementTree.Element("tie", type=mark.get("type", "stop"))
        after = [at for at, each in enumerate(note) if each.tag in ("pitch", "duration", "rest")]
        note.insert(after[-1] + 1 if after else 0, tie)
