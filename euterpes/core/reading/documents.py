"""Where one score of a file ends and another, with a title of its own, begins.

A file may hold the parts of a piece one after another, each as it would be printed alone: the
flute's pages, with the title over the first, then the second flute's. Each is a score by itself.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace

from euterpes.core.reading.page import Page
from euterpes.core.reading.staves import System, find_systems
from euterpes.core.reading.titles import title_size

_AS_LARGE = 0.9
"""A title as large as the file's own is a score's; one of a movement or an exercise is smaller."""


def documents(pages: Sequence[Page]) -> list[tuple[Page, ...]]:
    """The pages of each score that has a title of its own, numbered from 0 in each.

    One begins where a page after the end of the music has a title as large as the first page's.
    """
    laid = [(page, find_systems(page)) for page in pages]
    first = next((n for n, (_, systems) in enumerate(laid) if systems), 0)
    size = title_size(*laid[first]) if laid else 0.0
    starts, ended = [0], False
    for number, (page, systems) in enumerate(laid):
        if not systems:
            continue
        if ended and size and title_size(page, systems) >= _AS_LARGE * size:
            starts.append(number)
        ended = _ends(systems[-1])
    return [
        tuple(replace(page, number=n) for n, page in enumerate(pages[start:end]))
        for start, end in zip(starts, [*starts[1:], len(pages)], strict=True)
    ]


def _ends(system: System) -> bool:
    """Whether the music ends with a line: a thick bar line is the last thing on its staves."""
    last = system.boundaries[-1] if system.boundaries else None
    return last is not None and last.thick and system.right - last.right <= system.space
