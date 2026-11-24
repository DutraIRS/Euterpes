"""The SVG writer: a layout as one picture that needs no font."""

from __future__ import annotations

from xml.etree import ElementTree

from euterpes.core.engraving import (
    Anchor,
    Curve,
    Layout,
    LayoutOptions,
    Line,
    Picture,
    Text,
    TextStyle,
    codepoint,
    layout_score,
)
from euterpes.core.engraving.svg import write_svg
from tests.builders import simple_score

SVG = "{http://www.w3.org/2000/svg}"


def _outline(point: int) -> str:
    return f"M0 0L1 0L1 {point % 7 + 1}Z"


def _layout() -> Layout:
    return layout_score(simple_score("C4:1/4 D4:1/4 E4:1/2"), LayoutOptions(width=60))


def test_each_glyph_is_defined_once_and_placed_where_used():
    layout = _layout()
    root = ElementTree.fromstring(write_svg(layout, _outline, title="Song"))
    defined = [path.get("id") for path in root.iter(f"{SVG}path") if path.get("id")]
    uses = list(root.iter(f"{SVG}use"))

    assert root.find(f"{SVG}title").text == "Song"
    assert len(defined) == len(set(defined))
    assert f"g{codepoint('gClef'):x}" in defined
    assert len(uses) >= 4  # the clef and three note heads at least
    assert root.get("width") == f"{layout.width * 10:.2f}".rstrip("0").rstrip(".")


def test_a_glyph_the_font_lacks_is_left_undefined():
    root = ElementTree.fromstring(write_svg(_layout(), lambda point: ""))
    assert not [path for path in root.iter(f"{SVG}path") if path.get("id")]


def test_words_keep_their_anchor_style_and_justified_width():
    layout = Layout(
        systems=(),
        header=(
            Text(30.0, 5.0, "Title & more", 3.0, Anchor.CENTRE, TextStyle.BOLD),
            Text(0.0, 9.0, "two words", 1.5, justify=40.0),
            Text(0.0, 12.0, "link", 1.0, url="https://example.org"),
        ),
        width=60.0,
        height=20.0,
    )
    root = ElementTree.fromstring(write_svg(layout, _outline))
    title, spread, link = root.iter(f"{SVG}text")

    assert (title.text, title.get("text-anchor"), title.get("font-weight")) == (
        "Title & more",
        "middle",
        "bold",
    )
    assert spread.get("textLength") == "400"
    assert root.find(f".//{SVG}a").get("href") == "https://example.org"
    assert link.get("text-decoration") == "underline"


def test_lines_curves_and_pictures():
    layout = Layout(
        systems=(),
        header=(
            Line(0.0, 1.0, 10.0, 1.0, 0.13),
            Curve((0.0, 0.0), (1.0, 1.0), (2.0, 1.0), (3.0, 0.0), 0.2),
            Picture(30.0, 0.0, 4.0, "bust.png"),
            Picture(10.0, 0.0, 4.0, "missing.png"),
        ),
        width=60.0,
        height=20.0,
    )
    files = {"bust.png": (b"\x89PNG data", 0.5)}
    root = ElementTree.fromstring(write_svg(layout, _outline, files.get))

    line = root.find(f".//{SVG}line")
    assert line.get("stroke-width") == "1.3"
    assert root.find(f".//{SVG}g/{SVG}path").get("d").startswith("M0 0 C10 10")
    images = list(root.iter(f"{SVG}image"))
    assert len(images) == 1  # the missing one is left out
    assert images[0].get("x") == "290"  # centred: 300 less half its 20 width
    assert images[0].get("href").startswith("data:image/png;base64,")
