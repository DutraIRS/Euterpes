"""Bar edits on the library's scores: what is done is right, in every staff and every bar.

The small texts of the other bar tests miss what real engraving files do: music written in
variables, repeats, voices, lyrics, pickups and short last bars.
"""

from importlib import resources

import pytest

from euterpes.core.lilypond import parse
from euterpes.core.lilypond.bar_edits import delete_bars, duplicate_bars, insert_bar, move_bars

SEED = resources.files("euterpes.resources") / "library_seed"


def _score(name):
    return parse((SEED / name / f"{name}.ly").read_text(encoding="utf-8"))


def _contents(score):
    """For each staff, for each bar, the places, pitches and lengths of its notes."""
    result = []
    for staff in score.staves:
        rows = [[] for _ in score.bars]
        for voice in staff.voices:
            bar = 0
            for event in voice.events:
                while bar + 1 < len(score.bars) and event.onset >= score.bars[bar].end:
                    bar += 1
                if event.notes:
                    names = tuple(sorted(note.pitch.name() for note in event.notes))
                    place = event.onset - score.bars[bar].start
                    rows[bar].append((place, names, event.length))
        result.append([sorted(row) for row in rows])
    return result


@pytest.mark.parametrize(
    "name",
    [
        "bach-polonaise-in-f-major",
        "mozart-menuet-kv-2",
        "petzold-minuet-in-g",
        "chopin-nocturne-op-9-no-2",
    ],
)
def test_bars_of_a_library_score_are_changed_and_nothing_else(name):
    document = _score(name)
    before = _contents(document.score)
    end = len(document.score.bars)
    cases = [
        (insert_bar(document, 2), lambda bars: [*bars[:2], [], *bars[2:]]),
        (insert_bar(document, end), lambda bars: [*bars, []]),
        (duplicate_bars(document, 2, 3), lambda bars: [*bars[:4], *bars[2:4], *bars[4:]]),
        (delete_bars(document, 2, 3), lambda bars: [*bars[:2], *bars[4:]]),
        (move_bars(document, 2, 2, 3), lambda bars: [*bars[:2], bars[3], bars[2], *bars[4:]]),
    ]
    for edit, wanted in cases:
        after = _contents(parse(edit.apply(document.text)).score)
        assert after == [wanted(bars) for bars in before]


@pytest.mark.parametrize(
    "name", ["bach-polonaise-in-f-major", "seikilos-epitaph", "petzold-minuet-in-g"]
)
def test_a_bar_goes_after_the_last_inside_the_music(name):
    document = _score(name)
    text = insert_bar(document, len(document.score.bars)).apply(document.text)
    assert len(parse(text).score.bars) == len(document.score.bars) + 1
