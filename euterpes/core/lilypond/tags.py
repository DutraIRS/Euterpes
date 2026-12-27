r"""Music with tags on it: what ``\keepWithTag`` and ``\removeWithTag`` leave of it.

``\tag #'print { ... }`` names a piece of music; the names then choose which pieces a score has.
"""

from __future__ import annotations

from dataclasses import dataclass, fields, replace
from typing import Any

from euterpes.core.lilypond.syntax import (
    LeftOutNode,
    ModeNode,
    Node,
    NoteNode,
    PitchMode,
    SequentialNode,
    TagNode,
    TransposeNode,
    Unheard,
)


@dataclass(frozen=True, slots=True)
class TagChoice:
    r"""One ``\keepWithTag`` or ``\removeWithTag``.

    Attributes:
        keep: Whether the pieces of these names are kept, not removed.
        names: The names given.
        groups: The names that belong together, as each ``\tagGroup`` so far says.
    """

    keep: bool
    names: frozenset[str]
    groups: tuple[frozenset[str], ...] = ()

    def leaves_out(self, tags: frozenset[str]) -> bool:
        """Whether a piece with these tags is left out.

        To keep a name leaves out the other names of its group; those of no group are one.
        """
        if not self.keep:
            return bool(tags & self.names)
        groups = {self._group(name) for name in self.names}
        return not tags & self.names and any(self._group(tag) in groups for tag in tags)

    def _group(self, name: str) -> int | None:
        return next((n for n, group in enumerate(self.groups) if name in group), None)


@dataclass(frozen=True, slots=True)
class TagAddition:
    r"""One ``\pushToTag`` or ``\appendToTag``: music put first or last in what has a name.

    Attributes:
        names: The names it is added to.
        music: What is added.
        last: Whether it is put last, not first.
        sign: Whether it is a sign alone (``->``), which goes on the note or chord of that name.
    """

    names: frozenset[str]
    music: Node
    last: bool
    sign: bool = False

    def added(self, body: Node | None) -> Node | None:
        """What a piece of that name holds, with the music added.

        A sign put last on a chord is not printed, as in LilyPond 2.26.
        """
        if body is None:
            return self.music
        if self.sign:
            lost = self.last and isinstance(body, NoteNode) and body.chord
            return body if lost else SequentialNode(body.span, (body, self.music))
        items = (body, self.music) if self.last else (self.music, body)
        return SequentialNode(body.span, items)


def changed(music: Node, change: TagChoice | TagAddition) -> Node | None:
    """The music with a choice or an addition made in it; None if nothing of it is left."""
    return _Changing(change).node(music, False)


class _Changing:
    """One walk over music. What a name used twice stands for is changed once."""

    def __init__(self, change: TagChoice | TagAddition) -> None:
        self._change = change
        self._done: dict[tuple[int, bool], Node | None] = {}

    def node(self, node: Node, relative: bool) -> Node | None:
        r"""A node changed. ``relative``: in a ``\relative`` of the music that is changed.

        There a piece left out is still what the next note is measured from.
        """
        key = (id(node), relative)
        if key not in self._done:
            self._done[key] = self._made(node, relative)
        return self._done[key]

    def _made(self, node: Node, relative: bool) -> Node | None:
        change = self._change
        if isinstance(node, TagNode):
            if isinstance(change, TagChoice) and change.leaves_out(node.names):
                return LeftOutNode(node.span, Unheard(node)) if relative else None
            if isinstance(change, TagAddition) and node.names & change.names:
                return replace(node, body=change.added(node.body))
        if isinstance(node, ModeNode | TransposeNode):
            relative = isinstance(node, ModeNode) and node.mode is PitchMode.RELATIVE
        new = {}
        for field in fields(node):
            held = getattr(node, field.name)
            made = self._value(held, relative)
            if made is not held:
                new[field.name] = made
        return replace(node, **new) if new else node

    def _value(self, held: Any, relative: bool) -> Any:
        """A field changed: a node, or the nodes of a tuple, those left out taken away."""
        if isinstance(held, Node):
            return self.node(held, relative)
        if not isinstance(held, tuple):
            return held
        made = [self._value(item, relative) for item in held]
        if len(made) == len(held) and all(a is b for a, b in zip(made, held, strict=True)):
            return held
        return tuple(item for item in made if item is not None)
