r"""How far from its clef a page prints the key signature, said as the setting of the LilyPond file.

LilyPond begins a key signature 3.5 staff spaces after the clef, or a little nearer; it began it
4 after it once, and other editions have a way of their own. A MusicXML file says where the first
key begins (``default-x``), and the LilyPond file sets the lines to open so
(``Clef.space-alist.key-signature``).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace
from statistics import median
from xml.etree import ElementTree

from euterpes.core.engraving.prefatory import ROOM_FROM
from euterpes.core.importers.title_looks import number_in
from euterpes.core.model import Score

_USUAL = 3.5
"""How far after the clef LilyPond begins it, in staff spaces."""
_ALIKE = 0.25
"""How near two such places are to be one, in staff spaces."""


def say_key_left(score: ElementTree.Element, lefts: Sequence[float]) -> None:
    """Say in a MusicXML score where its lines begin their key, where most of them agree.

    Args:
        score: The score; nothing is said in one that begins without a key signature.
        lefts: How far from the left end of its staff each key begins, in staff spaces.
    """
    key = score.find("part/measure/attributes/key")
    if key is None or (key.findtext("fifths") or "0") == "0" or not lefts:
        return
    usual = median(lefts)
    if 2 * sum(abs(left - usual) <= _ALIKE for left in lefts) > len(lefts):
        key.set("default-x", f"{10 * usual:.1f}")


def with_key_room(score: Score, root: ElementTree.Element) -> Score:
    """The score with its keys as far from their clefs as the file has the first of them."""
    said = (number_in(key.get("default-x")) for key in root.iterfind("part/measure/attributes/key"))
    left = next((each for each in said if each is not None), None)
    if left is None:
        return score
    room = round(left / 10 - ROOM_FROM, 1)
    return score if abs(room - _USUAL) <= _ALIKE else replace(score, key_room=room)
