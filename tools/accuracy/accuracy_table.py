"""The accuracy table kept ready: every mark by every set of pieces, in ``ACCURACY-TABLE.csv``.

    python tools/accuracy/accuracy_table.py    # print it as Markdown, cells under 95 in bold

A run that measures a whole set puts its own column there (:func:`record`), so that the table
always holds the latest numbers. A cell is the share in per cent of what the page prints that
is read right, rounded down, so 100 means every one; ``+3`` after it: three more were read that
are not on the page; ``-``: the set prints none. The last rows say when a column was measured,
and at which commit.
"""

from __future__ import annotations

import csv
import datetime
import os
import subprocess
import sys
from collections.abc import Iterable
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
TABLE = REPO / "ACCURACY-TABLE.csv"
LABELS = {
    "pitch": "Pitch",
    "length": "Length",
    "placed": "Place in the bar",
    "precision": "Precision",
    "rest": "Rests",
    "beam": "Beams",
    "tuplet": "Tuplets",
    "tie": "Ties",
    "slur": "Slurs",
    "articulation": "Articulations",
    "fingering": "Fingerings",
    "pedal": "Pedal",
    "dynamic": "Dynamics",
    "hairpin": "Hairpins",
    "words": "Words",
    "lyric": "Lyrics",
    "barline": "Bar lines",
    "ending": "Endings",
    "clef": "Clefs",
    "key": "Keys",
    "time": "Time signatures",
    "ottava": "Octave signs",
    "grace": "Grace notes",
    "metronome": "Metronome marks",
}
READ = " read"
"""After a mark's name: its count over what was read (as ``benchmark_table`` counts it)."""
SETS = [
    *("Scan real prints", "Scan real prints, sealed"),
    *("Scan synthetic4", "Scan train5", "Scan synthetic2", "Scan train3", "Scan synthetic3"),
    *("Scan train4", "PDF synthetic4", "PDF train5", "PDF train4", "PDF synthetic3"),
    *("PDF train3", "PDF synthetic2", "PDF train", "PDF train2", "PDF synthetic"),
]
"""The order of the columns; any other comes after them."""
MEASURED, COMMIT = "Measured", "Commit"
LOW = 95.0
Counts = dict[str, tuple[int, int]]


def cell(found: tuple[int, int] | None, read: tuple[int, int] | None = None) -> str:
    """One cell: the share found, and how many were read that are not there."""
    if not found or not found[1]:
        return "-"
    share = 1000 * found[0] // found[1]
    text = "100" if found[0] == found[1] else f"{share // 10}.{share % 10}"
    invented = read[1] - read[0] if read else 0
    return f"{text} +{invented}" if invented else text


def column(counts: Counts) -> dict[str, str]:
    """A set's cells by the names of their rows."""
    return {
        label: cell(counts.get(mark), counts.get(mark + READ)) for mark, label in LABELS.items()
    }


def load(file: Path = TABLE) -> dict[str, dict[str, str]]:
    """The table: a column's name -> a row's name -> its cell."""
    if not file.is_file():
        return {}
    with file.open(encoding="utf-8", newline="") as opened:
        rows = list(csv.reader(opened))
    return {
        name: {row[0]: row[at] for row in rows[1:]} for at, name in enumerate(rows[0]) if at > 0
    }


def _place(name: str) -> int:
    plain = name.partition(" (")[0]
    return SETS.index(plain) if plain in SETS else len(SETS)


def record(
    name: str,
    pieces: int,
    counts: Counts,
    file: Path = TABLE,
    *,
    when: str | None = None,
    commit: str | None = None,
) -> None:
    """Put the numbers of a whole set, such as ``PDF train4``, in the table in place of its old.

    Args:
        name: The route and the set.
        pieces: How many pieces were read.
        counts: Found and written by mark, summed over the pieces.
        file: The table.
        when: When it was measured, if not now.
        commit: The code it was measured with, if not the last commit.
    """
    table = {old: cells for old, cells in load(file).items() if old.partition(" (")[0] != name}
    table[f"{name} ({pieces})"] = {
        **column(counts),
        MEASURED: when or f"{datetime.datetime.now():%Y-%m-%d %H:%M}",
        COMMIT: commit or _last_commit(),
    }
    names = sorted(table, key=_place)
    beside = file.with_suffix(f".{os.getpid()}.tmp")
    with beside.open("w", encoding="utf-8", newline="") as opened:
        writer = csv.writer(opened)
        writer.writerow(["", *names])
        for row in [*LABELS.values(), MEASURED, COMMIT]:
            writer.writerow([row, *(table[each].get(row, "-") for each in names)])
    beside.replace(file)


def _last_commit() -> str:
    said = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"], cwd=REPO, capture_output=True, text=True
    )
    return said.stdout.strip() or "?"


def markdown(table: dict[str, dict[str, str]]) -> str:
    """The table as Markdown, the cells under 95 in bold, with a count of the cells."""
    names = list(table)
    lines = ["| | " + " | ".join(names) + " |", "|---" * (len(names) + 1) + "|"]
    for row in [*LABELS.values(), MEASURED, COMMIT]:
        cells = (table[name].get(row, "-") for name in names)
        shown = cells if row in (MEASURED, COMMIT) else (_bold(text) for text in cells)
        lines.append(f"| {row} | " + " | ".join(shown) + " |")
    cells = [table[name].get(row, "-") for name in names for row in LABELS.values()]
    return "\n".join([*lines, "", _summary(text for text in cells if text != "-")])


def _share(text: str) -> float:
    return float(text.partition(" ")[0])


def _bold(text: str) -> str:
    share, space, more = text.partition(" ")
    return f"**{share}**{space}{more}" if text != "-" and _share(text) < LOW else text


def _summary(cells: Iterable[str]) -> str:
    shares = [_share(text) for text in cells]
    full = sum(share == 100 for share in shares)
    return f"{len(shares)} cells: {full} at 100, {sum(share < LOW for share in shares)} under 95"


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    print(markdown(load()))
