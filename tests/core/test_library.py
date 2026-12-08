"""The piece library model: slugs, the piece record, and the folder tree."""

import pytest

from euterpes.core.library import (
    LibraryPiece,
    display_name,
    group_tree,
    matches,
    slug_for,
    slugify,
)


def test_slugify_keeps_only_letters_and_digits_lower_case():
    assert slugify("Nocturne, Op. 9 No. 2!") == "nocturne-op-9-no-2"
    assert slugify("") == "untitled"
    assert slugify("   ") == "untitled"


def test_slug_for_joins_composer_and_title():
    assert slug_for("Frédéric Chopin", "Nocturne") == slugify("Frédéric Chopin-Nocturne")


def test_a_piece_round_trips_through_a_mapping():
    piece = LibraryPiece(
        slug="chopin-nocturne",
        title="Nocturne",
        composer="Frédéric Chopin",
        catalogue="Op. 9, No. 2",
        year="1833",
        character=("Romantic", "elegant"),
        source="Mutopia Project",
        licence="Public domain",
        formats=frozenset({"ly", "mid"}),
    )
    restored = LibraryPiece.from_mapping(piece.to_mapping())
    assert restored == piece


def test_a_mapping_missing_optional_fields_reads_back_with_defaults():
    piece = LibraryPiece.from_mapping({"slug": "a", "title": "A", "composer": "B"})
    assert piece.catalogue == ""
    assert piece.year == ""
    assert piece.character == ()
    assert piece.source == ""
    assert piece.licence == ""
    assert piece.formats == frozenset()


@pytest.mark.parametrize(
    ("written", "read"),
    [(1905, ("1905",)), ([1, "calm"], ("1", "calm")), ("calm", ("calm",)), (None, ()), ("", ())],
)
def test_numbers_written_by_hand_into_a_mapping_are_read_as_words(written, read):
    data = {"slug": "a", "title": "T", "composer": "C", "year": 1905, "character": written}
    piece = LibraryPiece.from_mapping(data)
    assert piece.year == "1905" and piece.character == read
    assert matches(piece, (), "t 1905")


def test_with_formats_replaces_only_the_formats():
    piece = LibraryPiece(slug="a", title="A", composer="B")
    updated = piece.with_formats(frozenset({"wav"}))
    assert updated.formats == frozenset({"wav"})
    assert updated.slug == piece.slug and updated.title == piece.title


def _piece(slug, title="T", composer="C"):
    return LibraryPiece(slug=slug, title=title, composer=composer)


def test_group_tree_of_no_entries_is_an_empty_root():
    root = group_tree([])
    assert root == group_tree([])
    assert root.name == ""
    assert root.folders == ()
    assert root.pieces == ()


def test_pieces_directly_in_the_root_have_no_folders():
    root = group_tree([((), _piece("a"))])
    assert root.folders == ()
    assert [piece.slug for piece in root.pieces] == ["a"]


def test_pieces_are_grouped_under_their_folders_at_any_depth():
    root = group_tree(
        [
            (("Baroque",), _piece("bach", composer="Bach")),
            (("Romantic", "Chopin"), _piece("nocturne", composer="Chopin")),
        ]
    )
    assert [folder.name for folder in root.folders] == ["Baroque", "Romantic"]
    baroque, romantic = root.folders
    assert [piece.slug for piece in baroque.pieces] == ["bach"]
    assert baroque.folders == ()
    assert romantic.pieces == ()
    assert [folder.name for folder in romantic.folders] == ["Chopin"]
    assert [piece.slug for piece in romantic.folders[0].pieces] == ["nocturne"]


def test_folders_are_sorted_by_name_and_pieces_by_composer_then_title():
    root = group_tree(
        [
            (("Z",), _piece("z")),
            (("A",), _piece("a")),
            ((), _piece("later", composer="B", title="X")),
            ((), _piece("earlier", composer="A", title="Y")),
        ]
    )
    assert [folder.name for folder in root.folders] == ["A", "Z"]
    assert [piece.slug for piece in root.pieces] == ["earlier", "later"]


def test_empty_folders_are_part_of_the_tree():
    root = group_tree(
        [(("baroque",), _piece("bach"))], folders=[("baroque",), ("modern", "minimal"), ("new",)]
    )
    assert [folder.name for folder in root.folders] == ["baroque", "modern", "new"]
    assert [folder.name for folder in root.folders[1].folders] == ["minimal"]
    assert root.folders[2].pieces == ()


def test_a_kebab_case_folder_shows_in_title_case():
    assert display_name("seikilos-epitaph") == "Seikilos Epitaph"
    assert display_name("antiquity") == "Antiquity"
    assert display_name("Romantic") == "Romantic"
    assert display_name("op-9_no-2") == "Op 9 No 2"


def test_accents_are_folded_not_dropped():
    assert slugify("Étude in C") == "etude-in-c"
    assert slugify("Dvořák: Humoreske") == "dvorak-humoreske"


@pytest.mark.parametrize(
    ("name", "slug"),
    [
        ("Романтизм", "романтизм"),
        ("Йоганн Бах: Менуэт", "йоганн-бах-менуэт"),
        ("バロック", "バロック"),
        ("バッハ メヌエット", "バッハ-メヌエット"),
        ("한국 가곡", "한국-가곡"),
        ("हिन्दी", "हिन्दी"),
        ("موسيقى", "موسيقى"),
        ("Łódź", "łodz"),
        ("Chopin: Мазурка", "chopin-мазурка"),
    ],
)
def test_names_in_any_alphabet_keep_their_letters(name, slug):
    assert slugify(name) == slug
    assert slugify(slug) == slug


@pytest.mark.parametrize(
    ("name", "slug"),
    [
        ("Bach’s Minuet – No. 2", "bachs-minuet-no-2"),
        ("Opp. 9–10", "opp-910"),
        ("Suite ½", "suite-12"),
        ("İstanbul", "istanbul"),
        ("♪ ♫", "untitled"),
    ],
)
def test_latin_names_are_written_as_they_always_were(name, slug):
    assert slugify(name) == slug


@pytest.mark.parametrize("name", ["CON", "nul", "Aux.", "prn ", "Com1", "LPT9", "COM¹"])
def test_a_name_windows_keeps_for_a_device_is_not_used_alone(name):
    slug = slugify(name)
    assert slug.endswith("_") and slugify(slug) == slug
    assert display_name(slug) == display_name(slug.rstrip("_"))


def test_a_folder_name_has_nothing_a_file_system_refuses():
    assert slugify(' ..a<b>c:d"e/f\\g|h?i*j\tk.. ') == "a-b-c-d-e-f-g-h-i-j-k"
    assert slugify("Вальс. ") == "вальс"
    long = slugify("音楽" * 200)
    assert len(long.encode("utf-8")) <= 200 and set(long) == {"音", "楽"}
