"""Filling a freshly chosen library with the pieces Euterpes ships to try.

Each seed piece is bundled as LilyPond text, its MIDI and its engraved PDF, under
``resources/library_seed``. Its audio is rendered once, by the built-in synthesiser, the moment
it joins the library: no external program is asked for. Pieces are placed under a folder of
their musical era (Antiquity, Baroque, Classical, Romantic, Modern), so the library starts out
organised.
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path
from typing import Any

from euterpes.core.library import LibraryPiece
from euterpes.core.lilypond import parse
from euterpes.dsp.offline import render_score, write_wav
from euterpes.paths import resource_path
from euterpes.services.library import Library

SEED_DIR = "library_seed"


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


def seed_default_library(library: Library) -> list[LibraryPiece]:
    """Add every bundled piece the library does not already have. Returns what was added.

    A piece's audio is rendered from its bundled LilyPond text by the built-in synthesiser, so
    no external program is needed to hear it. Each is placed under a folder of its era.
    """
    added = []
    for entry in _manifest_entries():
        piece = LibraryPiece.from_mapping(entry)
        if library.has_piece(piece.slug):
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
            library.add_piece(piece, files, under=str(entry.get("era", "")), extras=pictures)
        added.append(piece)
    return added


AUDIO_VERSION = 2
"""The renderer that made the library's audio. Version 1 kept only the last notes of a piece and
misread several of the seed scores; a library made with it has its audio rendered again."""


def render_audio(library: Library) -> int:
    """Render the audio of every piece from its LilyPond text again. Returns how many."""
    count = 0
    for _parts, piece in library.entries():
        source = library.path_of(piece.slug, "ly")
        folder = library.find(piece.slug)
        if source is None or folder is None:
            continue
        document = parse(source.read_text(encoding="utf-8"))
        write_wav(folder / f"{piece.slug}.wav", render_score(document.score))
        count += 1
    return count
