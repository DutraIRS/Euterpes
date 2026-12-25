"""Filling a freshly chosen library with the pieces Euterpes ships to try.

Each seed piece is bundled as LilyPond text, its MIDI and its engraved PDF, under
``resources/library_seed``. Its audio is rendered once, by the built-in synthesiser, the moment
it joins the library: no external program is asked for. Pieces are placed under a folder of
their musical era (antiquity, baroque, classical, romantic, modern), then one of their author,
so the library starts out organised: ``antiquity/seikilos/seikilos-epitaph/``. Folder names are
kebab-case; the library page shows them in Title Case.
"""

from __future__ import annotations

import json
import tempfile
from collections.abc import Collection
from pathlib import Path
from typing import Any

from euterpes.core.library import LibraryPiece, slugify
from euterpes.core.lilypond import parse
from euterpes.core.text import N_
from euterpes.dsp.offline import render_score, write_wav
from euterpes.paths import resource_path
from euterpes.services.library import METADATA_FILE, Library, file_in

SEED_DIR = "library_seed"

_MARKED = (
    # The pieces' details, marked so the translation catalogue keeps them; the library
    # shows them through _(), which passes unknown text (a piece you added) unchanged.
    N_("Menuet"),
    N_("Minuet in G"),
    N_("Nocturne"),
    N_("Piano Concerto No. 3, I. Allegro con brio"),
    N_("Piano Sonata No. 1 in F minor: I. Allegro"),
    N_("Polonaise in F major"),
    N_("Prelude in C-sharp minor"),
    N_("Suite bergamasque: Clair de lune"),
    N_("Symphony No. 5, I. Allegro con brio"),
    N_("The Epitaph of Seikilos"),
    N_("Antiquity"),
    N_("Baroque"),
    N_("Classical"),
    N_("Modern"),
    N_("Romantic"),
    N_("Ancient"),
    N_("charming"),
    N_("concise"),
    N_("concerto"),
    N_("contemplative"),
    N_("dance-like"),
    N_("dramatic"),
    N_("dreamy"),
    N_("elegant"),
    N_("graceful"),
    N_("intense"),
    N_("lyrical"),
    N_("orchestral"),
    N_("peaceful"),
    N_("serene"),
    N_("spirited"),
    N_("stately"),
    N_("youthful"),
    N_("Mutopia Project (Stelios Samelis), after Breitkopf & Härtel, 1862-1865"),
    N_(
        "Mutopia Project (Stelios Samelis, adapted by Johannes Heinecke), "
        "after Breitkopf & Härtel, 1862-1865"
    ),
    N_("Mutopia Project, after Bosworth & Co., 1896"),
    N_("Mutopia Project, after Breitkopf & Härtel, 1862-1865"),
    N_("Mutopia Project, after Breitkopf & Härtel, 1877-1910"),
    N_("Mutopia Project, after E. Fromont, 1905"),
    N_("Mutopia Project, after G. Schirmer, New York, 1881"),
    N_("Mutopia Project, after the Bach-Gesellschaft Ausgabe, 1894"),
    N_("The opening eight bars, after the Notebook for Anna Magdalena Bach (1725)"),
    N_("The tombstone from Tralles, now in the National Museum of Denmark"),
    N_("Creative Commons Attribution-ShareAlike 3.0"),
    N_("Creative Commons Attribution-ShareAlike 4.0"),
    N_("Public domain"),
    N_("1st or 2nd century"),
)


def _manifest_entries() -> list[dict[str, Any]]:
    """The bundled seed manifest, as plain mappings, one per piece."""
    manifest = resource_path(SEED_DIR, "manifest.json")
    if not manifest.is_file():
        return []
    data: list[dict[str, Any]] = json.loads(manifest.read_text(encoding="utf-8"))
    return data


def seed_pieces() -> tuple[LibraryPiece, ...]:
    """The pieces Euterpes ships to try, read from the bundled seed manifest."""
    return tuple(LibraryPiece.from_mapping(entry) for entry in _manifest_entries())


def seed_place(entry: dict[str, Any]) -> tuple[str, ...]:
    """The folders a seed piece is kept under: its era, then its author, in kebab-case."""
    return tuple(slugify(str(entry[key])) for key in ("era", "author") if entry.get(key))


def tidy_seed(library: Library) -> int:
    """Move seed pieces an older version kept as ``<Era>/<piece>`` to ``era/author/piece``.

    Only pieces still right under their era's folder are moved: anything the user placed
    elsewhere stays. An era folder left with a capital is renamed to kebab-case. Returns how
    many pieces moved.
    """
    moved = 0
    eras = set()
    # Looked for right where an older version put them: a search of a large library is slow,
    # and this is done at every start.
    folders = [each.name for each in library.root.iterdir()] if library.root.is_dir() else []
    for entry in _manifest_entries():
        slug, place = str(entry["slug"]), seed_place(entry)
        for era in folders:
            if len(place) < 2 or era.lower() != place[0]:
                continue
            if (library.root / era / slug / METADATA_FILE).is_file():
                library.move((era, slug), (era, *place[1:]))
                eras.add(era)
                moved += 1
    for era in eras:
        if era != slugify(era):
            library.rename_folder((era,), era)
    return moved


def seed_slugs() -> list[str]:
    """The slug of every piece Euterpes ships."""
    return [str(entry["slug"]) for entry in _manifest_entries()]


def seed_default_library(library: Library, offered: Collection[str] = ()) -> list[LibraryPiece]:
    """Add every bundled piece the library does not already have. Returns what was added.

    A piece named in ``offered`` was given to this library before: if it is gone, the user
    removed it, and it is not added again.

    A piece's audio is rendered from its bundled LilyPond text by the built-in synthesiser, so
    no external program is needed to hear it. Each is placed under its era and author.
    """
    added = []
    for entry in _manifest_entries():
        piece = LibraryPiece.from_mapping(entry)
        if piece.slug in offered or library.has_piece(piece.slug):
            continue
        folder = resource_path(SEED_DIR, piece.slug)
        files = {
            suffix: folder / f"{piece.slug}.{suffix}"
            for suffix in ("ly", "mid", "pdf")
            if (folder / f"{piece.slug}.{suffix}").is_file()
        }
        ly_path = files.get("ly")
        with tempfile.TemporaryDirectory(prefix="euterpes-seed-") as scratch:
            if ly_path is not None:
                document = parse(ly_path.read_text(encoding="utf-8"))
                wav_path = Path(scratch) / f"{piece.slug}.wav"
                write_wav(wav_path, render_score(document.score))
                files["wav"] = wav_path
            pictures = sorted(folder.glob("*.png"))  # pictures the score names, beside it
            under = "/".join(seed_place(entry))
            library.add_piece(piece, files, under=under, extras=pictures)
        added.append(piece)
    return added


AUDIO_VERSION = 2
"""The renderer that made the library's audio. Version 1 kept only the last notes of a piece and
misread several of the seed scores; a library made with it has its audio rendered again."""


def render_audio(library: Library) -> int:
    """Render the audio of every piece from its LilyPond text again. Returns how many.

    A piece that cannot be read or written keeps the audio it has.
    """
    count = 0
    for parts, piece in library.entries():
        folder = library.root.joinpath(*parts, piece.slug)
        source = file_in(folder, "ly")
        if source is None:
            continue
        try:
            document = parse(source.read_text(encoding="utf-8-sig"))
            write_wav(folder / f"{piece.slug}.wav", render_score(document.score))
        except (OSError, UnicodeDecodeError):
            continue
        count += 1
    return count
