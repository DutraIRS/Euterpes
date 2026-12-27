"""Engraving, primitive JSON, playback cursor, and file exports."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import struct
import tempfile
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass, replace
from fractions import Fraction
from pathlib import Path
from typing import Any, Protocol

from euterpes.core import carrier, naming, note_colours
from euterpes.core.anchors import renumbered
from euterpes.core.annotations import (
    Annotation,
    anchored,
    extent,
    parse_annotations,
    positioned,
)
from euterpes.core.conversion import losses
from euterpes.core.engraving import (
    Anchor,
    Curve,
    Glyph,
    Layout,
    LayoutOptions,
    Line,
    Picture,
    Polygon,
    Primitive,
    Spacing,
    System,
    Text,
    TextStyle,
    codepoint,
    layout_score,
)
from euterpes.core.engraving.layout import pinned_signs
from euterpes.core.engraving.pages import page_breaks, page_top
from euterpes.core.engraving.svg import write_svg
from euterpes.core.exporters import write_musicxml
from euterpes.core.latex_page import LatexPageError, block_page
from euterpes.core.lilypond import parse
from euterpes.core.model import Score, Section
from euterpes.core.page_scale import (
    DEFAULT_SPACE_MM,
    Margins,
    fit_page_layout,
    sheet_mm,
    staff_space_mm,
)
from euterpes.core.playback import performance
from euterpes.core.timing import Timeline
from euterpes.i18n import explained
from euterpes.mobile_runtime import current as _runtime_current
from euterpes.mobile_runtime import state
from euterpes.paths import (
    resource_path,
)

STAFF_SPACE_MM = DEFAULT_SPACE_MM
PAGES, SCROLL, FOLLOW = "pages", "scroll", "follow"
VIEWS = (PAGES, SCROLL, FOLLOW)
MP3_KBPS = 192
_SOUND_BLOCK = 1 << 20  # how much of a sound is read at a time: even, its samples two bytes
STRIP_RIM = 2.0
PICTURE_WIDTH = 120.0
_DIGITS = 3
_ANCHORS = {Anchor.LEFT: "l", Anchor.CENTRE: "c", Anchor.RIGHT: "r"}
_STYLES = {
    TextStyle.REGULAR: "r",
    TextStyle.BOLD: "b",
    TextStyle.ITALIC: "i",
    TextStyle.BOLD_ITALIC: "x",
}


class Measurer(Protocol):
    """Measures words in the font the app draws the score's text with (a Kotlin object)."""

    def width(self, text: str, size: float) -> float:
        """How wide ``text`` of a size is, both in staff spaces."""
        ...


@dataclass(frozen=True, slots=True)
class _Open:
    """The score shown: its text, what was read from it, and where its pictures are."""

    text: str
    score: Score
    timeline: Timeline
    folder: Path | None


@dataclass(frozen=True, eq=False, slots=True)
class _Identity:
    """Keep an object alive and compare it by identity, not its equality implementation."""

    value: object

    def __hash__(self) -> int:
        return id(self.value)

    def __eq__(self, other: object) -> bool:
        return isinstance(other, _Identity) and self.value is other.value


def _current() -> _Open:
    """Return the one score that is open."""
    return _runtime_current()


@dataclass(frozen=True, slots=True)
class Paper:
    """A sheet of paper and its blank rims, in millimetres."""

    width: float = 210.0
    height: float = 297.0
    margin: float = 20.0
    own: Margins | None = None
    """The rims the file sets, each its own; else ``margin`` on every side."""

    @property
    def margins(self) -> Margins:
        """The rim on each side."""
        return self.own or Margins.even(self.margin)

    def of_file(self, score: Score) -> Paper:
        r"""The sheet and margins the file's ``\paper`` sets, in place of these."""
        width, height = sheet_mm(score) or (self.width, self.height)
        return Paper(width, height, self.margin, Margins.of(score, self.margin))

    def spaces(self, space_mm: float = STAFF_SPACE_MM) -> tuple[float, float, Margins]:
        """Its width, height and margins in staff spaces."""
        rims = self.margins.each(lambda mm: mm / space_mm)
        return self.width / space_mm, self.height / space_mm, rims


@dataclass(frozen=True, slots=True)
class ScoreLook:
    """The choices of Options that change how the score is engraved and its notes named.

    Spaces are free room in staff spaces, with the desktop's usual values; ``accidentals`` and
    ``names`` are the reading aids that colour notes; ``spelling`` is how notes are named
    (``letters``, ``german`` or ``solfege``). ``repeat_instrument_names`` repeats a staff's
    full name on later lines where the file gives it no short name.
    """

    line_space: float = 6.0
    staff_space: float = 7.0
    title_gap: float = 1.2
    subtitle_gap: float = 0.6
    page_scale: int = 100
    repeat_instrument_names: bool = False
    accidentals: bool = False
    names: bool = False
    spelling: str = naming.LETTERS


def score_look(options: str = "{}") -> str:
    """Take the choices of Options from the next engraving on.

    ``options`` is :class:`ScoreLook`'s fields as JSON; a field left out has its usual value.
    """
    state().look = ScoreLook(**json.loads(options))
    return ""


def _named(name: str) -> str:
    return naming.named(name, state().look.spelling)


def _tints(score: Score) -> list[list[Any]]:
    """The notes the reading aids colour, as ``[event, note, key]``.

    Note -1 is the event's own parts (its stem and flag), coloured when all its notes take one
    colour.
    """
    notes = note_colours.note_keys(score, state().look.accidentals, state().look.names)
    events = note_colours.event_keys(score, state().look.accidentals, state().look.names)
    return [
        *([event, note, key] for (event, note), key in notes.items()),
        *([event, -1, key] for event, key in events.items()),
    ]


def engrave(
    width_mm: float = 210.0,
    height_mm: float = 297.0,
    margin_mm: float = 20.0,
    measurer: Measurer | None = None,
    view: str = PAGES,
    line: float = 0.0,
    constant: bool = False,
    keep: bool = True,
    annotations_json: str = "[]",
    phone: bool = False,
) -> str:
    r"""Engrave the score shown in one of the desktop's three views.

    ``view`` is "pages" (sheets of paper), "scroll" (one long strip of lines, each
    ``line`` staff spaces wide) or "follow" (one endless line, without the titles, to slide past
    a cursor that stays put). ``constant`` spaces the notes by time, so the cursor moves at one
    speed. With ``keep`` false (a file being written) the sheets shown, which taps are read
    against, stay as they were.

    The pages are of the paper given unless the file sets its own (``\paper``), as they are
    printed. With ``phone`` the paper given is the phone's narrow strip, made to read the music
    on a small screen, and is kept.

    Returns JSON with the ``view``; the sheet's size in staff spaces (in scroll and follow the
    one sheet holds all the music); ``paper``, the width of the paper given, which a view fits
    its zoom to; each page's primitives in staff spaces from the sheet's top left corner (see
    :func:`primitive_json`); the cursor's table (see :func:`cursor_table`); the notes' ``tints``;
    and in follow the ``signs`` held at the left (see :func:`held_signs`). ``measurer``
    measures the score's words in the app's font.
    """
    opened, paper = _current(), Paper(width_mm, height_mm, margin_mm)
    if view == PAGES and not phone:
        paper = paper.of_file(opened.score)
    shown, laid = _engraved(
        opened,
        paper,
        measurer,
        view,
        line,
        constant,
        parse_annotations(annotations_json),
        phone=phone,
    )
    if keep:
        state().laid = laid
    return shown


def _engraved(
    opened: _Open,
    paper: Paper,
    measurer: Measurer | None,
    view: str = PAGES,
    line: float = 0.0,
    constant: bool = False,
    annotations: Sequence[Annotation] = (),
    cached_views: bool = True,
    lines: tuple[int, ...] = (),
    phone: bool = False,
) -> tuple[str, tuple[Layout, Sheets]]:
    """A score engraved for a view, as JSON, with the layout and sheets it was made of.

    ``cached_views`` is false for a score that is not the one shown, whose engraving neither
    takes from the shown score's views kept nor adds to them. ``lines`` counts the bars of each
    line, as :class:`LayoutOptions` takes it. On a ``phone`` the paper is not the file's own.
    """
    if view not in VIEWS:
        raise ValueError(f"no such view: {view}")
    space_mm = staff_space_mm(opened.score, state().look.page_scale)
    width, height, rims = paper.spaces(space_mm)
    if view == SCROLL and line <= 0:
        line = width - 4.0
    if view != SCROLL or line <= 0:
        line = width - rims.left - rims.right
    key = (
        paper,
        view,
        line,
        constant,
        lines,
        phone,
        state().look,
        _Identity(measurer),
        opened.folder,
        _picture_inputs(opened) if view != FOLLOW else (),
    )
    cached = _remembered(opened.score, key) if cached_views else None
    if cached is not None:
        return cached.shown(annotations), cached.laid
    text_width = None if measurer is None else _measure_with(measurer)

    def layout_at(scale: float) -> Layout:
        page_width, _height, page_rims = paper.spaces(scale)
        layout_width = page_width - page_rims.left - page_rims.right if view == PAGES else line
        options = LayoutOptions(
            width=max(layout_width, 20.0),
            spacing=Spacing.CONSTANT_SPEED if constant else Spacing.ENGRAVED,
            system_distance=state().look.line_space,
            staff_distance=state().look.staff_space,
            repeat_instrument_names=state().look.repeat_instrument_names,
            space_mm=scale,
            title=view != FOLLOW,
            single_line=view == FOLLOW,
            title_gap=state().look.title_gap,
            subtitle_gap=state().look.subtitle_gap,
            text_width=text_width,
            picture_ratio=lambda written: _picture_ratio(opened, written),
            lines=lines,
            reflows=phone,
        )
        return layout_score(opened.score, options, opened.timeline.written_seconds)

    if view == PAGES:
        upright = paper.margins.upright
        space_mm, layout = fit_page_layout(space_mm, paper.height, upright, layout_at)
        width, height, rims = paper.spaces(space_mm)
        line = width - rims.left - rims.right
    else:
        layout = layout_at(space_mm)
    left = min((system.left for system in layout.systems), default=0.0)
    if view == PAGES:
        # Instrument names hang into the margin; a phone's narrow one cannot hold them, and
        # they keep to the sheet.
        sheets = Sheets(
            page_breaks(layout, height - rims.top - rims.bottom, below=rims.bottom),
            max(rims.sides(1)[0] - left, 0.5),
            rims.top,
            max(rims.sides(2)[0] - left, 0.5),
            opened.score.first_page or 1,
        )
        sheet = (width, height)
    else:
        sheets = Sheets([list(layout.systems)], max(STRIP_RIM - left, 0.5), STRIP_RIM)
        right = max([layout.width, *(system.right for system in layout.systems)])  # titles too
        sheet = (right + sheets.dx(0) + STRIP_RIM, layout.height + 2 * STRIP_RIM)
    placed = [
        _page(layout, systems, number, sheets, opened.folder)
        for number, systems in enumerate(sheets.pages)
    ]
    before = _compact(
        {
            "view": view,
            "width": _r(sheet[0]),
            "height": _r(sheet[1]),
            "paper": _r(width),
            "line": _r(line),
            "space_mm": space_mm,
            "rims_mm": [_rims_mm(paper.margins, sheets, page) for page in range(len(placed))],
            "title": opened.score.title,
            "composer": opened.score.header_field("composer"),
            "pages": placed,
        }
    )
    after = _compact(
        {
            "signs": held_signs(opened.score, layout, sheets) if view == FOLLOW else [],
            "cursor": cursor_table(opened.score, opened.timeline, layout, sheets),
            "tints": _tints(opened.score),
        }
    )
    result = _Engraved(before.removesuffix("}"), after.removeprefix("{"), (layout, sheets))
    if cached_views:
        _remember(opened.score, key, result)
    return result.shown(annotations), result.laid


def _compact(value: object) -> str:
    """An engraving's JSON, written as short as it goes."""
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


@dataclass(frozen=True, slots=True)
class _Engraved:
    """A view engraved: its JSON on either side of the annotations, and what they go on.

    The annotations are not part of the engraving, so a stroke of the pen lays nothing out again.
    """

    before: str
    after: str
    laid: tuple[Layout, Sheets]

    def shown(self, annotations: Sequence[Annotation]) -> str:
        """The view's JSON with these annotations placed on it."""
        placed = _compact(_annotation_sheets(annotations, *self.laid))
        return f'{self.before},"annotations":{placed},{self.after}'


_engraving_score: Score | None = None
_engraving_cache: dict[tuple[Any, ...], _Engraved] = {}


def _remembered(score: Score, key: tuple[Any, ...]) -> _Engraved | None:
    """Return a previous view of the same parsed score without engraving or serialising it."""
    global _engraving_score
    if _engraving_score is not score:
        _engraving_cache.clear()
        _engraving_score = score
    return _engraving_cache.get(key)


def _rims_mm(margins: Margins, sheets: Sheets, page: int) -> list[float]:
    """The top, bottom, left and right rims of a sheet, in mm, for what is drawn in them."""
    left, right = margins.sides(sheets.first + page)
    return [margins.top, margins.bottom, left, right]


def _remember(score: Score, key: tuple[Any, ...], result: _Engraved) -> None:
    """Keep the last few display views, dropping the oldest when the phone switches among them."""
    if _engraving_score is not score:
        return
    if len(_engraving_cache) >= 3:
        del _engraving_cache[next(iter(_engraving_cache))]
    _engraving_cache[key] = result


def _annotation_sheets(
    annotations: Sequence[Annotation], layout: Layout, sheets: Sheets
) -> list[dict[str, Any]]:
    """Place each annotation on the page holding its current position."""
    starts = [page_top(list(systems), page) for page, systems in enumerate(sheets.pages)]
    placed = []
    for original in annotations:
        item = positioned(original, layout)
        box = layout.boxes.get(item.anchor) if item.anchor is not None else None
        if box is None and 0 <= item.pane < len(sheets.pages):
            page = item.pane
        else:
            y = (box.top + box.bottom) / 2 if box else item.points[0][1]
            page = max((index for index, top in enumerate(starts) if top <= y), default=0)
        dy = sheets.dy(page)
        shown = item.json()
        shown["pane"] = page
        shown["points"] = [[_r(x + sheets.dx(page)), _r(y + dy)] for x, y in item.points]
        placed.append(shown)
    return placed


def _anchor_on_page(item: Annotation, layout: Layout, sheets: Sheets, page: int) -> Annotation:
    starts = [page_top(list(systems), number) for number, systems in enumerate(sheets.pages)]
    top = starts[page]
    bottom = starts[page + 1] if page + 1 < len(starts) else float("inf")
    boxes = {
        number: box
        for number, box in layout.boxes.items()
        if top <= (box.top + box.bottom) / 2 < bottom
    }
    item = replace(item, pane=page, anchor=None, origin=(0.0, 0.0))
    return anchored(item, replace(layout, boxes=boxes))


def annotation_create(
    number: int,
    kind: str,
    page: int,
    points_json: str,
    text: str = "",
    colour: str = "",
    width: float = 0.2,
    opacity: float = 1.0,
    image: str = "",
) -> str:
    """Create an annotation from points on a currently displayed sheet.

    A LaTeX block brings its ``image``, the picture of it the phone drew (base64 PNG).
    """
    laid = state().laid
    if laid is None:
        raise RuntimeError("the score has not been engraved")
    layout, sheets = laid
    if page < 0 or page >= len(sheets.pages):
        raise ValueError("the annotation's page is not displayed")
    points = json.loads(points_json)
    item = Annotation.from_json(
        {
            "number": number,
            "kind": kind,
            "points": [[float(x) - sheets.dx(page), float(y) - sheets.dy(page)] for x, y in points],
            "text": text,
            "image": image,
            "pane": page,
            "colour": colour,
            "width": width,
            "opacity": opacity,
        }
    )
    return json.dumps(_anchor_on_page(item, layout, sheets, page).json())


def annotations_follow(before: str, annotations_json: str) -> str:
    """The number each annotation's note has in the open score, as a JSON list.

    The annotations count in the score as ``before`` reads: a mark stays with its note wherever
    the edits since have put it, as on the desktop.
    """
    opened = _current()
    numbers = [item.anchor for item in parse_annotations(annotations_json)]
    return json.dumps(renumbered(numbers, before, parse(before).score, opened.text, opened.score))


def _mathml(latex: str, display: bool) -> str:
    """One formula as MathML, by latex2mathml, which the app bundles for its LaTeX blocks."""
    from latex2mathml.converter import convert

    return convert(latex, display="block" if display else "inline")


def latex_page(text: str) -> str:
    """Write a LaTeX block as a web page for the phone to draw, or say, translated, why not."""
    try:
        return json.dumps({"page": block_page(text, _mathml), "error": ""}, ensure_ascii=False)
    except LatexPageError as error:
        return json.dumps({"page": "", "error": explained(error)}, ensure_ascii=False)


def annotation_move(
    item_json: str, dx: float, dy: float, from_page: int = -1, to_page: int = -1
) -> str:
    """Move an annotation in the currently displayed layout and re-anchor it."""
    laid = state().laid
    if laid is None:
        raise RuntimeError("the score has not been engraved")
    layout, sheets = laid
    if from_page != -1 or to_page != -1:
        if not (0 <= from_page < len(sheets.pages) and 0 <= to_page < len(sheets.pages)):
            raise ValueError("the annotation's page is not displayed")
        dx += sheets.dx(from_page) - sheets.dx(to_page)
        dy += sheets.dy(from_page) - sheets.dy(to_page)
    item = positioned(Annotation.from_json(json.loads(item_json)), layout)
    moved = replace(item, points=tuple((x + dx, y + dy) for x, y in item.points))
    result = (
        _anchor_on_page(moved, layout, sheets, to_page) if to_page >= 0 else anchored(moved, layout)
    )
    return json.dumps(result.json())


def held_signs(score: Score, layout: Layout, sheets: Sheets) -> list[dict[str, Any]]:
    """What follow holds still at the left while the line slides under it.

    The clefs, keys, time and staff lines, as ``{"from": x, "right": x, "items": [...]}``: from
    where on the sheet they are in force, where they end, and their primitives. One entry for
    each place they change, in order, the first from 0.
    """
    if not layout.systems:
        return []
    system = layout.systems[0]
    dx, dy = sheets.dx(0), sheets.dy(0)
    found: list[dict[str, Any]] = []
    held: tuple[Primitive, ...] | None = None
    for bar in score.bars:
        items, right = pinned_signs(score, system, bar.start)
        if items == held:
            continue
        held = items
        place = layout.cursor(bar.start)
        shown = (primitive_json(item.moved(dx, dy)) for item in items)
        found.append(
            {
                "from": 0.0 if not found or place is None else _r(place.x + dx),
                "right": _r(right + dx),
                "items": [item for item in shown if item is not None],
            }
        )
    return found


def _measure_with(measurer: Measurer) -> Callable[[str, float], float]:
    return lambda text, size: float(measurer.width(text, size))


def _page(
    layout: Layout, systems: Sequence[System], number: int, sheets: Sheets, folder: Path | None
) -> dict[str, Any]:
    """One sheet's primitives, moved onto it: the header on the first, then its lines."""
    items: list[Primitive] = list(layout.header) if number == 0 else []
    for system in systems:
        items.extend(system.items)
    dx, dy = sheets.dx(number), sheets.dy(number)
    found = (primitive_json(item.moved(dx, dy), folder) for item in items)
    return {"items": [item for item in found if item is not None]}


def _r(value: float) -> float:
    return round(value, _DIGITS)


def primitive_json(item: Primitive, folder: Path | None = None) -> list[Any] | None:
    """One primitive as a short JSON list, its kind first; None for a picture not found.

    - ``["g", x, y, codepoint, scale, event, note]``: a glyph of the music font, origin on the
      baseline; the event and note it draws (-1 for none), for taps and the selection.
    - ``["l", x1, y1, x2, y2, width, event]``: a line with flat ends: a stem has its event.
    - ``["p", event, x1, y1, x2, y2, ...]``: a filled polygon: a stretch of a beam has its event.
    - ``["c", x0, y0, x1, y1, x2, y2, x3, y3, thickness]``: a tie or slur.
    - ``["t", x, y, text, size, anchor, style, justify, url]``: words on a baseline; anchor is
      ``l``, ``c`` or ``r``, style ``r``, ``b`` or ``i``; the address it links to, or empty.
    - ``["i", x, y, height, path, anchor]``: a picture's file, top at y.
    """
    match item:
        case Glyph():
            event = -1 if item.event_id is None else item.event_id
            note = -1 if item.note is None else item.note
            return ["g", _r(item.x), _r(item.y), codepoint(item.name), _r(item.scale), event, note]
        case Line():
            event = -1 if item.event_id is None else item.event_id
            return ["l", _r(item.x1), _r(item.y1), _r(item.x2), _r(item.y2), _r(item.width), event]
        case Polygon():
            event = -1 if item.event_id is None else item.event_id
            return ["p", event, *(_r(value) for point in item.points for value in point)]
        case Curve():
            points = (item.start, item.control1, item.control2, item.end)
            return ["c", *(_r(value) for point in points for value in point), _r(item.thickness)]
        case Text():
            return _text_json(item)
        case Picture():
            path = find_picture(item.path, folder)
            if path is None:
                return None
            return ["i", _r(item.x), _r(item.y), _r(item.height), str(path), _ANCHORS[item.anchor]]
    return None


def _text_json(item: Text) -> list[Any]:
    turned = [_r(item.angle)] if item.angle else []  # last, and only when turned (\rotate)
    return [
        "t",
        _r(item.x),
        _r(item.y),
        item.text,
        _r(item.size),
        _ANCHORS[item.anchor],
        _STYLES[item.style],
        _r(item.justify),
        item.url,
        item.colour,
        *turned,
    ]


def find_picture(written: str, folder: Path | None) -> Path | None:
    """The file a score's picture names: as written, beside the score, or with the seed scores."""
    candidates = [Path(written)] if Path(written).is_absolute() else []
    folders = [folder] if folder is not None else []
    folders.append(resource_path("library_seed", "seikilos-epitaph"))
    candidates += [place / written for place in folders]
    return next((path for path in candidates if path.is_file()), None)


def _picture_inputs(opened: _Open) -> tuple[tuple[Path | None, float | None], ...]:
    """Track picture availability and composer aspect ratio used by the layout."""
    pictures = []
    for field in ("dedication", "composer"):
        written = opened.score.header_field("image:" + field)
        if written:
            path = written.split(" ", 2)[2]
            found = find_picture(path, opened.folder)
            ratio = _picture_ratio(opened, path) if field == "composer" and found else None
            pictures.append((found, ratio))
    return tuple(pictures)


def _picture_ratio(opened: _Open, written: str) -> float:
    """How wide a picture is per unit of height, from its PNG header; 0.75 if unknown."""
    path = find_picture(written, opened.folder)
    if path is None:
        return 0.75
    with path.open("rb") as file:
        head = file.read(24)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        return 0.75
    width, height = int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")
    return width / height if height else 0.75


class Outliner(Protocol):
    """Gives the outlines of the music font's glyphs, from the font the app draws with."""

    def outline(self, point: int) -> str:
        """A glyph's outline as SVG path data, one staff space to the unit (see svg.Outline)."""
        ...


def _picture_layout(opened: _Open, measurer: Measurer | None) -> Layout:
    """The whole score laid out as one tall picture, as the desktop's SVG and PNG exports are."""
    options = LayoutOptions(
        width=PICTURE_WIDTH,
        system_distance=state().look.line_space,
        staff_distance=state().look.staff_space,
        repeat_instrument_names=state().look.repeat_instrument_names,
        title_gap=state().look.title_gap,
        subtitle_gap=state().look.subtitle_gap,
        text_width=None if measurer is None else _measure_with(measurer),
        picture_ratio=lambda written: _picture_ratio(opened, written),
    )
    return layout_score(opened.score, options)


def engrave_picture(measurer: Measurer | None = None, annotations_json: str = "[]") -> str:
    """The whole score as one tall picture, for a PNG: :func:`engrave`'s JSON with one sheet."""
    opened = _current()
    layout = _picture_layout(opened, measurer)
    annotations = parse_annotations(annotations_json)
    left, top, right, bottom = extent(
        annotations, layout, None if measurer is None else _measure_with(measurer)
    )
    items = [*layout.header, *(item for system in layout.systems for item in system.items)]
    found = (primitive_json(item.moved(-left, -top), opened.folder) for item in items)
    return json.dumps(
        {
            "width": _r(right - left),
            "height": _r(bottom - top),
            "space_mm": STAFF_SPACE_MM,
            "pages": [{"items": [item for item in found if item is not None]}],
            "annotations": _annotation_sheets(
                annotations, layout, Sheets([layout.systems], -left, -top)
            ),
            "cursor": [],
            "tints": _tints(opened.score),
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )


def export_svg(
    outliner: Outliner, measurer: Measurer | None = None, annotations_json: str = "[]"
) -> str:
    """The whole score as the text of one SVG picture, with the glyphs as outlines."""
    opened = _current()

    def picture(written: str) -> tuple[bytes, float] | None:
        path = find_picture(written, opened.folder)
        return None if path is None else (path.read_bytes(), _picture_ratio(opened, written))

    return write_svg(
        _picture_layout(opened, measurer),
        lambda point: str(outliner.outline(point)),
        picture,
        title=opened.score.title,
        annotations=parse_annotations(annotations_json),
        text_width=None if measurer is None else _measure_with(measurer),
    )


def export_musicxml() -> str:
    """The score shown as MusicXML text, as the desktop exports it."""
    return write_musicxml(_current().score)


def export_losses(kind: str) -> str:
    """What exporting the score to a format (``midi``, ``png``…) would lose, as JSON words."""
    return json.dumps(losses(_current().score, kind))


def export_carry(path: str) -> bool:
    """Keep a copy of the score's text inside a file just exported, as the desktop does.

    Opening it again then loses nothing. False for a format that cannot carry a copy.
    """
    file, source = Path(path), _current().text
    return _carry_in_blocks(file, source) or carrier.embed_file(file, source)


def _carry_in_blocks(path: Path, source: str) -> bool:
    """:func:`carrier.embed_file` for a sound the app wrote, without holding the sound.

    Half an hour of it is hundreds of megabytes, which embedding in memory needs several times
    over. False, with the file untouched, for any other kind or shape of file.
    """
    form = carrier.form_of(path)
    if form == "wav":
        if not _plain_wav(path):
            return False
    elif form == "mp3":
        with path.open("rb") as sound:
            if sound.read(3) == b"ID3":
                return False
    else:
        return False
    with path.open("rb") as sound:
        stamp = hashlib.file_digest(sound, "sha256").hexdigest()
    # What the carrier puts round or after a file with nothing in it is the copy's own part.
    empty = b"RIFF\x04\x00\x00\x00WAVE" if form == "wav" else b""
    added = carrier._INSERT[form](empty, carrier.pack(source, stamp))[len(empty) :]
    handle, name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(handle, "wb") as target, path.open("rb") as sound:
            if form == "wav":
                size = path.stat().st_size - 8 + len(added)
                target.write(b"RIFF" + struct.pack("<I", size))
                sound.seek(8)
                shutil.copyfileobj(sound, target, _SOUND_BLOCK)
                target.write(added)
            else:
                target.write(added)
                shutil.copyfileobj(sound, target, _SOUND_BLOCK)
        os.replace(name, path)
    except BaseException:
        Path(name).unlink(missing_ok=True)
        raise
    return True


def _plain_wav(path: Path) -> bool:
    """Whether a WAV file is whole chunks to its end, with no copy of a score among them."""
    size = path.stat().st_size
    with path.open("rb") as file:
        head = file.read(12)
        if head != b"RIFF" + struct.pack("<I", max(size - 8, 0)) + b"WAVE":
            return False
        at = 12
        while at + 8 <= size:
            file.seek(at)
            kind, length = struct.unpack("<4sI", file.read(8))
            if kind == b"eutp":
                return False
            at += 8 + length + (length & 1)
    return at == size


def encode_mp3(source: str, target: str, rate: int) -> str:
    """Encode raw 16-bit mono samples (the file ``source``) as an MP3 file, with LAME.

    The sound is rendered in Kotlin and passed through files, so no array crosses the bridge.
    Returns "" when it is written, else why it could not be.
    """
    try:
        import lameenc  # LAME's own Android build, from Chaquopy's index (android/app)
    except ImportError:
        return "the MP3 encoder is not in this build"
    encoder = lameenc.Encoder()
    encoder.set_bit_rate(MP3_KBPS)
    encoder.set_in_sample_rate(rate)
    encoder.set_channels(1)
    encoder.set_quality(2)
    # A block at a time, which LAME makes the same file of: a long piece is never held whole.
    with Path(source).open("rb") as sound, Path(target).open("wb") as coded:
        while block := sound.read(_SOUND_BLOCK):
            coded.write(encoder.encode(block))
        coded.write(encoder.flush())
    return ""


def performance_notes() -> str:
    """Every note the score plays, as JSON rows ``[start, end, pitch, velocity, staff]``.

    Times are seconds at the written tempo. The app renders them as audio with the desktop's
    additive synthesiser, which it carries in Kotlin (numpy has no place on the phone yet).
    """
    opened = _current()
    return json.dumps(
        [
            [_r(item.start), _r(item.end), item.pitch, item.velocity, item.staff]
            for item in performance(opened.score, opened.timeline)
        ]
    )


@dataclass(frozen=True, slots=True)
class Sheets:
    """Lines of music placed on sheets: which lines each sheet holds and how they are moved.

    Attributes:
        pages: The lines of each sheet.
        right_dx: What is added to a layout x to place it on a right-hand sheet, in staff
            spaces.
        margin: The sheet's blank rim above, in staff spaces.
        left_dx: The same as ``right_dx`` for a left-hand sheet, where the two differ.
        first: The number of the first sheet, which says which are left-hand ones.
    """

    pages: Sequence[Sequence[System]]
    right_dx: float
    margin: float
    left_dx: float | None = None
    first: int = 1

    def dx(self, number: int) -> float:
        """What is added to a layout x to place it on sheet ``number``, from 0."""
        turned = (self.first + number) % 2 == 0
        return self.right_dx if self.left_dx is None or not turned else self.left_dx

    def dy(self, number: int) -> float:
        """What is added to a layout y to place it on sheet ``number``."""
        return self.margin - page_top(list(self.pages[number]), number)


def cursor_table(
    score: Score, timeline: Timeline, layout: Layout, sheets: Sheets
) -> list[list[float]]:
    """Where the playback cursor is through the performance.

    One row ``[seconds, page, line, x, top, bottom, bar]`` for every moment of every line each
    time it is played, in time order, in staff spaces on its sheet, with the number of the bar
    it is in. Between two rows of the same line the cursor moves evenly; from one line to the
    next it jumps.
    """
    page_of = {
        system.index: number for number, systems in enumerate(sheets.pages) for system in systems
    }
    last_bar = score.bars[-1].number if score.bars else 0
    rows = []
    for index, section in enumerate(_sections(score)):
        for system, position, x in _stops(layout, section):
            place = layout.cursor(system.start)
            if place is None:
                continue
            number = page_of[system.index]
            dy = sheets.dy(number)
            bar = score.bar_at(position)
            rows.append(
                [
                    _r(timeline.seconds_in(index, position)),
                    float(number),
                    float(system.index),
                    _r(x + sheets.dx(number)),
                    _r(place.top + dy),
                    _r(place.bottom + dy),
                    float(bar.number if bar is not None else last_bar),
                ]
            )
    return rows


def _sections(score: Score) -> tuple[Section, ...]:
    """The sections in play order; a piece without any is one section from start to end."""
    if score.play_order:
        return score.play_order
    return (Section(Fraction(0), score.length),) if score.length else ()


def _stops(layout: Layout, section: Section) -> Iterator[tuple[System, Fraction, float]]:
    """Each moment of the lines that a section plays, with its line and its x, in order."""
    for system in layout.systems:
        if system.end < section.start or system.start > section.end:
            continue
        for stop in system.stops:
            if section.start <= stop.position <= section.end:
                yield system, stop.position, stop.x
