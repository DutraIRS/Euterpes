"""How many notes PDF import reads correctly, against scores whose LilyPond source is known.

Give a folder with one sub-folder for each piece, holding ``NAME.ly`` (the truth) and
``NAME.read.ly``, what ``euterpes-cli convert NAME-a4.pdf -o NAME.read.ly`` made of the PDF.
The pieces are not part of the repository.

A note is correct when its bar, as read, holds a note of the same pitch and written length,
whatever the staff, voice or place in the bar. The bars of the two are first lined up so that a
bar missed or read twice costs only itself. Grace notes are counted apart, by pitch and bar
only: how long a grace note is written is cosmetic.
"""

from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from euterpes.core.lilypond import parse
from euterpes.core.model import Score


def notes(score: Score, with_length: bool, grace: bool = False) -> list[Counter]:
    """What each bar holds, all staves together: how often each pitch (and length) stands."""
    bars: list[Counter] = [Counter() for _bar in score.bars]
    for event in score.events():
        bar = score.bar_at(event.onset)
        if bar is None or event.grace is not grace:
            continue
        for note in event.notes:
            bars[bar.index][note.pitch.midi, event.duration.log2 if with_length else 0] += 1
    return bars


def matched(truth: list[Counter], read: list[Counter]) -> tuple[int, int]:
    """How many of the true notes are found with the bars best lined up, and how many exist."""
    best = [0] * (len(read) + 1)
    for expected in truth:
        row = [0]
        for index, got in enumerate(read):
            paired = best[index] + sum((expected & got).values())
            row.append(max(paired, best[index + 1], row[index]))
        best = row
    return best[-1], sum(sum(bar.values()) for bar in truth)


def main(folder: Path) -> int:
    """Print each piece's share of correct notes, and the share over all of them."""
    totals = [0, 0, 0]
    print(f"{'piece':32} {'staves':>7} {'notes':>6} {'pitch':>7} {'+length':>8} {'grace':>7}")
    for piece in sorted(path for path in folder.iterdir() if path.is_dir()):
        truth_file, read_file = piece / f"{piece.name}.ly", piece / f"{piece.name}.read.ly"
        if not truth_file.is_file():
            continue
        truth = parse(truth_file.read_text(encoding="utf-8", errors="replace")).score
        text = read_file.read_text(encoding="utf-8") if read_file.is_file() else ""
        read = parse(text).score
        pitched, count = matched(notes(truth, False), notes(read, False))
        full, _count = matched(notes(truth, True), notes(read, True))
        graced, graces = matched(notes(truth, False, True), notes(read, False, True))
        totals = [totals[0] + pitched, totals[1] + full, totals[2] + count]
        staves = f"{len(truth.staves)}/{len(read.staves)}"
        shares = f"{pitched / max(count, 1):>7.1%} {full / max(count, 1):>8.1%}"
        print(f"{piece.name:32} {staves:>7} {count:>6} {shares} {graced:>3}/{graces:<3}")
    if totals[2]:
        print(f"all: pitch {totals[0] / totals[2]:.1%}, with length {totals[1] / totals[2]:.1%}")
    return 0 if totals[2] else 1


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1])))
