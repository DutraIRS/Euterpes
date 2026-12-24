"""How the lyrics of a scanned page are printed: how large, and how far under their staff.

The rows of syllables are found already (:mod:`euterpes.omr_lyrics`); here their ink is measured,
as that of the titles is (:mod:`euterpes.omr_titles`), and told as a MusicXML file has it: each
syllable's height from the top line of its staff, and one font for all that is sung.
"""

from __future__ import annotations

from collections.abc import Sequence
from statistics import median
from typing import TYPE_CHECKING, Any
from xml.etree import ElementTree

from euterpes.omr_lyrics import Verse
from euterpes.omr_picture import grey_picture
from euterpes.omr_titles import Printed, printed, stepped
from euterpes.omr_words import Staff

if TYPE_CHECKING:
    from euterpes.omr_geometry import PageLayout


def write_lyric_looks(
    score: ElementTree.Element,
    found: Sequence[Verse],
    notes: Sequence[ElementTree.Element],
    picture: Any,
    layout: PageLayout,
) -> None:
    """Say how what is sung on a page is printed.

    Args:
        score: The page's ``score-partwise``, its layout and its lyrics written.
        found: The page's verses.
        notes: The notes in the order the verses' places count them.
        picture: The page, in grey, or its file.
        layout: The page's layout.
    """
    page = grey_picture(picture)
    seen: list[Printed] = []
    for verse in found:
        looks = [look for line in verse.lines if (look := printed(page, line)) is not None]
        staff = _staff_of(verse, layout.lines)
        if not looks or staff is None:
            continue
        seen += looks
        under = median(look.base for look in looks) - staff.top
        for index, _syllable in verse.sung:
            for lyric in notes[index].findall(f"lyric[@number='{verse.number}']"):
                lyric.set("default-y", f"{-layout.tenths(under):.1f}")
    defaults = score.find("defaults")
    if not seen or defaults is None or not layout.dpi:
        return
    size = stepped(median(look.size for look in seen), layout.space)
    font = {"font-size": f"{size * 72 / layout.dpi:.2f}"}
    if 2 * sum(look.bold for look in seen) > len(seen):
        font["font-weight"] = "bold"
    if 2 * sum(look.italic for look in seen) > len(seen):
        font["font-style"] = "italic"
    ElementTree.SubElement(defaults, "lyric-font", font)


def _staff_of(verse: Verse, lines: Sequence[Sequence[Staff]]) -> Staff | None:
    """The staff a verse is sung on: of those in its place in a line of music, the nearest."""
    middle = median((line.top + line.bottom) / 2 for line in verse.lines)
    staves = [line[verse.staff] for line in lines if len(line) == verse.size]
    return min(staves, key=lambda staff: abs(staff.bottom - middle), default=None)
