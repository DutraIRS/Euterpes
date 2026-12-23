"""The piece library model: pieces kept together, one folder each, in the manner of Calibre.

A piece is identified by its slug, a filesystem-safe name made from its composer and title. Its
folder holds every format the library has of it: the LilyPond source, MIDI, rendered audio and
an engraved PDF, each named after the slug with its own suffix, alongside the piece's metadata
as JSON.

Above a piece's own folder, the user is free to nest any folders of their own, for instance by
era, composer or collection; :class:`LibraryNode` and :func:`group_tree` turn a flat list of
pieces and their folders into that tree, for the library's navigation to draw.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from typing import Any

_SLUG_UNSAFE = re.compile(r"[^A-Za-z0-9\x80-\U0010ffff]+")
"""The ASCII that parts the words of a name: everything but its letters and digits."""

DEVICES = frozenset(
    ("con", "prn", "aux", "nul", *(f"{port}{n}" for port in ("com", "lpt") for n in range(10)))
)
"""Names Windows keeps for devices, which no file or folder may have, whatever its ending."""

_NAME_BYTES = 200
"""The most UTF-8 bytes of a name outside ASCII: file systems stop at 255, suffixes included."""

METADATA_FORMAT = 1
"""The version of ``metadata.json`` this program writes; a file without one is this one."""


def slugify(text: str) -> str:
    """A lower-case, filesystem-safe name for a piece of text, with no repeated separators.

    Letters and digits of every alphabet are kept. Accents on Latin letters are folded rather
    than dropped: *Étude* becomes ``etude``, not ``tude``. Marks that belong to the letters of
    other alphabets stay. A name Windows keeps for a device gets a ``_``.
    """
    kept = []
    foreign = False  # whether the last character kept is a letter or digit outside ASCII
    for char in unicodedata.normalize("NFKD", text):
        if unicodedata.category(char).startswith("M"):
            if foreign:
                kept.append(char)
            continue
        foreign = not char.isascii() and char.isalnum()
        if foreign or char.isascii():
            kept.append(char)
    plain = unicodedata.normalize("NFC", "".join(kept))
    name = _SLUG_UNSAFE.sub("-", plain).strip("-").lower()
    if not name.isascii():
        name = name.encode("utf-8")[:_NAME_BYTES].decode("utf-8", "ignore").rstrip("-")
    if name in DEVICES:
        return f"{name}_"
    return name or "untitled"


def slug_for(composer: str, title: str) -> str:
    """The folder slug for a piece, from its composer and title."""
    return slugify(f"{composer}-{title}")


@dataclass(frozen=True, slots=True)
class LibraryPiece:
    """One piece of music in the library, with what is known of it.

    Attributes:
        slug: The folder and file stem it is kept under.
        title: The title of the piece.
        composer: Who wrote it.
        catalogue: Its opus, BWV, K. or similar number, or an empty string.
        year: The year it was written, or an empty string.
        character: Words describing its mood, for choosing it by feel.
        source: Where the score came from: an edition, an archive, a project.
        licence: The licence of the score source, for instance "Public domain".
        formats: The file suffixes this piece has in the library, without the dot.
    """

    slug: str
    title: str
    composer: str
    catalogue: str = ""
    year: str = ""
    character: tuple[str, ...] = ()
    source: str = ""
    licence: str = ""
    formats: frozenset[str] = field(default_factory=frozenset)

    def with_formats(self, formats: frozenset[str]) -> LibraryPiece:
        """This piece, with its ``formats`` replaced."""
        return replace(self, formats=formats)

    def with_slug(self, slug: str) -> LibraryPiece:
        """This piece, with its ``slug`` replaced."""
        return replace(self, slug=slug)

    def to_mapping(self) -> dict[str, Any]:
        """This piece as a plain mapping, ready for JSON."""
        return {
            "format": METADATA_FORMAT,
            "slug": self.slug,
            "title": self.title,
            "composer": self.composer,
            "catalogue": self.catalogue,
            "year": self.year,
            "character": list(self.character),
            "source": self.source,
            "licence": self.licence,
            "formats": sorted(self.formats),
        }

    @staticmethod
    def from_mapping(data: dict[str, Any]) -> LibraryPiece:
        """A piece read back from :meth:`to_mapping`."""
        return LibraryPiece(
            slug=str(data["slug"]),
            title=str(data["title"]),
            composer=str(data["composer"]),
            catalogue=str(data.get("catalogue", "")),
            year=str(data.get("year", "")),
            character=_words(data.get("character", ())),
            source=str(data.get("source", "")),
            licence=str(data.get("licence", "")),
            formats=frozenset(data.get("formats", ())),
        )


def _words(value: object) -> tuple[str, ...]:
    """Words of a ``metadata.json``, which people also write by hand: a list of them, or one.

    Raises:
        TypeError: If it is neither, as in another program's file.
    """
    if isinstance(value, list | tuple):
        return tuple(str(word) for word in value)
    if isinstance(value, str | int | float):
        return (str(value),) if value != "" else ()
    raise TypeError(f"not words: {value!r}")


def _folded(text: str) -> str:
    """Text as a search compares it: no accents, no capitals."""
    parts = unicodedata.normalize("NFKD", text.casefold())
    return "".join(char for char in parts if not unicodedata.combining(char))


def matches(piece: LibraryPiece, folders: Sequence[str], query: str) -> bool:
    """Whether a search finds a piece: every word of it is somewhere in what is known of it.

    Looked at: the title, composer, catalogue number, year, character and source, and the
    names of the folders that hold it. Capitals and accents do not count.
    """
    known = _folded(
        " ".join(
            (
                piece.title,
                piece.composer,
                piece.catalogue,
                piece.year,
                *piece.character,
                piece.source,
                *(display_name(folder) for folder in folders),
            )
        )
    )
    return all(word in known for word in _folded(query).split())


@dataclass(frozen=True, slots=True)
class LibraryNode:
    """One folder of the library tree: its name, the folders inside it, and the pieces in it.

    The root node's own ``name`` is empty. Folders and pieces are already sorted: folders by
    name, pieces by composer then title.
    """

    name: str = ""
    folders: tuple[LibraryNode, ...] = ()
    pieces: tuple[LibraryPiece, ...] = ()


def group_tree(
    entries: Sequence[tuple[tuple[str, ...], LibraryPiece]],
    name: str = "",
    folders: Sequence[tuple[str, ...]] = (),
) -> LibraryNode:
    """The pieces of a library, from (folder parts, piece) pairs, as one tree from the root.

    ``entries`` pairs a piece with the folders that hold it, outermost first, relative to the
    library root and not including the piece's own folder. An empty tuple of parts means the
    piece sits directly in this folder. ``folders`` names folders to show even when they hold
    no piece, such as a category just made.
    """
    here: list[LibraryPiece] = []
    by_first: dict[str, list[tuple[tuple[str, ...], LibraryPiece]]] = {}
    empty_by_first: dict[str, list[tuple[str, ...]]] = {}
    for parts, piece in entries:
        if parts:
            by_first.setdefault(parts[0], []).append((parts[1:], piece))
        else:
            here.append(piece)
    for parts in folders:
        if parts:
            by_first.setdefault(parts[0], [])
            empty_by_first.setdefault(parts[0], []).append(parts[1:])
    nodes = tuple(
        group_tree(rest, folder_name, empty_by_first.get(folder_name, ()))
        for folder_name, rest in sorted(by_first.items(), key=lambda pair: pair[0].lower())
    )
    pieces = tuple(sorted(here, key=lambda piece: (piece.composer, piece.title)))
    return LibraryNode(name=name, folders=nodes, pieces=pieces)


def display_name(folder: str) -> str:
    """A folder's name as the library shows it: kebab-case read as Title Case words.

    ``seikilos-epitaph`` shows as *Seikilos Epitaph*; a name already written with capitals or
    spaces keeps them, only its first letters raised.
    """
    words = re.split(r"[-_\s]+", folder.strip())
    return " ".join(word[:1].upper() + word[1:] for word in words if word)
