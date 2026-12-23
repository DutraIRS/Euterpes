"""Filling a freshly chosen library with the pieces Euterpes ships to try."""

from pathlib import Path

from euterpes.core.library import LibraryPiece
from euterpes.services.library import Library
from euterpes.ui import library_seed

A_SHORT_LY = """\\version "2.24.0"
\\score {
  \\new Staff { c'4 d'4 e'4 f'4 }
}
"""


def test_the_bundled_manifest_lists_the_pieces_euterpes_ships():
    pieces = library_seed.seed_pieces()
    assert len(pieces) == 10
    composers = {piece.composer for piece in pieces}
    assert "Frédéric Chopin" in composers
    assert "Johann Sebastian Bach" in composers
    assert "Christian Petzold" in composers  # the Minuet stays, in the library
    assert "Seikilos" in composers  # the opening score, under Antiquity


def test_every_bundled_piece_has_an_era_and_its_files_on_disk():
    eras = {entry["slug"]: entry.get("era", "") for entry in library_seed._manifest_entries()}
    for piece in library_seed.seed_pieces():
        assert eras[piece.slug] in {"Antiquity", "Baroque", "Classical", "Romantic", "Modern"}
        folder = library_seed.resource_path(library_seed.SEED_DIR, piece.slug)
        for suffix in ("ly", "mid", "pdf"):
            assert (folder / f"{piece.slug}.{suffix}").is_file(), f"{piece.slug}.{suffix}"


def _fake_seed(
    monkeypatch, seed_root: Path, piece: LibraryPiece, era: str = "", author: str = ""
) -> None:
    folder = seed_root / piece.slug
    folder.mkdir(parents=True)
    (folder / f"{piece.slug}.ly").write_text(A_SHORT_LY, encoding="utf-8")
    (folder / f"{piece.slug}.mid").write_bytes(b"MThd")
    (folder / f"{piece.slug}.pdf").write_bytes(b"%PDF-1.4")
    entry = {**piece.to_mapping(), "era": era, "author": author}
    monkeypatch.setattr(library_seed, "_manifest_entries", lambda: [entry])

    def fake_resource_path(*parts: str) -> Path | None:
        return seed_root.joinpath(*parts[1:]) if parts[0] == library_seed.SEED_DIR else None

    monkeypatch.setattr(library_seed, "resource_path", fake_resource_path)


def test_seeding_renders_audio_and_adds_every_bundled_format(tmp_path, monkeypatch):
    piece = LibraryPiece(slug="a-tune", title="A Tune", composer="Nobody")
    _fake_seed(monkeypatch, tmp_path / "seed", piece)
    library = Library(tmp_path / "library")

    added = library_seed.seed_default_library(library)

    assert [p.slug for p in added] == ["a-tune"]
    stored = library.list_pieces()[0]
    assert stored.formats == frozenset({"ly", "mid", "pdf", "wav"})
    assert (library.find("a-tune") / "a-tune.wav").stat().st_size > 0


def test_seeding_places_each_piece_under_its_era_then_its_author_in_kebab_case(
    tmp_path, monkeypatch
):
    piece = LibraryPiece(slug="a-tune", title="A Tune", composer="Nobody")
    _fake_seed(monkeypatch, tmp_path / "seed", piece, era="Baroque", author="nobody")
    library = Library(tmp_path / "library")

    library_seed.seed_default_library(library)

    assert library.find("a-tune") == library.root / "baroque" / "nobody" / "a-tune"


def test_an_older_library_of_era_folders_is_tidied_into_era_and_author(tmp_path, monkeypatch):
    piece = LibraryPiece(slug="a-tune", title="A Tune", composer="Nobody")
    _fake_seed(monkeypatch, tmp_path / "seed", piece, era="Baroque", author="nobody")
    library = Library(tmp_path / "library")
    library.add_piece(piece, {}, under="Baroque")  # as an older version seeded it
    library.add_piece(LibraryPiece(slug="mine", title="Mine", composer="Me"), {}, under="Baroque")

    assert library_seed.tidy_seed(library) == 1

    assert [p.name for p in library.root.iterdir()] == ["baroque"]  # renamed to kebab-case
    assert library.find("a-tune") == library.root / "baroque" / "nobody" / "a-tune"
    assert library.find("mine") == library.root / "baroque" / "mine", "the user's own stays"


def test_audio_is_rendered_again_for_every_piece_that_can_be_read(tmp_path):
    library = Library(tmp_path / "library")
    score = tmp_path / "score.ly"
    score.write_text(A_SHORT_LY, encoding="utf-8")
    broken = tmp_path / "broken.ly"
    broken.write_bytes(b"{ c'4 } % \xe9\xff")  # not UTF-8
    for slug, source, under in (("a", broken, ""), ("b", score, ""), ("b", score, "again")):
        piece = LibraryPiece(slug=slug, title=slug, composer="Me")
        library.add_piece(piece, {"ly": source}, under=under)

    assert library_seed.render_audio(library) == 2

    made = sorted(path.relative_to(library.root).as_posix() for path in library.root.rglob("*.wav"))
    assert made == ["again/b/b.wav", "b/b.wav"], "two pieces of one name each have theirs"


def test_seeding_again_does_not_duplicate_a_piece_already_there(tmp_path, monkeypatch):
    piece = LibraryPiece(slug="a-tune", title="A Tune", composer="Nobody")
    _fake_seed(monkeypatch, tmp_path / "seed", piece)
    library = Library(tmp_path / "library")

    library_seed.seed_default_library(library)
    added_again = library_seed.seed_default_library(library)

    assert added_again == []
    assert len(library.list_pieces()) == 1


def _only_seikilos(monkeypatch):
    """Seed the bundled Seikilos epitaph alone: every bundled piece's audio takes minutes."""
    entries = [e for e in library_seed._manifest_entries() if e["slug"] == "seikilos-epitaph"]
    assert entries, "the Seikilos epitaph is in the bundled manifest"
    monkeypatch.setattr(library_seed, "_manifest_entries", lambda: entries)


def test_seikilos_is_seeded_under_antiquity_with_its_picture(tmp_path, monkeypatch):
    from euterpes.services.library import Library

    _only_seikilos(monkeypatch)
    library = Library(tmp_path)
    library_seed.seed_default_library(library)
    folder = library.find("seikilos-epitaph")
    assert folder is not None
    parts = folder.relative_to(library.root).parts
    assert parts == ("antiquity", "seikilos", "seikilos-epitaph")
    assert (folder / "seikilos.png").is_file(), "the picture the score names, beside it"
    assert (folder / "seikilos-epitaph.ly").is_file()


def test_a_piece_opened_from_the_library_finds_its_picture_there(qt, tmp_path, monkeypatch):
    from euterpes.services.library import Library
    from euterpes.services.player import Player
    from euterpes.services.session import Session
    from euterpes.ui import score_painter
    from euterpes.ui.main_window import MainWindow
    from euterpes.ui.score_view import load_music_font
    from tests.builders import minuet
    from tests.fakes import FakeClock, RecordingSynth

    _only_seikilos(monkeypatch)
    library = Library(tmp_path)
    library_seed.seed_default_library(library)
    folder = library.find("seikilos-epitaph")
    text = (folder / "seikilos-epitaph.ly").read_text(encoding="utf-8")
    shown = MainWindow(
        Session(minuet()), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    try:
        shown.files.open_from_library(text, "The Epitaph of Seikilos", str(folder))
        assert folder in score_painter.image_folders
        shown.new_file()
        assert folder not in score_painter.image_folders, "another score does not look there"
    finally:
        shown._session.set_text(shown._session._saved)
        shown.close()
