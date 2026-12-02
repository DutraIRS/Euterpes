"""The library as the window uses it: work in the background, old audio refreshed once."""

from pathlib import Path

from euterpes import settings
from euterpes.core.library import LibraryPiece
from euterpes.services.library import Library
from euterpes.ui import library_seed
from euterpes.ui.background import wait_for_background
from euterpes.ui.library_controller import LibraryController
from euterpes.ui.library_page import LibraryPage

MINUET = r"\relative c'' { \time 3/4 d4 g, a | b c d | g,2. }"


def _library_with_one_piece(root: Path) -> Library:
    library = Library(root)
    source = root.parent / "minuet.ly"
    source.write_text(MINUET, encoding="utf-8")
    library.add_piece(LibraryPiece("anon-minuet", "Minuet", "Anon"), {"ly": source})
    return library


def test_audio_made_by_an_older_renderer_is_rendered_again_once(qt, tmp_path):
    library = _library_with_one_piece(tmp_path / "library")
    settings.put(settings.LIBRARY_PATH, str(library.root))
    settings.put(settings.LIBRARY_AUDIO, 1)
    settings.put(settings.LIBRARY_OFFERED, library_seed.seed_slugs())
    page = LibraryPage()
    controller = LibraryController(page, page, "Bravura")
    controller.load()
    assert wait_for_background()
    qt.processEvents()
    assert (library.find("anon-minuet") / "anon-minuet.wav").stat().st_size > 1000
    assert settings.get(settings.LIBRARY_AUDIO) == library_seed.AUDIO_VERSION
    assert page._busy.isHidden()


def test_a_library_rendered_by_this_version_is_left_alone(qt, tmp_path):
    library = _library_with_one_piece(tmp_path / "library")
    settings.put(settings.LIBRARY_PATH, str(library.root))
    settings.put(settings.LIBRARY_AUDIO, library_seed.AUDIO_VERSION)
    settings.put(settings.LIBRARY_OFFERED, library_seed.seed_slugs())
    page = LibraryPage()
    LibraryController(page, page, "Bravura").load()
    assert wait_for_background()
    qt.processEvents()
    assert library.path_of("anon-minuet", "wav") is None


def test_no_library_means_nothing_to_load(qt):
    page = LibraryPage()
    controller = LibraryController(page, page, "Bravura")
    assert controller.library is None
    controller.load()
    assert not page._empty.isHidden()


def test_a_library_the_installer_chose_is_filled_at_the_first_start_without_asking(
    qt, tmp_path, monkeypatch
):
    from euterpes.ui import library_controller

    def never(*_args):
        raise AssertionError("the installer already asked where the library lives")

    seeded: list[Library] = []
    monkeypatch.setattr(library_controller, "LibrarySetupDialog", never)
    monkeypatch.setattr(library_seed, "seed_default_library", seeded.append)
    root = tmp_path / "Chosen in the installer"
    settings.put(settings.LIBRARY_PATH, str(root))
    settings.put(settings.LIBRARY_SEED, "true")  # as the installer writes it, a string
    page = LibraryPage()
    controller = LibraryController(page, page, "Bravura")
    controller.offer_setup()
    controller.load()
    assert wait_for_background()
    qt.processEvents()

    assert [library.root for library in seeded] == [root] and root.is_dir()
    assert not settings.get(settings.LIBRARY_SEED), "filled once, not at every start"
    assert settings.get(settings.LIBRARY_AUDIO) == library_seed.AUDIO_VERSION
    controller.load()
    assert wait_for_background()
    assert len(seeded) == 1


def test_pieces_a_newer_version_ships_are_added_once_and_not_after_the_user_removes_them(
    qt, tmp_path, monkeypatch
):
    library = _library_with_one_piece(tmp_path / "library")
    settings.put(settings.LIBRARY_PATH, str(library.root))
    settings.put(settings.LIBRARY_AUDIO, library_seed.AUDIO_VERSION)
    settings.put(settings.LIBRARY_OFFERED, ["an-older-piece"])
    calls: list[list[str]] = []
    monkeypatch.setattr(
        library_seed, "seed_default_library", lambda _library, offered: calls.append(list(offered))
    )
    page = LibraryPage()
    controller = LibraryController(page, page, "Bravura")
    controller.load()
    assert wait_for_background()
    qt.processEvents()

    assert calls == [["an-older-piece"]]
    assert settings.get_list(settings.LIBRARY_OFFERED) == library_seed.seed_slugs()
    controller.load()
    assert wait_for_background()
    assert len(calls) == 1, "everything was offered; nothing more is added"


def test_a_bundled_piece_already_offered_is_not_added_again(tmp_path):
    library = Library(tmp_path / "library")
    slugs = library_seed.seed_slugs()
    assert "beethoven-symphony-no-5-i-allegro-con-brio" in slugs
    offered = [slug for slug in slugs if slug != "beethoven-symphony-no-5-i-allegro-con-brio"]
    added = library_seed.seed_default_library(library, offered)
    assert [piece.slug for piece in added] == ["beethoven-symphony-no-5-i-allegro-con-brio"]
    assert library.has_piece("beethoven-symphony-no-5-i-allegro-con-brio")
