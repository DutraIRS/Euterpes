"""Writing records as partwise MusicXML, and reading them back."""

from fractions import Fraction

from euterpes.core.importers import partwise, read_musicxml
from euterpes.core.pitch import Pitch


def test_a_hidden_rest_is_written_as_not_printed():
    bar = partwise.Bar(
        voices={
            "1": [
                partwise.Sounding(Fraction(1, 4), hidden=True),
                partwise.Sounding(Fraction(3, 4), (Pitch(0, 0, 4),)),
            ]
        }
    )
    data = partwise.to_musicxml([partwise.Part(bars=[bar])], {})
    assert b'print-object="no"' in data
    score = read_musicxml(data)
    notes = [event for event in score.events() if event.notes]
    assert [event.onset for event in notes] == [Fraction(1, 4)]
