"""The library page: the folder tree and the chosen piece's details."""

from euterpes.core.library import LibraryPiece
from euterpes.services.library import Library
from euterpes.ui.library_page import LibraryPage, _piece_lines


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


def test_pieces_appear_in_the_tree_and_selecting_one_shows_its_details(tmp_path, qt):
    library = _seed(tmp_path, under="Romantic")
    page = LibraryPage()
    page.set_library(library)

    assert page._tree.topLevelItemCount() == 1
    folder_item = page._tree.topLevelItem(0)
    assert folder_item.text(0) == "Romantic"
    piece_item = folder_item.child(0)
    assert piece_item.text(0) == "A Piece"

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
        ("Antiquity", [("Seikilos", [("Seikilos Epitaph", [])])]),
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
    assert _tree_names(page) == [("Favourites", [("A Piece", [])])]
    page.move(("favourites", "a-piece"), ())
    page.remove_category(("favourites",))
    assert _tree_names(page) == [("A Piece", [])]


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
    assert _tree_names(page) == [("Baroque", [("A Piece", [])])]
