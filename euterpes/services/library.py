"""The piece library on disk: pieces kept together, under any folders the user likes.

Like Calibre keeps a book's formats under one folder per book, this keeps a piece's LilyPond
source, MIDI, rendered audio and engraved PDF under one folder per piece, named after its slug,
with a ``metadata.json`` holding what is known of it. Folders above a piece's own are free for
the user to organise pieces into, by composer, era, collection or anything else, as deep as they
like: only the deepest folder of a branch, the one holding ``metadata.json``, is a piece.
"""

from __future__ import annotations

import json
import shutil
from collections.abc import Mapping, Sequence
from pathlib import Path, PurePath

from euterpes.core.library import LibraryPiece

METADATA_FILE = "metadata.json"


class Library:
    """A tree of folders, where a piece is any folder holding a ``metadata.json``."""

    def __init__(self, root: Path) -> None:
        self.root = root

    def find(self, slug: str) -> Path | None:
        """Where a piece's files live, searched for anywhere under the library, or None.

        Pieces are found by the name of their own folder, wherever it is nested.
        """
        if not self.root.is_dir():
            return None
        return next(
            (
                metadata.parent
                for metadata in self.root.rglob(METADATA_FILE)
                if metadata.parent.name == slug
            ),
            None,
        )

    def has_piece(self, slug: str) -> bool:
        """Whether a piece of this slug is already in the library."""
        return self.find(slug) is not None

    def add_piece(
        self,
        piece: LibraryPiece,
        files: Mapping[str, Path],
        under: PurePath | str = "",
        extras: Sequence[Path] = (),
    ) -> LibraryPiece:
        """Copy ``files`` (a format suffix, without the dot, to a source path) into the library.

        ``under`` is a path of folders, relative to the library root, to place the piece's own
        folder inside, for example ``"Romantic/Chopin"``; the default places it directly under
        the root. ``extras`` are copied under their own names: pictures the score names.
        Returns the piece with its ``formats`` set to what was copied.

        Raises:
            OSError: If a file cannot be read, or the library cannot be written to.
        """
        folder = self.root / under / piece.slug
        folder.mkdir(parents=True, exist_ok=True)
        for suffix, source in files.items():
            shutil.copy2(source, folder / f"{piece.slug}.{suffix}")
        for extra in extras:
            shutil.copy2(extra, folder / extra.name)
        stored = piece.with_formats(frozenset(files.keys()))
        (folder / METADATA_FILE).write_text(
            json.dumps(stored.to_mapping(), indent=2, ensure_ascii=False), encoding="utf-8"
        )
        return stored

    def path_of(self, slug: str, suffix: str) -> Path | None:
        """Where one format of a piece is kept, or None if the library does not have it."""
        folder = self.find(slug)
        if folder is None:
            return None
        candidate = folder / f"{slug}.{suffix}"
        return candidate if candidate.is_file() else None

    def list_pieces(self) -> list[LibraryPiece]:
        """Every piece the library holds, at any depth, sorted by composer then title."""
        pieces = [piece for _parts, piece in self.entries()]
        return sorted(pieces, key=lambda piece: (piece.composer, piece.title))

    def entries(self) -> list[tuple[tuple[str, ...], LibraryPiece]]:
        """Every piece with the folders that hold it, relative to the root, outermost first.

        The piece's own folder is not included in the parts: a piece kept directly under
        ``Baroque/bach-polonaise-in-f-major`` pairs with ``("Baroque",)``. A folder whose
        metadata cannot be read is skipped. Used to draw the library as a tree.
        """
        found = []
        if self.root.is_dir():
            for metadata in self.root.rglob(METADATA_FILE):
                try:
                    data = json.loads(metadata.read_text(encoding="utf-8"))
                    piece = LibraryPiece.from_mapping(data)
                except (ValueError, KeyError, OSError):
                    continue
                parts = metadata.parent.relative_to(self.root).parts[:-1]
                found.append((parts, piece))
        return sorted(found, key=lambda pair: (pair[0], pair[1].composer, pair[1].title))

    def remove_piece(self, slug: str) -> None:
        """Delete a piece's folder and everything in it. Harmless if it is not there."""
        folder = self.find(slug)
        if folder is not None:
            shutil.rmtree(folder, ignore_errors=True)
