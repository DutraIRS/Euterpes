r"""The recorded faults of the group "markup": words, markups, footers, instrument names.

Each fault has a small file in ``tests/fixtures/defects`` (``F003.ly`` ...) and a row in
``status-markup.json``. A fault that still holds has a test marked ``xfail(strict=True)`` that
states the right outcome; when the fault is fixed the mark must go. A fault already fixed has the
same test without the mark.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from euterpes.core.engraving import LayoutOptions, layout_score
from euterpes.core.engraving.canvas import ink_box
from euterpes.core.engraving.pages import book_pages
from euterpes.core.engraving.primitives import UNDERLINE, Glyph, Line, Primitive, Text
from euterpes.core.lilypond import parse
from euterpes.core.lilypond.document import book

FIXTURES = Path(__file__).parents[2] / "fixtures" / "defects"
VERSION = '\\version "2.24.0"\n'


def _source(fault: str) -> str:
    return (FIXTURES / f"{fault}.ly").read_text(encoding="utf-8")


def _items(source: str) -> list[Primitive]:
    """Everything the engraver draws for a score, headers and words included."""
    layout = layout_score(parse(source).score, LayoutOptions(width=100.0))
    found = list(layout.header)
    for leaf in layout.leaves:
        found += leaf.items
    for system in layout.systems:
        found += system.items
    return found


def _texts(source: str) -> list[Text]:
    return [item for item in _items(source) if isinstance(item, Text)]


def _glyphs(source: str, name: str) -> list[Glyph]:
    return [item for item in _items(source) if isinstance(item, Glyph) and item.name == name]


def _word(texts: list[Text], word: str) -> Text:
    """The first text that holds the word, a text holding several words answering for each."""
    return next(text for text in texts if word in text.text.split())


def _right(text: Text) -> float:
    """Where a text ends, a justified one running to its width."""
    if text.justify:
        return text.x + text.justify
    box = ink_box(text)
    assert box is not None
    return box[1]


def _left_and_right(source: str, words: tuple[str, ...]) -> float:
    """How far the texts that hold the words reach, from the leftmost to the rightmost."""
    held = [text for text in _texts(source) if any(word in text.text for word in words)]
    return max(_right(text) for text in held) - min(text.x for text in held)


def _errors(source: str) -> list[str]:
    return [d.message for d in parse(source).diagnostics if d.severity.name == "ERROR"]


def _staff_tops_on_the_page(source: str) -> list[float]:
    """The page y of the first staff of each score of a book."""
    scores = book(source)
    layouts = [layout_score(score, LayoutOptions(width=100.0)) for score in scores]
    return [
        placed.systems[0].staff_tops[0] - placed.top
        for page in book_pages(layouts, 200.0)
        for placed in page
    ]


def _without(source: str, line: str) -> str:
    assert line in source
    return source.replace(line, "")


# F003 -------------------------------------------------------------------------------------


@pytest.mark.xfail(strict=True, reason="F003")
def test_f003_a_translated_markup_stands_that_far_to_the_right():
    moved = _word(_texts(_source("F003")), "moved").x
    plain = _word(_texts(VERSION + '{ c\'1 }\n\\markup "moved"\n'), "moved").x
    assert moved - plain >= 9.0


@pytest.mark.xfail(strict=True, reason="F003")
def test_f003_a_fill_line_spreads_its_items_over_the_line_width():
    assert _left_and_right(_source("F003"), ("left", "right")) >= 55.0


@pytest.mark.xfail(strict=True, reason="F003")
def test_f003_a_lowered_word_stands_below_the_one_before_it():
    texts = _texts(_source("F003"))
    assert _word(texts, "down").y - _word(texts, "up").y >= 0.5


# F005 -------------------------------------------------------------------------------------


@pytest.mark.xfail(strict=True, reason="F005")
def test_f005_a_flat_and_a_sharp_in_a_markup_stand_in_the_order_written():
    source = _source("F005")
    (flat,) = _glyphs(source, "accidentalFlat")
    (sharp,) = _glyphs(source, "accidentalSharp")
    assert flat.x < sharp.x


# F011 -------------------------------------------------------------------------------------


def test_f011_a_justify_line_is_spread_to_the_line_width():
    assert _word(_texts(_source("F011")), "one").justify == 60.0


@pytest.mark.xfail(strict=True, reason="F011")
def test_f011_a_fill_line_spreads_its_items_over_the_line_width():
    lines = [text for text in _texts(_source("F011")) if "one" in text.text][1:]
    assert max(_right(text) for text in lines) - min(text.x for text in lines) >= 55.0


# F014 -------------------------------------------------------------------------------------


@pytest.mark.xfail(strict=True, reason="F014")
def test_f014_an_overlay_sets_its_items_one_over_the_other():
    texts = _texts(_source("F014"))
    over = next(text for text in texts if "yy" in text.text.split() or text.text == "yy")
    under = _word(texts, "xxxxxxxx")
    assert over is not under
    assert over.x < _right(under)


@pytest.mark.xfail(strict=True, reason="F014")
def test_f014_a_combine_of_two_markups_is_read():
    assert _errors(VERSION + '{ c\'1^\\markup \\combine "AAAAAAAA" "bb" }') == []


# F016 -------------------------------------------------------------------------------------


def test_f016_the_silent_space_between_scores_moves_the_second_score_down():
    source = _source("F016")
    moved = _staff_tops_on_the_page(source)[1]
    level = _staff_tops_on_the_page(_without(source, '\\euterpes-space "10"\n'))[1]
    assert moved - level == pytest.approx(10.0, abs=1.0)


# F022 -------------------------------------------------------------------------------------


@pytest.mark.xfail(strict=True, reason="F022")
def test_f022_a_translate_inside_with_dimensions_moves_a_top_level_markup_to_the_right():
    moved = _word(_texts(_source("F022")), "moved").x
    plain = _word(_texts(VERSION + '{ c\'1 }\n\\markup "moved"\n'), "moved").x
    assert moved - plain >= 7.0


@pytest.mark.xfail(strict=True, reason="F022")
def test_f022_a_fill_line_inside_a_column_sets_its_second_item_at_the_right_end():
    texts = _texts(_source("F022"))
    assert _word(texts, "R").x - _word(texts, "L").x >= 40.0


# F032 -------------------------------------------------------------------------------------


@pytest.mark.xfail(strict=True, reason="F032")
def test_f032_a_vspace_unit_is_about_three_staff_spaces_as_in_lilypond():
    source = _source("F032")
    gap = _word(_texts(source), "second").y - _word(_texts(source), "first").y
    plain = _without(source, "\\markup \\vspace #3\n")
    level = _word(_texts(plain), "second").y - _word(_texts(plain), "first").y
    assert (gap - level) / 3 == pytest.approx(3.0, abs=0.3)


# F035 -------------------------------------------------------------------------------------


def test_f035_a_negative_hspace_pulls_the_next_word_back_over_the_last():
    texts = _texts(_source("F035"))
    assert _word(texts, "def").x < _right(_word(texts, "abc"))


# F044 -------------------------------------------------------------------------------------


def test_f044_a_zero_size_translated_markup_does_not_move_a_placed_staff():
    def staff_top(source: str) -> float:
        layout = layout_score(parse(source).score, LayoutOptions(width=100.0))
        return layout.systems[0].staff_tops[0]

    source = _source("F044")
    assert staff_top(source) == staff_top(source.replace("(0 . 6)", "(0 . 0)"))


# F054 -------------------------------------------------------------------------------------


@pytest.mark.xfail(strict=True, reason="F054")
def test_f054_a_raised_flat_character_inside_a_concat_stands_higher_than_the_letter():
    texts = _texts(_source("F054"))
    flat = next(text for text in texts if "♭" in text.text)
    letter = next(text for text in texts if "B" in text.text)
    assert flat is not letter
    assert flat.y < letter.y - 1.0


# F077 -------------------------------------------------------------------------------------


def test_f077_an_hspace_inside_a_concat_keeps_the_words_apart():
    texts = _texts(_source("F077"))
    assert _word(texts, "B").x - _right(_word(texts, "A")) >= 3.5


def test_f077_a_justify_line_inside_a_fill_line_is_justified():
    assert _word(_texts(_source("F077")), "a").justify == 60.0


# F112 -------------------------------------------------------------------------------------


def test_f112_two_hspaces_in_one_line_both_count():
    texts = _texts(_source("F112"))
    assert _word(texts, "two").x - _right(_word(texts, "one")) >= 5.0


# F113 -------------------------------------------------------------------------------------


def test_f113_a_justify_line_is_set_to_the_whole_line_width():
    assert _word(_texts(_source("F113")), "alpha").justify == 80.0


# F135 -------------------------------------------------------------------------------------


@pytest.mark.xfail(strict=True, reason="F135")
def test_f135_a_word_space_override_widens_the_gaps_of_a_line():
    text = _word(_texts(_source("F135")), "a")
    assert _right(text) - text.x >= 8.5


def test_f135_a_justify_line_of_concat_words_is_justified():
    justified = next(text for text in _texts(_source("F135")) if text.text.startswith("A"))
    assert justified.justify == 80.0


# F142 -------------------------------------------------------------------------------------


def test_f142_a_justify_line_under_a_fontsize_is_justified():
    text = _word(_texts(_source("F142")), "a")
    assert text.justify == 80.0
    assert text.size > 2.2


# F143 -------------------------------------------------------------------------------------


@pytest.mark.xfail(strict=True, reason="F143")
def test_f143_a_fill_line_of_many_words_spreads_them_over_the_line():
    assert _left_and_right(_source("F143"), ("one", "five")) >= 80.0


# F144 -------------------------------------------------------------------------------------


def test_f144_a_negative_hspace_is_not_ignored():
    texts = [text for text in _texts(_source("F144")) if text.text == "def"]
    negative, none = texts
    assert none.x - negative.x == pytest.approx(3.0, abs=0.5)


# F148 -------------------------------------------------------------------------------------


@pytest.mark.xfail(strict=True, reason="F148")
def test_f148_a_line_of_words_keeps_its_hspace_between_them():
    texts = _texts(_source("F148"))
    assert _word(texts, "b").x - _word(texts, "a").x >= 10.0


# F170 -------------------------------------------------------------------------------------


@pytest.mark.xfail(strict=True, reason="F170")
def test_f170_one_italic_word_in_a_justified_markup_leaves_the_others_upright():
    assert not _word(_texts(_source("F170")), "See").style.italic


# F180 -------------------------------------------------------------------------------------


@pytest.mark.xfail(strict=True, reason="F180")
def test_f180_the_note_command_of_lilypond_2_26_is_read():
    assert _errors(_source("F180")) == []


# F187 -------------------------------------------------------------------------------------


@pytest.mark.xfail(strict=True, reason="F187")
def test_f187_a_flat_sign_in_a_markup_string_is_drawn_as_the_flat_glyph():
    texts = _texts(_source("F187"))
    assert not any("♭" in text.text for text in texts)


# F195 -------------------------------------------------------------------------------------


def _instrument_name_texts(markup: str) -> list[Text]:
    staff = "\\new Staff \\with { instrumentName = \\markup " + markup + " } { c'1 }"
    return _texts(VERSION + staff)


@pytest.mark.xfail(strict=True, reason="F195")
def test_f195_a_raise_in_an_instrument_name_lifts_it():
    plain = _instrument_name_texts('"Flute"')[0].y
    lifted = _instrument_name_texts('\\raise #3 "Flute"')[0].y
    assert plain - lifted >= 2.0


@pytest.mark.xfail(strict=True, reason="F195")
def test_f195_a_center_column_in_an_instrument_name_centres_its_lines():
    first, second = _instrument_name_texts('\\center-column { "Flute" "in C" }')
    centre = [(ink_box(text)[0] + ink_box(text)[1]) / 2 for text in (first, second)]  # type: ignore[index]
    assert centre[0] == pytest.approx(centre[1], abs=0.3)


def test_f195_a_column_in_an_instrument_name_sets_one_line_under_the_other():
    first, second = _instrument_name_texts('\\column { "Flute" "in C" }')
    assert second.y > first.y


# F202 -------------------------------------------------------------------------------------


@pytest.mark.xfail(strict=True, reason="F202")
def test_f202_the_instrument_name_of_a_staff_group_is_drawn():
    assert any(text.text == "104" for text in _texts(_source("F202")))


# F208 -------------------------------------------------------------------------------------


@pytest.mark.xfail(strict=True, reason="F208")
def test_f208_a_flat_command_in_a_line_stands_between_its_words_not_over_them():
    source = _source("F208")
    (flat,) = _glyphs(source, "accidentalFlat")
    boxes = [ink_box(text) for text in _texts(source)]
    assert not any(box and box[0] < flat.x < box[1] for box in boxes)


# F213 -------------------------------------------------------------------------------------


def test_f213_a_bold_word_in_a_concat_leaves_a_gap_before_the_next_word():
    texts = _texts(_source("F213"))
    bold, plain = _word(texts, "pression"), _word(texts, "selon")
    assert bold.style.bold
    assert not plain.style.bold
    assert plain.x - _right(bold) >= 0.5


# F214 -------------------------------------------------------------------------------------


@pytest.mark.xfail(strict=True, reason="F214")
def test_f214_one_styled_word_in_a_justify_line_leaves_the_others_plain():
    assert not _word(_texts(_source("F214")), "a").style.italic


# F215 -------------------------------------------------------------------------------------


def test_f215_an_underlined_word_carries_its_underline():
    assert any(UNDERLINE in text.text for text in _texts(_source("F215")))


# F217 -------------------------------------------------------------------------------------


@pytest.mark.xfail(strict=True, reason="F217")
def test_f217_a_sharp_command_in_a_justify_line_is_drawn():
    source = _source("F217")
    drawn = _glyphs(source, "accidentalSharp") or [t for t in _texts(source) if "♯" in t.text]
    assert drawn


# F218 -------------------------------------------------------------------------------------


@pytest.mark.xfail(strict=True, reason="F218")
def test_f218_a_score_inside_a_markup_is_not_printed_as_words():
    assert not any("Staff" in text.text for text in _texts(_source("F218")))


# F221 -------------------------------------------------------------------------------------


@pytest.mark.xfail(strict=True, reason="F221")
def test_f221_the_instrument_name_of_a_piano_staff_is_drawn_beside_its_staves_names():
    assert any(text.text == "II" for text in _texts(_source("F221")))


# F222 -------------------------------------------------------------------------------------


@pytest.mark.xfail(strict=True, reason="F222")
def test_f222_a_bold_instrument_name_is_set_in_bold():
    assert _word(_texts(_source("F222")), "1").style.bold


# F227 -------------------------------------------------------------------------------------


@pytest.mark.xfail(strict=True, reason="F227")
def test_f227_one_italic_word_in_a_text_script_leaves_the_others_upright():
    assert not _word(_texts(_source("F227")), "Allegretto").style.italic


# F236 -------------------------------------------------------------------------------------


def test_f236_an_underline_survives_an_hspace_in_the_same_line():
    assert any(UNDERLINE in text.text for text in _texts(_source("F236")))


# F237 -------------------------------------------------------------------------------------


def test_f237_a_large_hspace_moves_the_second_word_far_to_the_right():
    texts = _texts(_source("F237"))
    assert _word(texts, "12").x - _word(texts, "No.").x >= 70.0


# F247 and F248 ----------------------------------------------------------------------------


def test_f247_the_footer_plate_number_is_set_in_bold():
    (line,) = parse(_source("F247")).score.footer
    assert line.style == "bold"


@pytest.mark.xfail(strict=True, reason="F247")
def test_f247_the_page_number_of_a_bold_header_is_set_in_bold():
    # The score has no field for this yet: ``page_number_style`` is the name the test expects.
    assert getattr(parse(_source("F247")).score, "page_number_style", "") == "bold"


@pytest.mark.xfail(strict=True, reason="F247")
def test_f247_a_header_with_the_number_last_puts_it_at_the_right():
    assert parse(_source("F247")).score.page_number_place == "top-right"


@pytest.mark.xfail(strict=True, reason="F248")
def test_f248_a_null_item_counts_in_a_header_fill_line_so_the_number_stands_at_the_right():
    assert parse(_source("F248")).score.page_number_place == "top-right"


# F257 -------------------------------------------------------------------------------------


@pytest.mark.xfail(strict=True, reason="F257")
def test_f257_a_zero_size_translated_item_in_a_line_takes_no_room():
    texts = _texts(_source("F257"))
    note = _word(texts, "note")
    assert note is not _word(texts, "a")
    assert _word(texts, "b").x - _right(_word(texts, "a")) < 3.0


# F268 -------------------------------------------------------------------------------------


@pytest.mark.xfail(strict=True, reason="F268")
def test_f268_a_raise_on_the_only_footer_item_does_not_move_it_as_in_lilypond():
    (line,) = parse(_source("F268")).score.footer
    assert line.raised == 0.0


# F272 -------------------------------------------------------------------------------------


@pytest.mark.xfail(strict=True, reason="F272")
def test_f272_a_translate_inside_with_dimensions_lifts_the_word_above_the_next_markup():
    texts = _texts(_source("F272"))
    assert _word(texts, "after").y - _word(texts, "raised").y >= 4.0


# F275 -------------------------------------------------------------------------------------


@pytest.mark.xfail(strict=True, reason="F275")
def test_f275_a_fill_line_with_an_empty_first_item_sets_the_other_at_the_right_end():
    assert _right(_word(_texts(_source("F275")), "X")) >= 55.0


# F294 -------------------------------------------------------------------------------------


@pytest.mark.xfail(strict=True, reason="F294")
def test_f294_a_musicglyph_in_a_markup_is_drawn_smaller_under_fontsize_and_magnify():
    glyphs = _glyphs(_source("F294"), "stringsUpBow")
    assert len(glyphs) == 3
    assert glyphs[1].scale < glyphs[0].scale
    assert glyphs[2].scale < glyphs[0].scale


# F312 -------------------------------------------------------------------------------------


def test_f312_a_column_after_bold_text_does_not_overlap_it():
    texts = _texts(_source("F312"))
    bold = next(text for text in texts if text.style.bold)
    column = _word(texts, "Springender")
    assert column.x >= _right(bold)
    assert not column.style.bold


# F320 -------------------------------------------------------------------------------------


@pytest.mark.xfail(strict=True, reason="F320")
def test_f320_an_if_on_first_page_before_an_unbraced_markup_prints_on_the_first_page_only():
    (line,) = parse(_source("F320")).score.footer
    assert line.first_only


# F323 -------------------------------------------------------------------------------------


@pytest.mark.xfail(strict=True, reason="F323")
def test_f323_the_odd_and_the_even_footer_each_print_on_their_own_pages():
    pytest.importorskip("PySide6.QtWidgets")
    from euterpes.ui import page_dress

    dress = page_dress.current(parse(_source("F323")).score)
    assert [line.text for line in dress.footer_lines(0)] == ["odd"]
    assert [line.text for line in dress.footer_lines(1)] == ["even"]


# F332 -------------------------------------------------------------------------------------


@pytest.mark.xfail(strict=True, reason="F332")
def test_f332_a_draw_line_rule_in_a_note_markup_is_drawn_under_the_staff():
    source = _source("F332")
    layout = layout_score(parse(source).score, LayoutOptions(width=100.0))
    system = layout.systems[0]
    bottom = system.staff_tops[0] + 4.0
    assert any(
        isinstance(item, Line)
        and item.y1 == item.y2
        and item.y1 > bottom + 0.5
        and 8.0 <= item.x2 - item.x1 <= 12.0
        for item in system.items
    )


# F334 -------------------------------------------------------------------------------------


@pytest.mark.xfail(strict=True, reason="F334")
def test_f334_a_vspace_after_the_line_of_a_footer_column_lifts_the_line():
    (line,) = parse(_source("F334")).score.footer
    assert line.raised >= 3.0


# F342 -------------------------------------------------------------------------------------


@pytest.mark.xfail(strict=True, reason="F342")
def test_f342_a_translate_inside_with_dimensions_in_a_footer_moves_the_word_across():
    lines = {line.text: line for line in parse(_source("F342")).score.footer}
    assert lines["moved"].indent >= 4.5
