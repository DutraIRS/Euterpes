"""The accuracy table: each corpus by notes and marks, each cell ``before -> now``.

Work goes on in the newest rows, Mutopia ``train4`` and ``synthetic3`` (music composed at
random by ``make_synthetic.py``). What a new PDF gets is their first run, before any work on
them. The other rows, on which the reader was mended before, only guard against loss. The
Kallimacheia scans follow. Columns are the notes (pitch, pitch and length, in place, precision)
and every kind of mark. A cell is the share of what the truth writes that the read finds; ``-``
where the truth writes nothing. The last line counts the cells at 100 %.

    python tools/accuracy/benchmark_table.py --now                  # the current tree
    python tools/accuracy/benchmark_table.py --now --baseline SHA   # and the tree at SHA
    python tools/accuracy/benchmark_table.py --now --json OUT       # save the numbers
    python tools/accuracy/benchmark_table.py --load OUT             # print saved numbers
    python tools/accuracy/accuracy_table.py                         # the latest of every set

A measured set takes its column's place in ``ACCURACY-TABLE.csv``, which the last command prints.

Each piece is read in a process of its own (a piece the reader cannot read aborts only
itself), several at once (``--workers``). Before and after are compared only on the pieces
both can read. The baseline tree is ``git archive SHA euterpes tools`` in a temporary folder,
with the current ``tools`` copied over it so the split files exist; it is deleted afterwards.

Scans take about a minute a page, so the Kallimacheia row is read from a file
(``--kallimacheia FILE``) that the Kallimacheia benchmark writes::

    {"before": {"pitch": [found, written], "articulation": [found, written], ...},
     "now":    {"pitch": [found, written], ...}}

Columns are those of ``COLUMNS`` (``precision`` is [pitch-and-length found, found + invented]);
a column left out is shown as ``-``, ``before`` may be left out, and with no file the row is
``n/a``. The held-out splits ``test`` and ``test2`` are measured only with ``--held-out``,
once.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.accuracy import accuracy_table

REPO = Path(__file__).resolve().parents[2]
TOOLS = Path(__file__).resolve().parent
MUTOPIA = Path("scratch/mutopia/p")
SYNTHETIC = Path("scratch/synthetic")
SYNTHETIC2 = Path("scratch/synthetic2")
SYNTHETIC3 = Path("scratch/synthetic3")
UNREADABLE = {"syn-dense-guitar", "syn-fingerings-left-right", "syn-page-break"}
NOTES = ["pitch", "length", "placed", "precision"]
MARKS = [
    "articulation", "dynamic", "hairpin", "words", "pedal", "fingering", "slur", "tie",
    "lyric", "barline", "ending", "tuplet", "ottava", "beam", "clef", "key", "time",
    "rest", "grace", "metronome",
]  # fmt: skip
COLUMNS = NOTES + MARKS
READ = " read"
"""After a mark's name: its count over what was read, so that an invented mark lowers it."""
UNTOLD = "beams untold: "
"""Before the reason a piece's beams are not counted: the entry holds how many there are."""
HEADS = {"length": "pitch+length", "placed": "in place"}
SCANS = "Kallimacheia"
HELD_OUT = ["test", "test2"]
Counts = dict[str, tuple[int, int]]
Pieces = dict[str, Counts]  # piece name -> column -> (found, written)


def counts(piece: dict[str, Any]) -> Counts:
    """One piece's found and written counts per column, from ``omr_accuracy --json``."""
    notes, length = piece["notes"], piece["length"]
    found: Counts = {
        "pitch": (piece["pitch"], notes),
        "length": (length, notes),
        "placed": (piece["placed"], notes),
        "precision": (length, length + piece["extra"]),
    }
    for kind, (hit, written, extra) in piece["marks"].items():
        if kind in MARKS:
            found[kind] = (hit, written)
            found[kind + READ] = (hit, hit + extra)
    for reason, beams in piece.get("beams_untold", {}).items():
        found[UNTOLD + reason] = (0, beams)
    return found


def total(pieces: Pieces, names: set[str] | None = None) -> Counts:
    """The counts of the pieces (all of them, or ``names``) summed per column."""
    summed: dict[str, list[int]] = {}
    for name, found in pieces.items():
        if names is not None and name not in names:
            continue
        for column, (hit, written) in found.items():
            cell = summed.setdefault(column, [0, 0])
            cell[0] += hit
            cell[1] += written
    return {column: (hit, written) for column, (hit, written) in summed.items()}


def percent(cell: tuple[int, int] | None) -> str:
    """A cell's share as ``12.3``, or ``-`` where nothing is written."""
    return f"{100 * cell[0] / cell[1]:.1f}" if cell and cell[1] else "-"


def is_full(cell: tuple[int, int] | None, read: tuple[int, int] | None = None) -> bool:
    """Whether everything that is written is found, and nothing that was ``read`` is invented."""
    return bool(cell and cell[1] and cell[0] == cell[1]) and (read is None or read[0] == read[1])


def cell_text(before: tuple[int, int] | None, now: tuple[int, int] | None) -> str:
    """``before -> now``, or ``now`` alone when there is no before."""
    shown = percent(now)
    return shown if before is None else f"{percent(before)} -> {shown}"


def row_cells(before: Counts | None, now: Counts | None, columns: list[str]) -> list[str]:
    """The texts of one row, a corpus, over ``columns``; ``n/a`` where there is no now."""
    if now is None:
        return ["n/a"] * len(columns)
    return [
        cell_text(before.get(column, (0, 0)) if before is not None else None, now.get(column))
        for column in columns
    ]


Row = tuple[str, int, Counts | None, Counts | None]
"""A corpus, its pieces, and its counts before and now."""


def markdown(rows: list[Row]) -> str:
    """What is found of what is written, what is right of the marks read, and the 100 % count.

    One line a corpus ``(name, pieces, before, now)`` in each table. A cell is at 100 % only
    when everything written is found and nothing is invented.
    """
    lines = grid(rows, COLUMNS)
    lines += ["", "Of the marks read, those that are written (the rest are invented):", ""]
    lines += grid(rows, [kind + READ for kind in MARKS])
    counted = [now for *_, now in rows if now is not None]
    cells = [(now.get(c), now.get(c + READ)) for now in counted for c in COLUMNS]
    full = sum(is_full(cell, read) for cell, read in cells)
    possible = sum(bool(cell and cell[1]) for cell, _ in cells)
    lines += ["", f"Cells at 100 %, with nothing invented: {full} of {possible}"]
    return "\n".join(lines)


def grid(rows: list[Row], columns: list[str]) -> list[str]:
    """One table over ``columns``, as lines of Markdown."""
    names = [HEADS.get(column, column.removesuffix(READ)) for column in columns]
    heads = ["corpus", "pieces", *names]
    lines = ["| " + " | ".join(heads) + " |", "|" + "---|" * len(heads)]
    for name, pieces, before, now in rows:
        cells = [name, str(pieces), *row_cells(before, now, columns)]
        lines.append("| " + " | ".join(cells) + " |")
    return lines


CEILINGS = (
    "`line` (where a line of the page begins) is not a column of the table: the tool counts "
    "it and the table leaves it out.",
    "Mazurka-Op6-No1: 49 notes of `*1/2` lengths are a known ceiling until a rule exists.",
)
"""What the table cannot reach, each with its reason, printed under it."""


def beams_left_out(now: dict[str, Pieces]) -> list[str]:
    """The pieces whose beams are not counted, each with the reason and how many they are."""
    out = [
        f"  {corpus}/{piece}: {beams} beams, {column.removeprefix(UNTOLD)}"
        for corpus, pieces in now.items()
        for piece, found in pieces.items()
        for column, (_, beams) in found.items()
        if column.startswith(UNTOLD)
    ]
    return ["", f"pieces whose beams are left out, as their rule is not known: {len(out)}", *out]


def under_the_table(
    routes: dict[str, dict[str, Route]] | None, now: dict[str, Pieces] | None = None
) -> str:
    """The lines under the table: born-digital pieces read as pictures, and the ceilings.

    A PDF made by LilyPond holds its music as signs; one read as a picture is a fault of the
    reader (target 0), listed with its reason. ``routes`` is None for numbers saved before
    the tool recorded them.
    """
    lines = [""]
    if routes is None:
        lines.append("born-digital pieces read as pictures: not recorded in these numbers")
    else:
        pictures = [
            f"  {corpus}/{piece}: {reason}"
            for corpus, pieces in routes.items()
            for piece, (route, reason) in pieces.items()
            if route == "picture"
        ]
        lines += [f"born-digital pieces read as pictures: {len(pictures)}", *pictures]
    lines += beams_left_out(now or {})
    lines += ["", "Ceilings:", *(f"  {text}" for text in CEILINGS)]
    return "\n".join(lines)


def corpora(held_out: bool) -> dict[str, tuple[Path, str, list[str]]]:
    """Each measured corpus: folder, ``--split`` and pieces (never test unless asked)."""
    split = json.loads((TOOLS / "omr_mutopia_split.json").read_text(encoding="utf-8"))
    syn = json.loads((TOOLS / "omr_synthetic_split.json").read_text(encoding="utf-8"))
    chosen = {
        "train4": (MUTOPIA, "train4", list(split["train4"])),
        "synthetic3": (SYNTHETIC3, "synthetic3", list(syn["synthetic3"])),
        "train3": (MUTOPIA, "train3", list(split["train3"])),
        "synthetic2": (SYNTHETIC2, "synthetic2", list(syn["synthetic2"])),
        "train": (MUTOPIA, "train", list(split["train"])),
        "train2": (MUTOPIA, "train2", list(split["train2"])),
        "synthetic": (
            SYNTHETIC,
            "synthetic",
            [name for name in syn["synthetic"] if name not in UNREADABLE],
        ),
    }
    if held_out:
        print("WARNING: the held-out splits count once; do not tune on them.", file=sys.stderr)
        for name in HELD_OUT:
            chosen[name] = (MUTOPIA, name, list(split[name]))
    return chosen


def command(tree: Path, folder: Path, split: str, piece: str, out: Path) -> tuple[list[str], Any]:
    """The command and environment that read one piece with the code of ``tree``.

    The script puts its own repo root on ``sys.path``, so it must be the tree's own copy.
    """
    script = tree / "tools" / "accuracy" / "omr_accuracy.py"
    args = [sys.executable, str(script), str(REPO / folder), "--split", split]
    args += ["--piece", piece, "--json", str(out)]
    env = dict(os.environ, PYTHONPATH=str(tree), PYTHONIOENCODING="utf-8")
    env["QT_QPA_PLATFORM"] = "offscreen"
    return args, env


Route = tuple[str, str]
"""How a piece's PDF was read, ``signs`` or ``picture``, and why it was a picture."""


def read_piece(job: tuple[Path, Path, str, str]) -> tuple[str, Counts | None, Route | None]:
    """Read one piece with a tree's code; ``None`` when it cannot be read, which stderr says why.

    The route is how the PDF was read, when the tree's tool says (an older tree does not).
    """
    tree, folder, split, piece = job
    with tempfile.TemporaryDirectory(prefix="acc-") as scratch:
        out = Path(scratch) / "r.json"
        args, env = command(tree, folder, split, piece, out)
        said = b""
        try:
            said = subprocess.run(
                args, cwd=tree, env=env, capture_output=True, timeout=900, check=False
            ).stderr
            data = json.loads(out.read_text(encoding="utf-8"))["pieces"][0]
        except (OSError, ValueError, KeyError, IndexError, subprocess.TimeoutExpired) as error:
            last = said.decode("utf-8", "replace").strip().splitlines()[-1:] or [repr(error)]
            print(f"{split}/{piece} not read: {last[0]}", file=sys.stderr, flush=True)
            return piece, None, None
    route = (data["route"], data.get("route_reason", "")) if data.get("route") else None
    return (piece, counts(data), route) if data["notes"] else (piece, None, route)


Chosen = dict[str, tuple[Path, str, list[str]]]


def measure(
    tree: Path,
    chosen: Chosen,
    workers: int,
    label: str = "",
    routes: dict[str, dict[str, Route]] | None = None,
) -> dict[str, Pieces]:
    """Every corpus of ``chosen`` read with the code of ``tree``: corpus -> piece -> counts.

    A line on stderr says how far the reading is each time a piece is done. With ``routes``
    given, it is filled with corpus -> piece -> how the PDF was read.
    """
    jobs = [
        (tree, folder, split, piece) for folder, split, names in chosen.values() for piece in names
    ]
    lock = threading.Lock()
    finished = [0]
    started = time.monotonic()

    def read_and_say(job: tuple[Path, Path, str, str]) -> tuple[str, Counts | None, Route | None]:
        found = read_piece(job)
        with lock:
            finished[0] += 1
            minutes = (time.monotonic() - started) / 60
            print(
                f"[{label}] {finished[0]}/{len(jobs)} {job[2]}/{job[3]}"
                f"{'' if found[1] else ' (not read)'}  {minutes:.1f} min",
                file=sys.stderr,
                flush=True,
            )
        return found

    with ThreadPoolExecutor(max_workers=workers) as pool:
        done = list(pool.map(read_and_say, jobs))
    result: dict[str, Pieces] = {name: {} for name in chosen}
    for (_tree, _folder, split, _piece), (piece, found, route) in zip(jobs, done, strict=True):
        name = next(key for key, value in chosen.items() if value[1] == split)
        if found is not None:
            result[name][piece] = found
        if routes is not None and route is not None:
            routes.setdefault(name, {})[piece] = route
    return result


def baseline_tree(sha: str, target: Path) -> None:
    """Build the tree at ``sha`` in ``target``, the current ``tools`` copied over its own."""
    git = subprocess.Popen(
        ["git", "archive", sha, "euterpes", "tools"], cwd=REPO, stdout=subprocess.PIPE
    )
    with tarfile.open(fileobj=git.stdout, mode="r|") as archive:
        archive.extractall(target)
    if git.wait() != 0:
        raise ValueError(f"git archive {sha} failed")
    ignore = shutil.ignore_patterns("__pycache__")
    shutil.copytree(REPO / "tools", target / "tools", ignore=ignore, dirs_exist_ok=True)
    link_engines(target)


def link_engines(target: Path) -> None:
    """Give the baseline tree the engines folder of the repository (a junction, else a copy)."""
    engines = REPO / "engines"
    if not engines.is_dir():
        return
    junction = ["cmd", "/c", "mklink", "/J", str(target / "engines"), str(engines)]
    made = os.name == "nt" and subprocess.run(junction, capture_output=True, check=False)
    if not made or made.returncode != 0:
        shutil.copytree(engines, target / "engines")


def remove_tree(target: Path) -> None:
    """Delete the temporary tree, unlinking the engines junction before it."""
    engines = target / "engines"
    if engines.is_junction():
        os.rmdir(engines)
    shutil.rmtree(target, ignore_errors=True)


def read_scans(file: Path | None) -> tuple[Counts | None, Counts | None]:
    """The before and now counts of the Kallimacheia scans, ``None`` where the file lacks them."""
    if file is None or not file.is_file():
        return None, None
    data = json.loads(file.read_text(encoding="utf-8"))

    def side(key: str) -> Counts | None:
        part = data.get(key)
        if not isinstance(part, dict):
            return None
        return {column: (int(v[0]), int(v[1])) for column, v in part.items() if column in COLUMNS}

    return side("before"), side("now")


def rows_of(
    now: dict[str, Pieces], before: dict[str, Pieces] | None, scans: Path | None
) -> list[tuple[str, int, Counts | None, Counts | None]]:
    """The table's rows; before and now are summed over the pieces both can read."""
    rows: list[tuple[str, int, Counts | None, Counts | None]] = []
    for name, pieces in now.items():
        names = set(pieces) & set(before[name]) if before is not None else set(pieces)
        rows.append(
            (name, len(names), total(before[name], names) if before else None, total(pieces, names))
        )
    scan_before, scan_now = read_scans(scans)
    rows.append((SCANS, 0, scan_before, scan_now))
    return rows


def run(args: argparse.Namespace) -> int:
    """Measure or load the numbers, print the table, save them with ``--json``."""
    scans = args.kallimacheia
    if args.load:
        saved = json.loads(args.load.read_text(encoding="utf-8"))
        now, before = saved["now"], saved.get("baseline")
        routes: dict[str, dict[str, Route]] | None = saved.get("routes")
    else:
        routes = {}
        chosen = {k: v for k, v in corpora(args.held_out).items() if k in args.only}
        before = None
        now = measure(REPO, chosen, args.workers, "now", routes)
        if args.json:  # kept at once, so a long baseline run does not hold it back
            kept = {"now": now, "baseline": None, "routes": routes}
            args.json.write_text(json.dumps(kept), encoding="utf-8")
        for name, pieces in now.items():  # each set was read whole: ACCURACY-TABLE.csv has it
            accuracy_table.record(f"PDF {name}", len(pieces), total(pieces))
        if args.baseline:
            target = Path(tempfile.mkdtemp(prefix="acc-base-"))
            try:
                baseline_tree(args.baseline, target)
                before = measure(target, chosen, args.workers, "before")
            finally:
                remove_tree(target)
    if args.json:
        kept = {"now": now, "baseline": before, "routes": routes}
        args.json.write_text(json.dumps(kept), encoding="utf-8")
    print(markdown(rows_of(now, before, scans)))
    print(under_the_table(routes, now))
    return 0


def parser() -> argparse.ArgumentParser:
    """The command line."""
    cli = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    cli.add_argument("--now", action="store_true", help="measure the current tree")
    cli.add_argument("--baseline", metavar="SHA", help="also measure the tree at this commit")
    cli.add_argument("--json", type=Path, metavar="OUT", help="save the numbers")
    cli.add_argument(
        "--load", type=Path, metavar="FILE", help="print saved numbers, measure nothing"
    )
    cli.add_argument("--kallimacheia", type=Path, metavar="FILE", help="the scans' numbers")
    cli.add_argument(
        "--only",
        nargs="+",
        default=[
            *("train4", "synthetic3", "train3", "synthetic2"),
            *("train", "train2", "synthetic", "test", "test2"),
        ],
        help="the corpora to measure (default: all)",
    )
    cli.add_argument("--workers", type=int, default=max(1, min(4, (os.cpu_count() or 2) // 2)))
    cli.add_argument("--held-out", action="store_true", help="also test and test2, once only")
    return cli


if __name__ == "__main__":
    options = parser().parse_args()
    if not (options.now or options.load):
        parser().error("give --now or --load")
    sys.exit(run(options))
