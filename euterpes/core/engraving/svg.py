"""An engraved layout written as one SVG picture that needs no font to be shown.

The music font's glyphs are drawn as outlines, which whoever calls gives (the Android app takes
them from the font it draws the score with); each is defined once and placed where it is used.
Words stay words, in a serif face, so the picture can be searched. Pictures a score names are
put inside the file. Black on white, as printed pages are.
"""

from __future__ import annotations

import base64
import struct
from collections.abc import Callable, Iterable, Sequence
from xml.sax.saxutils import escape, quoteattr

from euterpes.core.annotations import Annotation, extent, positioned
from euterpes.core.engraving.layout import Layout
from euterpes.core.engraving.metrics import codepoint
from euterpes.core.engraving.primitives import (
    CURVE_ENDS,
    Anchor,
    Curve,
    Glyph,
    Line,
    Picture,
    Polygon,
    Primitive,
    Text,
    underlined_runs,
)

Outline = Callable[[int], str]
"""The outline of a music font glyph by its code point: SVG path data, one staff space to the
unit, its origin on the baseline; empty for a glyph the font lacks."""

PictureFile = Callable[[str], tuple[bytes, float] | None]
"""A picture a score names, as written: its file's bytes and its width per unit of height, or
None when it cannot be found."""

ZOOM = 10.0
"""Units per staff space, as the desktop's SVG pictures have."""

_ANCHORS = {Anchor.LEFT: "start", Anchor.CENTRE: "middle", Anchor.RIGHT: "end"}
_ANCHOR_SHARE = {Anchor.LEFT: 1.0, Anchor.CENTRE: 0.0, Anchor.RIGHT: -1.0}
"""Which way the middle of words lies from their anchor, in half their width."""


def write_svg(
    layout: Layout,
    outline: Outline,
    picture: PictureFile | None = None,
    title: str = "",
    zoom: float = ZOOM,
    annotations: Sequence[Annotation] = (),
    text_width: Callable[[str, float], float] | None = None,
) -> str:
    """The whole layout, its header and every line, as the text of one SVG file."""
    items = [*layout.header, *(item for system in layout.systems for item in system.items)]
    left, top, right, bottom = extent(annotations, layout, text_width)
    width, height = _n((right - left) * zoom), _n((bottom - top) * zoom)
    found = _picture_files(items, picture)
    parts = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'width="{width}" height="{height}" '
        f'viewBox="{_n(left * zoom)} {_n(top * zoom)} {width} {height}">',
    ]
    if title:
        parts.append(f"<title>{escape(title)}</title>")
    parts.append(_definitions(items, outline))
    parts.append(
        f'<rect x="{_n(left * zoom)}" y="{_n(top * zoom)}" '
        f'width="{width}" height="{height}" fill="#fff"/>'
    )
    parts.append('<g fill="#000">')
    parts.extend(filter(None, (_element(item, zoom, found) for item in items)))
    parts.extend(_annotation(positioned(item, layout), zoom) for item in annotations)
    parts.append("</g>\n</svg>\n")
    return "\n".join(parts)


def _annotation(item: Annotation, zoom: float) -> str:
    x, y = item.points[0]
    if item.kind == "ink":
        colour = item.colour or "#000000"
        attributes = (
            f'stroke="{colour}" stroke-opacity="{_n(item.opacity)}" '
            f'stroke-width="{_n(item.width * zoom)}" stroke-linecap="round" stroke-linejoin="round"'
        )
        if len(item.points) == 1:
            return (
                f'<circle cx="{_n(x * zoom)}" cy="{_n(y * zoom)}" '
                f'r="{_n(item.width * zoom / 2)}" fill="{colour}" '
                f'fill-opacity="{_n(item.opacity)}"/>'
            )
        points = " ".join(f"{_n(px * zoom)},{_n(py * zoom)}" for px, py in item.points)
        return f'<polyline points="{points}" fill="none" {attributes}/>'
    if item.kind == "text":
        lines = [
            f'<tspan x="{_n(x * zoom)}" '
            f'dy="{_n(zoom * (1.5 if i == 0 else 2.0))}">{escape(line)}</tspan>'
            for i, line in enumerate(item.text.split("\n"))
        ]
        return (
            f'<text x="{_n(x * zoom)}" y="{_n(y * zoom)}" font-family="serif" '
            f'font-size="{_n(1.5 * zoom)}" xml:space="preserve">{"".join(lines)}</text>'
        )
    data = base64.b64decode(item.image, validate=True)
    width, height = struct.unpack(">II", data[16:24])
    address = f"data:image/png;base64,{item.image}"
    return (
        f'<image x="{_n(x * zoom)}" y="{_n(y * zoom)}" '
        f'width="{_n(width * zoom * 1.5 / 20)}" height="{_n(height * zoom * 1.5 / 20)}" '
        f'href="{address}" xlink:href="{address}"/>'
    )


def _picture_files(
    items: Iterable[Primitive], picture: PictureFile | None
) -> dict[str, tuple[bytes, float]]:
    found: dict[str, tuple[bytes, float]] = {}
    for item in items:
        if isinstance(item, Picture) and picture is not None and item.path not in found:
            read = picture(item.path)
            if read is not None:
                found[item.path] = read
    return found


def _definitions(items: Iterable[Primitive], outline: Outline) -> str:
    """Each glyph used, once, by its code point."""
    used = sorted({codepoint(item.name) for item in items if isinstance(item, Glyph)})
    paths = [(point, outline(point)) for point in used]
    shapes = [f'<path id="g{point:x}" d={quoteattr(data)}/>' for point, data in paths if data]
    return "<defs>\n" + "\n".join(shapes) + "\n</defs>"


def _element(item: Primitive, zoom: float, pictures: dict[str, tuple[bytes, float]]) -> str:
    """One primitive as an SVG element; empty for a picture not found."""
    match item:
        case Glyph():
            return _glyph(item, zoom)
        case Line():
            return (
                f'<line x1="{_n(item.x1 * zoom)}" y1="{_n(item.y1 * zoom)}" '
                f'x2="{_n(item.x2 * zoom)}" y2="{_n(item.y2 * zoom)}" stroke="#000" '
                f'stroke-width="{_n(item.width * zoom)}"/>'
            )
        case Polygon():
            points = " ".join(f"{_n(x * zoom)},{_n(y * zoom)}" for x, y in item.points)
            return f'<polygon points="{points}"/>'
        case Curve():
            return _curve(item, zoom)
        case Text():
            return _text(item, zoom)
        case Picture():
            return _picture(item, zoom, pictures.get(item.path))
    return ""


def _glyph(glyph: Glyph, zoom: float) -> str:
    point = codepoint(glyph.name)
    scale = _n(zoom * glyph.scale)
    return (
        f'<use href="#g{point:x}" xlink:href="#g{point:x}" '
        f'transform="translate({_n(glyph.x * zoom)} {_n(glyph.y * zoom)}) scale({scale})"/>'
    )


def _curve(curve: Curve, zoom: float) -> str:
    """A tie or a slur: out along one edge and back along the other, filled, its ends round."""
    swell = curve.swell

    def point(xy: tuple[float, float], lift: float = 0.0) -> str:
        return f"{_n(xy[0] * zoom)} {_n((xy[1] + lift) * zoom)}"

    out = f"C{point(curve.control1, swell)} {point(curve.control2, swell)} {point(curve.end)}"
    back = f"C{point(curve.control2, -swell)} {point(curve.control1, -swell)} {point(curve.start)}"
    pen = f'stroke="#000" stroke-width="{_n(CURVE_ENDS * zoom)}" stroke-linejoin="round"'
    return f'<path d="M{point(curve.start)} {out} {back}Z" {pen}/>'


def _text(text: Text, zoom: float) -> str:
    attributes = [
        f'x="{_n(text.x * zoom)}"',
        f'y="{_n(text.y * zoom)}"',
        f'font-size="{_n(max(text.size * zoom, 6.0))}"',
        'font-family="serif"',
    ]
    if text.style.bold:
        attributes.append('font-weight="bold"')
    if text.style.italic:
        attributes.append('font-style="italic"')
    if text.colour:
        attributes.append(f"fill={quoteattr(text.colour)}")
    if text.justify > 0 and " " in text.text.strip():  # spread to fill its width exactly
        attributes.append(f'textLength="{_n(text.justify * zoom)}" lengthAdjust="spacing"')
    elif text.anchor is not Anchor.LEFT:
        attributes.append(f'text-anchor="{_ANCHORS[text.anchor]}"')
    if text.url:
        attributes.append('text-decoration="underline"')
    if text.angle:  # about the middle of its letters, as near as their width is known
        letters = len(underlined_runs(text.text)[0])
        middle = text.x + 0.26 * text.size * letters * _ANCHOR_SHARE[text.anchor]
        centre = f"{_n(middle * zoom)} {_n((text.y - 0.35 * text.size) * zoom)}"
        attributes.append(f'transform="rotate({_n(-text.angle)} {centre})"')
    element = f"<text {' '.join(attributes)}>{_letters(text.text)}</text>"
    if text.url:
        return f"<a href={quoteattr(text.url)}>{element}</a>"
    return element


def _letters(words: str) -> str:
    r"""Words for a ``<text>``, the letters ``\underline`` marked in underlined spans."""
    plain, runs = underlined_runs(words)
    out, at = [], 0
    for start, end in runs:
        out.append(escape(plain[at:start]))
        out.append(f'<tspan text-decoration="underline">{escape(plain[start:end])}</tspan>')
        at = end
    out.append(escape(plain[at:]))
    return "".join(out)


def _picture(picture: Picture, zoom: float, file: tuple[bytes, float] | None) -> str:
    if file is None:
        return ""
    data, ratio = file
    height = picture.height * zoom
    width = height * ratio
    shift = {Anchor.LEFT: 0.0, Anchor.CENTRE: width / 2, Anchor.RIGHT: width}[picture.anchor]
    kind = "png" if data.startswith(b"\x89PNG") else "jpeg"
    address = f"data:image/{kind};base64,{base64.b64encode(data).decode('ascii')}"
    return (
        f'<image x="{_n(picture.x * zoom - shift)}" y="{_n(picture.y * zoom)}" '
        f'width="{_n(width)}" height="{_n(height)}" preserveAspectRatio="none" '
        f'href="{address}" xlink:href="{address}"/>'
    )


def _n(value: float) -> str:
    """A number as short as two decimals allow."""
    text = f"{value:.2f}".rstrip("0").rstrip(".")
    return "0" if text in ("", "-0") else text


__all__ = ["ZOOM", "Outline", "PictureFile", "write_svg"]
