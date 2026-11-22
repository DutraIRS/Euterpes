r"""The header and what follows the music: pictures, the room between titles, words under it."""

import pytest

from euterpes.core.engraving import Anchor, LayoutOptions, Picture, Text, layout_score
from euterpes.core.lilypond import parse

PICTURED = (
    '\\header { dedication = \\markup \\image #Y #16 "bust.png" title = "Song" }\n'
    "{ c'4 d' e' f' }"
)
COMPOSER = (
    '\\header { title = "Song" subtitle = "Old" '
    'composer = \\markup \\right-column { \\image #Y #12 "bust.png" "Seikilos" } }\n'
    "{ c'4 d' e' f' }"
)


def _header(text, **options):
    return layout_score(parse(text).score, LayoutOptions(width=120, **options)).header


def _texts(items):
    return {item.text: item for item in items if isinstance(item, Text)}


def test_a_dedication_s_picture_stands_over_the_title_and_pushes_it_down():
    plain = _header(PICTURED.replace('dedication = \\markup \\image #Y #16 "bust.png"', ""))
    pictured = _header(PICTURED)
    picture = next(item for item in pictured if isinstance(item, Picture))
    title, before = _texts(pictured)["Song"], _texts(plain)["Song"]
    assert (picture.path, picture.height) == ("bust.png", 16.0)
    assert picture.y + picture.height < title.y
    assert title.y - before.y == pytest.approx(picture.height + 1.0)
    assert picture.x == title.x  # centred over it


def test_the_composer_s_picture_stands_over_the_composer_s_name_on_the_right():
    items = _header(COMPOSER)
    picture = next(item for item in items if isinstance(item, Picture))
    name = _texts(items)["Seikilos"]
    assert picture.anchor is Anchor.RIGHT and name.anchor is Anchor.RIGHT
    assert picture.x == name.x
    assert picture.y + picture.height < name.y - 1.0
    assert _texts(items)["Song"].y < picture.y + picture.height  # the title is beside it


def test_the_room_under_the_title_and_above_the_composer_is_chosen():
    tight = _texts(_header(COMPOSER, title_gap=0.0, subtitle_gap=0.0))
    loose = _texts(_header(COMPOSER, title_gap=3.0, subtitle_gap=0.0))
    assert loose["Old"].y - tight["Old"].y == pytest.approx(3.0)
    plain = COMPOSER.replace(
        '\\markup \\right-column { \\image #Y #12 "bust.png" "Seikilos" }', '"Seikilos"'
    )
    near = _texts(_header(plain, subtitle_gap=0.0))
    far = _texts(_header(plain, subtitle_gap=2.0))
    assert far["Seikilos"].y - near["Seikilos"].y == pytest.approx(2.0)


def test_words_after_the_music_are_set_under_it_and_a_link_is_kept():
    text = (
        "{ c'4 d' e' f' }\n"
        '\\markup \\wordwrap-string "' + "word " * 80 + '"\n'
        '\\markup \\fill-line { \\with-url "https://example.org" "More" }\n'
    )
    layout = layout_score(parse(text).score, LayoutOptions(width=60))
    last = layout.systems[-1]
    words = [i for i in last.items if isinstance(i, Text) and i.event_id is None]
    lines = [w for w in words if w.text.startswith("word")]
    assert len(lines) > 3  # broken to the width
    assert all(len(w.text) * 0.52 * w.size <= 62 for w in lines)
    link = next(w for w in words if w.text == "More")
    assert link.url == "https://example.org" and link.anchor is Anchor.CENTRE
    assert min(w.y for w in words) > max(last.staff_tops) + 4
    assert last.bottom >= link.y


def test_header_markups_with_pictures_read_without_problems():
    for text in (PICTURED, COMPOSER):
        assert not parse(text).diagnostics
    assert parse(COMPOSER).score.header_field("composer") == "Seikilos"
