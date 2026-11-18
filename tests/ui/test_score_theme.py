"""The score can have a theme of its own, different from the program's."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6.QtWidgets")

from euterpes.ui import theme


@pytest.fixture(autouse=True)
def restore(qt):
    yield
    theme.apply_theme(qt, "dark")
    theme.apply_score_theme("match")


def test_the_score_follows_the_program_until_given_its_own_theme(qt):
    theme.apply_theme(qt, "light")
    theme.apply_score_theme("match")
    assert theme.score_theme() is theme.current()
    assert theme.score_theme().name == "light"


def test_the_score_keeps_its_theme_when_the_program_changes(qt):
    theme.apply_theme(qt, "dark")
    theme.apply_score_theme("sepia")
    assert theme.score_theme().name == "sepia"
    theme.apply_theme(qt, "midnight")
    assert theme.score_theme().name == "sepia"


def test_every_named_score_theme_can_be_chosen(qt):
    theme.apply_theme(qt, "dark")
    for name in theme.SCORE_THEMES:
        theme.apply_score_theme(name)
        if name == "match":
            assert theme.score_theme() is theme.current()
        else:
            assert theme.score_theme().name == name


def test_an_unknown_score_theme_falls_back_to_the_program(qt):
    theme.apply_theme(qt, "midnight")
    theme.apply_score_theme("nonsense")
    assert theme.score_theme() is theme.current()
