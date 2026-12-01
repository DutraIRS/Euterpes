"""Fixtures shared by every test.

Tests never touch the real preferences, data folders, sound card or MIDI ports of the machine
they run on.
"""

import os

import pytest

# Qt draws into memory. Set before any test imports PySide6.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture(autouse=True)
def _own_data_folders(tmp_path_factory, monkeypatch):
    """Point the per-user folders at a temporary place, so tests leave no trace on the machine."""
    home = tmp_path_factory.mktemp("home")
    monkeypatch.setenv("LOCALAPPDATA", str(home / "local"))
    monkeypatch.setenv("XDG_DATA_HOME", str(home / "data"))
    monkeypatch.setenv("EUTERPES_SETTINGS_FILE", str(home / "settings.ini"))
