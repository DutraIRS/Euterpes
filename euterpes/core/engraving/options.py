"""How the caller wants the score laid out."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum


class Spacing(Enum):
    """How notes are spaced along a line."""

    ENGRAVED = "engraved"
    """Each note gets the room that reads best: longer notes a little more."""
    CONSTANT_SPEED = "constant speed"
    """Room is proportional to time, so the playback cursor moves at one speed."""


@dataclass(frozen=True, slots=True)
class LayoutOptions:
    r"""The few things a caller may choose about the layout.

    Attributes:
        width: The room for one line of music, in staff spaces.
        spacing: Engraved spacing or constant speed.
        speed: For constant speed, how many staff spaces the cursor moves per second.
        staff_distance: The room between the bottom line of a staff and the top line of the next.
        system_distance: The free room between two lines of music.
        title: Whether to set the title and composer above the music.
        footer: Whether to set copyright and footer text under the last system.  This is
            independent of ``title`` so a title-less follow view does not discard score metadata.
        title_gap: The free room between the title and the subtitle, in staff spaces.
        subtitle_gap: The free room between the subtitle (or the title) and the composer.
        picture_ratio: How wide a picture the score names is per unit of its height, found by
            whoever can open it; None to guess.
        text_width: How wide words of a size are, both in staff spaces, measured in the font
            they are drawn in; None to guess. Paragraphs under the music are broken by it.
        hide_empty_staves: Leave out of a line the staves that have no note in it and ask to
            be hidden then, as LilyPond's ``\RemoveEmptyStaves`` (from the second line on) and
            ``\RemoveAllEmptyStaves`` (on the first line too) ask.
        single_line: Set the whole piece on one endless line at its natural spacing, for a
            view that slides the music past a fixed cursor; ``width`` is then ignored.
        repeat_instrument_names: On the lines after the first, set a staff's full name where
            the file gives it no short name. Off, those lines show the short name or nothing,
            as LilyPond prints them.
        space_mm: How long a staff space prints, in mm, to turn lengths the file gives in
            mm (``indent``) into staff spaces; None for the score's usual size.
        lines: How many bars each line holds, from the first, to set a score with another's
            line breaks (dictation's answer under its melody, bar under bar). A line too full is
            packed tighter; the bars after them are set as usual. Empty: lines take the bars
            that fit. Engraved spacing only.
        reflows: Whether the page is a screen's strip and not paper: lines the file measured for
            its own paper are then set afresh where they would have to shrink too much.
    """

    width: float = 120.0
    spacing: Spacing = Spacing.ENGRAVED
    speed: float = 6.0
    staff_distance: float = 7.0
    measured_spacing: bool = True
    """Whether staves whose ink touched in a first drawing are moved apart and drawn again."""
    system_distance: float = 5.0
    title: bool = True
    footer: bool = True
    title_gap: float = 1.2
    subtitle_gap: float = 0.6
    picture_ratio: Callable[[str], float] | None = None
    text_width: Callable[[str, float], float] | None = None
    hide_empty_staves: bool = True
    single_line: bool = False
    repeat_instrument_names: bool = False
    space_mm: float | None = None
    lines: tuple[int, ...] = ()
    reflows: bool = False

    def __post_init__(self) -> None:
        if not self.width > 0 or not self.speed > 0:
            raise ValueError("the width and the speed must be positive")
