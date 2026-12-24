r"""Where a page begins its keys, from ``default-x`` to the setting of the LilyPond file."""

from fractions import Fraction
from xml.etree import ElementTree

import pytest

from euterpes.core.importers import partwise
from euterpes.core.importers.key_rooms import say_key_left
from euterpes.core.importers.musicxml import read_musicxml
from euterpes.core.pitch import Key, Pitch


def _read(lefts, fifths=-3):
    """The score of a page of four bars whose lines begin their keys so far from their left end."""
    note = partwise.Sounding(Fraction(1), (Pitch(0, 0, 4),))
    bars = [partwise.Bar({"1": [note]}, time=(4, 4, "")) for _ in range(4)]
    bars[0].key = Key(fifths)
    part = partwise.Part(name="", staves=1, bars=bars)
    dress = partwise.Dress(key_lefts=lefts)
    return read_musicxml(partwise.to_musicxml([part], {}, None, dress))


@pytest.mark.parametrize(
    ("lefts", "room"),
    [
        ((), None),
        ((4.77, 4.75, 4.8), 4.0),
        ((4.27, 4.27, 4.27), None),  # LilyPond's own, now and before
        ((4.15, 4.15), None),
        ((3.9, 3.9), 3.1),
        ((4.77, 4.8, 6.3), 4.0),  # one of them is another sign
        ((4.0, 4.8, 5.4, 6.3), None),  # no two alike: they tell nothing
        ((4.0, 5.4), None),
    ],
)
def test_the_keys_stand_where_most_lines_have_them(lefts, room):
    assert _read(lefts).key_room == room


def test_a_piece_without_a_key_signature_tells_no_place_for_one():
    assert _read((4.77, 4.77), fifths=0).key_room is None


def test_a_score_without_bars_is_left_as_it_is():
    score = ElementTree.fromstring("<score-partwise/>")
    say_key_left(score, [4.77])
    assert ElementTree.tostring(score) == b"<score-partwise />"
