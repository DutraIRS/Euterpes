"""Fixtures for the tests of the interface: one Qt application, drawing offscreen."""

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtWidgets import QApplication


@pytest.fixture(scope="session")
def qt():
    """The application every widget needs."""
    return QApplication.instance() or QApplication(["test"])
