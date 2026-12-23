r"""A page's words set side by side, the room between its blocks, and ties with one end."""

import pytest

from euterpes.core.engraving import LayoutOptions, Text, layout_score
from euterpes.core.engraving.canvas import TEXT_SIZE, text_width
from euterpes.core.engraving.markup_boxes import WORD_GAP, set_box
from euterpes.core.engraving.primitives import Curve, Line
from euterpes.core.lilypond import parse
from euterpes.core.lilypond.document import book
from euterpes.core.lilypond.extensions import SPACE, block_text
from euterpes.core.model import MarkupBox

MUSIC = "{ c''4 d'' e'' f'' }"
LEGEND = r"""\markup \fill-line {
  \right-column { "Down" "Up" }
  \draw-line #'(0 . -4)
  \left-column { "Ab" "Auf" }
}
"""


def _layout(source: str):
    document = parse('\\version "2.24.0"\n' + source)
    return layout_score(document.score, LayoutOptions(width=100.0))


def _words(layout) -> dict[str, Text]:
    return {item.text: item for item in layout.header if isinstance(item, Text)}


def _staff_top(source: str) -> float:
    return _layout(source).systems[0].top


def test_columns_and_a_rule_stand_side_by_side():
    layout = _layout(LEGEND + MUSIC)
    words = _words(layout)
    assert words["Down"].y == words["Ab"].y < words["Up"].y == words["Auf"].y
    (rule,) = [item for item in layout.header if isinstance(item, Line)]
    assert words["Down"].x < rule.x1 < words["Ab"].x
    assert abs(rule.y2 - rule.y1) == 4.0


def test_hspace_and_raise_place_words_in_a_line():
    words = _words(_layout('\\markup \\line { \\hspace #10 "Far" \\raise #2 "High" }\n' + MUSIC))
    plain = _words(_layout('\\markup \\line { \\hspace #0 "Far" \\raise #0 "High" }\n' + MUSIC))
    assert words["Far"].x - plain["Far"].x == 10.0
    assert words["Far"].y - words["High"].y == 2.0


def test_a_null_first_item_sets_the_other_flush_right():
    layout = _layout('\\markup \\fill-line { \\null "Anon." }\n' + MUSIC)
    assert _words(layout)["Anon."].x > 50.0


def test_a_block_alone_in_a_fill_line_stands_in_the_middle_of_the_page():
    source = '\\markup \\fill-line { \\center-column { "A longer first line" "Short" } }\n'
    words = _words(_layout(source + MUSIC))
    middle = _words(_layout('\\markup \\fill-line { "Short" }\n' + MUSIC))["Short"].x
    short = words["Short"]
    wide = text_width("Short") * short.size / TEXT_SIZE

    assert words["A longer first line"].x > 30.0
    assert short.x + wide / 2 == pytest.approx(middle, abs=0.5)


def test_the_silent_space_moves_the_music_up_or_down():
    source = block_text([SPACE]) + '\\markup "Title"\n\\euterpes-space "ROOM"\n' + MUSIC
    level = _staff_top(source.replace("ROOM", "0"))
    assert _staff_top(source.replace("ROOM", "6")) - level == pytest.approx(6.0)
    assert _staff_top(source.replace("ROOM", "-1.5")) - level == pytest.approx(-1.5)


def test_a_score_with_a_magnified_staff_is_set_that_much_smaller():
    first, second = book(
        r"""\score { \new Staff \with { \magnifyStaff #5/7 } { c''1 } }
\score { c''1 }"""
    )
    assert first.staff_size == (second.staff_size or 20.0) * 5 / 7


def test_an_open_tie_leaves_its_note_and_a_repeat_tie_reaches_it():
    def curves(music: str) -> list[Curve]:
        (system,) = _layout(music).systems
        return [item for item in system.items if isinstance(item, Curve)]

    assert curves(MUSIC) == []
    (after,) = curves(r"{ c''1\laissezVibrer }")
    (before,) = curves(r"{ c''1\repeatTie }")
    assert before.start[0] < after.start[0]
    assert before.end[0] < after.start[0]


def test_a_line_opening_with_hspace_is_indented_that_much():
    words = _words(_layout('\\markup \\line { \\hspace #3 "Lift" }\n\\markup "Then"\n' + MUSIC))
    assert words["Lift"].x - words["Then"].x == 3.0


def test_a_footer_keeps_its_first_page_items_level_and_raised():
    source = (
        "\\paper { oddFooterMarkup = \\markup \\with-dimensions-from \\null \\raise #8 "
        '\\column { \\if \\on-first-page \\fill-line { "15538" \\bold "Copyright" "" } '
        '\\unless \\on-first-page \\fill-line { "15538" "" } } }\n'
    )
    number, words, later = parse(source + MUSIC).score.footer
    assert (number.side, words.side, words.style) == ("left", "center", "bold")
    assert words.beside and words.first_only and not number.beside
    assert later.later_only and not later.first_only
    assert {line.raised for line in (number, words, later)} == {8.0}


def test_words_taking_no_room_do_not_move_a_placed_line():
    music = (
        "{ \\once \\override Score.NonMusicalPaperColumn.line-break-system-details = "
        "#'((Y-offset . 20)) c''4^\\markup \\with-dimensions #'(0 . 0) #'(0 . 0) "
        "\\translate #'(0 . UP) \"(1)\" d'' e'' f'' }"
    )
    low, high = (_layout(music.replace("UP", up)).systems[0] for up in ("2", "9"))
    assert low.page_top() == pytest.approx(high.page_top())


def test_a_group_ending_in_a_style_does_not_take_in_what_follows() -> None:
    source = (
        r'me = \markup { "Composer Name" } '
        r'\markup \fill-line { \column { "a" \bold } \column { \concat { "Al" \char ##x00A9 } } }'
        r" { c'1 }"
    )
    (found,) = [p.box for p in parse(source).score.paragraphs if p.box]
    assert [child.kind for child in found.children] == ["left", "left"]
    concat = found.children[1].children[0]
    assert concat.kind == "concat"
    assert [part.text for part in concat.children] == ["Al", "©"]


def test_magnifying_one_staff_of_several_leaves_the_score_its_size() -> None:
    source = r"\score { << \new Staff \with { \magnifyStaff #2/3 } { c''1 } \new Staff { c'1 } >> }"
    assert parse(source).score.staff_size is None


def test_a_picture_sized_by_its_height_is_as_wide_as_its_file_is_shaped() -> None:
    wide = MarkupBox("image", text="figure.png", amount=10.0)
    box = MarkupBox("row", children=(wide, MarkupBox("text", text="after")))

    made = set_box(box, 2.0, 3.0, lambda text, size: size, ratio=lambda path: 3.0)

    picture, words = made.items
    assert (picture.height, words.x) == (10.0, 30.0 + WORD_GAP)


def test_a_line_keeps_each_word_s_own_slant_and_its_underline() -> None:
    words = _words(_layout('\\markup \\line { "la" \\underline "Ut" \\italic "(Ut" }\n' + MUSIC))
    spaced = _words(_layout('\\markup \\line { "la" \\hspace #1 \\underline "Ut" }\n' + MUSIC))

    underlined = "U\u0332t\u0332"
    assert [words[text].style.italic for text in ("la", underlined, "(Ut")] == [False, False, True]
    assert underlined in spaced


def test_a_laissez_vibrer_moved_by_extra_offset_stands_where_it_is_put() -> None:
    def arc(tweak: str) -> Curve:
        (system,) = _layout("{ c''1" + tweak + r"\laissezVibrer }").systems
        (found,) = [item for item in system.items if isinstance(item, Curve)]
        return found

    level, moved = arc("-"), arc(r"-\tweak extra-offset #'(0.5 . 1.2) ")
    assert moved.start[0] - level.start[0] == pytest.approx(0.5)
    assert level.start[1] - moved.start[1] == pytest.approx(1.2)  # LilyPond counts upwards


def test_the_words_of_a_link_beside_others_carry_its_address_and_do_not_show_it():
    words = _words(_layout(r'\markup \line { \raise #1 \with-url "#page=2" "go" "on" }' + MUSIC))
    assert {text: item.url for text, item in words.items()} == {"go": "#page=2", "on": ""}


def test_words_with_no_music_are_set_as_they_are_over_music():
    assert list(_words(_layout(r'\markup "alone"'))) == ["alone"]
