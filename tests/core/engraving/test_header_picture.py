r"""A picture over the title: ``dedication = \markup \image #Y #16 "file.png"`` in the header."""

from euterpes.core.engraving import LayoutOptions, Picture, Text, layout_score
from euterpes.core.lilypond import parse

PICTURED = (
    '\\header { dedication = \\markup \\image #Y #16 "bust.png" title = "Song" }\n'
    "{ c'4 d' e' f' }"
)


def _header(text):
    return layout_score(parse(text).score, LayoutOptions(width=120)).header


def test_the_picture_stands_over_the_title_and_pushes_it_down():
    plain = _header(PICTURED.replace('dedication = \\markup \\image #Y #16 "bust.png"', ""))
    pictured = _header(PICTURED)
    picture = next(item for item in pictured if isinstance(item, Picture))
    title = next(item for item in pictured if isinstance(item, Text))
    before = next(item for item in plain if isinstance(item, Text))
    assert (picture.path, picture.height) == ("bust.png", 16.0)
    assert picture.y + picture.height < title.y
    assert title.y - before.y == picture.height + 1.0
    assert picture.x == title.x  # centred over it


def test_a_header_markup_with_an_image_reads_without_problems():
    document = parse(PICTURED)
    assert not document.diagnostics
    assert document.score.header_field("image:dedication") == "Y 16 bust.png"
