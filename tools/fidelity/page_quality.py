r"""Measures of a page's default quality: collisions, ink off the paper and lines.

A score is laid out with Euterpes' engraver and, from what the engraver would draw, this counts
the pairs of things whose ink overlaps and should not (a fingering on a note head, two words
over each other, a slur through a dynamic), the things drawn outside the width given, and the
lines of music with how full the last one is. It measures only; it changes nothing.

    python tools/fidelity/page_quality.py FILE.ly [FILE.ly]... [--width 100] [--json OUT.json]

A folder stands for the ``*.ly`` files in it, not those ending ``.read.ly``.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from euterpes.core.engraving import LayoutOptions, layout_score
from euterpes.core.engraving.canvas import ink_box
from euterpes.core.engraving.layout import Layout
from euterpes.core.engraving.primitives import Curve, Glyph, Text
from euterpes.core.lilypond.document import book

MARGIN = 0.1
"""How far each side of a box is pulled in before two boxes are said to overlap, in spaces."""

_EXEMPT = frozenset(
    {
        ("head", "head"),
        ("accidental", "head"),
        ("accidental", "accidental"),
        ("clef", "time"),
        ("curve", "head"),
        ("accidental", "curve"),
    }
)
_SCRIPTS = ("artic", "ornament", "fermata", "breathMark", "strings", "keyboardPedal", "caesura")
_Box = tuple[float, float, float, float]


@dataclass(frozen=True)
class Quality:
    """What one score's default layout measures.

    Attributes:
        lines: How many lines of music.
        collisions: How many pairs of things overlap that should not, by the pair of classes.
        off_paper: How many things reach outside the width.
        last_line_fill: The last line's width as a share of the first's; None for one line.
    """

    lines: int
    collisions: dict[str, int]
    off_paper: int
    last_line_fill: float | None


def _glyph_class(name: str) -> str | None:
    kinds = (
        ("head", name.startswith("notehead")),
        ("accidental", name.startswith("accidental")),
        ("rest", name.startswith("rest")),
        ("clef", name.endswith("Clef") or "Clef8" in name or "ClefChange" in name),
        ("time", name.startswith("timeSig")),
        ("dynamic", name.startswith("dynamic")),
        ("script", name.startswith(_SCRIPTS)),
        ("finger", name.startswith("fingering")),
    )
    return next((kind for kind, holds in kinds if holds), None)


def class_of(item: object) -> str | None:
    """The class a primitive is counted under, or None when it is never counted."""
    if isinstance(item, Glyph):
        return _glyph_class(item.name)
    if isinstance(item, Text):
        return "text" if item.text.strip() else None
    if isinstance(item, Curve):
        return "curve"
    return None


def _points(curve: Curve) -> list[tuple[float, float]]:
    """Seventeen points along a cubic Bezier, from its start to its end."""
    found = []
    for step in range(17):
        t = step / 16
        u = 1 - t
        weights = (u**3, 3 * u * u * t, 3 * u * t * t, t**3)
        corners = (curve.start, curve.control1, curve.control2, curve.end)
        found.append(
            (
                sum(w * p[0] for w, p in zip(weights, corners, strict=True)),
                sum(w * p[1] for w, p in zip(weights, corners, strict=True)),
            )
        )
    return found


def _shrunk(box: _Box) -> _Box:
    def pulled(low: float, high: float) -> tuple[float, float]:
        if high - low < 2 * MARGIN:
            middle = (low + high) / 2
            return middle, middle
        return low + MARGIN, high - MARGIN

    left, right = pulled(box[0], box[1])
    top, bottom = pulled(box[2], box[3])
    return left, right, top, bottom


def _hull(item: object) -> _Box | None:
    """The box of a primitive, a curve's being the least box round its points."""
    if isinstance(item, Curve):
        points = _points(item)
        xs, ys = [p[0] for p in points], [p[1] for p in points]
        return min(xs), max(xs), min(ys), max(ys)
    if isinstance(item, (Glyph, Text)):
        return ink_box(item)
    return None


def _same_event(one: object, two: object) -> bool:
    return (
        isinstance(one, Glyph)
        and isinstance(two, Glyph)
        and one.event_id is not None
        and one.event_id == two.event_id
    )


def _curve_hits(curve: Curve, box: _Box) -> bool:
    left, right, top, bottom = _shrunk(box)
    return any(left <= x <= right and top <= y <= bottom for x, y in _points(curve)[1:16])


def _boxes_meet(one: _Box, two: _Box) -> bool:
    a, b = _shrunk(one), _shrunk(two)
    return a[0] < b[1] and b[0] < a[1] and a[2] < b[3] and b[2] < a[3]


def _pair(one: object, two: object) -> tuple[str, str] | None:
    """The sorted classes of two primitives that may collide, or None when they cannot."""
    first, second = class_of(one), class_of(two)
    if first is None or second is None:
        return None
    pair = (first, second) if first <= second else (second, first)
    return None if pair in _EXEMPT else pair


def collide(one: object, two: object) -> bool:
    """Whether two primitives of a system overlap as they should not."""
    if _pair(one, two) is None or _same_event(one, two):
        return False
    curves = [item for item in (one, two) if isinstance(item, Curve)]
    if len(curves) == 2:
        return False
    if curves:
        other = two if curves[0] is one else one
        box = ink_box(other) if isinstance(other, (Glyph, Text)) else None
        return box is not None and _curve_hits(curves[0], box)
    first, second = ink_box(one), ink_box(two)  # type: ignore[arg-type]
    return first is not None and second is not None and _boxes_meet(first, second)


def _collisions(items: Sequence[object]) -> Counter[str]:
    """Count the colliding pairs of one system, sweeping by left edge."""
    boxed = []
    for item in items:
        if class_of(item) is None:
            continue
        hull = _hull(item)
        if hull is not None:
            boxed.append((hull, item))
    boxed.sort(key=lambda each: each[0][0])
    found: Counter[str] = Counter()
    for at, (hull, item) in enumerate(boxed):
        for other_hull, other in boxed[at + 1 :]:
            if other_hull[0] > hull[1]:
                break
            pair = _pair(item, other)
            if pair is not None and collide(item, other):
                found["+".join(pair)] += 1
    return found


def _off_paper(items: Sequence[object], width: float) -> int:
    count = 0
    for item in items:
        box = _hull(item) if class_of(item) is not None else None
        if box is None and isinstance(item, (Glyph, Text)):
            box = ink_box(item)
        if box is not None and (box[0] < -0.5 or box[1] > width + 0.5):
            count += 1
    return count


def quality(layout: Layout) -> Quality:
    """Measure one laid-out score."""
    found: Counter[str] = Counter()
    off = 0
    for system in layout.systems:
        found += _collisions(system.items)
        off += _off_paper(system.items, layout.width)
    systems = layout.systems
    fill = None
    if len(systems) >= 2:
        first = systems[0].right - systems[0].left
        fill = (systems[-1].right - systems[-1].left) / first if first else None
    return Quality(len(systems), dict(found), off, fill)


def measure_file(path: Path, width: float) -> list[Quality]:
    """Lay out every score of a LilyPond file and measure each."""
    text = path.read_text(encoding="utf-8")
    return [quality(layout_score(score, LayoutOptions(width=width))) for score in book(text)]


def _files(paths: Sequence[Path]) -> list[Path]:
    found: list[Path] = []
    for path in paths:
        if path.is_dir():
            found += sorted(p for p in path.glob("*.ly") if not p.name.endswith(".read.ly"))
        else:
            found.append(path)
    return found


def _row(name: str, score: str, lines: int, collisions: int, off: int, fill: str) -> str:
    return f"{name:32} {score:>5} {lines:>6} {collisions:>11} {off:>10} {fill:>10}".rstrip()


def main(paths: Sequence[Path], width: float, as_json: Path | None) -> int:
    """Measure the files and print one line per score. Returns the exit code."""
    print(_row("file", "score", "lines", "collisions", "off paper", "last line"))
    rows: list[dict[str, object]] = []
    total: Counter[str] = Counter()
    failed = False
    for path in _files(paths):
        try:
            measured = measure_file(path, width)
        except Exception as error:
            print(f"{path.name}: could not be laid out: {error}")
            failed = True
            continue
        for number, one in enumerate(measured, 1):
            fill = "-" if one.last_line_fill is None else f"{one.last_line_fill:.0%}"
            print(
                _row(
                    path.name,
                    str(number),
                    one.lines,
                    sum(one.collisions.values()),
                    one.off_paper,
                    fill,
                )
            )
            total["lines"] += one.lines
            total["collisions"] += sum(one.collisions.values())
            total["off"] += one.off_paper
            total["scores"] += 1
            total.update({f"pair:{k}": v for k, v in one.collisions.items()})
            rows.append(
                {
                    "file": path.name,
                    "score": number,
                    "lines": one.lines,
                    "collisions": one.collisions,
                    "off_paper": one.off_paper,
                    "last_line_fill": one.last_line_fill,
                }
            )
    print(_row("all", str(total["scores"]), total["lines"], total["collisions"], total["off"], ""))
    pairs = [(k[5:], v) for k, v in total.most_common() if k.startswith("pair:")]
    if pairs:
        print("collisions by pair: " + ", ".join(f"{k} {v}" for k, v in pairs))
    if as_json is not None:
        as_json.parent.mkdir(parents=True, exist_ok=True)
        as_json.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
    return 1 if failed else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", type=Path, nargs="+")
    parser.add_argument("--width", type=float, default=100.0)
    parser.add_argument("--json", type=Path, default=None)
    args = parser.parse_args()
    sys.exit(main(args.paths, args.width, args.json))
