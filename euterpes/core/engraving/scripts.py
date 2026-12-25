"""The marks over and under a note, and the order LilyPond stacks them in.

Each stands a little off the note, or off the mark before it, and out of the staff; a dot, a dash
or a wedge goes inside it, in a space. The numbers are LilyPond 2.26's, in staff spaces.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Sequence

from euterpes.core.engraving import metrics
from euterpes.core.engraving.analysis import Placed
from euterpes.core.engraving.canvas import THIN_LINE, Canvas
from euterpes.core.engraving.fermatas import Waiting
from euterpes.core.engraving.primitives import Glyph, Line

ARTICULATION_SIDES = {
    side: {
        name: f"{base}{side.capitalize()}"
        for name, base in (
            ("staccato", "articStaccato"),
            ("accent", "articAccent"),
            ("tenuto", "articTenuto"),
            ("marcato", "articMarcato"),
            ("staccatissimo", "articStaccatissimo"),
            ("portato", "articTenutoStaccato"),
            ("snappizzicato", "pluckedSnapPizzicato"),
        )
    }
    for side in ("above", "below")
}
"""The glyph of each articulation on the head side: below when the stem is up, above if down."""

ARTICULATIONS = {
    "fermata": "fermataAbove",
    "shortfermata": "fermataShortAbove",
    "longfermata": "fermataLongAbove",
    "verylongfermata": "fermataVeryLongAbove",
    "veryshortfermata": "fermataVeryShortAbove",
    "trill": "ornamentTrill",
    "prall": "ornamentShortTrill",
    "mordent": "ornamentMordent",
    "prallprall": "ornamentTremblement",
    "prallmordent": "ornamentPrecompTrillWithMordent",
    "turn": "ornamentTurn",
    "reverseturn": "ornamentTurnInverted",
    "slashturn": "ornamentTurnSlash",
    "haydnturn": "ornamentHaydn",
    "upbow": "stringsUpBow",
    "downbow": "stringsDownBow",
    "flageolet": "stringsHarmonic",
    "thumb": "stringsThumbPosition",
    "open": "brassMuteOpen",
    "stopped": "brassMuteClosed",
    "halfopen": "brassMuteHalfClosed",
    "segno": "segno",
    "coda": "coda",
}
"""The marks set above the note and the staff, stacked upwards in the order written.

``_``, and the lower of two voices, set them below."""

TURNED = {
    **{name: name.replace("Above", "Below") for name in ARTICULATIONS.values()},
    "stringsUpBow": "stringsUpBowTurned",
    "stringsDownBow": "stringsDownBowTurned",
}
"""The glyph of each of those marks when it is set below."""
MARK_OF = {
    **{glyph: name for side in ARTICULATION_SIDES.values() for name, glyph in side.items()},
    **{glyph: name for name, above in ARTICULATIONS.items() for glyph in (above, TURNED[above])},
}
"""The mark that each of these glyphs is of."""
ABOVE_ALWAYS = frozenset(ARTICULATIONS)

MARK_PAD = 0.2
"""The room between a mark and the stem, the beam or the mark before it: LilyPond's padding."""
_FERMATAS = frozenset(name for name in ARTICULATIONS if "fermata" in name)
_FERMATA_PAD = 0.46
"""The same of a fermata, which stands outside the staff with the dynamics."""
_NESTED = 0.12
"""How much nearer an accent stands to a dot, which its open end goes round."""
FINGERS = 100
"""The place of the fingerings in a stack."""
_ORDER = {
    "staccato": -100,
    "tenuto": -50,
    "flageolet": 50,
    "trill": 150,
    **dict.fromkeys(_FERMATAS, 175),
    "upbow": 180,
    "downbow": 180,
}
"""The place of each mark in a stack, the least nearest the note; 0 where it is not here."""
_BY_THE_MIDDLE = frozenset({"staccato", "tenuto"})
"""The marks whose middle stands in a space of the staff."""
_BY_THE_FOOT = frozenset({"staccatissimo", "marcato"})
"""The marks whose nearer end does."""
_OVER_STEM = frozenset({"staccato", "staccatissimo"})
"""The marks that stand over the stem, not the head, alone past its end."""
_STEM = metrics.default("stemThickness")

ESPRESSIVO_WIDTH = 2.4
"""How wide the espressivo's two little hairpins are together, in staff spaces."""
ESPRESSIVO_HALF = 0.4
"""Half the espressivo's opening, in staff spaces."""


def glyphs_of(*names: str) -> frozenset[str]:
    """The glyphs of some marks, over a note and under it."""
    return frozenset(_glyph(name, above) for name in names for above in (True, False))


def is_above(item: Placed, name: str, up: bool) -> bool:
    r"""Whether a mark of a note goes above it; ``up`` says which way the note's stem points.

    ``^`` and ``_`` say so themselves. Among several voices each has its marks on its own side,
    as ``\voiceOne`` to ``\voiceFour`` set them: past its stems, out of the others' way.
    """
    if name in item.event.forced_above:
        return True
    if name in item.event.forced_below:
        return False
    if item.number:
        return item.number % 2 == 1
    return name in ABOVE_ALWAYS or not up


def in_a_space(y: float, top: float, away: float) -> float:
    """The height of a mark's middle, moved ``away`` from the note into a space of its staff."""
    if not top - 0.5 <= y <= top + 4.5:
        return y
    steps = (math.ceil if away > 0 else math.floor)(round((y - top) * 2, 6))
    return top + (steps if steps % 2 else steps + away) / 2


def stacked(item: Placed, up: bool, above: bool) -> tuple[list[str], list[str]]:
    """The marks on one side of a note, the nearest first: those under its fingerings, and over."""
    names = sorted(
        (
            name
            for name in item.event.articulations
            if is_script(name) and is_above(item, name, up) == above
        ),
        key=lambda name: _ORDER.get(name, 0),
    )
    first = sum(_ORDER.get(name, 0) < FINGERS for name in names)
    return names[:first], names[first:]


def is_script(name: str) -> bool:
    """Whether a mark is one of those that stand over a note or under it."""
    return name in ARTICULATIONS or name in ARTICULATION_SIDES["above"] or name == "espressivo"


def draw_stack(
    canvas: Canvas,
    item: Placed,
    names: Sequence[str],
    centre: float,
    above: bool,
    edge: float,
    waiting: list[Waiting],
    past_stem: bool = False,
) -> float:
    """Draw marks one past the other from the ``edge`` of what they stand at, and return theirs.

    A fermata is not drawn, nor what is past it: ``waiting`` gets them till the slurs are there.
    """
    top = canvas.top(item.staff)
    away = -1.0 if above else 1.0
    furthest = min if above else max
    staff_edge = top - THIN_LINE / 2 if above else top + 4.0 + THIN_LINE / 2
    late = False
    for before, name in zip(("", *names), names, strict=False):
        near, far, middle = _reach(name, above)
        pad = _FERMATA_PAD if name in _FERMATAS else MARK_PAD
        start = edge + away * pad
        if (before, name) == ("staccato", "accent"):
            start -= away * _NESTED
        if name in _BY_THE_MIDDLE:
            half = abs(far - near) / 2
            start = in_a_space(start + away * half, top, away) - away * half
        elif name in _BY_THE_FOOT:
            start = in_a_space(start, top, away)
        else:
            start = furthest(start, staff_edge + away * pad)
        y = start - near
        if name == "espressivo":
            draw_espressivo(canvas, centre, y, item.event.id)
        else:
            aside = (metrics.box("noteheadBlack").width - _STEM) / 2
            x = centre - middle - (away * aside if past_stem and _over_stem(names) else 0.0)
            glyph = Glyph(x, y, _glyph(name, above), 1.0, item.event.id)
            late = late or name in _FERMATAS
            if late:
                waiting.append(Waiting(glyph, item.staff.number, above))
            else:
                canvas.add(glyph)
        edge = y + far
    return edge


def _over_stem(names: Iterable[str]) -> bool:
    """Whether some marks are one that stands over the stem, alone."""
    return len(found := list(names)) == 1 and found[0] in _OVER_STEM


def _glyph(name: str, above: bool) -> str:
    if name in ARTICULATIONS:
        return ARTICULATIONS[name] if above else TURNED[ARTICULATIONS[name]]
    return ARTICULATION_SIDES["above" if above else "below"][name]


def _reach(name: str, above: bool) -> tuple[float, float, float]:
    """The edge of a mark nearest the note, the farthest, and its middle across."""
    if name == "espressivo":
        near, far, middle = ESPRESSIVO_HALF, -ESPRESSIVO_HALF, 0.0
    else:
        ink = metrics.box(_glyph(name, above))
        near, far, middle = ink.bottom, ink.top, (ink.left + ink.right) / 2
    return (near, far, middle) if above else (far, near, middle)


def draw_espressivo(canvas: Canvas, centre: float, y: float, event_id: int) -> None:
    """LilyPond's espressivo: a little crescendo and diminuendo, ``<>``, at the head side."""
    left, right = centre - ESPRESSIVO_WIDTH / 2, centre + ESPRESSIVO_WIDTH / 2
    for edge in (-ESPRESSIVO_HALF, ESPRESSIVO_HALF):
        canvas.add(Line(left, y, centre, y + edge, THIN_LINE, event_id))
        canvas.add(Line(centre, y + edge, right, y, THIN_LINE, event_id))
