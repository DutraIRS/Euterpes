"""The piece library model: slugs and the piece record."""

from euterpes.core.library import LibraryPiece, slug_for, slugify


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


def test_with_formats_replaces_only_the_formats():
    piece = LibraryPiece(slug="a", title="A", composer="B")
    updated = piece.with_formats(frozenset({"wav"}))
    assert updated.formats == frozenset({"wav"})
    assert updated.slug == piece.slug and updated.title == piece.title
