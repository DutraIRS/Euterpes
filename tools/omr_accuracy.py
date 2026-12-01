"""How many notes PDF import reads correctly, against scores whose LilyPond source is known.

Give a folder with one sub-folder for each piece, holding ``NAME.ly`` (the truth) and
``NAME.read.ly``, what ``euterpes-cli convert NAME-a4.pdf -o NAME.read.ly`` made of the PDF.
The pieces are not part of the repository.

A note is correct when the reading has the same pitch with the same written length, in the same
order among the notes of the piece. Grace notes are counted apart.
"""

from __future__ import annotations

import sys
from difflib import SequenceMatcher
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from euterpes.core.lilypond import parse
from euterpes.core.model import Score


def notes(score: Score, with_length: bool, grace: bool = False) -> list[list[tuple]]:
    """The notes of each staff in the order they are written; chords from the lowest."""
    found = []
    for staff in score.staves:
        listed = sorted(
            (event.onset, note.pitch.midi, event.duration.log2 if with_length else 0)
            for voice in staff.voices
            for event in voice.events
            if event.grace is grace
            for note in event.notes
        )
        found.append([(pitch, length) for _onset, pitch, length in listed])
    return found


def matched(truth: list[list[tuple]], read: list[list[tuple]]) -> tuple[int, int]:
    """How many of the true notes are found, in order, and how many there are.

    Staves are compared all together, top to bottom, so a part split or joined by the reading
    costs only the notes it moves.
    """
    expected = [note for staff in truth for note in staff]
    got = [note for staff in read for note in staff]
    blocks = SequenceMatcher(a=expected, b=got, autojunk=False).get_matching_blocks()
    return sum(block.size for block in blocks), len(expected)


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
        graced, graces = matched(notes(truth, True, True), notes(read, True, True))
        totals = [totals[0] + pitched, totals[1] + full, totals[2] + count]
        staves = f"{len(truth.staves)}/{len(read.staves)}"
        shares = f"{pitched / max(count, 1):>7.1%} {full / max(count, 1):>8.1%}"
        print(f"{piece.name:32} {staves:>7} {count:>6} {shares} {graced:>3}/{graces:<3}")
    if totals[2]:
        print(f"all: pitch {totals[0] / totals[2]:.1%}, with length {totals[1] / totals[2]:.1%}")
    return 0 if totals[2] else 1


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1])))
