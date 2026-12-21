"""4/4 and 2/2 print as C and ¢ unless the score asks for numbers, and files keep the choice."""

import pytest

from euterpes.core.engraving import Glyph, LayoutOptions, layout_score
from euterpes.core.exporters.musicxml import write_musicxml
from euterpes.core.importers.musicxml import read_musicxml
from euterpes.core.importers.writing import write_score
from euterpes.core.lilypond import parse

NUMBERS = "\\numericTimeSignature "


def _score(metre, before=""):
    return parse("{ " + before + f"\\time {metre} c'1 }}").score


def _signs(score):
    laid = layout_score(score, LayoutOptions(width=90))
    items = [item for system in laid.systems for item in system.items]
    return [i.name for i in items if isinstance(i, Glyph) and i.name.startswith("timeSig")]


@pytest.mark.parametrize(("metre", "sign"), [("4/4", "timeSigCommon"), ("2/2", "timeSigCutCommon")])
def test_common_and_cut_time_print_as_their_signs(metre, sign):
    assert _signs(_score(metre)) == [sign]


def test_numbers_print_when_the_score_asks_for_them():
    assert _signs(_score("4/4", NUMBERS)) == ["timeSig4", "timeSig4"]
    assert _signs(_score("2/2", NUMBERS)) == ["timeSig2", "timeSig2"]


def test_numbers_asked_for_in_one_score_of_a_book_hold_for_that_score_only():
    from euterpes.core.lilypond.document import book

    scores = book(r"\score { \time 4/4 c1 } \score { \numericTimeSignature \time 4/4 d1 }")
    assert [score.numeric_time for score in scores] == [False, True]
    held = book(r"\score { c1 \layout { \numericTimeSignature } } \score { d1 }")
    assert [score.numeric_time for score in held] == [True, False]
    every = book(r"\layout { \numericTimeSignature } \score { c1 } \score { d1 }")
    assert [score.numeric_time for score in every] == [True, True]


def test_a_staff_s_own_choice_holds_for_it_alone():
    r"""As LilyPond: ``\numericTimeSignature`` in one staff and ``TimeSignature.style = #'C``
    in the other, each staff's 4/4 prints as its own asks."""
    score = parse(
        r"<< \new Staff { \time 4/4 \numericTimeSignature c'1 }"
        r" \new Staff { \time 4/4 \override Staff.TimeSignature.style = #'C c'1 } >>"
    ).score
    laid = layout_score(score, LayoutOptions(width=90))
    items = [
        i for i in laid.systems[0].items if isinstance(i, Glyph) and i.name.startswith("timeSig")
    ]
    tops = laid.systems[0].staff_tops
    by_staff: dict[int, list[str]] = {number: [] for number in range(len(tops))}
    for item in items:
        number = min(range(len(tops)), key=lambda each: abs(tops[each] + 2 - item.y))
        by_staff[number].append(item.name)
    assert by_staff[0] == ["timeSig4", "timeSig4"]
    assert by_staff[1] == ["timeSigCommon"]


def test_the_style_override_prints_c_and_the_numbered_style_numbers():
    assert _signs(_score("4/4", r"\override Staff.TimeSignature.style = #'C ")) == ["timeSigCommon"]
    assert _signs(_score("4/4", r"\override Staff.TimeSignature.style = #'numbered ")) == [
        "timeSig4",
        "timeSig4",
    ]


def test_the_override_and_the_default_overrule_the_score_s_own():
    assert _signs(_score("4/4", r"\numericTimeSignature \defaultTimeSignature ")) == [
        "timeSigCommon"
    ]
    assert _signs(
        _score("4/4", r"\numericTimeSignature \override Staff.TimeSignature.style = #'C ")
    ) == ["timeSigCommon"]
    back = r"\override Staff.TimeSignature.style = #'C \revert Staff.TimeSignature.style "
    assert _signs(_score("4/4", back)) == ["timeSigCommon"]


def test_other_metres_print_as_numbers():
    assert _signs(_score("2/4")) == ["timeSig2", "timeSig4"]


@pytest.mark.parametrize("before", ["", NUMBERS])
@pytest.mark.parametrize("metre", ["4/4", "2/2"])
def test_musicxml_and_lilypond_keep_the_choice(metre, before):
    score = _score(metre, before)
    through_musicxml = read_musicxml(write_musicxml(score).encode("utf-8"))
    assert through_musicxml.numeric_time is bool(before)
    assert parse(write_score(through_musicxml)).score.numeric_time is bool(before)
