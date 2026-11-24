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
from dataclasses import replace
from pathlib import Path, PurePath

from euterpes.core.library import LibraryPiece, slug_for, slugify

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

    def unique_slug(self, slug: str) -> str:
        """``slug``, or a numbered variant if the library already has a piece of that slug."""
        if not self.has_piece(slug):
            return slug
        number = 2
        while self.has_piece(f"{slug}-{number}"):
            number += 1
        return f"{slug}-{number}"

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

    def folders(self) -> list[tuple[str, ...]]:
        """Every folder that is not a piece nor inside one, relative to the root, as parts.

        Includes empty folders, so a category just made shows before anything is put in it.
        """
        found: list[tuple[str, ...]] = []
        if not self.root.is_dir():
            return found
        pending = [self.root]
        while pending:
            folder = pending.pop()
            for child in sorted(folder.iterdir()):
                if child.is_dir() and not (child / METADATA_FILE).is_file():
                    found.append(child.relative_to(self.root).parts)
                    pending.append(child)
        return sorted(found)

    def make_folder(self, parts: Sequence[str], name: str) -> tuple[str, ...]:
        """Make a category named ``name`` (written in kebab-case) inside the folder ``parts``.

        Returns the new folder's parts. Raises:
            OSError: If it cannot be made, or a folder of that name is already there.
        """
        made = (*parts, slugify(name))
        self.root.joinpath(*made).mkdir(parents=True, exist_ok=False)
        return made

    def rename_folder(self, parts: Sequence[str], name: str) -> tuple[str, ...]:
        """Rename the category ``parts`` to ``name``, written in kebab-case. Returns its parts.

        Raises:
            OSError: If the folder cannot be renamed, or the name is taken.
        """
        source = self.root.joinpath(*parts)
        renamed = (*parts[:-1], slugify(name))
        target = self.root.joinpath(*renamed)
        if target.exists() and not _same_place(source, target):
            raise FileExistsError(target)
        _rename(source, target)
        return renamed

    def move(self, parts: Sequence[str], into: Sequence[str]) -> tuple[str, ...]:
        """Move the folder ``parts`` (a category or a piece) inside the category ``into``.

        Returns its new parts; moving a folder where it already is, or inside itself, leaves it.

        Raises:
            OSError: If it cannot be moved, or the place already holds a folder of that name.
        """
        parts, into = tuple(parts), tuple(into)
        if into[: len(parts)] == parts or parts[:-1] == into:
            return parts
        target = self.root.joinpath(*into, parts[-1])
        if target.exists():
            raise FileExistsError(target)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(self.root.joinpath(*parts)), str(target))
        return (*into, parts[-1])

    def remove_folder(self, parts: Sequence[str]) -> None:
        """Delete an empty category.

        Raises:
            OSError: If the folder still holds anything.
        """
        self.root.joinpath(*parts).rmdir()

    def rename_piece(self, slug: str, title: str) -> str:
        """Give a piece a new title, and its folder and files the slug that goes with it.

        Files named after the old slug (``<slug>.ly``, ``.pdf``, ``.wav``…) take the new one;
        others, such as pictures the score names, keep theirs. Returns the new slug.

        Raises:
            OSError: If the piece is not there or its files cannot be renamed.
            ValueError: If its metadata cannot be read.
        """
        folder = self.find(slug)
        if folder is None:
            raise FileNotFoundError(slug)
        metadata = folder / METADATA_FILE
        piece = LibraryPiece.from_mapping(json.loads(metadata.read_text(encoding="utf-8")))
        wanted = slug_for(piece.composer, title)
        new = wanted if wanted == slug else self.unique_slug(wanted)
        for file in folder.iterdir():
            if file.is_file() and file.stem == slug:
                file.rename(folder / f"{new}{file.suffix}")
        renamed = replace(piece, title=title.strip(), slug=new)
        metadata.write_text(
            json.dumps(renamed.to_mapping(), indent=2, ensure_ascii=False), encoding="utf-8"
        )
        _rename(folder, folder.with_name(new))
        return new

    def remove_piece(self, slug: str) -> None:
        """Delete a piece's folder and everything in it. Harmless if it is not there."""
        folder = self.find(slug)
        if folder is not None:
            shutil.rmtree(folder, ignore_errors=True)


def _same_place(first: Path, second: Path) -> bool:
    """Whether two paths name one folder, as on a file system that ignores letter case."""
    try:
        return first.samefile(second)
    except OSError:
        return False


def _rename(source: Path, target: Path) -> None:
    """Rename a folder, also when only the case of its letters changes."""
    if _same_place(source, target):
        step = source.with_name(source.name + ".renaming")
        source.rename(step)
        source = step
    source.rename(target)
