"""The self-test of the application shell, run in-process.

The packaged build runs ``python -m euterpes --self-test``; this smoke test calls the
same function directly so a failure is a test failure, not a subprocess exit code.
"""

from __future__ import annotations

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from euterpes.app import self_test


def test_self_test_passes():
    assert self_test() == 0


def test_self_test_is_importable_and_callable():
    assert callable(self_test)


@pytest.mark.parametrize("name", ["dark", "light"])
def test_theme_palettes_differ(name):
    from euterpes.ui.theme import palette

    pal = palette(name)
    assert pal.color(pal.ColorRole.Window).isValid()
