"""Annotations drawn over a score and saved beside its LilyPond text."""

from __future__ import annotations

import base64
import itertools
import json
import math
import re
import statistics
import struct
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import TYPE_CHECKING, Any

from euterpes.core.files import write_safely

if TYPE_CHECKING:
    from euterpes.core.engraving import Layout


@dataclass(frozen=True, slots=True)
class Annotation:
    """A freehand stroke or text label in staff-space coordinates."""

    number: int
    kind: str
    points: tuple[tuple[float, float], ...]
    text: str = ""
    pane: int = 0
    image: str = ""
    anchor: int | None = None
    origin: tuple[float, float] = (0.0, 0.0)
    colour: str = ""
    width: float = 0.18
    opacity: float = 1.0

    def json(self) -> dict[str, Any]:
        """Return the JSON representation."""
        return {
            "number": self.number,
            "kind": self.kind,
            "points": [[x, y] for x, y in self.points],
            "text": self.text,
            "pane": self.pane,
            "image": self.image,
            "anchor": self.anchor,
            "origin": list(self.origin),
            "colour": self.colour,
            "width": self.width,
            "opacity": self.opacity,
        }

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> Annotation:
        """Read an annotation from its JSON representation."""
        if not isinstance(data, dict):
            raise ValueError("an annotation must be an object")
        origin_x, origin_y = data.get("origin", (0.0, 0.0))
        item = cls(
            int(data["number"]),
            str(data["kind"]),
            tuple((float(x), float(y)) for x, y in data["points"]),
            str(data.get("text", "")),
            int(data.get("pane", 0)),
            str(data.get("image", "")),
            int(data["anchor"]) if data.get("anchor") is not None else None,
            (float(origin_x), float(origin_y)),
            str(data.get("colour", "")),
            float(data.get("width", 0.18)),
            float(data.get("opacity", 1.0)),
        )
        if item.kind not in ("ink", "text", "latex") or not item.points:
            raise ValueError("an annotation needs a supported kind and at least one point")
        if item.kind == "latex" and not item.image:
            raise ValueError("a LaTeX annotation needs its rendered image")
        if not (0 < item.width <= 4 and 0 <= item.opacity <= 1):
            raise ValueError("invalid annotation pen width or opacity")
        if item.colour and not re.fullmatch(r"#[0-9a-fA-F]{6}", item.colour):
            raise ValueError("invalid annotation pen colour")
        return item


def annotation_path(path: Path) -> Path:
    """The sidecar beside a score."""
    return path.with_name(path.name + ".annotations.json")


def parse_annotations(text: str) -> list[Annotation]:
    """Read and validate a JSON list of annotations."""
    data = json.loads(text)
    if not isinstance(data, list):
        raise ValueError("annotations must be a list")
    return [Annotation.from_json(item) for item in data]


def read_annotations(path: Path) -> list[Annotation]:
    """Read a score's sidecar, or return an empty list if there is none."""
    sidecar = annotation_path(path)
    if not sidecar.is_file():
        return []
    try:
        return parse_annotations(sidecar.read_text(encoding="utf-8"))
    except (ValueError, KeyError, TypeError) as error:
        raise ValueError(f"invalid annotations in {sidecar}: {error}") from error


def write_annotations(path: Path, annotations: list[Annotation]) -> None:
    """Write a score's annotations to its sidecar; a score with none has no sidecar."""
    if not annotations:
        annotation_path(path).unlink(missing_ok=True)
        return
    write_safely(
        annotation_path(path), json.dumps([item.json() for item in annotations], indent=2) + "\n"
    )


_WORD_GAP = (2.0, 1.0)
"""How far apart, across and down, two strokes of one piece of writing may be, in staff spaces."""


def written_together(items: Sequence[Annotation], number: int) -> list[Annotation]:
    """The freehand strokes that make one piece of writing with stroke ``number``.

    Strokes on its page that are close to it, or to one already taken, as the letters and
    words of a phrase are. ``items`` are given where they show.
    """
    strokes = [item for item in items if item.kind == "ink"]
    taken = [item for item in strokes if item.number == number]
    left = [item for item in strokes if item.number != number]
    for near in taken:  # grows as it is read
        close = [other for other in left if other.pane == near.pane and _close(near, other)]
        taken.extend(close)
        left = [other for other in left if other not in close]
    return taken


def written_lines(strokes: Sequence[Annotation]) -> list[list[Annotation]]:
    """The strokes of a piece of writing line by line, from the top.

    The tallest strokes say where the lines are; a dot or an accent goes to the nearest one.
    """
    lines: list[list[Annotation]] = []
    for stroke in sorted(strokes, key=lambda item: _bounds(item)[1] - _bounds(item)[3]):
        _left, top, _right, bottom = _bounds(stroke)
        middle = (top + bottom) / 2
        for line in lines:
            boxes = [_bounds(item) for item in line]
            high, low = min(box[1] for box in boxes), max(box[3] for box in boxes)
            reach = max((low - high) / 4, 0.5)
            if high - reach <= middle <= low + reach:
                line.append(stroke)
                break
        else:
            lines.append([stroke])
    return sorted(lines, key=lambda line: min(_bounds(item)[1] for item in line))


_SPARSE = 0.2
"""Writing whose usual gap between letters is wider than this share of its height is sparse."""
_LETTER_GAP = 0.15
"""The widest gap kept between two letters of sparse writing, in heights of the line."""
_WORD_GAP_HEIGHTS = (0.45, 0.4)
"""A gap wider than the first is a space between words, and is set to the second."""
_WORD_GAP_TIMES = 2.0
"""And a space is a gap this many times the usual one."""


def tightened(strokes: Sequence[Annotation]) -> list[Annotation]:
    """A line of writing with the wide gaps between its letters closed, as the reader likes it.

    Writing done with a mouse is spread out: a reader of print takes each letter for a word.
    Writing whose usual gap is wider than a fifth of its height has its letter gaps narrowed and
    its spaces between words set to a fixed width; any other writing is returned as it is.
    """
    if not strokes:
        return []
    spans = sorted((min(x for x, _y in s.points), max(x for x, _y in s.points)) for s in strokes)
    joined = [list(spans[0])]
    for left, right in spans[1:]:
        if left <= joined[-1][1]:
            joined[-1][1] = max(joined[-1][1], right)
        else:
            joined.append([left, right])
    gaps = [after[0] - before[1] for before, after in itertools.pairwise(joined)]
    ys = [y for s in strokes for _x, y in s.points]
    height = max(max(ys) - min(ys), 1.0)
    usual = statistics.median(gaps) if gaps else 0.0
    if usual <= _SPARSE * height:
        return list(strokes)
    wide, space = _WORD_GAP_HEIGHTS
    shifts = [0.0]
    for gap in gaps:
        is_space = gap > max(_WORD_GAP_TIMES * usual, wide * height)
        kept = space * height if is_space else min(gap, _LETTER_GAP * height)
        shifts.append(shifts[-1] + kept - gap)
    moved = []
    for stroke in strokes:
        left = min(x for x, _y in stroke.points)
        shift = shifts[max(i for i, span in enumerate(joined) if span[0] <= left)]
        moved.append(replace(stroke, points=tuple((x + shift, y) for x, y in stroke.points)))
    return moved


def _bounds(item: Annotation) -> tuple[float, float, float, float]:
    """A stroke's left, top, right and bottom."""
    xs, ys = zip(*item.points, strict=True)
    return min(xs), min(ys), max(xs), max(ys)


def _close(one: Annotation, other: Annotation) -> bool:
    a, b = _bounds(one), _bounds(other)
    across, down = _WORD_GAP
    return (
        a[0] <= b[2] + across
        and b[0] <= a[2] + across
        and a[1] <= b[3] + down
        and b[1] <= a[3] + down
    )


def anchored(
    item: Annotation, layout: Layout, within: tuple[float, float] = (-math.inf, math.inf)
) -> Annotation:
    """Remember the nearest event's position so the mark follows it on reflow.

    ``within`` are the heights the mark's page holds. A mark in the blank of a page is tied to
    a note of that page, not to a nearer one of the next; on a page with no note, to none.
    """
    item = replace(item, anchor=None, origin=(0.0, 0.0))
    low, high = within
    boxes = [
        (number, box)
        for number, box in layout.boxes.items()
        if low <= (box.top + box.bottom) / 2 <= high
    ]
    if not item.points or not boxes:
        return item
    x, y = item.points[0]
    number, box = min(
        boxes,
        key=lambda pair: (
            ((pair[1].left + pair[1].right) / 2 - x) ** 2
            + ((pair[1].top + pair[1].bottom) / 2 - y) ** 2
        ),
    )
    return replace(
        item, anchor=number, origin=((box.left + box.right) / 2, (box.top + box.bottom) / 2)
    )


def positioned(item: Annotation, layout: Layout) -> Annotation:
    """Place an annotation at its anchor in the current layout."""
    box = layout.boxes.get(item.anchor) if item.anchor is not None else None
    if box is None:
        return item
    dx = (box.left + box.right) / 2 - item.origin[0]
    dy = (box.top + box.bottom) / 2 - item.origin[1]
    return replace(item, points=tuple((x + dx, y + dy) for x, y in item.points))


def height_on_page(item: Annotation, layout: Layout) -> float:
    """The height that says which page a mark is on: its note's, or else its own.

    Its own cannot say by itself: the blank at the foot of a page has the heights of the music
    on the next one.
    """
    box = layout.boxes.get(item.anchor) if item.anchor is not None else None
    return (box.top + box.bottom) / 2 if box is not None else item.points[0][1]


def extent(
    items: Sequence[Annotation],
    layout: Layout,
    text_width: Callable[[str, float], float] | None = None,
) -> tuple[float, float, float, float]:
    """Bounds of the layout and its positioned annotations in staff spaces."""
    left, top, right, bottom = 0.0, 0.0, layout.width, layout.height
    for raw in items:
        item = positioned(raw, layout)
        xs, ys = zip(*item.points, strict=True)
        if item.kind == "ink":
            pad = item.width / 2
            bounds = min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad
        elif item.kind == "text":
            lines = item.text.split("\n")
            width = max(
                (text_width(line, 1.5) if text_width else len(line) * 1.5) for line in lines
            )
            bounds = xs[0], ys[0], xs[0] + width, ys[0] + len(lines) * 2.0
        else:
            data = base64.b64decode(item.image, validate=True)
            if not data.startswith(b"\x89PNG\r\n\x1a\n") or len(data) < 24:
                raise ValueError("invalid LaTeX annotation image")
            width, height = struct.unpack(">II", data[16:24])
            bounds = xs[0], ys[0], xs[0] + width * 1.5 / 20, ys[0] + height * 1.5 / 20
        left, top = min(left, bounds[0]), min(top, bounds[1])
        right, bottom = max(right, bounds[2]), max(bottom, bounds[3])
    return left, top, right, bottom
