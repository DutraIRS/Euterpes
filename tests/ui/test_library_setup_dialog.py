"""Choosing where the piece library lives at the first start."""

from PySide6.QtWidgets import QFileDialog

from euterpes.ui.library_setup_dialog import LibrarySetupDialog


def test_browse_starts_at_the_nearest_folder_that_exists(qt, tmp_path, monkeypatch):
    """The suggested library doesn't exist yet at the first start; a dialog given a missing
    folder opens somewhere unrelated (KDE's in the working folder)."""
    asked = []

    def chooser(_parent, _title, start):
        asked.append(start)
        return str(tmp_path / "Chosen")

    monkeypatch.setattr(QFileDialog, "getExistingDirectory", staticmethod(chooser))
    dialog = LibrarySetupDialog()
    dialog._path.setText(str(tmp_path / "Documents" / "Euterpes" / "Library"))
    dialog._browse()
    assert asked == [str(tmp_path)]
    assert dialog.chosen_path() == tmp_path / "Chosen"
