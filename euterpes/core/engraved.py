"""What comes back from an outside engraver (LilyPond): its problems and its click links.

LilyPond reports mistakes as ``file:line:column: error: message`` and, with point-and-click on,
writes ``textedit://file:line:char:column`` links into its SVG pages. Both are read here as plain
text, so they can be tested without LilyPond and shown by any interface.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ElementTree
from dataclasses import dataclass
from urllib.parse import unquote

from euterpes.core.importers.untrusted import parse_xml
from euterpes.core.text import MarkedError

MAX_OUTPUT_CHARS = 20000
"""How much of the engraver's own words are kept: enough to read, never a flood."""

MAX_PAGE_BYTES = 64 * 1024 * 1024
"""The largest single page or file accepted from the engraver."""

MAX_PAGES = 200
"""The most pages accepted from one run."""


@dataclass(frozen=True, slots=True)
class Problem:
    """One mistake the engraver pointed at: a line and a column, both from 1, and its words."""

    line: int
    column: int
    kind: str
    message: str


class EngravingError(Exception):
    """The engraver is missing, ran out of time, or rejected the text.

    Attributes:
        problems: The mistakes that point into the user's text, when the engraver gave any.
        output: The engraver's own words, trimmed, for showing as they are.
    """

    def __init__(self, message: str, problems: tuple[Problem, ...] = (), output: str = "") -> None:
        super().__init__(message)
        self.problems = problems
        self.output = output or message


_PROBLEM = re.compile(
    r"^(?P<file>.+?):(?P<line>\d+):(?P<column>\d+): "
    r"(?P<kind>fatal error|programming error|error|warning)?:? ?(?P<message>.*)$"
)


def parse_problems(output: str, filename: str) -> tuple[Problem, ...]:
    """The mistakes in the engraver's words that point into the file called ``filename``."""
    found = []
    for text in output.splitlines():
        match = _PROBLEM.match(text.strip())
        if not match:
            continue
        name = match["file"].replace("\\", "/").rsplit("/", 1)[-1]
        if name != filename:
            continue
        found.append(
            Problem(
                int(match["line"]),
                int(match["column"]),
                match["kind"] or "error",
                match["message"],
            )
        )
    return tuple(found)


_CODE = re.compile(r"\\include\b|[#$]\s*\(|\\displayScheme|\\scheme")


def runs_code(text: str) -> bool:
    """Whether a score reads other files or holds Scheme, which LilyPond would run as code."""
    return _CODE.search(text) is not None


def offset_at(text: str, line: int, column: int) -> int:
    """The offset in ``text`` of a line (from 1) and column (from 0), kept inside that line."""
    start = 0
    for _ in range(line - 1):
        newline = text.find("\n", start)
        if newline < 0:
            return len(text)
        start = newline + 1
    end = text.find("\n", start)
    end = len(text) if end < 0 else end
    return min(start + max(column, 0), end)


@dataclass(frozen=True, slots=True)
class Link:
    """A place on an SVG page (in its own units) that LilyPond ties to a spot in the text."""

    x: float
    y: float
    line: int
    column: int


_TEXTEDIT = re.compile(r"^textedit://(?P<file>.*):(?P<line>\d+):(?P<char>\d+):(?P<column>\d+)$")
_OPERATION = re.compile(r"(translate|scale)\s*\(([^)]*)\)")


def _numbers(text: str) -> list[float]:
    return [float(part) for part in re.split(r"[\s,]+", text.strip()) if part]


def _transformed(
    matrix: tuple[float, float, float, float], attribute: str | None
) -> tuple[float, float, float, float]:
    """The scale and offset after a ``transform`` made of translations and scalings."""
    sx, sy, tx, ty = matrix
    for name, arguments in _OPERATION.findall(attribute or ""):
        values = _numbers(arguments)
        if not values:
            continue
        if name == "translate":
            tx += sx * values[0]
            ty += sy * (values[1] if len(values) > 1 else 0.0)
        else:
            sx *= values[0]
            sy *= values[1] if len(values) > 1 else values[0]
    return sx, sy, tx, ty


class _UnreadablePageError(MarkedError):
    """A page that is not well-formed XML or declares entities: it gives no links."""


def _href(element: ElementTree.Element) -> str:
    for key, value in element.attrib.items():
        if key == "href" or key.endswith("}href"):
            return value
    return ""


def _anchor(
    element: ElementTree.Element, matrix: tuple[float, float, float, float]
) -> tuple[float, float]:
    """Where a link's picture starts: the first moved element inside it, else the link itself."""
    for child in element:
        if "transform" in child.attrib:
            _sx, _sy, tx, ty = _transformed(matrix, child.attrib["transform"])
            return tx, ty
        found = _anchor(child, matrix)
        if found != (matrix[2], matrix[3]):
            return found
    return matrix[2], matrix[3]


def _walk(
    element: ElementTree.Element,
    matrix: tuple[float, float, float, float],
    filename: str,
    found: list[Link],
) -> None:
    matrix = _transformed(matrix, element.attrib.get("transform"))
    if element.tag.rsplit("}", 1)[-1] == "a":
        match = _TEXTEDIT.match(unquote(_href(element)))
        if match and match["file"].replace("\\", "/").rsplit("/", 1)[-1] == filename:
            x, y = _anchor(element, matrix)
            found.append(Link(x, y, int(match["line"]), int(match["char"])))
    for child in element:
        _walk(child, matrix, filename, found)


def text_links(svg: bytes | str, filename: str) -> tuple[Link, ...]:
    """The point-and-click links of one SVG page that point into the file ``filename``.

    A link's place is where its picture is moved to, which for a note is its head, so finding
    the nearest link to a click finds the note. An unreadable page gives no links.
    """
    data = svg.encode("utf-8") if isinstance(svg, str) else svg
    try:  # entity tricks can blow a page up; LilyPond never writes them, so they are refused
        root = parse_xml(data, _UnreadablePageError)
    except _UnreadablePageError:
        return ()
    found: list[Link] = []
    _walk(root, (1.0, 1.0, 0.0, 0.0), filename, found)
    return tuple(found)


def nearest_link(links: tuple[Link, ...], x: float, y: float, reach: float) -> Link | None:
    """The link closest to a point, if it is within ``reach``."""
    best: tuple[float, Link] | None = None
    for link in links:
        distance = (link.x - x) ** 2 + (link.y - y) ** 2
        if distance <= reach * reach and (best is None or distance < best[0]):
            best = (distance, link)
    return best[1] if best else None
