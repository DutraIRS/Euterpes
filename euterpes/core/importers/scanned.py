r"""Putting right what a recognition engine gets wrong in a scanned page.

An engine reads the music's symbols, not always the page. Two things it leaves out or invents
can be put right from the words a PDF holds as text:

- the titles at the head of the page: title, subtitle, composer and catalogue number;
- a dashed line after ``cresc.`` or ``dim.``, whose dashes are read as tenuto marks.

It also calls a part it cannot name "Voice", which no one wrote.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass, replace

from euterpes.core.model import Event, EventKind, Score, Staff, Voice

UNNAMED = frozenset({"Voice"})
"""The names an engine gives a part it knows nothing about."""

DASH_GAP = 4
"""The most notes between two tenuto marks read from one dashed line."""

DASHES = 3
"""The fewest tenuto marks, close together, taken for a dashed line."""

HEAD_SHARE = 0.3
"""The titles of a page stand in this share of its height, from the top."""

_CATALOGUE = re.compile(
    r"(BWV|Op\.?|Opus|KV|K\.?|Hob\.?|D\.?|RV|WoO|HWV|TWV|BuxWV|S\.|L\.)\s*[0-9IVXL]", re.IGNORECASE
)


@dataclass(frozen=True, slots=True)
class PageLine:
    """One line of words on a page.

    Attributes:
        text: The words.
        size: The size of the letters, in points.
        left: Where the line starts, as a share of the page's width.
        right: Where it ends, the same way.
        top: How far down the page it stands, as a share of its height.
    """

    text: str
    size: float
    left: float
    right: float
    top: float


def titles(lines: Sequence[PageLine]) -> dict[str, str]:
    """The header fields the head of a first page holds, as far as they can be told apart.

    The title is the largest centred line, the subtitle the centred line under it, the
    composer the line set against the right margin, the catalogue number one such as
    ``BWV 1067`` or ``Op. 9``.
    """
    head = sorted(
        (line for line in lines if line.top < HEAD_SHARE and line.text.strip()),
        key=lambda line: line.top,
    )
    centred = [line for line in head if abs((line.left + line.right) / 2 - 0.5) < 0.08]
    if not centred:
        return {}
    title = max(centred, key=lambda line: line.size)
    found = {"title": title.text.strip()}
    under = [line for line in centred if title.top < line.top < title.top + 0.08]
    if under:
        found["subtitle"] = under[0].text.strip()
    for line in head:
        words = line.text.strip()
        if _CATALOGUE.match(words):
            found.setdefault("opus", words)
        elif line.right > 0.8 and line.left > 0.45 and line.top > title.top:
            found.setdefault("composer", words)
    return found


def tidy(score: Score, lines: Sequence[PageLine]) -> Score:
    """A scanned score with its titles, without invented names and misread dashes."""
    header = {
        name: words
        for name, words in score.header
        if not name.startswith("source-")  # the engine's notes: a folder of this computer
    }
    for name, words in titles(lines).items():
        header.setdefault(name, words)
    written = " ".join(line.text for line in lines).lower()
    kinds = [kind for kind in ("cresc", "dim") if kind in written]
    staves = tuple(_tidy_staff(staff, kinds) for staff in score.staves)
    return replace(score, header=tuple(header.items()), staves=staves)


def _tidy_staff(staff: Staff, kinds: Sequence[str]) -> Staff:
    voices = staff.voices
    if kinds:  # the page has dashed lines: tenuto marks in a row are their dashes
        only = kinds[0] if len(kinds) == 1 else ""
        voices = tuple(_without_dashes(voice, only) for voice in voices)
    name = "" if staff.instrument in UNNAMED else staff.instrument
    return replace(staff, instrument=name, voices=voices)


def _without_dashes(voice: Voice, kind: str) -> Voice:
    """A voice without the tenuto marks that were a dashed line.

    With ``kind`` (``cresc`` or ``dim``) the line is put back as the hairpin written in words,
    from the note before its first dash to the note of its last, or the dynamic that ends it.
    """
    events = list(voice.events)
    notes = [index for index, event in enumerate(events) if event.kind is EventKind.NOTE]
    clusters: list[list[int]] = []
    for place, index in enumerate(notes):
        if "tenuto" not in events[index].articulations:
            continue
        near = bool(clusters) and place - clusters[-1][-1] <= DASH_GAP
        # A dynamic ends a dashed line: dashes after it are another's.
        if near and not any(events[notes[p]].dynamic for p in range(clusters[-1][-1] + 1, place)):
            clusters[-1].append(place)
        else:
            clusters.append([place])
    for cluster in clusters:
        if len(cluster) < DASHES:
            continue
        for place in cluster:
            events[notes[place]] = _plain(events[notes[place]])
        if kind:
            _dashed(events, notes, cluster, kind)
    return replace(voice, events=tuple(events))


def _plain(event: Event) -> Event:
    return replace(event, articulations=tuple(a for a in event.articulations if a != "tenuto"))


def _dashed(events: list[Event], notes: list[int], cluster: list[int], kind: str) -> None:
    """Write the hairpin in words over a cluster of dashes, where no other hairpin runs."""
    first = max(cluster[0] - 1, 0)
    after = range(cluster[-1], min(cluster[-1] + DASH_GAP + 1, len(notes)))
    last = next((p for p in after if events[notes[p]].dynamic), cluster[-1])
    inside = [events[notes[p]] for p in range(first, last + 1)]
    if any(event.hairpin_start or event.hairpin_end for event in inside):
        return
    events[notes[first]] = replace(events[notes[first]], hairpin_start=kind, hairpin_text=True)
    events[notes[last]] = replace(events[notes[last]], hairpin_end=True)
