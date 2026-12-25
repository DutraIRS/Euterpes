"""The library's workflows where they went wrong: choosing it, filling it, searching, opening."""

from pathlib import Path

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtWidgets import QMessageBox

from euterpes import settings
from euterpes.core.library import LibraryPiece
from euterpes.services.importing import Importer, ImportFailedError
from euterpes.services.library import Library
from euterpes.ui.library_controller import LibraryController
from euterpes.ui.library_page import LibraryPage
from euterpes.ui.library_setup_dialog import LibrarySetupDialog

MUSIC = "{ c'4 d' e' f' }"


def _library(root: Path, *pieces: tuple[str, str, str, str]) -> Library:
    """A library of (slug, title, composer, folder)."""
    library = Library(root)
    source = root.parent / "source.ly"
    source.write_text(MUSIC, encoding="utf-8")
    for slug, title, composer, folder in pieces:
        library.add_piece(LibraryPiece(slug, title, composer), {"ly": source}, under=folder)
    return library


def _shown(page: LibraryPage) -> set[str]:
    found, pending = set(), [page._tree.invisibleRootItem()]
    while pending:
        item = pending.pop()
        for number in range(item.childCount()):
            child = item.child(number)
            if not child.isHidden():
                found.add(child.text(0).removeprefix("\U0001f4c3 "))
                pending.append(child)
    return found


def test_a_search_finds_by_any_detail_and_folder_without_accents_or_capitals(qt, tmp_path):
    page = LibraryPage()
    page.set_library(
        _library(
            tmp_path / "library",
            ("chopin-etude", "Étude", "Chopin", "romantic"),
            ("bach-polonaise", "Polonaise", "Bach", "baroque"),
        )
    )
    page._search.setText("etude CHOPIN")
    assert _shown(page) == {"Romantic", "Étude"}
    page._search.setText("baroque")
    assert _shown(page) == {"Baroque", "Polonaise"}
    page.refresh()
    assert _shown(page) == {"Baroque", "Polonaise"}, "the search stays when the tree is redrawn"
    page._search.setText("")
    assert _shown(page) == {"Romantic", "Étude", "Baroque", "Polonaise"}


@pytest.mark.parametrize(
    "body", ["[1, 2]", "{", '{"slug": "x", "title": "t", "composer": "c", "character": null}']
)
def test_another_program_s_metadata_file_is_passed_over(qt, tmp_path, body):
    library = _library(tmp_path / "library", ("a-piece", "A Piece", "A", ""))
    (library.root / "foreign").mkdir()
    (library.root / "foreign" / "metadata.json").write_text(body, encoding="utf-8")
    page = LibraryPage()
    page.set_library(library)
    assert [piece.title for piece in library.list_pieces()] == ["A Piece"]


def test_a_piece_folder_renamed_by_hand_still_opens(qt, tmp_path):
    library = _library(tmp_path / "library", ("a-piece", "A Piece", "A", ""))
    (library.root / "a-piece").rename(library.root / "mine now")
    page = LibraryPage()
    page.set_library(library)
    opened = []
    page.open_requested.connect(lambda text, _name, _folder: opened.append(text))
    page._double_clicked(page.find_item(("mine now",)), 0)
    assert opened == [MUSIC]


def test_of_two_copies_of_a_piece_the_chosen_one_is_renamed(qt, tmp_path):
    library = _library(
        tmp_path / "library", ("a-piece", "A Piece", "A", "one"), ("a-piece", "A Piece", "A", "two")
    )
    page = LibraryPage()
    page.set_library(library)
    page.rename_piece("a-piece", "Other", ("two", "a-piece"))
    assert (library.root / "one" / "a-piece").is_dir()
    assert (library.root / "two" / "a-other" / "a-other.ly").is_file()


def test_a_piece_that_cannot_be_read_says_so(qt, tmp_path, monkeypatch):
    library = _library(tmp_path / "library", ("a-piece", "A Piece", "A", ""))
    (library.root / "a-piece" / "a-piece.ly").write_bytes(b"{ c'1 } % \xe9")
    said = []
    monkeypatch.setattr(QMessageBox, "warning", lambda _p, _t, text: said.append(text))
    page = LibraryPage()
    page.set_library(library)
    page._double_clicked(page.find_item(("a-piece",)), 0)
    assert len(said) == 1 and "A Piece" in said[0]


@pytest.mark.parametrize("typed", ["", "   ", "Library", "./here"])
def test_the_library_needs_a_whole_path(qt, typed):
    dialog = LibrarySetupDialog()
    dialog._path.setText(typed)
    assert not dialog._ok.isEnabled()


def test_a_folder_that_cannot_be_made_is_reported(qt, tmp_path, monkeypatch):
    said = []
    monkeypatch.setattr(QMessageBox, "warning", lambda _p, _t, text: said.append(text))
    (tmp_path / "a-file").write_text("x", encoding="utf-8")
    page = LibraryPage()
    LibraryController(page, page, "Bravura")._fill(tmp_path / "a-file")
    assert said and not settings.get(settings.LIBRARY_PATH)


def test_a_lilypond_file_comes_in_as_it_is_written(tmp_path):
    path = tmp_path / "mine.ly"
    path.write_text("% my own\n{ c'1 }\n", encoding="utf-8")
    assert Importer().read(path).texts == ("% my own\n{ c'1 }\n",)
    path.write_text("% nothing here", encoding="utf-8")
    with pytest.raises(ImportFailedError):
        Importer().read(path)


def test_a_piece_is_opened_with_the_files_it_includes(qt, tmp_path):
    """What is opened is a copy that stands in no folder, where no included file is found."""
    library = Library(tmp_path)
    folder = tmp_path / "tune"
    source = tmp_path / "source.ly"
    source.write_text('\\include "notes.ily"\n{ \\melody }\n', encoding="utf-8")
    library.add_piece(LibraryPiece(slug="tune", title="Tune", composer=""), {"ly": source})
    (folder / "notes.ily").write_text("melody = { c'4 }\n", encoding="utf-8")
    page = LibraryPage()
    page.set_library(library)
    opened = []
    page.open_requested.connect(lambda text, _name, _folder: opened.append(text))
    page._double_clicked(page.find_item(("tune",)), 0)
    assert opened == ["melody = { c'4 }\n\n\n{ \\melody }\n"]
