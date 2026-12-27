"""Tests of the benchmark's runner. Run: ``pytest tools/accuracy/check_benchmark.py``."""

import json
import subprocess
from pathlib import Path

import pytest

from tools.accuracy import accuracy_table, benchmark, omr_accuracy


@pytest.fixture
def defined(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A benchmark of a few pieces of each kind; the folder for a run."""
    definition = {
        "train": {"scans": ["print"], "synthetic": ["made"], "pdf": ["alpha", "beta", "gamma"]},
        "test": {"scans": [], "synthetic": [], "pdf": ["sealed"]},
    }
    file = tmp_path / "benchmark.json"
    file.write_text(json.dumps(definition), encoding="utf-8")
    monkeypatch.setattr(omr_accuracy, "BENCHMARK_FILE", file)
    return tmp_path / "run"


def _piece(name: str, notes: int, placed: int, extra: int = 0, **more: object) -> dict:
    """What the tool writes for one piece."""
    marks = {"slur": [3, 4, 1], "line": [1, 1, 0]}
    piece = {"name": name, "notes": notes, "pitch": notes, "length": placed, "placed": placed}
    return {"set": "train", "pieces": [{**piece, "extra": extra, "marks": marks, **more}]}


def _reader(pieces: dict[str, dict | str]):
    """A stand-in for the tool: writes the result of each piece asked for, or fails with a word."""
    calls: list[list[str]] = []

    def run(args, **_options):
        calls.append(args)
        name = args[args.index("--piece") + 1]
        found = pieces[name]
        if isinstance(found, str):
            return subprocess.CompletedProcess(args, 1, b"", found.encode())
        Path(args[args.index("--json") + 1]).write_text(json.dumps(found), encoding="utf-8")
        return subprocess.CompletedProcess(args, 0, b"read\n", b"")

    return run, calls


def test_a_set_is_five_columns_and_a_scan_is_read_one_way(defined: Path) -> None:
    """The PDFs and the synthetic pieces are read as scans and from their own signs."""
    jobs = benchmark.jobs("train", omr_accuracy.KINDS, benchmark.WAYS)
    assert [(job.kind, job.way, job.name) for job in jobs] == [
        ("scans", "scan", "print"),
        ("synthetic", "scan", "made"),
        *(("pdf", "scan", name) for name in ("alpha", "beta", "gamma")),
        ("synthetic", "signs", "made"),
        *(("pdf", "signs", name) for name in ("alpha", "beta", "gamma")),
    ]
    assert benchmark.columns(["pdf"], ["signs"]) == [("pdf", "signs")]


def test_a_pdf_is_read_as_a_picture_only_where_it_stands_for_a_scan(defined: Path) -> None:
    """A real scan takes the way the program itself chooses; the program measured is named."""
    options = benchmark.Options(program=Path("elsewhere"))
    as_scan, env = benchmark.command(
        benchmark.Job("train", "pdf", "scan", "alpha"), defined, options
    )
    own_signs, _ = benchmark.command(
        benchmark.Job("train", "pdf", "signs", "alpha"), defined, options
    )
    scan, _ = benchmark.command(benchmark.Job("train", "scans", "scan", "print"), defined, options)
    assert "--pictures" in as_scan and "--pictures" not in own_signs + scan
    assert env["EUTERPES_PROGRAM"] == "elsewhere"
    assert as_scan[as_scan.index("--json") + 1].endswith("alpha.part")
    again, _ = benchmark.command(
        benchmark.Job("train", "pdf", "scan", "alpha"), defined, benchmark.Options(rescore=True)
    )
    assert "--cached" in again and "--pictures" not in again


def test_a_piece_is_read_once_and_a_failed_one_only_when_asked_again(defined: Path) -> None:
    """A run that was stopped goes on where it was."""
    run, calls = _reader({"alpha": _piece("alpha", 10, 9), "beta": "accuracy: beta: no staves"})
    alpha, beta = (benchmark.Job("train", "pdf", "scan", name) for name in ("alpha", "beta"))
    options = benchmark.Options()
    assert benchmark.read_piece(alpha, defined, options, run) == "scored"
    assert benchmark.read_piece(beta, defined, options, run) == "accuracy: beta: no staves"
    assert benchmark.read_piece(alpha, defined, options, run) == "kept"
    assert benchmark.read_piece(beta, defined, options, run) == "kept"
    assert len(calls) == 2
    home = alpha.home(defined)
    assert sorted(each.name for each in home.iterdir()) == [
        "alpha.json",
        "alpha.txt",
        "beta.failed.txt",
        "beta.txt",
    ]
    mended, _ = _reader({"beta": _piece("beta", 4, 4)})
    asked_again = benchmark.Options(again=True)
    assert benchmark.read_piece(beta, defined, asked_again, mended) == "scored"
    assert not (home / "beta.failed.txt").exists() and (home / "beta.json").is_file()


def test_a_piece_that_never_ends_costs_only_itself(defined: Path) -> None:
    """Its place is taken by the reason, and the run goes on."""

    def never(args, **options):
        raise subprocess.TimeoutExpired(args, options["timeout"])

    job = benchmark.Job("train", "pdf", "scan", "alpha")
    assert benchmark.read_piece(job, defined, benchmark.Options(timeout=7), never) == (
        "not read in 7 seconds"
    )
    assert (job.home(defined) / "alpha.failed.txt").read_text("utf-8") == "not read in 7 seconds\n"


def test_only_what_was_read_is_scored_again(defined: Path) -> None:
    """Scoring again reads nothing: a piece without a kept read stays as it was."""
    run, calls = _reader({"alpha": _piece("alpha", 10, 10)})
    alpha, beta = (benchmark.Job("train", "pdf", "scan", name) for name in ("alpha", "beta"))
    reads = alpha.home(defined) / "reads"
    reads.mkdir(parents=True)
    (reads / "alpha.read.ly").write_text("{ c'4 }", encoding="utf-8")
    (alpha.home(defined) / "alpha.json").write_text(json.dumps(_piece("alpha", 10, 2)), "utf-8")
    again = benchmark.Options(rescore=True)
    assert benchmark.read_piece(alpha, defined, again, run) == "scored"
    assert benchmark.read_piece(beta, defined, again, run) == "kept"
    assert len(calls) == 1 and "--cached" in calls[0]
    assert benchmark.gather(defined, "train", "pdf", "scan").pieces["alpha"]["placed"] == 10


def _column(defined: Path) -> benchmark.Column:
    """The train PDFs read as scans: one right, one broken, one whose answer is not understood."""
    pieces = {
        "alpha": _piece("alpha", 10, 10, left_out=[]),
        "beta": _piece("beta", 100, 80, 3, left_out=[[1, "words"], [1, "ties"], [3, "words"]]),
        "gamma": "accuracy: gamma: reference: Unexpected 5",
    }
    run, _calls = _reader(pieces)
    for name in pieces:
        benchmark.read_piece(
            benchmark.Job("train", "pdf", "scan", name), defined, benchmark.Options(), run
        )
    return benchmark.gather(defined, "train", "pdf", "scan")


def test_a_column_counts_its_notes_and_marks_and_tells_of_its_pieces(defined: Path) -> None:
    """The totals are sums over the pieces; the pieces are counted by how they came out."""
    column = _column(defined)
    assert column.name == "Train PDF, as scans" and column.listed == 3
    summed = benchmark.total(benchmark.counts(piece) for piece in column.pieces.values())
    assert summed["placed"] == (90, 110) and summed["precision"] == (90, 93)
    assert summed["slur"] == (6, 8) and summed["slur read"] == (6, 8)
    assert "line" not in summed, "what the table has no row for is left out"
    assert column.more() == {
        accuracy_table.RIGHT: "1",
        accuracy_table.BROKEN: "1",
        accuracy_table.FAILED: "0",
        accuracy_table.UNTOLD: "1",
        accuracy_table.PARTLY: "2",
    }
    said = "\n".join(benchmark.summary(column))
    assert (
        "2 of 3 pieces scored (0 the reader failed on, 1 answer files not understood, 0 not" in said
    )
    assert "110 notes: pitch 100, length 81.8, in place 81.8" in said
    assert "failed: gamma: accuracy: gamma: reference: Unexpected 5" in said


def test_a_program_that_does_not_say_what_it_left_out_gets_no_count_of_it(defined: Path) -> None:
    """An older program's pages are not passed for whole."""
    run, _calls = _reader({"alpha": _piece("alpha", 5, 5, left_out=None)})
    benchmark.read_piece(
        benchmark.Job("train", "pdf", "scan", "alpha"), defined, benchmark.Options(), run
    )
    assert benchmark.gather(defined, "train", "pdf", "scan").more()[accuracy_table.PARTLY] == "-"


def test_a_column_takes_its_place_in_the_table(defined: Path, tmp_path: Path) -> None:
    """With how many of its pieces were scored, when, and by which program."""
    table = tmp_path / "table.csv"
    benchmark.record(_column(defined), "abc1234", table)
    cells = accuracy_table.load(table)["Train PDF, as scans (2 of 3)"]
    assert cells["Place in the bar"] == "81.8" and cells["Slurs"] == "75.0 +2"
    assert cells[accuracy_table.UNTOLD] == "1" and cells["Commit"] == "abc1234"
    benchmark.record(benchmark.gather(defined, "train", "pdf", "signs"), "abc1234", table)
    assert list(accuracy_table.load(table)) == ["Train PDF, as scans (2 of 3)"], "nothing read"


def test_no_piece_of_the_closed_set_is_named(
    defined: Path, capsys: pytest.CaptureFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Neither as it is read, nor where it failed, nor when two columns are compared."""
    job = benchmark.Job("test", "pdf", "scan", "sealed")
    failing, _ = _reader({"sealed": "accuracy: sealed: no staves"})
    read = benchmark.read_piece
    monkeypatch.setattr(benchmark, "read_piece", lambda *asked: read(*asked, failing))
    benchmark.read_all([job], defined, benchmark.Options(), workers=1)
    assert "[1/1] test pdf-scan: not scored" in capsys.readouterr().out
    column = benchmark.gather(defined, "test", "pdf", "scan")
    assert column.failed == {"sealed": "accuracy: sealed: no staves"}
    assert "sealed" not in "\n".join(benchmark.summary(column))
    (job.home(defined) / "sealed.failed.txt").unlink()
    for way in ("scan", "signs"):
        home = benchmark.Job("test", "pdf", way, "sealed").home(defined)
        home.mkdir(parents=True, exist_ok=True)
        (home / "sealed.json").write_text(json.dumps(_piece("sealed", 50, 40)), "utf-8")
    said = "\n".join(
        benchmark.compare(defined / "test" / "pdf-scan", defined / "test" / "pdf-signs")
    )
    assert "sealed" not in said.replace(str(defined), "") and "      50       10       10" in said


def test_two_columns_are_compared_over_the_pieces_both_hold(defined: Path) -> None:
    """The piece whose loss differs most comes first; a piece only one holds is not summed."""
    first, second = defined / "a", defined / "b"
    for folder, pieces in (
        (first, {"alpha": (100, 90), "beta": (50, 50), "gamma": (10, 1)}),
        (second, {"alpha": (100, 99), "beta": (50, 20)}),
    ):
        folder.mkdir(parents=True)
        for name, (notes, placed) in pieces.items():
            (folder / f"{name}.json").write_text(json.dumps(_piece(name, notes, placed)), "utf-8")
    said = benchmark.compare(first, second)
    assert said[2] == "pieces in both: 2 (only in A: 1, only in B: 0)"
    assert said[3:5] == ["A: 93.3 % of 150 notes in place", "B: 79.3 % of 150 notes in place"]
    assert [line.split()[-1] for line in said[6:]] == ["beta", "alpha"]


def test_the_test_set_is_read_only_with_the_program_of_a_commit(defined: Path) -> None:
    """Work in progress never sees it: it could then be made to fit."""
    asked = benchmark.parser().parse_args(["test", "--out", str(defined)])
    asked.kind, asked.way = ["pdf"], ["scan"]
    with pytest.raises(ValueError, match="only with the program of a commit"):
        benchmark.run(asked)
    assert not defined.exists(), "nothing was begun"


def test_a_run_is_of_one_program(defined: Path) -> None:
    """Going on with another program would make a column of two."""
    assert benchmark._read_by(defined, "abc1234", begin=True) == "abc1234"
    assert benchmark._read_by(defined, "abc1234", begin=True) == "abc1234"
    with pytest.raises(ValueError, match="was read with abc1234, not def5678"):
        benchmark._read_by(defined, "def5678", begin=True)
    assert benchmark._read_by(defined, "def5678", begin=False) == "abc1234", "tabled as it was read"


def test_the_reading_waits_for_memory() -> None:
    """A reader started into a full machine is lost, and takes others with it."""
    free = iter([100, 100, 5000])
    slept: list[float] = []
    monkey = pytest.MonkeyPatch()
    monkey.setattr(benchmark.time, "sleep", slept.append)
    try:
        benchmark.wait_for_memory(2500, lambda: next(free))
        benchmark.wait_for_memory(0, lambda: 1)
        benchmark.wait_for_memory(2500, lambda: None)
    finally:
        monkey.undo()
    assert slept == [5, 5]
    assert benchmark.free_megabytes() is None or benchmark.free_megabytes() > 0
