"""Which line of music each mark between two of them is of.

A mark stands close to the notes it is for, and those may be far from their staff: under a note on
ledger lines it is often nearer to the staff of the next line. Marks are stacked too, a word over
the bracket of a tuplet over its notes. So the space between two lines of music is shared out as
an engraver fills it, from both sides: the mark nearest to the ink of either line is that line's,
and counts as its ink for the marks still left. Some marks tell their side themselves and go
first: a pedal sign is always under its notes, and a bracket's hooks turn to them. Others have a
side where they are looked for: dynamics and hairpins stand under their notes and a tempo's bold
words over them, unless they are far nearer to the other line. A line of verse is of the music
whose notes its syllables stand at: in a choir, the words of the highest voice may be over it.
"""

from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field
from itertools import combinations, pairwise

from euterpes.core.reading import names
from euterpes.core.reading.notes import staff_by_ledgers
from euterpes.core.reading.page import Box, Page, Stroke
from euterpes.core.reading.staves import Staff, System, nearest, thin_uprights

_STEM = 12.0
"""How long a stem is at most, in staff spaces."""
_ASIDE = 0.5
"""How far aside of a mark, in staff spaces, the ink it keeps clear of may be."""
_WORDS_APART = 1.5
"""How far apart, in staff spaces, two words or signs of one line of text are at most."""
_ALIGNED = 0.06
"""How unlike, in staff spaces, the heights of two words set in one line, as sung words are."""
_FAR_NEARER = 2.0
"""How many times nearer to the other line a mark is that stands on its unusual side."""
_HOOK = 1.5
"""How long the hook at a bracket's end is at most, in staff spaces."""
_EDGE = 3.0
"""How far, in staff spaces, the middle of a heading is at most from the start of its line."""
_AT_NOTE = 0.25
"""How far, in staff spaces, the middle of a syllable is at most from that of its note."""
_VERSE = 3
"""How many words a line of verse has at least."""
_SET = 0.8
"""What share of them is at its notes: among many notes, some words are at one by chance."""
_PIECES = 8
"""How many pieces a curve is taken in: its bounds are far from most of it."""

_Key = tuple[float, float, float, float]


@dataclass
class _Mark:
    """Signs that stand together: the words of a phrase, the lines of a hairpin."""

    boxes: list[Box]
    keys: list[_Key]
    text: bool = False
    curve: bool = False
    font: tuple[str, float] | None = None
    """The font of a word and its size."""
    words: list[Box] = field(default_factory=list)
    """The words among its signs."""
    side: int | None = None
    """Where the mark tells by itself: 0 for the line over it, 1 for the one under it."""
    usual: int | None = None
    """The line it is of as a rule."""
    far: list[float] = field(default_factory=lambda: [float("inf")] * 2)
    """How far it is from the ink of the line over it and of the one under it."""


class Outlines:
    """The owners of the marks of a page."""

    def __init__(self, page: Page, systems: Sequence[System]) -> None:
        self._systems = systems
        self._owners: dict[_Key, int] = {}
        heads = _heads(page, systems)
        self._inks: list[list[Box]] = _notes(page, systems, heads) if systems else []
        order = sorted(range(len(systems)), key=lambda n: systems[n].staves[0].top)
        if len(order) < 2:
            return
        inks = [list(notes) for notes in self._inks]
        space = systems[0].space
        marks = list(_marks(page, space))
        for above, below in pairwise(order):
            top, bottom = systems[above].staves[-1].bottom, systems[below].staves[0].top
            if top < bottom:
                here = [mark for mark in marks if _between(mark, top, bottom)]
                lines = _joined(here, space)
                for line in lines:
                    if line.side is None:
                        line.side = _sung(line.words, (heads[above][-1], heads[below][0]), space)
                self._share((above, below), (inks[above], inks[below]), lines)

    def owner(self, box: Box) -> int | None:
        """The system a sign, a word or a line with these bounds is of.

        None when no staff of the page reaches it across.
        """
        place = nearest(self._systems, box.middle_x, box.middle_y)
        return None if place is None else self._owners.get(_key(box), place[0])

    def gap(self, index: int, box: Box) -> float:
        """How far over or under the notes of a system a word is, of those over or under it."""
        return _apart([box], self._inks[index], _ASIDE * self._systems[index].space)

    def _share(
        self, pair: tuple[int, int], inks: tuple[list[Box], list[Box]], marks: list[_Mark]
    ) -> None:
        """Give the marks between two systems to one of them each, the nearest first."""
        staves = self._systems[pair[0]].staves[-1], self._systems[pair[1]].staves[0]
        aside = _ASIDE * staves[0].space
        left = list(marks)
        for mark in left:
            if mark.side is None and mark.text:
                mark.side = _at_the_edge(mark.boxes, *staves)
            for side, staff in enumerate(staves):
                lines = Box(staff.left, staff.top, staff.right, staff.bottom)
                mark.far[side] = _apart(mark.boxes, [lines, *inks[side]], aside)
        while left:
            mark = min(left, key=lambda each: (each.side is None, min(each.far)))
            left.remove(mark)
            side = _nearer(mark) if mark.side is None else mark.side
            self._owners.update(dict.fromkeys(mark.keys, pair[side]))
            for other in left:
                other.far[side] = min(other.far[side], _apart(other.boxes, mark.boxes, aside))


def _at_the_edge(boxes: Sequence[Box], above: Staff, below: Staff) -> int | None:
    """The line that words at the left edge of the music are of, where no note is over them.

    The last row of an instrument's name stands beside an indented line, nearer to it than to the
    next. A heading is centred on the start of the line under it.
    """
    left, right = min(box.left for box in boxes), max(box.right for box in boxes)
    aside = _ASIDE * below.space
    if left >= below.left - aside:
        return None
    top, bottom = min(box.top for box in boxes), max(box.bottom for box in boxes)
    beside = right <= above.left and below.left < above.left - aside
    if beside and top - above.bottom < below.top - bottom:
        return 0
    return 1 if abs((left + right) / 2 - below.left) <= _EDGE * below.space else None


def _nearer(mark: _Mark) -> int:
    above, below = mark.far
    if mark.usual is None:
        return 0 if above <= below else 1
    ways = above, below
    other = 1 - mark.usual
    return other if ways[other] * _FAR_NEARER < ways[mark.usual] else mark.usual


def _key(box: Box) -> _Key:
    return box.left, box.top, box.right, box.bottom


def _between(mark: _Mark, top: float, bottom: float) -> bool:
    if mark.curve:
        return any(top < box.middle_y < bottom for box in mark.boxes)
    return top < mark.boxes[0].middle_y < bottom


def _apart(boxes: Sequence[Box], inks: Sequence[Box], aside: float) -> float:
    """How far apart in height the nearest are, of those one over the other."""
    return min(
        (
            max(ink.top - box.bottom, box.top - ink.bottom, 0.0)
            for box in boxes
            for ink in inks
            if ink.left <= box.right + aside and ink.right >= box.left - aside
        ),
        default=float("inf"),
    )


def _heads(page: Page, systems: Sequence[System]) -> list[list[list[Box]]]:
    """The heads of each staff of each system."""
    found: list[list[list[Box]]] = [[[] for _ in system.staves] for system in systems]
    for glyph in page.glyphs:
        if names.head(glyph.name) is not None:
            place = staff_by_ledgers(page, systems, glyph)
            if place is not None:
                found[place[0]][place[1]].append(glyph.box)
    return found


def _sung(words: Sequence[Box], heads: Sequence[Sequence[Box]], space: float) -> int | None:
    """The staff whose notes a line's words are set at, when they are at those of one alone."""
    if len(words) < _VERSE:
        return None
    set_at = [
        sum(
            any(abs(word.middle_x - head.middle_x) <= _AT_NOTE * space for head in those)
            for word in words
        )
        for those in heads
    ]
    side = 0 if set_at[0] > set_at[1] else 1
    sung = set_at[side] >= _SET * len(words) and 2 * set_at[1 - side] <= len(words)
    return side if sung else None


def _notes(
    page: Page, systems: Sequence[System], heads: Sequence[Sequence[Sequence[Box]]]
) -> list[list[Box]]:
    """The heads of each system, with the stems and the beams they are on."""
    space = systems[0].space
    near = 0.2 * space
    stems = [
        Box(line.x, line.top, line.x, line.bottom)
        for line in thin_uprights(page, space)
        if line.bottom - line.top <= _STEM * space
    ]
    beams = [
        stroke.box
        for stroke in page.strokes
        if stroke.shape == "polygon" and stroke.filled and stroke.box.width > 0.5 * space
    ]
    found = []
    for staves in heads:
        inks = [head for those in staves for head in those]
        own = [stem for stem in stems if any(_beside(stem, head, near) for head in inks)]
        inks += own
        inks += [beam for beam in beams if any(_meets(stem, beam, near) for stem in own)]
        found.append(inks)
    return found


def _beside(stem: Box, head: Box, near: float) -> bool:
    aside = min(abs(stem.left - head.left), abs(stem.left - head.right))
    return aside <= near and stem.top <= head.bottom and stem.bottom >= head.top


def _meets(stem: Box, beam: Box, near: float) -> bool:
    across = beam.left - near <= stem.left <= beam.right + near
    return across and stem.top <= beam.bottom + near and stem.bottom >= beam.top - near


def _marks(page: Page, space: float) -> Iterator[_Mark]:
    """Everything on the page that may be a mark: words, signs that are no notes, lines, curves."""
    for word in page.words:
        font = (word.font, round(word.size, 1)) if word.text[:1].isalpha() else None
        usual = 1 if word.bold and not word.italic and len(word.text) > 1 else None
        yield _Mark([word.box], [_key(word.box)], text=True, font=font, usual=usual)
    for glyph in page.glyphs:
        if names.head(glyph.name) is None and names.rest(glyph.name) is None:
            side = 0 if names.pedal(glyph.name) is not None else None
            usual = 0 if names.dynamic_letter(glyph.name) is not None else None
            yield _Mark([glyph.box], [_key(glyph.box)], text=True, side=side, usual=usual)
    for stroke in page.strokes:
        if stroke.box.height > 6 * space and stroke.shape != "curve":
            continue
        if stroke.shape == "curve":
            yield _Mark(_along(stroke), [_key(stroke.box)], curve=True)
        elif stroke.shape != "polygon":
            yield _Mark([stroke.box], [_key(stroke.box)])


def _along(stroke: Stroke) -> list[Box]:
    """The bounds of a curve's pieces, for the first of the curves it is made of."""
    a, b, c, d = stroke.points[:4] if stroke.codes[:4] == "MCCC" else (stroke.points[0],) * 4
    places = [
        tuple(
            (1 - t) ** 3 * a[n] + 3 * t * (1 - t) ** 2 * b[n] + 3 * t * t * (1 - t) * c[n]
            + t**3 * d[n]
            for n in (0, 1)
        )
        for t in (k / _PIECES for k in range(_PIECES + 1))
    ]  # fmt: skip
    return [Box.around([(x0, y0), (x1, y1)]) for (x0, y0), (x1, y1) in pairwise(places)]


def _joined(marks: list[_Mark], space: float) -> list[_Mark]:
    """The marks, those that stand together made one: touching lines, the words of one line."""
    owner = list(range(len(marks)))

    def root(number: int) -> int:
        while owner[number] != number:
            number = owner[number]
        return number

    for one, two in combinations(range(len(marks)), 2):
        if not (marks[one].curve or marks[two].curve) and _together(marks[one], marks[two], space):
            owner[root(two)] = root(one)
    made: dict[int, _Mark] = {}
    for number, mark in enumerate(marks):
        whole = made.setdefault(root(number), _Mark([], [], mark.text, mark.curve))
        whole.boxes += mark.boxes
        whole.keys += mark.keys
        whole.words += mark.boxes if mark.font is not None else []
        whole.side = mark.side if whole.side is None else whole.side
        whole.usual = mark.usual if whole.usual is None else whole.usual
    for whole in made.values():
        if not (whole.text or whole.curve):
            whole.side = _hooked(whole.boxes, space)
            whole.usual = 0 if len(whole.boxes) == 2 and whole.side is None else None
    return list(made.values())


def _hooked(boxes: Sequence[Box], space: float) -> int | None:
    """The side the hooks of a bracket turn to; None for lines that are no bracket."""
    hooks = [box for box in boxes if box.width <= 0.3 * space < box.height <= _HOOK * space]
    lines = [box for box in boxes if box.width > max(space, 2 * box.height)]
    if len(lines) != 1 or not 1 <= len(hooks) <= 2 or len(hooks) + 1 != len(boxes):
        return None
    turns = {_turned(hook, lines[0]) for hook in hooks}
    return turns.pop() if len(turns) == 1 else None


def _turned(hook: Box, line: Box) -> int:
    """Whether a hook goes up from its line, 0, or down, 1."""
    return 0 if line.bottom - hook.top > hook.bottom - line.top else 1


def _together(one: _Mark, two: _Mark, space: float) -> bool:
    (a,), (b,) = one.boxes, two.boxes
    across = max(b.left - a.right, a.left - b.right)
    if one.text != two.text:
        return False
    if one.text:
        shared = min(a.bottom, b.bottom) - max(a.top, b.top)
        near = across <= _WORDS_APART * space and 2 * shared >= min(a.height, b.height)
        apart = min(abs(a.bottom - b.bottom), abs(a.top - b.top))
        return near or (one.font is not None and one.font == two.font and apart <= _ALIGNED * space)
    down = max(b.top - a.bottom, a.top - b.bottom)
    return across <= 0.1 * space and down <= 0.1 * space
