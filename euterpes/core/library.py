"""The piece library model: pieces kept together, one folder each, in the manner of Calibre.

A piece is identified by its slug, a filesystem-safe name made from its composer and title. Its
folder holds every format the library has of it: the LilyPond source, MIDI, rendered audio and
an engraved PDF, each named after the slug with its own suffix, alongside the piece's metadata
as JSON.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field, replace
from typing import Any

_SLUG_UNSAFE = re.compile(r"[^A-Za-z0-9]+")


def slugify(text: str) -> str:
    """A lower-case, filesystem-safe name for a piece of text, with no repeated separators."""
    return _SLUG_UNSAFE.sub("-", text).strip("-").lower() or "untitled"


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

    def to_mapping(self) -> dict[str, Any]:
        """This piece as a plain mapping, ready for JSON."""
        return {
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
            character=tuple(data.get("character", ())),
            source=str(data.get("source", "")),
            licence=str(data.get("licence", "")),
            formats=frozenset(data.get("formats", ())),
        )
