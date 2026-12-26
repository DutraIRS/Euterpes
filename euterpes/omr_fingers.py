"""The fingerings of a scanned page: the digits over and under its notes.

The reader of words finds the lines of text on a page, but few of the digits that stand alone
over and under the notes: on a page of Hanon it found a third of them. So the digits are
looked for as ink, :func:`digit_boxes`: a piece of ink standing by itself once the staff
lines, beams and stems are taken away, one to two staff spaces tall and hardly wider than tall,
at a staff, is read with the reader's recogniser alone, and those that say one digit from 0
to 5 are given to the note each stands at, then written into homr's MusicXML as that note's
fingering, above or below it, which the LilyPond writer turns into ``-5`` or ``_5``.

Not every digit is a fingering: a bar number stands left of a line's first note, a page number
far from any staff, a tuplet's figure on the notes of a tuplet. Those are left out.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import replace
from fractions import Fraction
from itertools import combinations, count
from statistics import median
from typing import Any
from xml.etree import ElementTree

import numpy

from euterpes.omr_picture import closed, grey_picture, ink_of, opened
from euterpes.omr_tuplets import LEANS
from euterpes.omr_words import Line, Staff, distance, in_words, notations_of, onsets

NEAR = 2.0
"""How far from a staff a fingering may stand, in staff heights: over the beam of a high note,
or between a piano's two staves."""
HEIGHT = (0.9, 2.2)
"""How tall a digit is, in staff spaces: a fingering is set a little larger than a space."""
SOLID = 0.75
"""The share of its box a digit's ink fills at most: a beam's end fills all of its box."""
THIN = 0.5
"""How wide, in its height, a solid piece of ink may be and still be a digit: a 1 is a solid
stroke, a beam's end a solid block."""
STROKE = 4.0
"""How many times longer than wide a piece of ink is, by its moments, to be a thin stroke."""
TILT = 25.0
"""How far from upright, in degrees, a thin stroke may lean and still be a 1: an italic 1
leans 10 to 18 degrees; the piece of a slur between two staff lines, 25 to 55."""
WEDGE = (0.25, 0.45)
"""What makes a solid piece of ink a staccatissimo's wedge and no 1: its widest row lies in
the top quarter of its height, no row below widens, and its last rows are at most this share
of the widest. A 1 is widest at its serifed foot, or, with the foot rubbed out with a staff
line, at the ear a third of the way down."""
HEAD = (0.9, 0.7)
"""How wide and how tall, in staff spaces, a solid blob of ink must be to be a note's head.
No stroke of a digit is as thick, nor the knot of a bold 4's strokes."""
HOLLOW = (0.5, 1.5)
"""How wide, in staff spaces, the white inside a hollow head is, a half note's or a whole
note's: wider than tall by :data:`FLAT`, whole or halved by a staff line through the head,
and an oval, filling at most :data:`OVAL` of its box. A digit's hole, a 0's or a 4's, is
taller than wide; the space of the staff shut in between two stems fills its box to the
corners."""
FLAT = 1.15
"""How much wider than tall a hollow head's white is, at least: a letter's eye is round."""
OVAL = 0.9
"""The share of its box a hollow head's white fills at most."""
RING = (0.4, 0.3)
"""How far, in staff spaces, a hollow head's ring reaches out from its white, each way and up
or down: thickest at the sides."""
SLACK = 0.35
"""How far, in staff spaces, a stem may run on past the head it joins to a beam and still end
at it: the head's tips beyond what is solid of it. A 1 standing on the head runs on
further, a whole digit's height."""
LINE = 3.0
"""How long a run of ink along the page is, in staff spaces, to be a line, a staff line or a
beam, where a head is looked for: a digit's stroke across a thick staff line is no blob."""
RUN_ALONG = 1.3
"""How long a run of ink along the page must be, in staff spaces, to be a line of the music
and no part of a digit: a beam, a ledger line, a staff line homr did not trace. No digit is
as wide."""
THIN_LINE = 0.28
"""How thick a tuplet's bracket or the end of a slur is down the page at most, in staff spaces."""
HOOK = 0.4
"""How much of a bracket's hook, from its end, its line may meet: a digit is crossed further on."""
RUN_DOWN = 2.5
"""How long a run of ink down the page must be, in staff spaces, to be a stem or a bar line
and no part of a digit. No digit is as tall, by :data:`HEIGHT`."""
GAP = 0.12
"""Half the height, in staff spaces, of what joins the pieces of a digit, one over the other:
the hairline strokes of an old engraving fade in a scan and fall below its threshold, and a
staff line rubbed out cuts a digit standing on it in two. Narrow, so that what stands beside
a digit, a speck of a line, is not joined to it."""
COLUMN = 0.35
"""How far from a note's middle a digit may stand to be in its column, in staff heights."""
REACH = 2.5
"""How far from its note a fingering may stand, in staff heights: past a beam and a stem.

The staff between them, over which stands the digit of a note far under it, does not count.
"""
MARGIN = 0.5
"""What a line's start holds before its first note, in staff heights: a clef, a bar number."""
MIN_SCORE = 0.8
"""How sure the reader must be of a digit, as of a word: a digit is plain, and read with less
it is a piece of a note, a stem or a rest, which the reader takes for a 1, a 0 or a 2."""
VOUCHED_SCORE = 0.5
"""How sure the reader must be of a digit standing in a row with one it is sure of."""
INSIDE = 0.1
"""How far inside a note's head, in staff spaces, the middle of a digit is that is a piece of it:
that of a fingering set close to its note is at the head's edge at most."""
LEVEL = 2.0
"""How far up or down from a digit, in digit heights, another stands in its row: the
fingerings of a passage follow their notes, one over a high note's beam up to two heights
above its neighbours; the other staff's row stands farther."""
STACKED = 0.8
"""How far under a digit, in digit heights, the next of its stack stands, at most."""
BEFORE = 0.85
"""How far before the middle of its note a digit beside a chord stands at most, in staff heights."""
BY_ITS_HEAD = 0.25
"""How far up or down from its note a digit beside a chord stands at most, in staff heights."""
ROW = 8.0
"""How far along the line, in digit heights, the digits of one row stand from each other."""
STEM = 0.17
"""How wide the stroke of a 1 is at least, in its height: a printed 1 has a quarter to a third,
a stem a tenth, which the reader takes for a 1 too."""
REST = 0.19
"""How wide the ink of a 4 is at least along most rows, in its height: an eighth rest in a staff,
a knob over a stem, is read as a 4."""
USUAL = 4
"""How many fingerings a page has at least for them to tell how they are set."""
LIGHT = 0.78
"""How much of the usual ink along a row a digit has at least that is set as they are."""
THICKEST = {1: 0.8, 2: 0.79, 3: 0.68, 4: 0.8, 5: 0.7}
"""How thick each digit is at least where it is thickest, against the usual one, the same way: the
strokes of a 3 and a 5 are lighter. One whose box holds a stem too has little ink along a row."""
ITALIC_ONE = 0.1
"""How far a 1 leans at least that is the *t* of a trill or a slanted stroke."""
CORNER = 0.1
"""How far from an end of the first staff the page's number stands at most, in the staff's width."""
NARROW = 0.35
"""How wide a 1 is at least, in its height: with its flag, about half. A dash of a broken bar
line, a fifth as wide as it is high, is read as a 1 as well."""
TIP = 0.4
"""How large the tip of a digit's stroke is at most that stands by itself, in the digit's ink."""
TIP_OFF = 0.12
"""How far from the digit's box it begins at most, in the digit's height."""
TIP_ENDS = 0.35
"""How far from the box it ends at most, the same way: what goes on is a slur or a line."""
PAIR = 1.5
"""How wide two digits printed against each other are at most, in their height."""
TWO = 0.85
"""How wide the ink of two digits printed against each other is at least, in its height: the
digits of a number stand apart, each in a box of its own, narrower than this."""
_DIGIT = re.compile(r"[0-5]")
_NO_WORDS = re.compile(r"\d\s?b{1,2}|(?=.*\d)[^A-Za-zÀ-ɏ]+")
"""A line with a digit that says no words, though it has letters: the flats of the next note after
it, or a sign that the reader took for a character of a far script, as a mordent for 小."""


Box = tuple[float, float, float, float]
"""A box on a page: left, top, right, bottom, in pixels."""


Polyline = list[tuple[float, float]]
"""A line traced across a page: points along it, left to right, in pixels."""


def digit_boxes(
    page: Any,
    staves: list[Staff],
    space: float,
    lines: list[Line],
    staff_lines: list[Polyline] | None = None,
) -> list[Box]:
    """The boxes of ink on a page the size and shape of a fingering digit, near a staff.

    Args:
        page: The page, a picture as homr sees it.
        staves: Its staves, in the picture's pixels.
        space: The distance between two lines of a staff, in pixels.
        lines: The lines of words the reader found: their letters are not digits.
        staff_lines: The staves' lines as homr traced them, each a row of points.

    A digit stands by itself, between :data:`HEIGHT` spaces tall, no wider than tall, or than
    :data:`PAIR` of its height where two are printed against each other, and no thinner than a
    fifth of it (a stem is), and not a solid block (a beam's end is; a 1 is a solid stroke, no
    wider than :data:`THIN` of its height). It stands at a staff,
    within :data:`NEAR` of it, over it, under it or on it where the staff is empty, and in no
    line of words.

    A fingering often touches the beam, the stem or the head it stands at, in a scan, and one
    on a staff is crossed by its lines: so the staff lines are rubbed out where homr traced
    them, where nothing crosses them, then the long runs of ink along the page, beams and
    ledger lines, the heads, solid blobs the size of :data:`HEAD` and the rings around the
    hollows of :data:`HOLLOW`, and the runs down the page, stems and bar lines, are taken
    away, and what is left of each digit stands alone, its pieces joined across the small
    gaps of :data:`GAP`. A digit standing on a line may lose its foot with the line: its box
    is reached down over the line again, so that the reader sees the whole digit. The stems
    are found before the lines are rubbed out, which would cut each into pieces too short to
    be a run, and only where a run goes on past the heads it crosses, through two of them, or
    from one head to a beam, as a 1 standing on a head runs down the page with that one head
    alone and on past it; and what stood beside a stem is no digit: a note's flag or the stub of
    a beam, the bar of a natural or a sharp, which a reader of digits takes for a 2 or a 1. A
    digit may touch the tip of its note's stem, and stand so close over a slur that the two would
    be joined: what is too large for a digit by itself is taken away before.
    """
    import cv2

    ink = _ink(page)
    along = cv2.getStructuringElement(cv2.MORPH_RECT, (max(int(RUN_ALONG * space), 3), 1))
    down = cv2.getStructuringElement(cv2.MORPH_RECT, (1, max(int(RUN_DOWN * space), 3)))
    blob = cv2.getStructuringElement(
        cv2.MORPH_ELLIPSE, (max(int(HEAD[0] * space), 3), max(int(HEAD[1] * space), 3))
    )
    long = cv2.getStructuringElement(cv2.MORPH_RECT, (max(int(LINE * space), 3), 1))
    long_runs = opened(ink, long)
    free = cv2.bitwise_and(ink, cv2.bitwise_not(long_runs))  # a digit across a line is thin
    heads = opened(free, blob) | _hollow_heads(ink, space)
    heads = cv2.dilate(heads, numpy.ones((3, 3), numpy.uint8))  # with their blurred edges
    downs = opened(ink, down)
    headless = cv2.bitwise_and(ink, cv2.bitwise_not(heads))
    rubbed = _rub_out(ink, staff_lines or [], space)
    thin = _long_thin(ink, space, along)
    ink &= ~thin
    beams = opened(ink, along)  # and ledger lines, the staff's gone
    stems = _stems(downs, headless, heads, beams, down, int(SLACK * space))
    runs = beams | stems | heads
    gap = 2 * int(GAP * space) + 1
    loose = _without_large(ink & ~runs, HEIGHT[1] * space)
    joined = closed(loose, numpy.ones((gap, 3), numpy.uint8))
    labels, stats, at_a_stem = _labelled(joined, stems, heads)
    words = [
        line
        for line in lines
        if any(char.isalpha() for char in line.text) and not _NO_WORDS.fullmatch(line.text.strip())
    ]
    crossed = cv2.dilate(thin, numpy.ones((3, 3), numpy.uint8))
    traced = [_in_rows(line) for line in staff_lines or []]  # once, not for each piece of ink
    out: list[Box] = []
    for label, (left, top, width, height, _area) in enumerate(stats[1:].tolist(), 1):
        piece = labels[top : top + height, left : left + width] == label
        on = (crossed[top : top + height, left : left + width] > 0) & piece
        if at_a_stem[label] or _slanted(piece) or _wedge(piece) or _is_a_hook(piece, on, space):
            continue
        box = _over_a_line((left, top, left + width, top + height), traced, rubbed)
        own = piece & (ink[top : top + height, left : left + width] > 0)  # not what joins it
        filled = int(own.sum()) - _in_the_lines_rows(own, on)
        if not _shaped_as_a_digit(box, width, filled, space):
            continue
        middle = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
        if not in_words(middle, words) and any(_beside(box, staff) for staff in staves):
            out.append(box)
    return out


def _long_thin(ink: Any, space: float, along: Any = None) -> Any:
    """The ink of thin lines along the page: a tuplet's bracket, a slur's end or a hairpin.

    A digit is often printed on one, or touches it. Such a line goes on for :data:`RUN_ALONG`
    staff spaces beside the digit, and is no thicker than :data:`THIN_LINE` down the page. With
    ``along``, a run so long, it is one too that is no longer than that with the digit's own ink
    in its row, as between a digit and a bracket's hook. That takes a slice out of the digit.
    """
    import cv2

    down = numpy.ones((int(THIN_LINE * space) + 1, 1), numpy.uint8)
    thin = ink & ~opened(ink, down)
    _count, labels, stats, _ = cv2.connectedComponentsWithStats(thin, connectivity=8)
    long = stats[:, cv2.CC_STAT_WIDTH] > RUN_ALONG * space
    long[0] = False
    short = 0 if along is None else thin & opened(ink, along)
    return numpy.where(long[labels], thin, short).astype(ink.dtype)


def _is_a_hook(piece: Any, on: Any, space: float) -> bool:
    """Whether a piece as thin as a line hangs on the end of one: the hook of a bracket.

    ``on`` is where the piece meets such lines.
    """
    rows, high = numpy.flatnonzero(on.any(axis=1)), len(piece)
    if not len(rows) or numpy.median(piece.sum(axis=1)) > THIN_LINE * space:
        return False
    return bool(rows[-1] < HOOK * high or rows[0] >= (1 - HOOK) * high)


def _in_the_lines_rows(piece: Any, on: Any) -> int:
    """How much of a piece's ink, beyond as much as is usual in its rows, a line through it adds."""
    rows = on.any(axis=1)
    if rows.all() or not rows.any():
        return 0
    along = piece.sum(axis=1)
    return max(int((along[rows] - numpy.median(along[~rows])).sum()), 0)


def _without_large(ink: Any, size: float) -> Any:
    """The ink but for its pieces wider or taller than ``size``: slurs, flags, lines and words."""
    import cv2

    _count, labels, stats, _ = cv2.connectedComponentsWithStats(ink, connectivity=8)
    large = stats[:, [cv2.CC_STAT_WIDTH, cv2.CC_STAT_HEIGHT]].max(axis=1) > size
    return numpy.where(large[labels], 0, ink).astype(ink.dtype)


def _shaped_as_a_digit(box: Box, width: int, area: int, space: float) -> bool:
    """Whether a box of ink is between :data:`HEIGHT` tall, no block, and no wider than two digits.

    Two of them may be printed against each other: see :func:`apart`.
    """
    height = box[3] - box[1]
    if not (HEIGHT[0] * space <= height <= HEIGHT[1] * space):
        return False
    if not (0.2 * height <= width <= PAIR * height):
        return False
    return not (area > SOLID * width * height and width > THIN * height)


def _slanted(piece: Any) -> bool:
    """Whether a piece of ink is a thin stroke leaning more than :data:`TILT` from upright.

    The piece of a slur or a tie between two staff lines, once the lines are rubbed out, is
    the size of a digit, and reads as a 1 with the lines gone. A 1 stands upright, or leans a
    little in italics; a thin stroke is one :data:`STROKE` times longer than wide, by its
    moments.
    """
    import cv2

    moments = cv2.moments(piece.astype(numpy.uint8), True)
    if not moments["m00"]:
        return False
    along, cross, down = (moments[key] / moments["m00"] for key in ("mu20", "mu11", "mu02"))
    mean = (along + down) / 2
    spread = math.sqrt(max(mean * mean - (along * down - cross * cross), 0.0))
    if math.sqrt((mean + spread) / max(mean - spread, 1e-9)) < STROKE:
        return False
    angle = math.degrees(math.atan2(2 * cross, along - down) / 2)  # of the long axis
    return abs(90 - abs(angle)) > TILT


def _wedge(piece: Any) -> bool:
    """Whether a piece of ink tapers from a wide end to a point, as a staccatissimo's wedge.

    The wedge is the size of a fingering and reads as a 1; it points to its note, up or down.
    Its :data:`WEDGE` shape tells it, on a piece no wider than :data:`THIN` of its height: a 2
    whose foot a staff line took tapers too, but is wider.
    """
    widths = piece.sum(axis=1)
    rows = numpy.nonzero(widths)[0]
    if len(rows) < 4 or numpy.count_nonzero(piece.any(axis=0)) > THIN * len(rows):
        return False
    widths = widths[rows[0] : rows[-1] + 1]
    return _tapers(widths) or _tapers(widths[::-1])


def _tapers(widths: Any) -> bool:
    """Whether a piece this wide in each of its rows gets narrower all the way to a point.

    A 1 is wide at its foot or its flag, but its stroke is of one width.
    """
    widest = int(widths.argmax())
    if widest > WEDGE[0] * len(widths) or (numpy.diff(widths[widest:]) > 0).any():
        return False
    point = widths[-3:].max()
    return bool(point <= WEDGE[1] * widths[widest] and point < widths[len(widths) // 2])


def without_staff_lines(page: Any, staff_lines: list[Polyline], space: float) -> Any:
    """A copy of the page with its staff lines rubbed out, white, where nothing crosses them.

    A digit on a staff line, read with the line through it, is a letter or a sign to the
    recogniser: a 1 crossed by a line is a plus sign, a 5 a 6. Rubbed out as the digit finder
    rubs them out (:func:`digit_boxes`), with a pixel of slack rather than two (a 2's base
    along a line, two pixels thicker than the line, is the digit's own), the lines leave the
    digit whole on white: filling the line's pixels with the paper's grey or with what
    surrounds them reads worse than white.
    """
    import cv2

    ink = _ink(page)
    before = ink.copy()
    _rub_out(ink, staff_lines, space, slack=1)
    ink &= ~_long_thin(ink, space)
    out = page.copy()
    out[cv2.bitwise_and(before, cv2.bitwise_not(ink)) > 0] = 255
    return out


def _ink(page: Any) -> Any:
    """The page's ink, white on black, at Otsu's threshold."""
    return ink_of(grey_picture(page))


def _hollow_heads(ink: Any, space: float) -> Any:
    """The rings of the hollow heads: the ink around each white the shape of a head's hollow.

    A hollow is white shut in by ink, between :data:`HOLLOW` spaces wide, wider than tall by
    :data:`FLAT` at least, and an oval, filling at most :data:`OVAL` of its box; a staff line
    through the head halves it, each half still an oval wider than tall. The ring is the ink
    within :data:`RING` of the hollow. Without it, the runs along the page cut the ring into
    two crescents, each the size of a digit and read as a 2.
    """
    import cv2

    white = (ink == 0).astype(numpy.uint8)
    _count, labels, stats, _centroids = cv2.connectedComponentsWithStats(white, connectivity=4)
    width, height, area = (stats[:, index].astype(float) for index in (2, 3, 4))
    hollow = (
        (HOLLOW[0] * space <= width)
        & (width <= HOLLOW[1] * space)
        & (height * FLAT <= width)
        & (area <= OVAL * width * height)
    )
    hollow[0] = False
    hollows = numpy.where(hollow[labels], 255, 0).astype(ink.dtype)
    ring = cv2.getStructuringElement(
        cv2.MORPH_ELLIPSE, (2 * int(RING[0] * space) + 1, 2 * int(RING[1] * space) + 1)
    )
    return cv2.dilate(hollows, ring) & ink


def _stems(runs: Any, headless: Any, heads: Any, beams: Any, down: Any, slack: int) -> Any:
    """The runs down the page that are stems.

    Those that run on past the heads they cross, through two heads or more, or from one head
    to a beam. A chord's stem runs through its heads, and the piece between two heads is kept
    with it; a beamed note's stem joins its head to the beam and ends at the head, within
    ``slack`` pixels; a 1 standing on a head runs down the page with that one head alone, on
    past it by its own height, and is no stem.
    """
    import cv2

    beyond = opened(headless, down)
    count, labels = cv2.connectedComponents(runs, connectivity=8)
    kept = numpy.bincount(labels[beyond > 0], minlength=count) > 0
    heads_count, head_labels = cv2.connectedComponents(heads, connectivity=8)
    both = (labels > 0) & (head_labels > 0)
    pairs = numpy.unique(labels[both].astype(numpy.int64) * heads_count + head_labels[both])
    crossed = numpy.bincount(pairs // heads_count, minlength=count)
    kept |= crossed >= 2
    kept |= (crossed == 1) & _joins_a_beam(labels, count, heads, beams, slack)
    kept[0] = False
    return numpy.where(kept[labels], runs, 0).astype(runs.dtype)


def _joins_a_beam(labels: Any, count: int, heads: Any, beams: Any, slack: int) -> Any:
    """Which runs, by label, go from a head at one end to a beam at the other and no further.

    The run ends at the head's edge, within ``slack`` pixels: a 1 standing on the head would
    run on past it.
    """
    rows = numpy.broadcast_to(numpy.arange(labels.shape[0])[:, None], labels.shape)

    def extent(mask: Any) -> tuple[Any, Any]:
        top, bottom = numpy.full(count, numpy.inf), numpy.full(count, -numpy.inf)
        numpy.minimum.at(top, labels[mask], rows[mask])
        numpy.maximum.at(bottom, labels[mask], rows[mask])
        return top, bottom

    run_top, run_bottom = extent(labels > 0)
    head_top, head_bottom = extent((labels > 0) & (heads > 0))
    beam_top, beam_bottom = extent((labels > 0) & (beams > 0))
    below = (beam_bottom > head_bottom) & (run_top >= head_top - slack)
    above = (beam_top < head_top) & (run_bottom <= head_bottom + slack)
    return below | above


def _labelled(ink: Any, stems: Any, heads: Any) -> tuple[Any, Any, Any]:
    """The pieces of ink, their labels and boxes, and by label which of them stand beside a stem.

    That is, touch it and lie along it by more than half their height: a digit over a stem, or
    under one that points down, touches no more than its tip. A flag stands at the stem's right:
    what touches it from the left, and none of the ``heads``, may be the digit over its head.
    """
    import cv2

    count, labels, stats, _ = cv2.connectedComponentsWithStats(ink, connectivity=8)
    widened = numpy.ones((3, 3), numpy.uint8)
    at_a_head = numpy.bincount(labels[cv2.dilate(heads, widened) > 0], minlength=count) > 0
    near = cv2.dilate(stems, widened)
    stem_count, stem_labels, stem_stats, _ = cv2.connectedComponentsWithStats(near, connectivity=8)
    both = (labels > 0) & (stem_labels > 0)
    pairs = numpy.unique(labels[both].astype(numpy.int64) * stem_count + stem_labels[both])
    of, stem = pairs // stem_count, pairs % stem_count
    top, stem_top = stats[of, cv2.CC_STAT_TOP], stem_stats[stem, cv2.CC_STAT_TOP]
    height, stem_height = stats[of, cv2.CC_STAT_HEIGHT], stem_stats[stem, cv2.CC_STAT_HEIGHT]
    along = numpy.minimum(top + height, stem_top + stem_height) - numpy.maximum(top, stem_top)
    end = stats[of, cv2.CC_STAT_LEFT] + stats[of, cv2.CC_STAT_WIDTH]
    middle = stem_stats[stem, cv2.CC_STAT_LEFT] + stem_stats[stem, cv2.CC_STAT_WIDTH] / 2
    taken = (2 * (along - 1) > height) & ((end > middle + 1) | at_a_head[of])  # 1 is widened
    beside = numpy.bincount(of[taken], minlength=count) > 0
    return labels, stats, beside


def _rub_out(ink: Any, staff_lines: list[Polyline], space: float, slack: int = 2) -> int:
    """Rub the staff lines out of the ink where nothing crosses them.

    Down each column of a line, the run of ink through it is rubbed out when it is no longer
    than the line is thick and a pixel more each side; a longer run is something across the
    line, a digit, a head or a stem, and stays whole. The line's ink is the run nearest where
    homr traced it, within the line's thickness: a trace is a pixel or two off here and
    there, and the remnants of a line left behind stick to the digits beside it. Returns the
    band's width in pixels; 0 without lines.
    """
    if not staff_lines:
        return 0
    thickness = line_thickness(ink, staff_lines, space)
    band = thickness + slack
    rows = numpy.arange(ink.shape[0])[:, None]
    for line in staff_lines:
        x, above, below = along_line(ink, line, max(thickness, 2), space)
        short = below - above < band
        x, above, below = x[short], above[short], below[short]
        if len(x):
            top, bottom = above.min(), below.max() + 1
            at = rows[top:bottom]
            ink[top:bottom, x] *= (at < above) | (at > below)
    return band


def along_line(ink: Any, line: Polyline, off: int, space: float) -> tuple[Any, Any, Any]:
    """The ink of a staff line: the columns it is seen in, and the first and last row in each.

    It is the run of ink nearest to where homr traced the line, ``off`` pixels from there at most.
    Where something crosses the line, the run is longer than the line is thick.
    """
    rows, columns = ink.shape[:2]
    reach = max(int(0.6 * space), off + 2)
    offsets = numpy.arange(-reach, reach + 1)
    nearest = sorted(range(-off, off + 1), key=abs)
    xs, ys = _in_rows(line)
    x = numpy.arange(max(int(xs.min()), 0), min(int(xs.max()), columns - 1) + 1)
    y = numpy.rint(numpy.interp(x, xs, ys)).astype(int)
    inside = (y - reach >= 0) & (y + reach < rows)
    x, y = x[inside], y[inside]
    strip = ink[y[None, :] + offsets[:, None], x[None, :]] > 0
    inked = strip[[reach + offset for offset in nearest]]
    found = inked.any(axis=0)
    x, y, strip, inked = x[found], y[found], strip[:, found], inked[:, found]
    up, down = _runs(strip)
    row = reach + numpy.array(nearest)[inked.argmax(axis=0)]
    at = row, numpy.arange(len(x))
    return x, y - reach + row - up[at] + 1, y - reach + row + down[at] - 1


def _runs(strip: Any) -> tuple[Any, Any]:
    """For each pixel of a strip, the run of ink reaching it from above and from below.

    The pixel itself is counted in each, so a run's length is their sum less one.
    """
    up, down = numpy.zeros(strip.shape, int), numpy.zeros(strip.shape, int)
    for index in range(strip.shape[0]):
        up[index] = (up[index - 1] + 1) * strip[index] if index else strip[index]
    for index in range(strip.shape[0] - 1, -1, -1):
        down[index] = (
            (down[index + 1] + 1) * strip[index] if index < strip.shape[0] - 1 else strip[index]
        )
    return up, down


def line_thickness(ink: Any, staff_lines: list[Polyline], space: float) -> int:
    """How thick the staff lines are, in pixels: the usual run of ink down through one.

    Measured every few pixels along each line, leaving out where something crosses it and the
    run is long. The thickness LilyPond gives a line, a tenth of a space, where nothing can be
    measured.
    """
    reach = max(int(0.5 * space), 2)
    rows, columns = ink.shape[:2]
    runs = []
    for line in staff_lines:
        xs, ys = _in_rows(line)
        first, last = max(int(xs.min()), 0), min(int(xs.max()), columns - 1)
        for x in range(first, last, 4):
            y = round(float(numpy.interp(x, xs, ys)))
            if y < reach or y + reach >= rows or not ink[y, x]:
                continue
            up = 0
            while up < reach and ink[y - up - 1, x]:
                up += 1
            down = 0
            while down < reach and ink[y + down + 1, x]:
                down += 1
            if up + down + 1 < reach:
                runs.append(up + down + 1)
    return int(numpy.median(runs)) if runs else max(round(0.1 * space), 1)


def _in_rows(line: Polyline) -> tuple[Any, Any]:
    """A traced line as two rows of numbers: where its points are across the page, and down it."""
    xs, ys = (numpy.array(values, float) for values in zip(*line, strict=True))
    return xs, ys


def _over_a_line(box: Box, staff_lines: list[tuple[Any, Any]], band: int) -> Box:
    """A box reached over the band of a rubbed-out staff line its top or bottom touches.

    Each line is given as :func:`_in_rows` has it.
    """
    left, top, right, bottom = (float(value) for value in box)
    x = (left + right) / 2
    for xs, ys in staff_lines:
        if not xs[0] <= x <= xs[-1]:
            continue
        y = float(numpy.interp(x, xs, ys))
        if abs(top - (y + band / 2)) <= 2:
            top = y - band / 2
        if abs(bottom - (y - band / 2)) <= 2:
            bottom = y + band / 2
    return left, top, right, bottom


def _beside(box: Box, staff: Staff) -> bool:
    """Whether a box stands at a staff: along it, and within reach of it or on it."""
    x, y = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    off = max(staff.top - y, y - staff.bottom)
    return staff.left <= x <= staff.right and off <= NEAR * staff.height


def apart(lines: Iterable[Line], page: Any, staves: Sequence[Staff]) -> list[Line]:
    """The lines read in the digits' boxes, two digits in one box a line each.

    A finger over the middle note of a tuplet is printed against the tuplet's own figure, over its
    edge, and the two are read as one number. In a staff such ink is something else, as the two
    strokes that repeat a beat, and at a staff's beginning, by its clef, it is a bar's number. The
    figure is the one that leans more: with a piece of the other in its box it hardly seems to.
    """
    ink = _ink(page)
    out: list[Line] = []
    for line in lines:
        text, wide = line.text.strip(), line.right - line.left >= TWO * line.height
        two = re.fullmatch(r"\d\d", text) and wide and len(line.places) == 2
        if two and not (_in_a_staff(line, staves) or _by_a_clef(line, staves)):
            cut = (line.places[0][1] + line.places[1][0]) / 2
            first = replace(line, text=text[0], right=cut, places=())
            second = replace(line, text=text[1], left=cut, places=())
            later = _shape(ink, first)[0] < _shape(ink, second)[0]
            out += [replace(first, leaning=not later), replace(second, leaning=later)]
        else:
            out.append(line)
    return out


def _by_a_clef(line: Line, staves: Sequence[Staff]) -> bool:
    """Whether a line begins no further right than the clef of the staff it stands nearest to."""
    nearest = min(staves, key=lambda staff: distance(line, staff), default=None)
    return nearest is not None and line.left < nearest.left + nearest.height / 2


def without_look_alikes(lines: list[Line], page: Any, staves: Sequence[Staff] = ()) -> list[Line]:
    """The lines read, less the tuplet figures, note heads and strokes taken for fingerings.

    No digit is wider than it is tall: a 0 whose ink is so is a note head, a 2 a turn, a 1 a
    whole rest. A 3 or a 5 whose ink leans is a tuplet's figure, unless most of the page's 2s
    and 4s lean too: then the edition prints its fingerings in italics. A 0 or a 1, or any digit
    in a staff, with its like close beside it is a head too: the two sides of a hollow one,
    parted where the staff lines were rubbed out. A 1 whose stroke is thinner than :data:`STEM`
    of its height is a piece of a stem, between a head and its beam, one narrower than
    :data:`NARROW` of it a dash of a broken line, and one that tapers a staccatissimo's wedge. A
    4 in a staff whose stroke is thinner than :data:`REST` of its height is an eighth rest.

    Args:
        lines: What was read where the digit finder looked, in the page's pixels.
        page: The page they were read on.
        staves: Its staves. What is read as a 2 or a 4 in one, a flat's curl or a metre, tells
            nothing of the fingerings.
    """
    ink = _ink(page)
    shaped = [(line, digit_of(line.text), *_shape(ink, line)) for line in lines]
    slanted = [
        (
            line,
            digit,
            digit is not None and (line.leaning or lean > LEANS.get(int(digit), math.inf)),
        )
        for line, digit, lean, wide in shaped
        if digit is None or not wide
    ]
    fingers = [
        leans
        for line, digit, leans in slanted
        if digit in ("2", "4") and not _in_a_staff(line, staves)
    ]
    italics = 2 * sum(fingers) > len(fingers)
    return [
        replace(line, leaning=True) if digit == "3" and leans else line
        for line, digit, leans in slanted
        if not (digit in ("3", "5") and leans and not italics)
        and not (digit != "3" and line.leaning)
        and not ((digit in ("0", "1") or _in_a_staff(line, staves)) and _half_a_head(ink, line))
        and not (digit == "1" and (_is_a_stroke(ink, line) or _wedge(_ink_in(ink, line))))
        and not (digit == "4" and _is_a_rest(ink, line, staves))
    ]


def _in_a_staff(line: Line, staves: Sequence[Staff]) -> bool:
    return any(distance(line, staff) <= 0 for staff in staves)


def _is_a_rest(ink: Any, line: Line, staves: Sequence[Staff]) -> bool:
    """Whether what was read as a 4 is an eighth rest in a staff: a knob, and a thin stem."""
    return _in_a_staff(line, staves) and _stroke(ink, line) < REST


def set_as_usual(digits: list[Line], page: Any, staves: Sequence[Staff]) -> list[Line]:
    """The digits set as the page's fingerings are, all of one weight.

    The numbers of pages and bars and the figures of tuplets are lighter than the fingerings of
    most editions, and so is what is no digit at all, a flat, a clef's curl or a rest. How they
    are set is told by those read surely over and under the staves; there a 1 that leans, no larger
    than they, is a letter. Where there are fewer than :data:`USUAL`, all are kept, but for a
    metre's.

    Args:
        digits: The digits, from :func:`digits`, in the page's pixels.
        page: The page they were read on, without its staff lines.
        staves: Its staves.
    """
    ink = _ink(page)
    digits = _without_metres(digits, staves)
    telling = [
        line
        for line in digits
        if line.score >= MIN_SCORE
        and line.text.strip() in ("1", "2", "4", "5")  # a 3 may be a triplet's
        and not _in_a_staff(line, staves)
    ]
    if len(telling) < USUAL:
        return digits
    usual = median(_stroke(ink, line) for line in telling)
    thickest = median(_thickest(ink, line) for line in telling)
    height = median(line.height for line in telling)

    def is_set_so(line: Line) -> bool:
        digit = int(line.text)
        light = _stroke(ink, line) < LIGHT * usual
        if digit in THICKEST and light and _thickest(ink, line) < THICKEST[digit] * thickest:
            return False
        small = line.height <= 1.1 * height
        return not (digit == 1 and small and _shape(ink, line)[0] > ITALIC_ONE)

    return [line for line in digits if is_set_so(line)]


def _without_metres(digits: Sequence[Line], staves: Sequence[Staff]) -> list[Line]:
    """The digits less those of metres: one fills half of the staff it stands in.

    What is taller than a third of its staff is one, and so is what stands over or under that in
    the same staff, though a half of either was lost with the staff's lines.
    """
    of_metres: list[Line] = []
    for staff in staves:
        inside = [line for line in digits if distance(line, staff) <= 0]
        for tall in inside:
            if tall.height > staff.height / 3:
                left, right = tall.left - tall.height / 2, tall.right + tall.height / 2
                of_metres += [x for x in inside if x.left < right and left < x.right]
    return [line for line in digits if not any(line is one for one in of_metres)]


def _thickest(ink: Any, line: Line) -> float:
    """How thick the ink in a line's box is where it is thickest, in pixels."""
    import cv2

    crop = numpy.pad(_ink_in(ink, line).astype(numpy.uint8), 1)
    if not crop.any():
        return 0.0
    paper = numpy.argwhere((cv2.dilate(crop, numpy.ones((3, 3), numpy.uint8)) > 0) & (crop == 0))
    off = ((numpy.argwhere(crop)[:, None] - paper[None]) ** 2).sum(axis=2)
    return 2 * float(math.sqrt(off.min(axis=1).max()))


def _ink_in(ink: Any, line: Line) -> Any:
    """Where in a line's box there is ink."""
    return ink[int(line.top) : math.ceil(line.bottom), int(line.left) : math.ceil(line.right)] > 0


def _is_a_stroke(ink: Any, line: Line) -> bool:
    """Whether a line read as a 1 is a bare stroke: a piece of a stem, or a dash."""
    return line.right - line.left < NARROW * line.height or _stroke(ink, line) < STEM


def _half_a_head(ink: Any, line: Line) -> bool:
    """Whether the ink in a line's box has its like beside it: as tall, as wide and close."""
    import cv2

    width, height = line.right - line.left, line.bottom - line.top
    top, left = max(int(line.top - height / 2), 0), max(int(line.left - 1.5 * width), 0)
    crop = ink[
        top : math.ceil(line.bottom + height / 2), left : math.ceil(line.right + 1.5 * width)
    ]
    if not crop.any():
        return False
    _, _, stats, _ = cv2.connectedComponentsWithStats(crop.astype(numpy.uint8), connectivity=8)
    slack = 0.15 * height
    for x, y, wide, tall in stats[1:, :4]:
        gap = max(left + x - line.right, line.left - (left + x + wide))
        if (
            0 <= gap < width
            and abs(top + y - line.top) <= slack
            and abs(top + y + tall - line.bottom) <= slack
            and 0.6 * width <= wide <= 1.6 * width
        ):
            return True
    return False


def _stroke(ink: Any, line: Line) -> float:
    """How wide the ink in a line's box usually is along a row, as a share of the box's height."""
    widths = numpy.count_nonzero(_ink_in(ink, line), axis=1)
    inked = widths[widths > 0]
    return float(numpy.median(inked)) / len(widths) if len(inked) else 0.0


def leans(lines: list[Line], page: Any) -> list[float]:
    """How far the ink of each line leans to the right: hardly where it is upright."""
    ink = _ink(page)
    return [math.inf if line.leaning else _shape(ink, line)[0] for line in lines]


def _shape(ink: Any, line: Line) -> tuple[float, bool]:
    """How far the ink in a line leans, and whether its largest piece is wider than tall.

    The strokes of a small 3 part where they are thinnest, and its lower half alone leans back.
    And the tip of a stroke may stand outside the box, its line to the digit too thin to be seen:
    without the tip at its lower left an italic 3 is upright.
    """
    import cv2

    crop = _ink_in(ink, line)
    if not crop.any():
        return 0.0, False
    count, _, stats, _ = cv2.connectedComponentsWithStats(crop.astype(numpy.uint8), connectivity=8)
    largest = 1 + int(numpy.argmax(stats[1:count, cv2.CC_STAT_AREA]))
    whole = _with_its_tips(ink, line, int(stats[largest, cv2.CC_STAT_AREA]))
    moments = cv2.moments(whole.astype(numpy.uint8), True)
    lean = -moments["mu11"] / moments["mu02"] if moments["mu02"] else 0.0
    return lean, bool(stats[largest, cv2.CC_STAT_WIDTH] > stats[largest, cv2.CC_STAT_HEIGHT])


def _with_its_tips(ink: Any, line: Line, largest: int) -> Any:
    """Where there is ink in a line's box, and in the tips of its strokes close beside it.

    Such a tip is :data:`TIP` as large as the digit's ``largest`` piece at most, begins no further
    from the box than :data:`TIP_OFF` of its height and ends within :data:`TIP_ENDS` of it.
    """
    import cv2

    top, bottom = int(line.top), math.ceil(line.bottom)
    left, right, high = int(line.left), math.ceil(line.right), bottom - top
    off, ends = max(round(TIP_OFF * high), 1), round(TIP_ENDS * high)
    above, start = max(top - off - 1, 0), max(left - ends - 1, 0)
    seen = (ink[above : bottom + off + 1, start : right + ends + 1] > 0).astype(numpy.uint8)
    own = numpy.zeros(seen.shape, bool)
    own[top - above : bottom - above, left - start : right - start] = _ink_in(ink, line)
    _, labels, stats, _ = cv2.connectedComponentsWithStats(seen, connectivity=8)
    for label, (x, y, wide, tall, area) in enumerate(stats.tolist()):
        whole = y > 0 and x > 0 and y + tall < seen.shape[0] and x + wide < seen.shape[1]
        gap = max(left - start - (x + wide), x - (right - start))
        if label and whole and gap <= off and area <= TIP * largest:
            own |= labels == label
    return own


def digits(lines: list[Line]) -> list[Line]:
    """The lines read as one digit from 0 to 5.

    Those read with confidence, :data:`MIN_SCORE`, and those read with less but at least
    :data:`VOUCHED_SCORE` that stand level with one read with confidence, within
    :data:`ROW` of it: the digits of a passage are set in a row, and the row vouches for a
    digit the reader was unsure of, a 1 with a wide foot or a 5 whose hairline faded. A
    digit in parentheses is no fingering: a method book's ``(1)`` at a note refers to a
    footnote. It is read as the words it is, or as the digit with a parenthesis read beside
    it, or over it, where the digit's box took one in. No digit is wider than it is tall: a 0 that
    is one is a half note's head, and the box of another holds more than the digit, the hooks of a
    tuplet's bracket. Of two read over each other one digit is printed, the surer.
    """
    parens = [line for line in lines if "(" in line.text or ")" in line.text]
    read = [
        line
        for line in lines
        if digit_of(line.text) is not None
        and not any(_beside_it(line, p) for p in parens)
        and line.right - line.left <= line.height
    ]
    sure = [line for line in read if line.score >= MIN_SCORE]
    vouched = [
        line
        for line in read
        if VOUCHED_SCORE <= line.score < MIN_SCORE and any(_level(line, other) for other in sure)
    ]
    return _once(sure + vouched)


def _once(lines: list[Line]) -> list[Line]:
    """The digits, one to a place: of two read over each other, the surer.

    The digit finder may box a figure twice, tight and loose, and a word be read where a box
    stands too.
    """
    kept: list[Line] = []
    for line in sorted(lines, key=lambda line: -line.score):
        x, y = (line.left + line.right) / 2, (line.top + line.bottom) / 2
        if not any(k.left <= x <= k.right and k.top <= y <= k.bottom for k in kept):
            kept.append(line)
    return [line for line in lines if any(line is k for k in kept)]


def digit_of(text: str) -> str | None:
    """The one digit from 0 to 5 a line of text is; None where it is none."""
    return text.strip() if _DIGIT.fullmatch(text.strip()) is not None else None


def _beside_it(line: Line, other: Line) -> bool:
    """Whether another line stands level with a digit and within its height of it."""
    dy = abs((line.top + line.bottom) / 2 - (other.top + other.bottom) / 2)
    gap = max(other.left - line.right, line.left - other.right, 0.0)
    return dy <= 0.5 * line.height and gap <= line.height


def _level(line: Line, other: Line) -> bool:
    """Whether a line stands level with another, in a row of digits."""
    height = max(line.height, other.height)
    dy = abs((line.top + line.bottom) / 2 - (other.top + other.bottom) / 2)
    dx = abs((line.left + line.right) / 2 - (other.left + other.right) / 2)
    return dy <= LEVEL * height and dx <= ROW * height


def off_rests(lines: list[Line], rests: list[tuple[float, float]]) -> list[Line]:
    """The digits that stand on no rest: a rest is read as a 2, and no finger is written on one.

    The upper half of a quarter rest alone looks most like one, and is that much above its middle.

    Args:
        lines: The digits, from :func:`digits`.
        rests: Where each rest is, its middle, in the same pixels.
    """
    return [
        line
        for line in lines
        if not any(
            abs(x - (line.left + line.right) / 2) <= line.height / 2
            and abs(y - (line.top + line.bottom) / 2) <= line.height
            for x, y in rests
        )
    ]


def off_graces(lines: list[Line], graces: Iterable[tuple[float, float]]) -> list[Line]:
    """The digits that are no grace note: its stem from its small head to its beam is read as a 1.

    Args:
        lines: The digits, from :func:`digits`.
        graces: Where each grace note is, its head's middle, in the same pixels.
    """
    heads = list(graces)
    return [
        line
        for line in lines
        if line.text.strip() != "1"
        or not any(line.left < x < line.right and line.top < y < line.bottom for x, y in heads)
    ]


def without_the_pages_number(lines: list[Line], number: int, staves: Sequence[Staff]) -> list[Line]:
    """The digits less the page's own number, which stands at a corner over its first staff."""
    if not staves:
        return lines
    first = min(staves, key=lambda staff: staff.top)
    corner = CORNER * (first.right - first.left)
    return [
        line
        for line in lines
        if line.text.strip() != str(number)
        or first.top - line.bottom < first.height / 4
        or first.left + corner < line.middle[0] < first.right - corner
    ]


def off_heads(lines: Sequence[Line], heads: Iterable[Box], space: float) -> list[Line]:
    """The digits that are no piece of a note's head.

    A ring without the staff lines it stands on is in two halves, each read as a 4 or a 5.

    Args:
        lines: The digits, from :func:`digits`.
        heads: The boxes of the heads that notes were read at, in the same pixels.
        space: The staff space.
    """
    inside = INSIDE * space
    boxes = [(a + inside, b + inside, c - inside, d - inside) for a, b, c, d in heads]
    return [
        line
        for line in lines
        if not any(a < line.middle[0] < c and b < line.middle[1] < d for a, b, c, d in boxes)
    ]


def place_fingers(
    found: list[Line],
    staves: list[Staff],
    notes: list[tuple[float, float]],
    chords: Sequence[int] | None = None,
) -> list[tuple[Line, int, bool]]:
    """Each digit with the note it is written at, and whether it stands above that note.

    Args:
        found: The digits, from :func:`digits`.
        staves: The page's staves.
        notes: Where each note or rest is, its middle, in the same pixels.
        chords: The chord of each note, by a number of its own; without them each note is alone.

    A digit stands in a note's column: within :data:`COLUMN` of the note's middle, and within
    :data:`REACH` above or below it; a digit over a beam stands further from its head than one
    over a bare head, and may belong to a note of the other staff of a piano. The digits of a
    passage are set in a row, one to a note, in the order of the notes: so the digits of a
    row are given to the notes of their columns together, as many as can be, each to its own
    note and in order, the nearest along the line and then up or down. The digits of a chord
    stand one on the other, as its notes do: they are one stack, given to a chord together.
    Or they stand before the chord, each beside its own note.
    A digit far from every staff, or left of where a line's notes begin, where the bar number
    stands, is no fingering, nor is one between the heads of a chord, which look like a 3 where
    they touch. One with a note's middle in it, as homr reads where the note is, may well be:
    a fingering stands close over or under its head, closer than homr's reading of where the
    head is; a head read as a digit is kept out before, by the stem it touches.
    """
    if not staves:
        return []
    chord_of = list(range(len(notes))) if chords is None else chords
    beside = _beside_chords(found, staves, notes, chord_of)
    out = [(digit, index, True) for digit, index in beside]
    others = [digit for digit in found if all(digit is not taken for taken, _index in beside)]
    candidates = _candidates(others, staves, notes, chord_of)
    for row in _rows(_stacks(candidates, Counter(chord_of))):
        for candidate, chord in _in_order(row):
            members = [index for index, its in enumerate(chord_of) if its == chord]
            for digit, index in _shared_out(candidate, [(notes[i], i) for i in members]):
                out.append((digit, index, candidate.y < notes[index][1]))
    return out


def _candidates(
    found: list[Line],
    staves: list[Staff],
    notes: list[tuple[float, float]],
    chord_of: Sequence[int],
) -> list[_Candidate]:
    """The digits with a chord in their column, over it or under it."""
    candidates = []
    for digit in found:
        staff = min(staves, key=lambda staff: distance(digit, staff))
        height = staff.height
        x, y = (digit.left + digit.right) / 2, (digit.top + digit.bottom) / 2
        if distance(digit, staff) > NEAR * height or x < staff.left + MARGIN * height:
            continue
        near = sorted(
            ((abs(note_x - x) + abs(note_y - y) / 4) / height, index)
            for index, (note_x, note_y) in enumerate(notes)
            if abs(note_x - x) <= COLUMN * height and _off(y, note_y, staff) <= REACH * height
        )
        if _between_heads(digit, [(chord_of[index], notes[index]) for _far, index in near]):
            continue
        column: dict[int, float] = {}
        for far, index in near:
            column.setdefault(chord_of[index], far)
        if column:
            candidates.append(_Candidate([digit], column))
    return candidates


def _off(digit: float, note: float, staff: Staff) -> float:
    """How far up or down a digit is from a note, but for the staff that lies between them."""
    between = min(digit, note) < staff.top and max(digit, note) > staff.bottom
    return abs(note - digit) - staff.height * between


def _beside_chords(
    found: list[Line],
    staves: list[Staff],
    notes: list[tuple[float, float]],
    chord_of: Sequence[int],
) -> list[tuple[Line, int]]:
    """The digits printed before a chord, two or more, each with the note it is level with.

    One digit alone may be another note's, or a sign beside the head read as one.
    """
    members: dict[int, list[int]] = {}
    for index, chord in enumerate(chord_of):
        members.setdefault(chord, []).append(index)
    before: dict[int, list[Line]] = {}
    for digit in found:
        height = min(staves, key=lambda staff: distance(digit, staff)).height
        x, y = (digit.left + digit.right) / 2, (digit.top + digit.bottom) / 2
        level = [
            (note_x - x, index)
            for index, (note_x, note_y) in enumerate(notes)
            if note_x > x and abs(note_y - y) <= BY_ITS_HEAD * height
        ]
        if level and min(level)[0] <= BEFORE * height:
            before.setdefault(chord_of[min(level)[1]], []).append(digit)
    out = []
    for chord, digits_before in before.items():
        heads = sorted((notes[index][1], index) for index in members[chord])
        column = sorted(digits_before, key=lambda digit: digit.top + digit.bottom)
        if 2 <= len(column) <= len(heads):
            out += min(
                (list(zip(column, own, strict=True)) for own in combinations(heads, len(column))),
                key=lambda pairs: sum(abs(d.top + d.bottom - 2 * y) for d, (y, _index) in pairs),
            )
    return [(digit, index) for digit, (_y, index) in out]


class _Candidate:
    """A digit that may be a fingering, or a stack of them, with the chords of its column.

    Each chord with how far it is from the digit: along the line, and a quarter of the way up
    or down.
    """

    def __init__(self, stack: list[Line], column: dict[int, float]) -> None:
        self.stack, self.column = stack, column
        self.x = sum(digit.left + digit.right for digit in stack) / 2 / len(stack)
        self.y = sum(digit.top + digit.bottom for digit in stack) / 2 / len(stack)

    @property
    def tall(self) -> float:
        """How tall its tallest digit is."""
        return max(digit.bottom - digit.top for digit in self.stack)


def _between_heads(digit: Line, near: list[tuple[int, tuple[float, float]]]) -> bool:
    """Whether a digit read on the page is two heads of a chord, one on the other."""
    heads: dict[int, list[float]] = {}
    for chord, (x, y) in near:
        if digit.left <= x <= digit.right:
            heads.setdefault(chord, []).append(y)
    middle = (digit.top + digit.bottom) / 2
    return any(min(ys) < middle < max(ys) for ys in heads.values())


def _stacks(candidates: list[_Candidate], sizes: Mapping[int, int]) -> list[_Candidate]:
    """The digits, those one on the other over a chord of as many notes made one, top first."""
    out: list[_Candidate] = []
    for candidate in sorted(candidates, key=lambda candidate: candidate.y):
        digit = candidate.stack[0]
        for upper in out:
            tall = max(candidate.tall, upper.tall)
            apart = digit.top - upper.stack[-1].bottom
            if abs(candidate.x - upper.x) > tall / 2 or apart > STACKED * tall:
                continue
            column = {
                chord: min(far, candidate.column[chord])
                for chord, far in upper.column.items()
                if chord in candidate.column and sizes[chord] > len(upper.stack)
            }
            if column:
                out[out.index(upper)] = _Candidate([*upper.stack, digit], column)
                break
        else:
            out.append(candidate)
    return out


def _shared_out(
    candidate: _Candidate, chord: list[tuple[tuple[float, float], int]]
) -> list[tuple[Line, int]]:
    """A stack's digits each with its note of the chord: as they stand, the highest first."""
    if len(candidate.stack) == 1:
        nearest = min(
            chord, key=lambda n: abs(n[0][0] - candidate.x) + abs(n[0][1] - candidate.y) / 4
        )
        return [(candidate.stack[0], nearest[1])]
    chord = sorted(chord, key=lambda note: note[0][1])
    if candidate.y > chord[-1][0][1]:  # under the chord, they are its lowest notes'
        chord = chord[-len(candidate.stack) :]
    return [(digit, index) for digit, (_where, index) in zip(candidate.stack, chord, strict=False)]


def _rows(candidates: list[_Candidate]) -> list[list[_Candidate]]:
    """The digits in rows, left to right: each goes on the row it stands most level with.

    The rows of a piano's two hands run along side by side, close enough for a digit of one
    to be level with one of the other: taken as one row, their order would be neither's. A
    digit standing over or under a row's last, within half its height, is another row's.
    """
    rows: list[list[_Candidate]] = []
    for candidate in sorted(candidates, key=lambda candidate: candidate.x):
        level = [
            (off, number)
            for number, row in enumerate(rows)
            if candidate.x - row[-1].x > row[-1].tall / 2
            and (off := _off_level(row[-1], candidate)) is not None
        ]
        if level:
            rows[min(level)[1]].append(candidate)
        else:
            rows.append([candidate])
    return rows


def _off_level(one: _Candidate, other: _Candidate) -> float | None:
    """How far up or down two digits or stacks stand from each other; None if not in one row."""
    offs = [
        abs(a.top + a.bottom - b.top - b.bottom) / 2
        for a in one.stack
        for b in other.stack
        if _level(a, b)
    ]
    return min(offs, default=None)


def _in_order(row: list[_Candidate]) -> list[tuple[_Candidate, int]]:
    """A row's digits each given its own chord, in the order of the chords.

    As many as can be, then the nearest: the best alignment of the row with its chords.
    """
    notes = sorted({chord for candidate in row for chord in candidate.column})
    best: list[list[tuple[int, float]]] = [
        [(0, 0.0)] * (len(notes) + 1) for _ in range(len(row) + 1)
    ]
    for i, candidate in enumerate(row, 1):
        for j, chord in enumerate(notes, 1):
            best[i][j] = max(best[i - 1][j], best[i][j - 1])
            if chord in candidate.column:
                matches, cost = best[i - 1][j - 1]
                paired = (matches + 1, cost - candidate.column[chord])
                best[i][j] = max(best[i][j], paired)
    out = []
    i, j = len(row), len(notes)
    while i and j:
        if best[i][j] == best[i - 1][j]:
            i -= 1
        elif best[i][j] == best[i][j - 1]:
            j -= 1
        else:
            out.append((row[i - 1], notes[j - 1]))
            i, j = i - 1, j - 1
    return out[::-1]


def write_triplets(figures: list[ElementTree.Element], musicxml: ElementTree.Element) -> None:
    """Make a triplet of the three equal notes each leaning 3 stands over, in a short measure.

    Homr reads a triplet as plain notes where the bar gives it no reason to do otherwise: it
    makes tuplets only to fill a bar, and a pickup or a last bar that is short is filled as it
    stands. There the printed figure is the only sign. A figure over the middle one of three
    consecutive notes of one value, none of them yet in a tuplet and the measure shorter than
    the meter's bar, makes them three in the time of two.

    Args:
        figures: The note each leaning 3 was placed at, its column.
        musicxml: homr's score, changed in place.
    """
    wanted = {id(note) for note in figures}
    for part in musicxml.iter("part"):
        bar, divisions = Fraction(0), 0
        for measure in part.findall("measure"):
            time = measure.find("attributes/time")
            division = measure.find("attributes/divisions")
            if division is not None:
                divisions = int(division.text or 0)
            if time is not None:
                beats, unit = time.findtext("beats") or "", time.findtext("beat-type") or ""
                told = beats.isdigit() and unit.isdigit()
                bar = Fraction(int(beats), int(unit)) if told else Fraction(0)
            if bar and divisions:
                _tripled_in(measure, wanted, bar * 4 * divisions)


def _tripled_in(measure: ElementTree.Element, wanted: set[int], bar: Fraction) -> None:
    """Make triplets, in a measure shorter than a bar of ``bar`` divisions, at the figures."""
    chords: list[list[ElementTree.Element]] = []
    for note in measure.findall("note"):
        if note.find("grace") is not None:
            continue
        if note.find("chord") is not None and chords:
            chords[-1].append(note)  # sounds with the note before: it has that one's length
        else:
            chords.append([note])
    lengths = [chord[0].findtext("duration") or "0" for chord in chords]
    if not all(length.isdigit() for length in lengths) or sum(map(int, lengths)) >= bar:
        return
    for index in range(1, len(chords) - 1):
        group = chords[index - 1 : index + 2]
        if any(id(note) in wanted for note in group[1]) and _a_plain_run(
            [chord[0] for chord in group]
        ):
            _tuplet_of(measure, group)


def _a_plain_run(group: list[ElementTree.Element]) -> bool:
    """Whether notes are of one value that a third of it divides, each in no tuplet yet."""
    first = group[0]
    return (
        first.findtext("type") in ("eighth", "16th", "32nd")
        and (first.findtext("duration") or "").isdigit()
        and int(first.findtext("duration") or 0) % 3 == 0
        and all(
            note.findtext("type") == first.findtext("type")
            and note.findtext("duration") == first.findtext("duration")
            and note.find("time-modification") is None
            and note.find("dot") is None
            and note.find("rest") is None
            for note in group
        )
    )


def _tuplet_of(measure: ElementTree.Element, group: list[list[ElementTree.Element]]) -> None:
    """Write three chords as a triplet: a third shorter, the bracket from the first to the last.

    Every note of a chord takes the new length. Chords whose lengths or types cannot be read
    are left as they are.
    """
    members = [note for chord in group for note in chord]
    lengths = [note.findtext("duration") or "" for note in members]
    if not all(length.isdigit() for length in lengths) or any(
        note.find("type") is None for note in members
    ):
        return
    taken = {tuplet.get("number") for tuplet in measure.iter("tuplet")}
    number = next(str(each) for each in count(1) if str(each) not in taken)
    for note, length in zip(members, lengths, strict=True):
        duration = note.find("duration")
        shown = note.find("type")
        if duration is None or shown is None:  # read above
            continue
        duration.text = str(int(length) * 2 // 3)
        modification = ElementTree.Element("time-modification")
        ElementTree.SubElement(modification, "actual-notes").text = "3"
        ElementTree.SubElement(modification, "normal-notes").text = "2"
        note.insert(list(note).index(shown) + 1, modification)
    for place in (0, 2):
        ElementTree.SubElement(
            notations_of(group[place][0]),
            "tuplet",
            type="start" if place == 0 else "stop",
            number=number,
        )


def write_fingerings(
    placed: list[tuple[ElementTree.Element, str, bool]],
    musicxml: ElementTree.Element,
    along: Mapping[ElementTree.Element, float] | None = None,
    column: float = 0.0,
    told: Collection[str] = (),
) -> dict[int, ElementTree.Element]:
    """Write each digit as its note's fingering in a MusicXML score, above or below the note.

    Args:
        placed: Each digit with its note, and whether it stands above it.
        musicxml: The score.
        along: How far along the page each note stands, where that is known.
        column: How far along the notes of one column stand from each other at most.
        told: The numbers of the page's tuplets whose figures were told from its fingerings.

    Returns:
        What was written for each digit, by the digit's number in ``placed``.

    The digits come as they stand on the page, the highest first. A digit that is its note's
    tuplet figure, the 3 over a triplet, is not a fingering; but the figure stands over the
    middle of its group, so the 3 over the first note or the last is one, and so is any where
    the page's figures of that number were told apart, by their slant. A
    staccatissimo or a trill homr read at a note given a 1 was the digit, a stroke at the
    note, and goes.
    """
    at_an_edge = _edges_of_tuplets(musicxml)
    written = {}
    numbered = [(*entry, number) for number, entry in enumerate(placed)]
    for note, digit, above, number in _stacked(numbered, musicxml, along or {}, column):
        if _tuplet_figure(note) == digit and digit not in told and note not in at_an_edge:
            continue
        notations = notations_of(note)
        if digit == "1":
            for parent, stroke in (("articulations", "staccatissimo"), ("ornaments", "trill-mark")):
                for group in notations.findall(parent):
                    for taken in group.findall(stroke):
                        group.remove(taken)
        technical = notations.find("technical")
        if technical is None:
            technical = ElementTree.SubElement(notations, "technical")
        fingering = ElementTree.SubElement(
            technical, "fingering", placement="above" if above else "below"
        )
        fingering.text = digit
        written[number] = fingering
    return written


def _stacked(
    placed: list[tuple[ElementTree.Element, str, bool, int]],
    musicxml: ElementTree.Element,
    along: Mapping[ElementTree.Element, float],
    column: float,
) -> list[tuple[ElementTree.Element, str, bool, int]]:
    """The digits of notes sounding together, stacked as the notes are: the higher, the higher.

    Where homr reads a note to be is not sure enough to tell the two notes of a column apart,
    one hand over the other, but their pitches are: the digits of the notes of one moment go to
    them in the order of the pitches. Two digits given to one note, one over it and one under,
    are its note's and another's sounding with it that has none. Notes that do not stand in one
    column of the page do not sound together, whatever homr made of the bar.
    """
    moment_of: dict[ElementTree.Element, tuple[int, int]] = {}
    sounding: dict[object, list[ElementTree.Element]] = {}
    for part in musicxml.iter("part"):
        for number, measure in enumerate(part.findall("measure")):
            for note, onset in onsets(measure):
                if note.find("pitch") is None:
                    continue
                moment_of[note] = (number, onset)
                sounding.setdefault((number, onset), []).append(note)
    together: dict[object, list[list[tuple[ElementTree.Element, str, bool, int]]]] = {}
    for entry in placed:
        here = together.setdefault(moment_of.get(entry[0], entry[0]), [])
        columns = [own for own in here if _in_column(entry[0], own[0][0], along, column)]
        if not columns:
            columns = [[]]
            here += columns
        columns[0].append(entry)
    out = []
    for moment, entries in ((moment, own) for moment, here in together.items() for own in here):
        notes = list(dict.fromkeys(entry[0] for entry in entries))
        spare = [
            note
            for note in sounding.get(moment, [])
            if note not in notes and _in_column(note, notes[0], along, column)
        ]
        while len(notes) < len(entries) and spare:
            notes.append(spare.pop(0))
        if len(notes) == len(entries):
            notes.sort(key=_pitch_height, reverse=True)
            entries = [(note, *entry[1:]) for note, entry in zip(notes, entries, strict=True)]
        out += entries
    return out


def _in_column(
    one: ElementTree.Element,
    other: ElementTree.Element,
    along: Mapping[ElementTree.Element, float],
    column: float,
) -> bool:
    """Whether two notes stand in one column of the page, as far as is known."""
    return one not in along or other not in along or abs(along[one] - along[other]) <= column


def _pitch_height(note: ElementTree.Element) -> int:
    """How high a note stands, in steps of the scale."""
    step = "CDEFGAB".index(note.findtext("pitch/step") or "C")
    return 7 * int(note.findtext("pitch/octave") or 0) + step


def _tuplet_figure(note: ElementTree.Element) -> str:
    return (note.findtext("time-modification/actual-notes") or "").strip()


def _edges_of_tuplets(musicxml: ElementTree.Element) -> set[ElementTree.Element]:
    """The first and last notes of the tuplets of three or more, and what sounds with them."""
    edges: list[list[ElementTree.Element]] = []  # chords, their later notes still to come
    for measure in musicxml.iter("measure"):
        groups: dict[tuple[str, str], list[list[ElementTree.Element]]] = {}
        last: list[ElementTree.Element] = []
        for note in measure.findall("note"):
            if note.find("chord") is not None:
                last.append(note)
                continue
            last = [note]
            lane = (note.findtext("staff") or "", note.findtext("voice") or "")
            ends = {tuplet.get("type") for tuplet in note.iterfind("notations/tuplet")}
            if "start" in ends:
                groups[lane] = []
            if lane in groups:
                groups[lane].append(last)
            if "stop" in ends and len(group := groups.pop(lane, [])) >= 3:
                edges += [group[0], group[-1]]
    return {note for chord in edges for note in chord}
