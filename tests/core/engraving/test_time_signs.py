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


def test_other_metres_print_as_numbers():
    assert _signs(_score("2/4")) == ["timeSig2", "timeSig4"]


@pytest.mark.parametrize("before", ["", NUMBERS])
@pytest.mark.parametrize("metre", ["4/4", "2/2"])
def test_musicxml_and_lilypond_keep_the_choice(metre, before):
    score = _score(metre, before)
    through_musicxml = read_musicxml(write_musicxml(score).encode("utf-8"))
    assert through_musicxml.numeric_time is bool(before)
    assert parse(write_score(through_musicxml)).score.numeric_time is bool(before)
