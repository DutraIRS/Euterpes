r"""A voice that is one of several here and has the staff to itself there (``\oneVoice``)."""

import pytest

from euterpes.core.engraving import Curve, Glyph, LayoutOptions, layout_score
from euterpes.core.engraving.analysis import analyse
from euterpes.core.lilypond import parse
from euterpes.core.playback import performance
from euterpes.core.timing import Timeline


def _voice(music: str):
    (voice,) = parse(r"\new Staff { \time 2/4 " + music + " }").score.staves[0].voices
    return voice


def _ups(text: str) -> list[bool]:
    """Whether each note's stem points up, in the order of the notes on the page."""
    score = parse(text).score
    up = analyse(score).up
    events = sorted(score.events(), key=lambda event: (event.onset, event.id))
    return [up[event.id] for event in events if event.notes]


def test_a_voice_whose_number_changes_is_one_voice_and_each_note_says_its_own():
    voice = _voice(r"a''4 a'' \voiceOne a'' a'' \oneVoice a'' a'' \voiceTwo e' e'")
    assert voice.number == 1, "the first it is given"
    assert [voice.number_at(event) for event in voice.events] == [0, 0, 1, 1, 0, 0, 2, 2]
    assert [event.voice_number for event in voice.events] == [0, 0, None, None, 0, 0, 2, 2]
    plain = _voice("a''4 a''")
    assert (plain.number, [event.voice_number for event in plain.events]) == (0, [None, None])


@pytest.mark.parametrize("value", ["4", "8"])  # beamed or not
def test_the_stems_follow_the_number_or_the_pitch_bar_by_bar(value):
    high, low = ("a''4 a''", "e'4 e'") if value == "4" else ("a''8 a'' a'' a''", "e'8 e' e' e'")
    text = rf"{{ \time 2/4 \voiceOne {high} \oneVoice {high} \voiceTwo {low} \oneVoice {low} }}"
    ups = _ups(text)
    count = len(ups) // 4
    assert ups == [True] * count + [False] * 2 * count + [True] * count


def test_a_rest_stands_in_the_middle_where_the_voice_has_the_staff_to_itself():
    text = r"\new Staff { \time 2/4 \voiceOne r4 r \oneVoice r r }"
    layout = layout_score(parse(text).score, LayoutOptions(width=80, title=False))
    rests = [i.y for i in layout.systems[0].items if isinstance(i, Glyph) and "rest" in i.name]
    assert len(rests) == 4
    assert rests[0] == rests[1] < rests[2] == rests[3]


def test_a_note_is_tied_over_the_change_of_the_voices_number_on_the_page_and_to_the_ear():
    text = r"\new Staff { \time 2/4 \voiceTwo cis''2~ \oneVoice cis''2 }"
    score = parse(text).score
    items = layout_score(score, LayoutOptions(width=80, title=False)).systems[0].items
    assert len([item for item in items if isinstance(item, Curve)]) == 1
    signs = [i.name for i in items if isinstance(i, Glyph) and i.name.startswith("accidental")]
    assert signs == ["accidentalSharp"], "none on the note tied to"
    assert len(performance(score, Timeline(score))) == 1


def test_two_numbers_that_sound_together_in_one_voice_are_two_stems_not_a_chord():
    text = r"\new Staff { \time 2/4 << { \voiceOne g''4 a'' } { \voiceTwo e'4 f' } >> }"
    voices = parse(text).score.staves[0].voices
    assert sorted((voice.number, len(voice.events)) for voice in voices) == [(1, 2), (2, 2)]
    assert sorted(_ups(text)) == [False, False, True, True]


def test_ties_and_dots_go_where_those_of_a_single_voice_do():
    """A lower voice's hang under its notes; a single one's tie is away from the stem."""

    def drawn(number: str) -> tuple[bool, bool]:
        text = rf"\new Staff {{ \time 3/4 \voiceTwo r2. {number} b'2.~ b' }}"
        items = (
            layout_score(parse(text).score, LayoutOptions(width=80, title=False)).systems[0].items
        )
        (tie,) = (item for item in items if isinstance(item, Curve))
        head = next(i for i in items if isinstance(i, Glyph) and i.name == "noteheadHalf")
        dot = next(
            i
            for i in items
            if isinstance(i, Glyph) and i.name == "augmentationDot" and i.x > head.x
        )
        return tie.control1[1] < tie.start[1], dot.y < head.y

    assert drawn("") == (False, False)
    assert drawn(r"\oneVoice") == (True, True)
