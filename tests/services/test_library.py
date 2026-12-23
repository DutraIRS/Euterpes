"""The piece library on disk: pieces kept together, under any folders the user likes."""

import contextlib
from pathlib import Path

import pytest

from euterpes.core.library import LibraryPiece, slug_for
from euterpes.services.library import Library


def _piece(slug="chopin-nocturne", title="Nocturne", composer="Chopin", **fields):
    return LibraryPiece(slug=slug, title=title, composer=composer, **fields)


def test_a_new_library_holds_no_pieces(tmp_path):
    library = Library(tmp_path)
    assert library.list_pieces() == []
    assert not library.has_piece("chopin-nocturne")
    assert library.find("chopin-nocturne") is None


def test_adding_a_piece_copies_every_format_and_writes_metadata(tmp_path):
    ly = tmp_path / "source.ly"
    mid = tmp_path / "source.mid"
    ly.write_text("{ c'4 }", encoding="utf-8")
    mid.write_bytes(b"MThd")
    library = Library(tmp_path / "library")

    stored = library.add_piece(_piece(), {"ly": ly, "mid": mid})

    assert stored.formats == frozenset({"ly", "mid"})
    piece_dir = library.find("chopin-nocturne")
    assert piece_dir == library.root / "chopin-nocturne"
    assert (piece_dir / "chopin-nocturne.ly").read_text(encoding="utf-8") == "{ c'4 }"
    assert (piece_dir / "chopin-nocturne.mid").read_bytes() == b"MThd"
    assert (piece_dir / "metadata.json").is_file()
    assert library.has_piece("chopin-nocturne")


def test_a_piece_can_be_placed_under_arbitrary_nested_folders(tmp_path):
    library = Library(tmp_path)
    library.add_piece(_piece(), {}, under="Romantic/Chopin")
    assert library.find("chopin-nocturne") == tmp_path / "Romantic" / "Chopin" / "chopin-nocturne"
    assert library.has_piece("chopin-nocturne")


def test_pieces_are_found_at_any_depth_and_in_any_mix_of_depths(tmp_path):
    library = Library(tmp_path)
    library.add_piece(_piece("flat-piece"), {})
    library.add_piece(_piece("one-deep", title="One"), {}, under="Composers")
    library.add_piece(_piece("three-deep", title="Three"), {}, under="A/B/C")

    slugs = {piece.slug for piece in library.list_pieces()}

    assert slugs == {"flat-piece", "one-deep", "three-deep"}


def test_entries_pairs_each_piece_with_the_folders_that_hold_it(tmp_path):
    library = Library(tmp_path)
    library.add_piece(_piece("flat-piece"), {})
    library.add_piece(_piece("nested-piece"), {}, under="Era/Composer")

    found = {piece.slug: parts for parts, piece in library.entries()}

    assert found == {"flat-piece": (), "nested-piece": ("Era", "Composer")}


def test_added_pieces_are_listed_sorted_by_composer_then_title(tmp_path):
    library = Library(tmp_path)
    library.add_piece(_piece("b-piece", title="Z", composer="B"), {})
    library.add_piece(_piece("a-piece", title="A", composer="A"), {}, under="Nested/Deeper")

    pieces = library.list_pieces()

    assert [piece.composer for piece in pieces] == ["A", "B"]


def test_pieces_of_one_name_are_listed_alike_whatever_order_the_disk_gives(tmp_path, monkeypatch):
    library = Library(tmp_path)
    library.add_piece(_piece("chopin-nocturne"), {})
    library.add_piece(_piece("chopin-nocturne-2"), {})
    walk = Path.rglob
    for backwards in (False, True):
        monkeypatch.setattr(
            Path,
            "rglob",
            lambda self, pattern, backwards=backwards: sorted(
                walk(self, pattern), reverse=backwards
            ),
        )
        slugs = [piece.slug for piece in library.list_pieces()]
        assert slugs == ["chopin-nocturne", "chopin-nocturne-2"]


def test_path_of_is_none_for_a_format_the_library_does_not_have(tmp_path):
    library = Library(tmp_path)
    library.add_piece(_piece(), {})
    assert library.path_of("chopin-nocturne", "wav") is None


def test_path_of_finds_a_copied_format_however_deeply_nested(tmp_path):
    ly = tmp_path / "source.ly"
    ly.write_text("{ c'4 }", encoding="utf-8")
    library = Library(tmp_path / "library")
    library.add_piece(_piece(), {"ly": ly}, under="Era/Composer")
    assert library.path_of("chopin-nocturne", "ly") == (
        library.root / "Era" / "Composer" / "chopin-nocturne" / "chopin-nocturne.ly"
    )


def test_removing_a_piece_deletes_its_folder_wherever_nested(tmp_path):
    library = Library(tmp_path)
    library.add_piece(_piece(), {}, under="Romantic/Chopin")
    assert library.has_piece("chopin-nocturne")
    library.remove_piece("chopin-nocturne")
    assert not library.has_piece("chopin-nocturne")


def test_removing_a_piece_that_is_not_there_is_harmless(tmp_path):
    Library(tmp_path).remove_piece("nothing-here")


def test_a_folder_with_bad_metadata_is_skipped(tmp_path):
    library = Library(tmp_path)
    bad = library.root / "Some" / "Category" / "broken"
    bad.mkdir(parents=True)
    (bad / "metadata.json").write_text("not json", encoding="utf-8")
    assert library.list_pieces() == []


def test_folders_lists_categories_with_or_without_pieces_but_not_pieces(tmp_path):
    library = Library(tmp_path)
    library.add_piece(_piece(), {}, under="romantic/chopin")
    (tmp_path / "empty").mkdir()
    assert library.folders() == [("empty",), ("romantic",), ("romantic", "chopin")]


def test_a_category_is_made_and_renamed_in_kebab_case(tmp_path):
    library = Library(tmp_path)
    assert library.make_folder((), "Late Romantic") == ("late-romantic",)
    made = library.make_folder(("late-romantic",), "Rachmaninoff")
    assert made == ("late-romantic", "rachmaninoff")
    assert library.rename_folder(("late-romantic",), "Post Romantic") == ("post-romantic",)
    assert (tmp_path / "post-romantic" / "rachmaninoff").is_dir()


def test_renaming_only_the_case_of_a_folder_works(tmp_path):
    library = Library(tmp_path)
    (tmp_path / "Baroque").mkdir()
    library.rename_folder(("Baroque",), "Baroque")
    assert [p.name for p in tmp_path.iterdir()] == ["baroque"]


def test_a_piece_or_a_category_moves_on_disk(tmp_path):
    library = Library(tmp_path)
    library.add_piece(_piece(), {}, under="romantic/chopin")
    library.make_folder((), "favourites")

    moved = library.move(("romantic", "chopin", "chopin-nocturne"), ("favourites",))
    assert moved == ("favourites", "chopin-nocturne")
    assert library.find("chopin-nocturne") == tmp_path / "favourites" / "chopin-nocturne"
    assert library.move(("romantic",), ("favourites",)) == ("favourites", "romantic")
    assert (tmp_path / "favourites" / "romantic" / "chopin").is_dir()


def test_a_folder_does_not_move_into_itself(tmp_path):
    library = Library(tmp_path)
    library.make_folder((), "a")
    library.make_folder(("a",), "b")
    assert library.move(("a",), ("a", "b")) == ("a",)
    assert (tmp_path / "a" / "b").is_dir()


def test_only_an_empty_category_is_removed(tmp_path):
    library = Library(tmp_path)
    library.add_piece(_piece(), {}, under="romantic")
    library.make_folder((), "empty")
    library.remove_folder(("empty",))
    assert not (tmp_path / "empty").exists()
    with contextlib.suppress(OSError):
        library.remove_folder(("romantic",))
    assert library.has_piece("chopin-nocturne")


def test_unique_slug_is_unchanged_when_the_library_does_not_have_it(tmp_path):
    library = Library(tmp_path)
    assert library.unique_slug("a-piece") == "a-piece"


def test_unique_slug_is_numbered_when_the_slug_is_already_taken(tmp_path):
    library = Library(tmp_path)
    library.add_piece(LibraryPiece(slug="a-piece", title="T", composer="C"), {})
    assert library.unique_slug("a-piece") == "a-piece-2"
    library.add_piece(LibraryPiece(slug="a-piece-2", title="T", composer="C"), {})
    assert library.unique_slug("a-piece") == "a-piece-3"


def test_unique_slug_keeps_clear_of_names_still_being_added(tmp_path):
    library = Library(tmp_path)
    library.add_piece(LibraryPiece(slug="a-piece", title="T", composer="C"), {})
    assert library.unique_slug("a-piece", {"a-piece-2"}) == "a-piece-3"
    assert library.unique_slug("another", {"another"}) == "another-2"


def test_categories_and_pieces_in_other_alphabets_keep_their_names(tmp_path):
    library = Library(tmp_path)
    assert library.make_folder((), "Романтизм") == ("романтизм",)
    assert library.make_folder((), "バロック") == ("バロック",)
    (tmp_path / "untitled").mkdir()  # as an older version named such a category
    piece = LibraryPiece(
        slug=slug_for("バッハ", "メヌエット"), title="メヌエット", composer="バッハ"
    )
    library.add_piece(piece, {}, under="バロック")
    assert library.find("バッハ-メヌエット") == tmp_path / "バロック" / "バッハ-メヌエット"
    assert library.folders() == [("untitled",), ("романтизм",), ("バロック",)]


def test_renaming_a_piece_retitles_it_and_renames_its_folder_and_files(tmp_path):
    ly = tmp_path / "source.ly"
    ly.write_text("{ c'4 }", encoding="utf-8")
    library = Library(tmp_path / "library")
    library.add_piece(_piece(), {"ly": ly, "pdf": ly}, under="romantic", extras=[ly])

    slug = library.rename_piece("chopin-nocturne", "Nocturne in E flat")

    assert slug == "chopin-nocturne-in-e-flat"
    folder = library.root / "romantic" / slug
    assert library.find(slug) == folder and not library.has_piece("chopin-nocturne")
    assert sorted(f.name for f in folder.iterdir()) == [
        f"{slug}.ly",
        f"{slug}.pdf",
        "metadata.json",
        "source.ly",  # a file the score names keeps its own name
    ]
    [piece] = library.list_pieces()
    assert (piece.slug, piece.title) == (slug, "Nocturne in E flat")


def test_renaming_a_piece_never_writes_over_a_file_the_user_put_beside_it(tmp_path):
    source = tmp_path / "source.ly"
    source.write_text("{ c'4 }", encoding="utf-8")
    library = Library(tmp_path / "library")
    library.add_piece(_piece(), {"ly": source, "pdf": source})
    folder = library.find("chopin-nocturne")
    own = folder / "chopin-waltz.pdf"
    own.write_text("mine", encoding="utf-8")

    with pytest.raises(FileExistsError):
        library.rename_piece("chopin-nocturne", "Waltz")

    assert own.read_text(encoding="utf-8") == "mine"
    assert sorted(file.name for file in folder.iterdir()) == [  # nothing was half renamed
        "chopin-nocturne.ly",
        "chopin-nocturne.pdf",
        "chopin-waltz.pdf",
        "metadata.json",
    ]


def test_renaming_a_piece_to_a_taken_slug_numbers_it(tmp_path):
    library = Library(tmp_path)
    library.add_piece(_piece(), {})
    library.add_piece(_piece(slug="chopin-waltz", title="Waltz"), {})
    assert library.rename_piece("chopin-waltz", "Nocturne") == "chopin-nocturne-2"


def test_renaming_only_the_case_of_a_title_keeps_the_slug(tmp_path):
    library = Library(tmp_path)
    library.add_piece(_piece(), {})
    assert library.rename_piece("chopin-nocturne", "NOCTURNE") == "chopin-nocturne"
    assert library.list_pieces()[0].title == "NOCTURNE"
