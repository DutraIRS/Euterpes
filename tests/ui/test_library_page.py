"""The library page: the folder tree and the chosen piece's details."""

import shutil
import time
from pathlib import Path

from PySide6.QtCore import QFile
from PySide6.QtGui import QDesktopServices
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QInputDialog, QMessageBox

from euterpes.core.library import LibraryPiece
from euterpes.services.library import Library
from euterpes.ui.library_page import LibraryPage, _piece_lines
from euterpes.ui.pdf_preview import REST_DELAY_MS


def test_piece_lines_is_empty_for_no_piece():
    assert _piece_lines(None) == ""


def test_piece_lines_lists_only_the_parts_that_are_known():
    piece = LibraryPiece(
        slug="a",
        title="T",
        composer="A Composer",
        catalogue="Op. 1",
        character=("Romantic",),
        licence="Public domain",
    )
    assert _piece_lines(piece) == "A Composer\nOp. 1\nRomantic\nPublic domain"


def _seed(tmp_path, under=""):
    library = Library(tmp_path)
    ly = tmp_path / "source.ly"
    ly.write_text("{ c'4 }", encoding="utf-8")
    piece = LibraryPiece(slug="a-piece", title="A Piece", composer="A Composer")
    library.add_piece(piece, {"ly": ly}, under=under)
    return library


def test_with_no_library_the_tree_is_empty_and_nothing_can_be_opened(qt):
    page = LibraryPage()
    page.set_library(None)
    assert page._tree.topLevelItemCount() == 0
    assert not page._open_button.isEnabled()
    assert page._open_button.isHidden()  # no greyed-out button where nothing is chosen


def test_a_button_makes_a_category_where_the_tree_is_chosen(tmp_path, qt, monkeypatch):
    page = LibraryPage()
    page.set_library(_seed(tmp_path, under="piano"))
    names = iter(["Voice", "Etudes", "Waltzes"])
    monkeypatch.setattr(QInputDialog, "getText", lambda *_a, **_k: (next(names), True))
    page._category_button.click()
    assert (tmp_path / "voice").is_dir(), "nothing chosen: at the top"
    page.find_item(("piano",)).setSelected(True)
    page._category_button.click()
    assert (tmp_path / "piano" / "etudes").is_dir()
    page._tree.clearSelection()
    page.find_item(("piano", "a-piece")).setSelected(True)
    page._category_button.click()
    assert (tmp_path / "piano" / "waltzes").is_dir(), "beside the piece chosen"


def test_the_open_button_shows_only_while_a_piece_is_chosen(tmp_path, qt):
    page = LibraryPage()
    page.set_library(_seed(tmp_path))
    assert page._open_button.isHidden()
    item = page._tree.topLevelItem(0)
    item = item.child(0) if item.childCount() else item
    item.setSelected(True)
    assert not page._open_button.isHidden()
    page._tree.clearSelection()
    assert page._open_button.isHidden()


def test_pieces_appear_in_the_tree_and_selecting_one_shows_its_details(tmp_path, qt):
    library = _seed(tmp_path, under="Romantic")
    page = LibraryPage()
    page.set_library(library)

    assert page._tree.topLevelItemCount() == 1
    folder_item = page._tree.topLevelItem(0)
    assert folder_item.text(0) == "Romantic"
    piece_item = folder_item.child(0)
    assert piece_item.text(0) == "\U0001f4c3 A Piece"

    piece_item.setSelected(True)

    assert page._title.text() == "A Piece"
    assert page._open_button.isEnabled()


def test_opening_a_piece_emits_its_lilypond_text(tmp_path, qt):
    library = _seed(tmp_path)
    page = LibraryPage()
    page.set_library(library)
    page._tree.topLevelItem(0).setSelected(True)

    received = []
    page.open_requested.connect(lambda text, name: received.append((text, name)))
    page._open_chosen()

    assert received == [("{ c'4 }", "A Piece")]


def test_double_clicking_a_piece_opens_it_at_once(tmp_path, qt):
    library = _seed(tmp_path, under="Baroque")
    page = LibraryPage()
    page.set_library(library)
    received = []
    page.open_requested.connect(lambda text, name: received.append((text, name)))

    piece_item = page._tree.topLevelItem(0).child(0)
    page._double_clicked(piece_item, 0)

    assert received == [("{ c'4 }", "A Piece")]


def test_double_clicking_a_folder_does_not_open_anything(tmp_path, qt):
    library = _seed(tmp_path, under="Baroque")
    page = LibraryPage()
    page.set_library(library)
    received = []
    page.open_requested.connect(lambda text, name: received.append((text, name)))

    page._double_clicked(page._tree.topLevelItem(0), 0)

    assert received == []


def _tree_names(page):
    """The tree's labels, nested as on the page."""

    def names(item):
        return (item.text(0), [names(item.child(i)) for i in range(item.childCount())])

    return [names(page._tree.topLevelItem(i)) for i in range(page._tree.topLevelItemCount())]


def test_the_tree_is_the_folder_tree_in_title_case(tmp_path, qt):
    library = Library(tmp_path / "library")
    ly = tmp_path / "source.ly"
    ly.write_text("{ c'4 }", encoding="utf-8")
    piece = LibraryPiece(slug="seikilos-epitaph", title="", composer="Seikilos")
    library.add_piece(piece, {"ly": ly}, under="antiquity/seikilos")
    (library.root / "late-romantic").mkdir()
    page = LibraryPage()
    page.set_library(library)

    assert _tree_names(page) == [
        ("Antiquity", [("Seikilos", [("\U0001f4c3 Seikilos Epitaph", [])])]),
        ("Late Romantic", []),
    ]


def _seed_apart(tmp_path):
    library = Library(tmp_path / "library")
    ly = tmp_path / "source.ly"
    ly.write_text("{ c'4 }", encoding="utf-8")
    library.add_piece(LibraryPiece(slug="a-piece", title="A Piece", composer="A"), {"ly": ly})
    return library


def test_categories_made_renamed_and_moved_on_the_page_change_the_folders(tmp_path, qt):
    library = _seed_apart(tmp_path)
    root = library.root
    page = LibraryPage()
    page.set_library(library)

    page.make_category((), "Late Romantic")
    assert (root / "late-romantic").is_dir()
    page.rename_category(("late-romantic",), "Favourites")
    assert (root / "favourites").is_dir()
    page.move(("a-piece",), ("favourites",))

    assert library.find("a-piece") == root / "favourites" / "a-piece"
    assert _tree_names(page) == [("Favourites", [("\U0001f4c3 A Piece", [])])]
    page.move(("favourites", "a-piece"), ())
    page.remove_category(("favourites",))
    assert _tree_names(page) == [("\U0001f4c3 A Piece", [])]


def test_a_move_onto_a_folder_of_the_same_name_is_refused_in_plain_words(tmp_path, qt, monkeypatch):
    library = _seed_apart(tmp_path)
    library.make_folder(("baroque",), "a-piece")
    page = LibraryPage()
    page.set_library(library)
    said = []
    monkeypatch.setattr(QMessageBox, "warning", lambda _parent, _title, text: said.append(text))

    page.move(("a-piece",), ("baroque",))
    page.make_category((), "baroque")

    taken = "The library could not be changed: there is already a file or folder of that name"
    assert said == [taken, taken]
    assert library.find("a-piece") == library.root / "a-piece"


def test_dropping_a_piece_on_a_category_moves_it_there(tmp_path, qt):
    from PySide6.QtCore import QMimeData, QPointF, Qt
    from PySide6.QtGui import QDropEvent

    library = _seed_apart(tmp_path)
    library.make_folder((), "baroque")
    page = LibraryPage()
    page.resize(600, 400)
    page.set_library(library)
    page.show()
    target = page.find_item(("baroque",))
    page._tree.setCurrentItem(page.find_item(("a-piece",)))
    where = QPointF(page._tree.visualItemRect(target).center())
    drop = QDropEvent(
        where,
        Qt.DropAction.MoveAction,
        QMimeData(),
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    page._tree.dropEvent(drop)

    assert library.find("a-piece") == library.root / "baroque" / "a-piece"
    assert _tree_names(page) == [("Baroque", [("\U0001f4c3 A Piece", [])])]


def _wait(qt, condition, seconds=5.0):
    end = time.monotonic() + seconds
    while not condition() and time.monotonic() < end:
        qt.processEvents()
        time.sleep(0.01)
    return condition()


def test_a_piece_renamed_on_the_page_is_renamed_on_disk(tmp_path, qt):
    library = _seed_apart(tmp_path)
    page = LibraryPage()
    page.set_library(library)
    page.find_item(("a-piece",)).setSelected(True)

    page.rename_piece("a-piece", "Another Piece")

    assert library.find("a-another-piece") == library.root / "a-another-piece"
    assert (library.root / "a-another-piece" / "a-another-piece.ly").is_file()
    assert _tree_names(page) == [("\U0001f4c3 Another Piece", [])]


def test_a_piece_removed_on_the_page_goes_to_the_bin(tmp_path, qt, monkeypatch):
    library = _seed_apart(tmp_path)
    binned = []

    def to_bin(path):
        binned.append(Path(path))
        shutil.rmtree(path)
        return True

    monkeypatch.setattr(QFile, "moveToTrash", to_bin)
    page = LibraryPage()
    page.set_library(library)

    page.remove_piece("a-piece")

    assert binned == [library.root / "a-piece"]
    assert _tree_names(page) == []


def test_show_in_folder_opens_the_folder_of_a_piece_or_category(tmp_path, qt, monkeypatch):
    library = _seed(tmp_path, under="baroque")
    opened = []
    monkeypatch.setattr(QDesktopServices, "openUrl", lambda url: opened.append(url.toLocalFile()))
    page = LibraryPage()
    page.set_library(library)

    page._show_folder(("baroque", "a-piece"))

    assert [Path(path) for path in opened] == [tmp_path / "baroque" / "a-piece"]


def test_changes_made_on_disk_outside_euterpes_show_on_the_page(tmp_path, qt):
    library = _seed_apart(tmp_path)
    page = LibraryPage()
    page.set_library(library)
    page.find_item(("a-piece",)).setSelected(True)

    (library.root / "romantic").mkdir()
    assert _wait(qt, lambda: page.find_item(("romantic",)) is not None)
    shutil.move(str(library.root / "a-piece"), str(library.root / "romantic" / "a-piece"))
    assert _wait(qt, lambda: _tree_names(page) == [("Romantic", [("\U0001f4c3 A Piece", [])])])
    shutil.rmtree(library.root / "romantic")
    assert _wait(qt, lambda: _tree_names(page) == [])


def test_the_page_keeps_the_chosen_piece_when_it_is_drawn_again(tmp_path, qt):
    library = _seed_apart(tmp_path)
    page = LibraryPage()
    page.set_library(library)
    page.find_item(("a-piece",)).setSelected(True)

    page.refresh()

    assert page._title.text() == "A Piece"


class FakePdfPages:
    """Draws any PDF as two white pages and records what it was asked for."""

    def __init__(self):
        self.asked = []

    def render(self, path, width, limit):
        self.asked.append((path, limit))
        return [(width, width, b"\xff" * width * width * 3)] * min(2, limit)


def test_a_piece_with_a_pdf_shows_its_pages_and_one_without_shows_none(tmp_path, qt):
    library = _seed_apart(tmp_path)
    ly = tmp_path / "source.ly"
    library.add_piece(LibraryPiece(slug="b-piece", title="B Piece", composer="B"), {"pdf": ly})
    pages = FakePdfPages()
    page = LibraryPage(pages)
    page.resize(900, 500)
    page.show()
    page.set_library(library)

    page.find_item(("b-piece",)).setSelected(True)
    pdf = library.root / "b-piece" / "b-piece.pdf"
    assert pages.asked == [(pdf, 1)]  # the first page at once
    assert page._preview.page_count == 1 and page._preview.isVisible()
    assert _wait(qt, lambda: len(pages.asked) > 1)  # the rest, a moment later
    assert pages.asked[1] == (pdf, 12) and page._preview.page_count == 2

    page._tree.clearSelection()
    page.find_item(("a-piece",)).setSelected(True)
    assert page._preview.page_count == 0 and not page._preview.isVisible()

    page.find_item(("a-piece",)).setSelected(False)
    page.find_item(("b-piece",)).setSelected(True)
    page._tree.clearSelection()  # chosen away before the other pages were drawn
    pages.asked.clear()
    QTest.qWait(3 * REST_DELAY_MS)
    assert not pages.asked and page._preview.page_count == 0
