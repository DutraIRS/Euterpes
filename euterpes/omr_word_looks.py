"""How the words between the staves of a scanned page are printed, and where they stand.

The words are found already (:mod:`euterpes.omr_words`), each with its note; here their ink is
measured, as that of the titles is (:mod:`euterpes.omr_titles`), and told as a MusicXML file has it:
:mod:`euterpes.core.importers.word_places` reads it.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from euterpes.omr_mark_heights import ink_box
from euterpes.omr_titles import printed, stepped
from euterpes.omr_words import Line, Staff

if TYPE_CHECKING:
    from euterpes.omr_geometry import PageLayout


def word_look(
    page: Any, words: Line, note: float, staff: Staff, layout: PageLayout
) -> dict[str, str]:
    """What a ``<words>`` says of how it is printed; nothing where its letters cannot be told.

    Args:
        page: The page, in grey.
        words: The words, on one line.
        note: Where the left of their note is, across.
        staff: The staff of their note.
        layout: The page's layout.
    """
    look = None if "\n" in words.text else printed(page, words)
    if look is None:
        return {}
    box = ink_box(page, words, layout.space)
    said = {
        "relative-x": f"{layout.tenths((box[0] if box else words.left) - note):.1f}",
        "default-y": f"{layout.tenths(staff.top - look.base):.1f}",
    }
    if layout.dpi:
        said["font-size"] = f"{stepped(look.size, layout.space) * 72 / layout.dpi:.2f}"
    if look.bold:
        said["font-weight"] = "bold"
    if look.italic:
        said["font-style"] = "italic"
    return said
