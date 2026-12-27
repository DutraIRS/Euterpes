"""The accuracy table kept ready: every mark by every column, in ``ACCURACY-TABLE.csv``.

    python tools/accuracy/accuracy_table.py    # print it as Markdown, cells under 95 in bold

The benchmark is one train set and one test set, each of three kinds of piece: scans of real
prints, synthetic pieces and PDFs from Mutopia (``benchmark.json``). A synthetic piece and a PDF
are read two ways, as a scan and from the PDF's own signs, so a set has five columns and the
table ten. ``benchmark.py`` puts a column there when it has read it (:func:`record`), so that
the table always holds the latest numbers.

A cell is the share in per cent of what the page prints that is read right, rounded down, so
100 means every one; ``+3`` after it: three more were read that are not on the page; ``-``: the
column prints none. Under the marks come the pieces: how many are right to the note, how many
lose over a tenth of their notes, how many the reader failed on, how many answer files Euterpes
could not understand, and how many pages were read without one of their parts. The last rows
say when a column was measured, and with which program.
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
"""After a mark's name: its count over what was read, so that an invented mark shows."""
SETS = ("train", "test")
COLUMNS = (
    ("scans", "scan"),
    ("synthetic", "scan"),
    ("pdf", "scan"),
    ("synthetic", "signs"),
    ("pdf", "signs"),
)
"""The columns of a set, in the table's order: a kind of piece and the way it is read."""
KINDS = {"scans": "scans", "synthetic": "synthetic", "pdf": "PDF"}
WAYS = {"scan": "as scans", "signs": "own signs"}
RIGHT, BROKEN = "Pieces right to the note", "Pieces losing over a tenth"
FAILED, UNTOLD = "Pieces the reader failed on", "Answer files not understood"
PARTLY = "Pages read only in part"
PIECE_ROWS = (RIGHT, BROKEN, FAILED, UNTOLD, PARTLY)
MEASURED, COMMIT = "Measured", "Commit"
LOW = 95.0
Counts = dict[str, tuple[int, int]]


def name_of(set_name: str, kind: str, way: str) -> str:
    """A column's name, such as ``Train PDF, as scans``; a scan is read one way only."""
    words = KINDS[kind] if kind == "scans" else f"{KINDS[kind]}, {WAYS[way]}"
    return f"{set_name.capitalize()} {words}"


ORDER = [name_of(set_name, kind, way) for set_name in SETS for kind, way in COLUMNS]
"""The order of the columns; any other comes after them."""


def cell(found: tuple[int, int] | None, read: tuple[int, int] | None = None) -> str:
    """One cell: the share found, and how many were read that are not there."""
    if not found or not found[1]:
        return "-"
    share = 1000 * found[0] // found[1]
    text = "100" if found[0] == found[1] else f"{share // 10}.{share % 10}"
    invented = read[1] - read[0] if read else 0
    return f"{text} +{invented}" if invented else text


def column(counts: Counts) -> dict[str, str]:
    """A column's cells by the names of their rows."""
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


def _plain(name: str) -> str:
    return name.partition(" (")[0]


def _place(name: str) -> int:
    plain = _plain(name)
    return ORDER.index(plain) if plain in ORDER else len(ORDER)


def record(
    name: str,
    pieces: int,
    counts: Counts,
    file: Path = TABLE,
    *,
    of: int | None = None,
    more: dict[str, str] | None = None,
    when: str | None = None,
    commit: str | None = None,
) -> None:
    """Put the numbers of a column, such as ``Train PDF, as scans``, in place of its old ones.

    Args:
        name: The column (:func:`name_of`).
        pieces: How many pieces were scored.
        counts: Found and written by mark, summed over the pieces.
        file: The table.
        of: How many pieces the column has, where not all were scored: the head says both.
        more: The rows about the pieces (``PIECE_ROWS``), each with its cell.
        when: When it was measured, if not now.
        commit: The program it was measured with, if not the last commit.
    """
    table = {old: cells for old, cells in load(file).items() if _plain(old) != name}
    head = f"{name} ({pieces})" if of in (None, pieces) else f"{name} ({pieces} of {of})"
    table[head] = {
        **column(counts),
        **(more or {}),
        MEASURED: when or f"{datetime.datetime.now():%Y-%m-%d %H:%M}",
        COMMIT: commit or last_commit(),
    }
    names = sorted(table, key=_place)
    beside = file.with_suffix(f".{os.getpid()}.tmp")
    with beside.open("w", encoding="utf-8", newline="") as opened:
        writer = csv.writer(opened)
        writer.writerow(["", *names])
        for row in [*LABELS.values(), *PIECE_ROWS, MEASURED, COMMIT]:
            writer.writerow([row, *(table[each].get(row, "-") for each in names)])
    beside.replace(file)


def last_commit() -> str:
    """The short name of the repository's last commit, ``?`` where git does not say."""
    said = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"], cwd=REPO, capture_output=True, text=True
    )
    return said.stdout.strip() or "?"


def markdown(table: dict[str, dict[str, str]]) -> str:
    """The table as Markdown, a block a set, the cells under 95 in bold, with a count of them."""
    blocks = [
        [name for name in table if name.startswith(f"{set_name.capitalize()} ")]
        for set_name in SETS
    ]
    blocks.append([name for name in table if not any(name in block for block in blocks)])
    lines: list[str] = []
    for names in blocks:
        if names:
            lines += [*_block(table, names), ""]
    cells = [table[name].get(row, "-") for name in table for row in LABELS.values()]
    return "\n".join([*lines, _summary(text for text in cells if text != "-")])


def _block(table: dict[str, dict[str, str]], names: list[str]) -> list[str]:
    """The lines of the columns ``names``: the marks, the pieces, when and with what."""
    lines = ["| | " + " | ".join(names) + " |", "|---" * (len(names) + 1) + "|"]
    for row in [*LABELS.values(), *PIECE_ROWS, MEASURED, COMMIT]:
        cells = (table[name].get(row, "-") for name in names)
        shown = (_bold(text) for text in cells) if row in LABELS.values() else cells
        lines.append(f"| {row} | " + " | ".join(shown) + " |")
    return lines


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
