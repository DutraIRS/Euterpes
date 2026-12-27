"""What each staff is called where a part is chosen: on the desktop and in the Android app."""

from __future__ import annotations

from collections.abc import Callable

from euterpes.core.model import Clef, GroupKind, Score
from euterpes.core.text import N_

CLEF_NAMES = {
    Clef.TREBLE: N_("treble clef"),
    Clef.BASS: N_("bass clef"),
    Clef.ALTO: N_("alto clef"),
    Clef.TENOR: N_("tenor clef"),
    Clef.TREBLE_8VB: N_("tenor voice"),
    Clef.SOPRANO: N_("soprano clef"),
    Clef.MEZZOSOPRANO: N_("mezzo-soprano clef"),
    Clef.BARITONE: N_("baritone clef"),
}


def staff_labels(score: Score, gettext: Callable[[str], str] = lambda text: text) -> list[str]:
    """A name for each staff: the hand of a piano staff, its own name, or its number and clef.

    A hand comes first: the names a score gives its contexts are often internal ("up",
    "OApartAG"), while "Right hand" is what a pianist chooses. Two staves which print two names
    are two instruments that share a brace, as first and second violins do. ``gettext`` puts
    the words into the interface's language.
    """
    _ = gettext
    instruments = {staff.number: staff.instrument for staff in score.staves}
    hands: dict[int, str] = {}
    for group in score.groups:
        printed = {instruments.get(staff) for staff in group.staves} - {"", None}
        if group.kind is GroupKind.BRACE and len(group.staves) == 2 and len(printed) < 2:
            hands[group.staves[0]] = _(N_("Right hand"))
            hands[group.staves[1]] = _(N_("Left hand"))
    labels = []
    for staff in score.staves:
        clef = _(CLEF_NAMES.get(staff.clefs[0].clef, N_("staff")))
        default = _(N_("Staff {number} ({clef})")).format(number=staff.number + 1, clef=clef)
        labels.append(hands.get(staff.number) or staff.instrument or staff.name or default)
    # Two staves of one instrument ("Horn in F") are told apart by their number.
    return [
        (
            f"{label} {staff.number + 1}"
            if labels.count(label) > 1 and staff.instrument == label
            else label
        )
        for label, staff in zip(labels, score.staves, strict=True)
    ]
