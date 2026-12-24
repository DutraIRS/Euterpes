r"""Where the bars of a score are written: which stretches of text hold which bars.

A bar is a stretch of music inside one pair of braces. It may be one stretch for a staff, or
one for each voice written on its own; a ``<< >>`` or a ``\tuplet`` that lies inside the bar
is part of its stretch. The stretches are found in the tree the parser makes of the text.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import TypeGuard

from euterpes.core.lilypond.document import Document
from euterpes.core.lilypond.lexer import significant
from euterpes.core.lilypond.parser import parse_tokens
from euterpes.core.lilypond.syntax import (
    BarCheckNode,
    CompressedNode,
    ContextNode,
    LyricsNode,
    ModeNode,
    Node,
    RepeatNode,
    SequentialNode,
    SimultaneousNode,
    TransposeNode,
    TupletNode,
)

Home = tuple[int, int]
"""A staff (its index) and a bar (its index)."""


@dataclass(frozen=True, slots=True)
class Stretch:
    """A piece of text that holds bars, and nothing of any other bar or unwanted staff.

    Attributes:
        start: The first offset of its music.
        end: The offset after its last note, the bar check that may follow left out.
        homes: The staff and bar of each note and rest in it.
    """

    start: int
    end: int
    homes: frozenset[Home]


class Places:
    """The tree of a document, with the staff and bar of every note and rest in it."""

    def __init__(self, document: Document) -> None:
        self._text = document.text
        self._root = parse_tokens(significant(document.tokens)).music
        bars = document.score.bars
        homes: dict[int, set[Home]] = defaultdict(set)
        for staff_index, staff in enumerate(document.score.staves):
            for voice in staff.voices:
                bar = 0
                for event in voice.events:
                    while bar + 1 < len(bars) and event.onset >= bars[bar].end:
                        bar += 1
                    if event.span is not None:
                        homes[event.span.start].add((staff_index, bar))
        self._leaves = homes
        self._found: dict[int, frozenset[Home]] = {}

    def homes(self, node: Node) -> frozenset[Home]:
        """The staff and bar of every note and rest written in a node."""
        known = self._found.get(id(node))
        if known is None:
            inner = [self.homes(child) for child in _children(node)]
            if inner:
                known = frozenset().union(*inner)
            else:
                known = frozenset(self._leaves.get(node.span.start, ()))
            self._found[id(node)] = known
        return known

    def stretches(self, wanted: Callable[[Home], bool]) -> list[Stretch]:
        """The longest stretches of text whose every note is wanted, in the order written.

        Together they need not hold every wanted note: one tied up in a larger piece of text
        with an unwanted note is left out, and the edit that asked is refused when checked.
        """
        found: dict[tuple[int, int], Stretch] = {}
        if self._root is not None:
            for stretch in self._walk(self._root, wanted, set()):
                found[(stretch.start, stretch.end)] = stretch
        return [found[key] for key in sorted(found)]

    def _walk(
        self, node: Node, wanted: Callable[[Home], bool], seen: set[int]
    ) -> Iterator[Stretch]:
        if id(node) in seen:  # a variable used twice is written once
            return
        seen.add(id(node))
        if isinstance(node, SequentialNode):
            yield from self._runs(node, wanted, seen)
            return
        for child in _children(node):
            yield from self._walk(child, wanted, seen)

    def _runs(
        self, node: SequentialNode, wanted: Callable[[Home], bool], seen: set[int]
    ) -> Iterator[Stretch]:
        """The stretches among the items of one pair of braces."""
        run: list[Node] = []
        for item in node.items:
            homes = self.homes(item)
            if not homes:
                continue  # a command or a bar check: it does not end a stretch
            if all(wanted(home) for home in homes) and self._whole(item, node):
                run.append(item)
                continue
            if run:
                yield self._stretch(run)
                run = []
            yield from self._walk(item, wanted, seen)
        if run:
            yield self._stretch(run)

    def _whole(self, item: Node, braces: Node) -> bool:
        r"""Whether an item of some braces may be cut out as it stands.

        Not the music of ``\relative`` and the like, nor what a name stands for: those are
        written elsewhere, or must stay where they are.
        """
        if isinstance(item, CompressedNode | ContextNode | ModeNode | TransposeNode):
            return False
        inside = braces.span.start <= item.span.start and item.span.end <= braces.span.end
        return inside and not self._text[: item.span.start].rstrip().endswith("=")

    def _stretch(self, run: list[Node]) -> Stretch:
        homes = frozenset().union(*(self.homes(item) for item in run))
        return Stretch(run[0].span.start, run[-1].span.end, homes)

    def boundary(self, staff: int, bar: int) -> list[int]:
        """Where new music goes so that it comes before bar ``bar`` of a staff.

        One offset for each voice written on its own there. Past the last bar, the place
        after the staff's music and the bar check that may close it.
        """
        found: list[int] = []
        if self._root is not None:
            self._boundary(self._root, staff, bar, found)
        return sorted(set(found))

    def _boundary(self, node: Node, staff: int, bar: int, found: list[int]) -> None:
        if _sung(node):  # music with its lyrics: the place is inside the music
            self._boundary(node.items[0], staff, bar, found)
        elif isinstance(node, SequentialNode):
            self._boundary_in(node, staff, bar, found)
            return
        children = [child for child in _children(node) if self._bars(child, staff)]
        if not children:
            return
        later = [c for c in children if max(self._bars(c, staff)) >= bar]
        if isinstance(node, SimultaneousNode):
            # Every voice or staff that goes on; past the end, those that reach it.
            longest = max(max(self._bars(c, staff)) for c in children)
            chosen = later or [c for c in children if max(self._bars(c, staff)) == longest]
        else:  # one after the other: a repeat's body, then its endings
            chosen = later[:1] or children[-1:]
        for child in chosen:
            self._boundary(child, staff, bar, found)

    def _boundary_in(self, node: SequentialNode, staff: int, bar: int, found: list[int]) -> None:
        last: int | None = None
        for index, item in enumerate(node.items):
            bars = self._bars(item, staff)
            if not bars:
                continue
            if min(bars) >= bar and (last is not None or min(bars) == bar):
                found.append(item.span.start)
                return
            if max(bars) >= bar:
                self._boundary(item, staff, bar, found)
                return
            last = index
        if last is None:
            return
        if self._structure(node.items[last], node):  # go on writing inside it, not after it
            self._boundary(node.items[last], staff, bar, found)
            return
        end = node.items[last].span.end
        for item in node.items[last + 1 :]:
            if not isinstance(item, BarCheckNode):
                break
            end = item.span.end
        found.append(end)

    def _structure(self, item: Node, braces: Node) -> bool:
        """Whether text written after an item would fall outside the music it holds."""
        return _sung(item) or not self._whole(item, braces)

    def _bars(self, node: Node, staff: int) -> set[int]:
        return {bar for home_staff, bar in self.homes(node) if home_staff == staff}


def _sung(node: Node) -> TypeGuard[SequentialNode]:
    r"""Whether a node is music with the lyrics after it (``music \addlyrics { ... }``)."""
    return isinstance(node, SequentialNode) and any(
        isinstance(item, LyricsNode) for item in node.items
    )


def _children(node: Node) -> tuple[Node, ...]:
    """The pieces of music a node holds; none for a note, a rest or a command."""
    if isinstance(node, SequentialNode):
        return node.items
    if isinstance(node, SimultaneousNode):
        return tuple(item for group in node.groups for item in group)
    if isinstance(node, RepeatNode):
        return tuple(child for child in (node.body, *node.alternatives) if child is not None)
    if isinstance(node, ContextNode | ModeNode | TransposeNode | TupletNode):
        return (node.body,) if node.body is not None else ()
    body = getattr(node, "body", None)
    return (body,) if isinstance(body, Node) else ()
