"""Correcting a piece's details before it joins the library."""

from euterpes.core.library import LibraryPiece
from euterpes.ui.library_add_dialog import LibraryPieceDialog


def test_fields_start_from_the_guessed_piece(qt):
    guess = LibraryPiece(
        slug="a-b", title="A Title", composer="A Composer", catalogue="Op. 1", year="1900"
    )
    dialog = LibraryPieceDialog(guess)
    assert dialog._title.text() == "A Title"
    assert dialog._composer.text() == "A Composer"
    assert dialog._catalogue.text() == "Op. 1"
    assert dialog._year.text() == "1900"


def test_ok_is_disabled_until_title_and_composer_are_both_filled(qt):
    dialog = LibraryPieceDialog(LibraryPiece(slug="", title="", composer=""))
    ok = dialog._buttons.button(dialog._buttons.StandardButton.Ok)
    assert not ok.isEnabled()
    dialog._title.setText("A Title")
    assert not ok.isEnabled()
    dialog._composer.setText("A Composer")
    assert ok.isEnabled()


def test_piece_recomputes_the_slug_from_the_edited_title_and_composer(qt):
    dialog = LibraryPieceDialog(LibraryPiece(slug="old-slug", title="Old", composer="Old"))
    dialog._title.setText("New Title")
    dialog._composer.setText("New Composer")
    piece = dialog.piece()
    assert piece.slug == "new-composer-new-title"
    assert piece.title == "New Title"
    assert piece.composer == "New Composer"


def test_character_is_split_on_commas_and_trimmed(qt):
    dialog = LibraryPieceDialog(LibraryPiece(slug="a", title="A", composer="B"))
    dialog._character.setText(" Romantic ,  elegant,,dramatic ")
    assert dialog.piece().character == ("Romantic", "elegant", "dramatic")


def test_folder_defaults_to_empty(qt):
    dialog = LibraryPieceDialog(LibraryPiece(slug="a", title="A", composer="B"))
    assert dialog.folder() == ""
