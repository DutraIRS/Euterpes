"""The numbers each release publishes: every column of the benchmark by every kind of mark.

    python tools/accuracy/release_record.py 1.4.2 RUN    # publish the record of a release
    python tools/accuracy/release_record.py --page       # write ACCURACY.md again from the records

A release is read whole, train and test, with the program of its commit (``benchmark.py train
--at COMMIT --out RUN``, then ``test``). The run is then published here:
``tools/accuracy/releases/VERSION.json`` holds, for each of the ten columns, how many of each
mark the pages print, how many were read right and how many were read that are not there, and
how the pieces came out. ``ACCURACY.md`` at the root of the repository shows the last release in
full, what changed since the one before, and a line for each release.

No number falls from one release to the next without a word. Publishing compares the new record
with the one before, cell by cell, on the columns whose pieces are the same, and refuses when a
share is lower, when more of what was read is not on the page, or when fewer pieces were
scored. A loss on the train set is looked into and mended. A loss on the test set is never
looked into on the test pieces: its cause is sought on the train set, or on fresh pieces. Only
the owner of the project lets a release go out with a loss (``--accept "why"``), and the record
then says so for everyone to read.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import sys
from fractions import Fraction
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tools.accuracy import accuracy_table, benchmark, omr_accuracy

RELEASES = Path(__file__).with_name("releases")
PAGE = accuracy_table.REPO / "ACCURACY.md"
BEFORE = "1.4.1"
"""The last release without a record: it and those before it are not measured again."""
HEAD = """# Accuracy of the import of printed music, release by release

This page is written by `tools/accuracy/release_record.py` from the records in
`tools/accuracy/releases/`. Do not edit it by hand.

Each release reads the whole benchmark with its own program and publishes what it got, so that
no release reads worse than the one before without everyone seeing it. The benchmark is one
train set, which the work looks at, and one test set, which nobody looks at: no piece of it is
opened, listed or used to choose between two versions, for the reader or for the engraver, and
only its totals are told. Each set has scans of real printed pages, synthetic pieces composed
at random, and PDFs of the Mutopia Project. A synthetic piece and a PDF are read two ways: as a
scan (a picture of each page) and from the PDF's own signs.

A cell is the share in per cent of what the pages print that was read right, rounded down, so
100 means every one. `+3` after it: three more were read that are not on the page. `-`: the
column prints none. Cells under 95 are in bold. The number after a column's name is how many
pieces were scored, of how many where some could not be.
"""
NONE_YET = f"""
No release has published its numbers yet: the first record is that of the release after
{BEFORE}.
"""
Record = dict[str, Any]
Loss = tuple[str, str, str, str]
"""A column, a row, what it was and what it is."""


def pieces_id(set_name: str, kind: str) -> str:
    """A mark of which pieces a column is of, that names none of them."""
    names = "\n".join(omr_accuracy.listed(set_name, kind))
    return hashlib.sha1(names.encode("utf-8")).hexdigest()[:12]


def record_of(version: str, out: Path, program: str, today: str) -> Record:
    """The record of a release, from the folder of the run that read it.

    Raises:
        ValueError: If a column is not read whole: a release publishes every piece.
    """
    columns: dict[str, Any] = {}
    for set_name in accuracy_table.SETS:
        for kind, way in accuracy_table.COLUMNS:
            column = benchmark.gather(out, set_name, kind, way)
            if len(column.pieces) + len(column.failed) != column.listed or not column.pieces:
                raise ValueError(f"{column.name} is not read whole in {out}")
            counts = benchmark.total(benchmark.counts(piece) for piece in column.pieces.values())
            columns[column.name] = {
                "pieces": len(column.pieces),
                "of": column.listed,
                "pieces_id": pieces_id(set_name, kind),
                "counts": {row: list(cell) for row, cell in sorted(counts.items())},
                "more": column.more(),
                "measured": f"{datetime.datetime.fromtimestamp(column.newest):%Y-%m-%d %H:%M}",
            }
    return {"version": version, "program": program, "published": today, "columns": columns}


def _share(cell: list[int] | None) -> Fraction | None:
    return Fraction(cell[0], cell[1]) if cell and cell[1] else None


def _text(cell: list[int] | None) -> str:
    return f"{accuracy_table.cell((cell[0], cell[1]))} ({cell[0]} of {cell[1]})" if cell else "-"


def losses(before: Record, now: Record) -> list[Loss]:
    """Every cell that is lower than in the record before, on the columns of the same pieces.

    Lower is: a smaller share of what is printed read right; a smaller share of what was read
    being on the page (more invented); fewer pieces scored.
    """
    lost: list[Loss] = []
    for name, column in now["columns"].items():
        old = before["columns"].get(name)
        if old is None or old["pieces_id"] != column["pieces_id"]:
            continue
        if column["pieces"] < old["pieces"]:
            lost.append((name, "Pieces scored", str(old["pieces"]), str(column["pieces"])))
        for row, cell in old["counts"].items():
            was, is_now = _share(cell), _share(column["counts"].get(row))
            if was is not None and (is_now is None or is_now < was):
                label = _label(row)
                lost.append((name, label, _text(cell), _text(column["counts"].get(row))))
    return lost


def _label(row: str) -> str:
    """A row's name in the table; of what was read, the share that is on the page."""
    mark = row.removesuffix(accuracy_table.READ)
    label = accuracy_table.LABELS.get(mark, mark)
    return f"{label}, of what was read" if row.endswith(accuracy_table.READ) else label


def changed_pieces(before: Record, now: Record) -> list[str]:
    """The columns that cannot be compared: their pieces are not those of the record before."""
    return [
        name
        for name, column in now["columns"].items()
        if name not in before["columns"]
        or before["columns"][name]["pieces_id"] != column["pieces_id"]
    ]


def _order(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in version.split(".") if part.isdecimal())


def load_all(folder: Path = RELEASES) -> list[Record]:
    """Every published record, the oldest release first."""
    files = folder.glob("*.json") if folder.is_dir() else []
    records = [json.loads(file.read_text(encoding="utf-8")) for file in files]
    return sorted(records, key=lambda record: _order(record["version"]))


def _table(record: Record) -> dict[str, dict[str, str]]:
    """A record as the table the working numbers are printed in."""
    table = {}
    for name, column in record["columns"].items():
        pieces, of = column["pieces"], column["of"]
        head = f"{name} ({pieces})" if pieces == of else f"{name} ({pieces} of {of})"
        counts = {row: (cell[0], cell[1]) for row, cell in column["counts"].items()}
        table[head] = {
            **accuracy_table.column(counts),
            **column["more"],
            accuracy_table.MEASURED: column["measured"],
            accuracy_table.COMMIT: record["program"],
        }
    return table


def _since(before: Record, now: Record) -> list[str]:
    """What changed from one record to the next, in lines."""
    lines = [f"### Since {before['version']}", ""]
    higher = same = 0
    for name, column in now["columns"].items():
        old = before["columns"].get(name)
        if old is None or old["pieces_id"] != column["pieces_id"]:
            continue
        for row, cell in column["counts"].items():
            was, is_now = _share(old["counts"].get(row)), _share(cell)
            if was is not None and is_now is not None:
                higher += is_now > was
                same += is_now == was
    lost = losses(before, now)
    lines.append(f"Higher: {higher} cells. The same: {same}. Lower: {len(lost)}.")
    for name, row, was_text, now_text in lost:
        lines.append(f"- Lower: {name}, {row}: {was_text} before, {now_text} now.")
    for each in now.get("accepted", []):
        lines.append(f"- The owner let it go out with that loss: {each}")
    for name in changed_pieces(before, now):
        lines.append(f"- Not compared, its pieces changed: {name}.")
    return [*lines, ""]


def _history(records: list[Record]) -> list[str]:
    """One line a release: the notes read in their place, column by column."""
    names = accuracy_table.ORDER
    lines = ["## Every release: notes read in their place", ""]
    lines += ["| Release | " + " | ".join(names) + " |", "|---" * (len(names) + 1) + "|"]
    for record in reversed(records):
        cells = []
        for name in names:
            column = record["columns"].get(name)
            cell = column["counts"].get("placed") if column else None
            cells.append(accuracy_table.cell((cell[0], cell[1])) if cell else "-")
        lines.append(f"| {record['version']} | " + " | ".join(cells) + " |")
    return [*lines, ""]


def page(records: list[Record]) -> str:
    """The published page: the last release in full, what changed, and every release in a line."""
    if not records:
        return HEAD + NONE_YET
    last = records[-1]
    lines = [
        f"## {last['version']}",
        "",
        f"Read with the program of commit `{last['program']}`, published {last['published']}.",
        "",
        accuracy_table.markdown(_table(last)),
        "",
    ]
    if len(records) > 1:
        lines += _since(records[-2], last)
    return HEAD + "\n" + "\n".join([*lines, *_history(records)])


def publish(
    version: str,
    out: Path,
    accept: str | None = None,
    folder: Path = RELEASES,
    page_file: Path = PAGE,
    today: str | None = None,
) -> int:
    """Write the record of a release and the page, unless a number fell without a word."""
    program = (out / benchmark.PROGRAM).read_text(encoding="utf-8").strip()
    now = record_of(version, out, program, today or f"{datetime.date.today():%Y-%m-%d}")
    earlier = [record for record in load_all(folder) if _order(record["version"]) < _order(version)]
    lost = losses(earlier[-1], now) if earlier else []
    for name, row, was_text, now_text in lost:
        print(f"lower than in {earlier[-1]['version']}: {name}, {row}: {was_text} -> {now_text}")
    if lost and not accept:
        print(f"{len(lost)} cells fell: the record of {version} is not published", file=sys.stderr)
        return 1
    if lost:
        now["accepted"] = [f"{len(lost)} cells lower: {accept}"]
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{version}.json").write_text(
        json.dumps(now, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
    )
    write_page(folder, page_file)
    print(f"published: {folder / f'{version}.json'} and {page_file}")
    return 0


def write_page(folder: Path = RELEASES, page_file: Path = PAGE) -> None:
    """Write the page again from the records."""
    page_file.write_text(page(load_all(folder)), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    cli = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    cli.add_argument("version", nargs="?", help="the release, such as 1.4.2")
    cli.add_argument("run", nargs="?", type=Path, help="the folder of the run that read it")
    cli.add_argument("--accept", metavar="WHY", help="the owner lets it go out with a loss")
    cli.add_argument("--page", action="store_true", help="only write ACCURACY.md again")
    args = cli.parse_args()
    if args.page:
        write_page()
        sys.exit(0)
    if not (args.version and args.run):
        cli.error("give the release and the folder of its run, or --page")
    try:
        sys.exit(publish(args.version, args.run, args.accept))
    except (OSError, ValueError) as error:
        sys.exit(f"release record: {error}")
