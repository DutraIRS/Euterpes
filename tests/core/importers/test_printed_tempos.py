"""A tempo printed as a range, or with words, is read from MusicXML without failing."""

import pytest

from euterpes.core.importers.musicxml import read_musicxml

SCORE = """<score-partwise><part-list><score-part id="P1"><part-name/></score-part></part-list>
<part id="P1"><measure number="1">
<attributes><divisions>1</divisions></attributes>
<direction><direction-type><words>Vivace</words></direction-type>
<direction-type><metronome><beat-unit>quarter</beat-unit><per-minute>{}</per-minute></metronome>
</direction-type></direction>
<note><pitch><step>C</step><octave>5</octave></pitch><duration>4</duration><type>whole</type>
</note></measure></part></score-partwise>"""


@pytest.mark.parametrize(
    ("printed", "speed"),
    [("63–76", 63.0), ("c. 120", 120.0), ("92.5", 92.5), ("presto", None)],
)
def test_the_first_number_is_the_speed_and_none_leaves_the_word(printed, speed):
    (mark,) = read_musicxml(SCORE.format(printed).encode("utf-8")).tempos
    assert mark.per_minute == speed
    assert mark.text == "Vivace"
