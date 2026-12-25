r"""How the bar numbers are set: read from ``\override Score.BarNumber``, written and read back."""

from dataclasses import replace

import pytest

from euterpes.core.importers.writing import write_score
from euterpes.core.lilypond import parse
from euterpes.core.model import BarNumberLook

MUSIC = r"c'1 \break d'1"

SETTINGS = [
    ("font-size = #0", BarNumberLook(steps=0.0)),
    ("font-size = 1.5", BarNumberLook(steps=1.5)),
    ("font-shape = #'italic", BarNumberLook(italic=True)),
    ("font-shape = #'upright", BarNumberLook()),
    ("font-series = #'bold", BarNumberLook(bold=True)),
    ("font-series = #'medium", BarNumberLook()),
    ("self-alignment-X = #LEFT", BarNumberLook(side=-1.0)),
    ("self-alignment-X = #CENTER", BarNumberLook(side=0.0)),
    ("self-alignment-X = #-0.5", BarNumberLook(side=-0.5)),
    ("padding = #2.4", BarNumberLook(padding=2.4)),
    ("padding = #'()", BarNumberLook()),
    ("color = #red", BarNumberLook()),
]


@pytest.mark.parametrize(("setting", "look"), SETTINGS)
def test_a_setting_is_read_in_a_layout_and_in_the_music(setting, look):
    layout = rf"\layout {{ \context {{ \Score \override BarNumber.{setting} }} }}"
    assert parse(rf"\score {{ {{ {MUSIC} }} {layout} }}").score.bar_number_look == look
    music = rf"{{ \override Score.BarNumber.{setting} {MUSIC} }}"
    assert parse(music).score.bar_number_look == look


def test_a_setting_for_one_number_is_not_that_of_all():
    music = rf"{{ \once \override Score.BarNumber.font-size = #3 {MUSIC} }}"
    assert parse(music).score.bar_number_look == BarNumberLook()


@pytest.mark.parametrize(
    "look",
    [
        BarNumberLook(),
        BarNumberLook(0.0, italic=True, side=-1.0, padding=2.4),
        BarNumberLook(-3.0, bold=True, side=0.0),
        BarNumberLook(side=0.5),
    ],
)
def test_what_is_written_reads_back_the_same(look):
    score = replace(parse(f"{{ {MUSIC} }}").score, bar_number_look=look)
    text = write_score(score)
    assert text.count("BarNumber") == (0 if look == BarNumberLook() else text.count("\\override"))
    assert parse(text).score.bar_number_look == look
    assert parse(text).score.bar_numbers


def test_a_score_without_bar_numbers_is_written_without():
    look = BarNumberLook(italic=True)
    score = replace(parse(f"{{ {MUSIC} }}").score, bar_numbers=False, bar_number_look=look)
    text = write_score(score)
    assert "\\omit BarNumber" in text and "\\override" not in text
    assert not parse(text).score.bar_numbers
