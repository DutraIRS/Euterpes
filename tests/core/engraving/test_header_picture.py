r"""The header and what follows the music: pictures, the room between titles, words under it."""

import pytest

from euterpes.core.engraving import Anchor, LayoutOptions, Picture, Text, layout_score
from euterpes.core.engraving.canvas import TEXT_SIZE, text_width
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
    assert title.y - before.y == pytest.approx(picture.height + 0.6)
    assert picture.x == title.x  # centred over it


LONG = (
    "\\header { title = \"Chopin, Préludio, Op. 28, Nº 7 - Não faça essa bela peça de forma "
    'mecânica, se envolva a música" subtitle = "procure se expressar de forma sentimental. '
    'Fique atento à correta leitura rítmica." }\n'
    "{ c'4 d' e' f' }"
)


def test_a_title_longer_than_the_page_is_set_on_as_many_lines_as_it_takes():
    items = _header(LONG)  # a page 120 staff spaces wide
    title = [item for item in items if isinstance(item, Text) and item.size == 3.0]
    subtitle = [item for item in items if isinstance(item, Text) and item.size == 1.8]
    assert len(title) > 1
    assert " ".join(item.text for item in title).startswith("Chopin, Préludio, Op. 28")
    assert " ".join(item.text for item in subtitle).startswith("procure se expressar")
    for item in title:
        assert text_width(item.text) * 3.0 / TEXT_SIZE <= 120 * 1.08 + 0.01, item.text
        assert item.anchor is Anchor.CENTRE and item.x == 61.0
    assert [item.y for item in title] == sorted(item.y for item in title)
    assert title[1].y - title[0].y == pytest.approx(3.0 * 1.2)
    assert subtitle[0].y > title[-1].y


def test_the_composer_s_picture_and_name_are_centred_on_each_other_at_the_right():
    items = _header(COMPOSER, picture_ratio=lambda path: 0.75)
    picture = next(item for item in items if isinstance(item, Picture))
    name = _texts(items)["Seikilos"]
    assert picture.anchor is Anchor.CENTRE and name.anchor is Anchor.CENTRE
    assert picture.x == name.x
    right = 120 + 1.0  # the line's width and its left margin: where a name alone ends
    assert picture.x + picture.height * 0.75 / 2 == pytest.approx(right, abs=0.01)
    assert picture.y + picture.height < name.y - 1.0
    assert _texts(items)["Song"].y < picture.y + picture.height  # the title is beside it


def test_on_narrow_paper_the_composer_s_picture_stands_under_the_titles():
    """A phone's paper has no room beside the title: the picture must not cover it."""
    items = _header(
        COMPOSER.replace('"Song"', '"A Rather Long Song"'), picture_ratio=lambda p: 0.75
    )
    narrow = layout_score(
        parse(COMPOSER.replace('"Song"', '"A Rather Long Song"')).score,
        LayoutOptions(width=40, picture_ratio=lambda path: 0.75),
    ).header
    wide_picture = next(item for item in items if isinstance(item, Picture))
    picture = next(item for item in narrow if isinstance(item, Picture))
    texts = _texts(narrow)
    assert wide_picture.y < _texts(items)["Old"].y  # beside the titles when there is room
    assert picture.y > texts["Old"].y  # under them when there is not
    assert texts["Seikilos"].y > picture.y + picture.height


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


def _gap(paper):
    text = "{ c'1 }\n" + paper + '\\markup "One"\n\\markup "Two"\n'
    score = parse(text).score
    words = [
        i
        for i in layout_score(score, LayoutOptions(width=60)).systems[-1].items
        if isinstance(i, Text) and i.text in ("One", "Two")
    ]
    return score.paragraph_padding, words[1].y - words[0].y


def test_paragraphs_stand_as_far_apart_as_the_paper_block_asks():
    """As in LilyPond's PDF: close by default, further when \\paper asks (G19)."""
    default, close = _gap("")
    padding, wide = _gap("\\paper { markup-markup-spacing.padding = #2 }\n")
    alist, same = _gap(
        "\\paper { markup-markup-spacing = #'((basic-distance . 1) (padding . 2)) }\n"
    )
    assert default is None and padding == alist == 2.0
    assert wide == same == pytest.approx(close + 1.5)


def test_a_centred_column_inside_fill_line_keeps_its_lines():
    text = '{ c\'1 }\n\\markup \\fill-line { \\center-column { "a" \\italic "b" } }\n'
    (paragraph,) = parse(text).score.paragraphs
    assert paragraph.text == "a\nb" and paragraph.centred
    assert paragraph.line_styles == ((False, False), (True, False))


def test_header_markups_with_pictures_read_without_problems():
    for text in (PICTURED, COMPOSER):
        assert not parse(text).diagnostics
    assert parse(COMPOSER).score.header_field("composer") == "Seikilos"


def test_a_text_dedication_draws_over_the_title():
    items = _header("\\header { dedication = \"To Clara\" title = \"Song\" }\n{ c'4 d' e' f' }")
    texts = _texts(items)
    assert texts["To Clara"].y < texts["Song"].y
