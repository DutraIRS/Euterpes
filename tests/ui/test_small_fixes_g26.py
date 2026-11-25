"""Small fixes of 2026-11-25 (G26): the wheel, the emoji row, the library button, the zoom keys."""

import pytest

pytest.importorskip("PySide6.QtWidgets")


def test_the_library_page_offers_a_location_only_when_there_is_none(qt, tmp_path):
    from euterpes.services.library import Library
    from euterpes.ui.library_page import LibraryPage

    page = LibraryPage()
    page.set_library(None)
    assert not page._choose_button.isHidden()
    page.set_library(Library(tmp_path))
    assert page._choose_button.isHidden()
