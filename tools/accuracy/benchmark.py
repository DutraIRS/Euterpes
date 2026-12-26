"""The benchmark read whole: one train set and one test set, each of three kinds of piece.

    python tools/accuracy/benchmark.py train                         # the train set, all of it
    python tools/accuracy/benchmark.py train --kind pdf --way signs  # one column of it
    python tools/accuracy/benchmark.py test --at v1.4.1              # the closed set, of a release
    python tools/accuracy/benchmark.py train --record                # table a run as far as it is
    python tools/accuracy/benchmark.py --compare COLUMN-A COLUMN-B   # two columns, by the piece
    python tools/accuracy/accuracy_table.py                          # the table as it stands

The pieces are those of ``benchmark.json``, in ``scratch/benchmark/SET/KIND/NAME``
(:mod:`tools.accuracy.omr_accuracy`). A kind is ``scans`` (scans of real prints), ``synthetic``
(pieces made by ``make_synthetic.py``) or ``pdf`` (PDFs of the Mutopia Project). A synthetic
piece and a PDF are read two ways: ``scan``, as a picture of each page, which is what a scan of
that print would get, and ``signs``, from the PDF's own signs. That is five columns a set, the
ten of ``ACCURACY-TABLE.csv``.

Each piece is read in a process of its own, so that one the reader breaks down on, or never
ends, costs only itself. Its result is kept as soon as it is read, in the run's folder
(``--out``, by default ``scratch/benchmark/runs/PROGRAM``): ``SET/KIND-WAY/NAME.json`` is what
``omr_accuracy.py --json`` writes, ``NAME.failed.txt`` says why a piece could not be scored,
``NAME.txt`` is what the tool said, ``reads/`` holds the texts read. A run that was stopped
goes on where it was: a piece that has a result is not read again (``--again`` reads the failed
ones again). When the run ends, each column takes its place in the table.

Which program reads: the files of this repository as they are, the program of a commit
(``--at``, built in a temporary folder) or of another folder (``--tree``). A change is measured
with ``--at``, after it is committed, so that what the table says is what the history holds; a
run's folder is of one program only. ``--rescore`` scores the kept reads of a run again without
reading, with the scorer as it is now.

The train set is for work: its pieces are named, and ``omr_accuracy.py --misses`` lists what a
read missed. The test set is closed: this tool tells its totals and how the loss lies over its
pieces, never which piece. A rule made after looking at a piece of the test set makes that
piece a train piece: move it in ``benchmark.json``.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
from collections.abc import Callable, Iterable, Iterator, Sequence
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tools.accuracy import accuracy_table, omr_accuracy

REPO = Path(__file__).resolve().parents[2]
TOOL = Path(__file__).with_name("omr_accuracy.py")
RUNS = omr_accuracy.BENCHMARK / "runs"
WAYS = ("scan", "signs")
FAILED = ".failed.txt"
ANSWER = ": reference: "
"""In why a piece was not scored: it is its answer file that Euterpes could not understand."""
PROGRAM = "program.txt"
"""In a run's folder: the program that read it."""
TENTH = 0.1
Counts = dict[str, tuple[int, int]]
Run = Callable[..., "subprocess.CompletedProcess[bytes]"]


@dataclass(frozen=True)
class Job:
    """One piece to read one way."""

    set_name: str
    kind: str
    way: str
    name: str

    def home(self, out: Path) -> Path:
        """The folder of its column in a run."""
        return out / self.set_name / f"{self.kind}-{self.way}"


@dataclass(frozen=True)
class Options:
    """How the pieces are read."""

    program: Path = REPO
    pieces: Path = omr_accuracy.BENCHMARK
    again: bool = False
    rescore: bool = False
    free_mb: int = 0
    low: bool = False
    timeout: float = 1800.0


def columns(kinds: Sequence[str], ways: Sequence[str]) -> list[tuple[str, str]]:
    """The columns asked for, in the table's order; a scan is read one way only."""
    return [(kind, way) for kind, way in accuracy_table.COLUMNS if kind in kinds and way in ways]


def jobs(set_name: str, kinds: Sequence[str], ways: Sequence[str]) -> list[Job]:
    """Every piece of the columns asked for, a column after the other."""
    return [
        Job(set_name, kind, way, name)
        for kind, way in columns(kinds, ways)
        for name in omr_accuracy.listed(set_name, kind)
    ]


def command(job: Job, out: Path, options: Options) -> tuple[list[str], dict[str, str]]:
    """The command and the environment that read one piece with the program of a folder."""
    home = job.home(out)
    args = [sys.executable, str(TOOL), str(options.pieces)]
    args += ["--set", job.set_name, "--kind", job.kind, "--piece", job.name]
    args += ["--reads", str(home / "reads"), "--json", str(home / f"{job.name}.part")]
    if options.rescore:
        args.append("--cached")
    elif job.way == "scan" and job.kind != "scans":
        args.append("--pictures")
    env = dict(os.environ, EUTERPES_PROGRAM=str(options.program))
    env.update(PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    env.setdefault("QT_QPA_PLATFORM", "offscreen")
    env.setdefault("EUTERPES_OMR_WORKERS", "1")  # the pieces are read side by side instead
    return (["nice", "-n", "19", *args] if options.low and os.name != "nt" else args), env


def free_megabytes() -> int | None:
    """The memory that is free now, in megabytes; None where the system does not say."""
    if sys.platform == "win32":
        import ctypes

        class Status(ctypes.Structure):
            _fields_ = [
                ("length", ctypes.c_ulong),
                ("load", ctypes.c_ulong),
                *((name, ctypes.c_ulonglong) for name in ("all", "free", "a", "b", "c", "d", "e")),
            ]

        status = Status(length=ctypes.sizeof(Status))
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
        return int(status.free) // 2**20
    try:
        return os.sysconf("SC_AVPHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") // 2**20
    except (ValueError, OSError):
        return None


def wait_for_memory(megabytes: int, free: Callable[[], int | None] = free_megabytes) -> None:
    """Wait until so much memory is free: a reader that starts into a full machine is lost."""
    said = False
    while megabytes and (now := free()) is not None and now < megabytes:
        if not said:
            print(f"  waiting for {megabytes} MB of free memory ({now} free)", flush=True)
            said = True
        time.sleep(5)


def _due(job: Job, out: Path, options: Options) -> bool:
    """Whether a piece is to be read: it has no result, or its failed read is asked for again."""
    home = job.home(out)
    if options.rescore:  # only what was read can be scored again
        return (home / "reads" / f"{job.name}.read.ly").is_file()
    if (home / f"{job.name}.json").is_file():
        return False
    return options.again or not (home / f"{job.name}{FAILED}").is_file()


def read_piece(job: Job, out: Path, options: Options, run: Run = subprocess.run) -> str:
    """Read and score one piece unless it has a result. Returns kept, scored, or why not."""
    if not _due(job, out, options):
        return "kept"
    home = job.home(out)
    result, part = home / f"{job.name}.json", home / f"{job.name}.part"
    failed = home / f"{job.name}{FAILED}"
    home.mkdir(parents=True, exist_ok=True)
    wait_for_memory(options.free_mb)
    args, env = command(job, out, options)
    low = subprocess.IDLE_PRIORITY_CLASS if options.low and os.name == "nt" else 0
    try:
        done = run(
            args,
            cwd=options.program,
            env=env,
            capture_output=True,
            timeout=options.timeout,
            creationflags=low,
            check=False,
        )
        said = (done.stdout + done.stderr).decode("utf-8", "replace")
        why = "" if done.returncode == 0 and part.is_file() else _last_line(said)
    except subprocess.TimeoutExpired:
        said = why = f"not read in {options.timeout:.0f} seconds"
    except OSError as error:
        said = why = f"not started: {error}"
    (home / f"{job.name}.txt").write_text(said, encoding="utf-8")
    if why:
        part.unlink(missing_ok=True)
        failed.write_text(why + "\n", encoding="utf-8")
        return why
    failed.unlink(missing_ok=True)
    part.replace(result)
    return "scored"


def _last_line(said: str) -> str:
    lines = [line.strip() for line in said.splitlines() if line.strip()]
    return lines[-1] if lines else "it ended without a word"


def read_all(todo: list[Job], out: Path, options: Options, workers: int) -> None:
    """Read every piece, some at once, saying how far the reading is as each one ends."""
    lock = threading.Lock()
    started = time.monotonic()
    ended = [0]

    def read_and_say(job: Job) -> None:
        state = read_piece(job, out, options)
        with lock:
            ended[0] += 1
            minutes = (time.monotonic() - started) / 60
            closed = job.set_name == omr_accuracy.CLOSED  # not a piece of it is named
            which = "" if closed else f" {job.name}"
            how = state[:120] if state in ("kept", "scored") or not closed else "not scored"
            print(
                f"[{ended[0]}/{len(todo)}] {job.set_name} {job.kind}-{job.way}{which}: {how}"
                f"  ({minutes:.1f} min)",
                flush=True,
            )

    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        list(pool.map(read_and_say, todo))


def counts(piece: dict[str, Any]) -> Counts:
    """One piece's found and written by row of the table, from ``omr_accuracy --json``."""
    notes, length = piece["notes"], piece["length"]
    found: Counts = {
        "pitch": (piece["pitch"], notes),
        "length": (length, notes),
        "placed": (piece["placed"], notes),
        "precision": (length, length + piece["extra"]),
    }
    for kind, (hit, written, extra) in piece["marks"].items():
        if kind in accuracy_table.LABELS:
            found[kind] = (hit, written)
            found[kind + accuracy_table.READ] = (hit, hit + extra)
    return found


def total(pieces: Iterable[Counts]) -> Counts:
    """The counts of the pieces summed by row."""
    summed: dict[str, list[int]] = {}
    for found in pieces:
        for row, (hit, written) in found.items():
            cell = summed.setdefault(row, [0, 0])
            cell[0] += hit
            cell[1] += written
    return {row: (hit, written) for row, (hit, written) in summed.items()}


@dataclass
class Column:
    """What a run holds of one column: its pieces scored, and why the others were not."""

    set_name: str
    kind: str
    way: str
    listed: int
    pieces: dict[str, dict[str, Any]] = field(default_factory=dict)
    failed: dict[str, str] = field(default_factory=dict)
    newest: float = 0.0

    @property
    def name(self) -> str:
        """The column's name in the table."""
        return accuracy_table.name_of(self.set_name, self.kind, self.way)

    @property
    def closed(self) -> bool:
        """Whether no piece of it may be named."""
        return self.set_name == omr_accuracy.CLOSED

    @property
    def untold(self) -> list[str]:
        """The pieces whose answer file Euterpes could not understand."""
        return [name for name, why in self.failed.items() if ANSWER in why]

    @property
    def broken(self) -> list[str]:
        """The pieces the reader failed on."""
        return [name for name, why in self.failed.items() if ANSWER not in why]

    def lost(self, name: str) -> tuple[int, int]:
        """A piece's notes that are not read in their place, and its notes."""
        piece = self.pieces[name]
        return piece["notes"] - piece["placed"], piece["notes"]

    def more(self) -> dict[str, str]:
        """The rows of the table that are about the pieces."""
        right = sum(
            not self.lost(name)[0] and not piece["extra"] for name, piece in self.pieces.items()
        )
        over = sum(lost > TENTH * notes for lost, notes in map(self.lost, self.pieces))
        told = [piece.get("left_out") for piece in self.pieces.values()]
        pages = sum(len({page for page, _what in each}) for each in told if each)
        return {
            accuracy_table.RIGHT: str(right),
            accuracy_table.BROKEN: str(over),
            accuracy_table.FAILED: str(len(self.broken)),
            accuracy_table.UNTOLD: str(len(self.untold)),
            accuracy_table.PARTLY: "-" if None in told else str(pages),
        }


def gather(out: Path, set_name: str, kind: str, way: str) -> Column:
    """What the run in ``out`` holds of one column."""
    names = omr_accuracy.listed(set_name, kind)
    column = Column(set_name, kind, way, len(names))
    home = Job(set_name, kind, way, "").home(out)
    for name in names:
        result, failed = home / f"{name}.json", home / f"{name}{FAILED}"
        if result.is_file():
            column.pieces[name] = json.loads(result.read_text(encoding="utf-8"))["pieces"][0]
            column.newest = max(column.newest, result.stat().st_mtime)
        elif failed.is_file():
            column.failed[name] = failed.read_text(encoding="utf-8").strip()
    return column


def summary(column: Column) -> list[str]:
    """What a column came to, in lines: its totals, then how the loss lies over the pieces."""
    scored = total(counts(piece) for piece in column.pieces.values())
    rest = column.listed - len(column.pieces) - len(column.failed)
    lines = [
        f"{column.name}: {len(column.pieces)} of {column.listed} pieces scored"
        f" ({len(column.broken)} the reader failed on, {len(column.untold)} answer files not"
        f" understood, {rest} not read yet)"
    ]
    if not column.pieces:
        return lines
    cells = [
        f"{label} {accuracy_table.cell(scored[row])}"
        for row, label in (("pitch", "pitch"), ("length", "length"), ("placed", "in place"))
    ]
    lines.append(f"  {scored['pitch'][1]} notes: {', '.join(cells)}")
    more = column.more()
    lost = sorted(map(column.lost, column.pieces), reverse=True)
    lines.append(
        f"  by the piece: {more[accuracy_table.RIGHT]} right to the note, "
        f"{more[accuracy_table.BROKEN]} losing over a tenth; "
        f"the worst five hold {sum(each[0] for each in lost[:5])} of the "
        f"{sum(each[0] for each in lost)} notes lost"
    )
    pictures = sum(piece.get("route") == "picture" for piece in column.pieces.values())
    if column.way == "signs" and pictures:
        lines.append(f"  read as pictures though the PDF holds its signs: {pictures}")
    if not column.closed:
        lines += [f"  failed: {name}: {why}" for name, why in column.failed.items()]
    return lines


def record(column: Column, commit: str, table: Path = accuracy_table.TABLE) -> None:
    """Put a column's numbers in the table: nothing where no piece of it is scored."""
    if not column.pieces:
        return
    when = datetime.datetime.fromtimestamp(column.newest)
    accuracy_table.record(
        column.name,
        len(column.pieces),
        total(counts(piece) for piece in column.pieces.values()),
        table,
        of=column.listed,
        more=column.more(),
        when=f"{when:%Y-%m-%d %H:%M}",
        commit=commit,
    )


def compare(first: Path, second: Path) -> list[str]:
    """Two columns of results side by side, over the pieces both hold, worst difference first.

    The folders are columns of runs (``RUN/SET/KIND-WAY``): of two programs, or of the two ways
    of reading. No piece of the closed set is named.
    """
    held = [
        {
            file.stem: json.loads(file.read_text(encoding="utf-8"))
            for file in sorted(folder.glob("*.json"))
        }
        for folder in (first, second)
    ]
    both = sorted(set(held[0]) & set(held[1]))
    lines = [
        f"A: {first}",
        f"B: {second}",
        f"pieces in both: {len(both)} (only in A: {len(held[0]) - len(both)}, "
        f"only in B: {len(held[1]) - len(both)})",
    ]
    if not both:
        return lines
    kept_closed = {
        name
        for kind in omr_accuracy.KINDS
        for name in omr_accuracy.listed(omr_accuracy.CLOSED, kind)
    }
    closed = not kept_closed.isdisjoint(both)
    rows = []
    for name in both:
        one, other = (each[name]["pieces"][0] for each in held)
        lost = (one["notes"] - one["placed"], other["notes"] - other["placed"])
        rows.append((abs(lost[0] - lost[1]), one["notes"], *lost, "" if closed else name))
    notes = sum(row[1] for row in rows)
    for label, at in (("A", 2), ("B", 3)):
        placed = notes - sum(row[at] for row in rows)
        lines.append(f"{label}: {accuracy_table.cell((placed, notes))} % of {notes} notes in place")
    lines.append(f"{'notes':>8} {'lost A':>8} {'lost B':>8}")
    for _difference, count, lost_a, lost_b, name in sorted(rows, reverse=True):
        if lost_a or lost_b:
            lines.append(f"{count:>8} {lost_a:>8} {lost_b:>8}  {name}".rstrip())
    return lines


def tree_at(commit: str, target: Path) -> None:
    """Build the program of a commit in ``target``, with a copy of this repository's engines.

    A copy, not a link: a folder left behind by a run that was killed is then safe to delete.
    """
    git = subprocess.Popen(["git", "archive", commit, "euterpes"], cwd=REPO, stdout=subprocess.PIPE)
    with tarfile.open(fileobj=git.stdout, mode="r|") as archive:
        archive.extractall(target, filter="data")
    if git.wait() != 0:
        raise ValueError(f"git archive {commit} failed")
    if (REPO / "engines").is_dir():
        shutil.copytree(REPO / "engines", target / "engines")


def _git(*args: str) -> str:
    said = subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True, check=False)
    return said.stdout.strip()


def program_name(args: argparse.Namespace) -> str:
    """What the table calls the program asked for: its commit, or its folder."""
    if args.commit:
        return str(args.commit)
    if args.at:
        commit = _git("rev-parse", "--short", args.at)
        if not commit:
            raise ValueError(f"no commit {args.at}")
        return commit
    if args.tree:
        return str(args.tree.resolve().name)
    edited = "+" if _git("status", "--porcelain", "--", "euterpes") else ""
    return accuracy_table.last_commit() + edited


@contextmanager
def program_folder(args: argparse.Namespace) -> Iterator[Path]:
    """The folder of the program to read with: a commit's is built, and removed afterwards."""
    if not args.at:
        yield args.tree.resolve() if args.tree else REPO
        return
    target = Path(tempfile.mkdtemp(prefix="benchmark-"))
    try:
        tree_at(args.at, target)
        yield target
    finally:
        shutil.rmtree(target, ignore_errors=True)


def _read_by(out: Path, name: str, begin: bool) -> str:
    """The program a run was read with, which a run that begins or goes on must be of.

    Raises:
        ValueError: If the run was begun with another program: its columns would be of two.
    """
    note = out / PROGRAM
    before = note.read_text(encoding="utf-8").strip() if note.is_file() else name
    if begin and before != name:
        raise ValueError(f"{out} was read with {before}, not {name}: give another --out")
    if begin:
        out.mkdir(parents=True, exist_ok=True)
        note.write_text(name + "\n", encoding="utf-8")
    return before


def run(args: argparse.Namespace) -> int:
    """Read what is asked for, say what it came to, and put it in the table."""
    if args.compare:
        print("\n".join(compare(*args.compare)))
        return 0
    name = program_name(args)
    out = args.out or RUNS / name
    reading = not (args.record or args.rescore)
    if reading and args.set_name == omr_accuracy.CLOSED and not args.at:
        raise ValueError(
            "the test set is read only with the program of a commit (--at), for a release:"
            " never to see what a change does, and never to choose between two versions"
        )
    name = _read_by(out, name, begin=reading)
    todo = jobs(args.set_name, args.kind, args.way)
    if args.rescore:  # with the scorer of this repository, whatever read the pieces
        read_all(todo, out, Options(REPO, args.pieces, rescore=True), args.workers)
    elif reading:
        with program_folder(args) as folder:
            options = Options(
                folder, args.pieces, args.again, False, args.free_mb, args.low, args.timeout
            )
            read_all(todo, out, options, args.workers)
    for kind, way in columns(args.kind, args.way):
        column = gather(out, args.set_name, kind, way)
        print("\n".join(summary(column)), flush=True)
        record(column, name)
    return 0


def parser() -> argparse.ArgumentParser:
    """The command line."""
    cli = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    cli.add_argument("set_name", nargs="?", choices=omr_accuracy.SETS, metavar="SET")
    cli.add_argument("--kind", action="append", choices=omr_accuracy.KINDS, help="default: all")
    cli.add_argument("--way", action="append", choices=WAYS, help="default: both")
    cli.add_argument("--out", type=Path, metavar="RUN", help="the run's folder")
    cli.add_argument("--pieces", type=Path, default=omr_accuracy.BENCHMARK, help="SET/KIND/NAME")
    cli.add_argument("--at", metavar="COMMIT", help="measure the program of this commit")
    cli.add_argument("--tree", type=Path, metavar="FOLDER", help="measure this folder's program")
    cli.add_argument("--commit", metavar="NAME", help="what the table calls the program")
    cli.add_argument("--workers", type=int, default=1, help="pieces read at once (default 1)")
    cli.add_argument("--free-mb", type=int, default=0, help="wait for this much free memory")
    cli.add_argument("--low", action="store_true", help="read at the lowest priority")
    cli.add_argument("--timeout", type=float, default=1800.0, help="seconds a piece may take")
    cli.add_argument("--again", action="store_true", help="read the failed pieces again")
    cli.add_argument("--rescore", action="store_true", help="score the kept reads again")
    cli.add_argument("--record", action="store_true", help="read nothing: table what is there")
    cli.add_argument("--compare", nargs=2, type=Path, metavar="COLUMN", help="two RUN/SET/KIND-WAY")
    return cli


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    options = parser().parse_args()
    if not (options.compare or options.set_name):
        parser().error("give a set, train or test, or --compare")
    options.kind = options.kind or list(omr_accuracy.KINDS)
    options.way = options.way or list(WAYS)
    try:
        sys.exit(run(options))
    except (OSError, ValueError) as error:
        sys.exit(f"benchmark: {error}")
