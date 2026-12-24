"""A page of a scan for tests, with words drawn on it: each letter a stem."""

import numpy

from euterpes.omr_geometry import PageLayout
from euterpes.omr_words import Header, Line, Staff

SPACE = 20.0
WIDTH, HEIGHT = 2480, 3508
LEFT, RIGHT = 200, 2280
SIZE = 44.0  # LilyPond's text beside such staves


class ScannedPage:
    """A page with words drawn as stems: as high as capitals, and as many as their letters."""

    def __init__(self, title: str = ""):
        self.picture = numpy.full((HEIGHT, WIDTH), 255, numpy.uint8)
        self.lines: list[Line] = []
        self.header = Header(title=title) if title else None

    def word(self, text, base, left=None, right=None, middle=None, said=None, sure=1.0, size=SIZE):
        """Words drawn, a letter each half a size; ``said`` is what was read of them."""
        step = size / 2
        wide = step * len(text)
        if right is not None:
            left = right - wide
        elif middle is not None:
            left = middle - wide / 2
        places = []
        for at, letter in enumerate(text):
            x = round(left + at * step)
            if letter != " ":
                self.picture[round(base - 0.74 * size) : base, x : x + 4] = 0
                places.append((float(x), x + step))
        said = said or text
        known = tuple(places) if len(said.replace(" ", "")) == len(places) else ()
        box = left - 2, base - 0.8 * size, left + wide, base + 0.2 * size
        self.lines.append(Line(said, *box, sure, places=known))
        return self

    def layout(self, dpi=300.0):
        """Three lines of music on it, of one staff each."""
        lines = [[Staff(LEFT, top, RIGHT, top + 80)] for top in (600, 1600, 2800)]
        return PageLayout(WIDTH, HEIGHT, dpi, SPACE, lines, [[], [], []])
