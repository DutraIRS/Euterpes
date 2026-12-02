r"""The copyright block that every Mutopia score carries, as it is meant to read.

Mutopia sets the block as a markup of three columns (a name, two bars, two lines of words) with
``\maintainer`` and ``\footer`` where LilyPond fills in the header's fields and ``\char`` for the
copyright sign and the dashes. Read for its words alone, it comes out as one long line with holes
in it. :func:`copyright_lines` makes the two lines the block prints.
"""

from __future__ import annotations

import re

_BLOCK = re.compile(
    r"^Mutopia Project Typeset using LilyPond(?: (?P<year>\d{4}))? by "
    r"(?P<licence>.+?) free to distribute, modify, and perform$"
)


def copyright_lines(flat: str, maintainer: str = "", footer: str = "") -> str | None:
    """The two lines of a Mutopia copyright block read for its words, or None if it is not one.

    Args:
        flat: The block's words, joined as the markup reader gives them.
        maintainer: The header's ``maintainer``, which the block names.
        footer: The header's ``footer``, the Mutopia reference the first line ends with.
    """
    found = _BLOCK.match(" ".join(flat.split()))
    if found is None:
        return None
    year = f" © {found['year']}" if found["year"] else ""
    by = f" by {maintainer}" if maintainer else ""
    reference = f" — {footer}" if footer else ""
    return (
        f"Typeset using LilyPond{year}{by}{reference}\n"
        f"{found['licence']} — free to distribute, modify, and perform"
    )
