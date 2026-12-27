"""Tests of a release's record. Run: ``pytest tools/accuracy/check_release_record.py``."""

import json
from pathlib import Path

import pytest

from tools.accuracy import accuracy_table, benchmark, omr_accuracy, release_record

KINDS = {"scans": "print", "synthetic": "made", "pdf": "piece"}


def _define(file: Path, monkeypatch: pytest.MonkeyPatch, more: tuple[str, ...] = ()) -> None:
    """A benchmark of one piece of each kind in each set, and ``more`` train PDFs."""
    definition = {
        "train": {kind: [f"open-{name}"] for kind, name in KINDS.items()},
        "test": {kind: [f"sealed-{name}"] for kind, name in KINDS.items()},
    }
    definition["train"]["pdf"] += more
    file.write_text(json.dumps(definition), encoding="utf-8")
    monkeypatch.setattr(omr_accuracy, "BENCHMARK_FILE", file)


def _read(run: Path, placed: int = 90, invented: int = 1, failing: str = "") -> Path:
    """A run that read every piece of the benchmark, each of a hundred notes."""
    run.mkdir(parents=True, exist_ok=True)
    (run / benchmark.PROGRAM).write_text("abc1234\n", encoding="utf-8")
    for set_name in accuracy_table.SETS:
        for kind, way in accuracy_table.COLUMNS:
            home = benchmark.Job(set_name, kind, way, "").home(run)
            home.mkdir(parents=True, exist_ok=True)
            for name in omr_accuracy.listed(set_name, kind):
                marks = {"slur": [8, 10, invented]}
                piece = {"name": name, "notes": 100, "pitch": 100, "length": placed, "extra": 0}
                piece |= {"placed": placed, "marks": marks, "left_out": []}
                if name == failing:
                    (home / f"{name}.failed.txt").write_text("accuracy: no staves\n", "utf-8")
                else:
                    (home / f"{name}.json").write_text(json.dumps({"pieces": [piece]}), "utf-8")
    return run


@pytest.fixture
def home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A folder with a small benchmark defined in it."""
    _define(tmp_path / "benchmark.json", monkeypatch)
    return tmp_path


def _publish(home: Path, version: str, run: Path, accept: str | None = None) -> int:
    return release_record.publish(
        version, run, accept, home / "releases", home / "ACCURACY.md", today="2026-12-27"
    )


def test_a_release_publishes_every_column_by_every_mark(home: Path) -> None:
    """Both sets, each kind, each way, each kind of mark, and how the pieces came out."""
    assert _publish(home, "1.4.2", _read(home / "run")) == 0
    record = json.loads((home / "releases" / "1.4.2.json").read_text("utf-8"))
    assert record["version"] == "1.4.2" and record["program"] == "abc1234"
    assert list(record["columns"]) == accuracy_table.ORDER
    column = record["columns"]["Test PDF, as scans"]
    assert column["pieces"] == column["of"] == 1
    assert column["counts"]["placed"] == [90, 100] and column["counts"]["slur read"] == [8, 9]
    assert column["more"][accuracy_table.BROKEN] == "0"
    page = (home / "ACCURACY.md").read_text("utf-8")
    assert "## 1.4.2" in page and "commit `abc1234`, published 2026-12-27" in page
    assert "| Slurs | **80.0** +1 | **80.0** +1 |" in page
    assert "| 1.4.2 | 90.0 | 90.0 |" in page
    assert page == release_record.page(release_record.load_all(home / "releases"))


def test_no_piece_of_the_test_set_is_named_in_what_is_published(home: Path) -> None:
    """A record says which pieces a column is of by a mark that names none."""
    _publish(home, "1.4.2", _read(home / "run"))
    published = (home / "releases" / "1.4.2.json").read_text("utf-8")
    published += (home / "ACCURACY.md").read_text("utf-8")
    assert "sealed" not in published and "open-" not in published


def test_a_release_that_is_not_read_whole_is_not_published(home: Path) -> None:
    """Every piece has a result, or a word on why it could not be scored."""
    run = _read(home / "run")
    (run / "test" / "pdf-scan" / "sealed-piece.json").unlink()
    with pytest.raises(ValueError, match="Test PDF, as scans is not read whole"):
        _publish(home, "1.4.2", run)
    assert not (home / "releases").exists()


@pytest.mark.parametrize(
    ("worse", "said"),
    [
        ({"placed": 89}, "Place in the bar: 90.0 (90 of 100) -> 89.0 (89 of 100)"),
        ({"invented": 2}, "Slurs, of what was read: 88.8 (8 of 9) -> 80.0 (8 of 10)"),
    ],
)
def test_a_number_that_fell_stops_the_release(
    home: Path, capsys: pytest.CaptureFixture, worse: dict, said: str
) -> None:
    """Less of what is printed read right, or more read that is not printed."""
    _publish(home, "1.4.2", _read(home / "run"))
    assert _publish(home, "1.4.3", _read(home / "later", **worse)) == 1
    assert f"lower than in 1.4.2: Test scans, {said}" in capsys.readouterr().out
    assert not (home / "releases" / "1.4.3.json").exists()


def test_a_piece_that_can_no_longer_be_scored_stops_the_release(
    home: Path, capsys: pytest.CaptureFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The shares of the pieces left may be as good as before: the piece is still lost."""
    _define(home / "benchmark.json", monkeypatch, ("open-other",))
    _publish(home, "1.4.2", _read(home / "run"))
    assert _publish(home, "1.4.3", _read(home / "later", failing="open-other")) == 1
    said = capsys.readouterr().out
    assert "lower than in 1.4.2: Train PDF, as scans, Pieces scored: 2 -> 1" in said
    assert said.count("lower than") == 2, "only the two columns that piece is in"


def test_only_the_owner_lets_a_loss_out_and_the_page_says_so(home: Path) -> None:
    """A release never reads worse than the one before without everyone seeing it."""
    _publish(home, "1.4.2", _read(home / "run"))
    assert _publish(home, "1.4.3", _read(home / "later", placed=89), accept="a rule taken out") == 0
    page = (home / "ACCURACY.md").read_text("utf-8")
    assert "### Since 1.4.2" in page and "Lower: 20." in page
    assert (
        "- Lower: Train scans, Place in the bar: 90.0 (90 of 100) before, 89.0 (89 of 100)" in page
    )
    assert "- The owner let it go out with that loss: 20 cells lower: a rule taken out" in page
    assert page.index("| 1.4.3 | 89.0") < page.index("| 1.4.2 | 90.0"), "the newest release first"


def test_a_release_that_reads_better_is_published_and_says_how_much(home: Path) -> None:
    """Higher and equal cells are counted; nothing is lower."""
    _publish(home, "1.4.2", _read(home / "run"))
    assert _publish(home, "1.4.3", _read(home / "later", placed=95, invented=0)) == 0
    page = (home / "ACCURACY.md").read_text("utf-8")
    assert "Higher: 30 cells. The same: 30. Lower: 0." in page


def test_a_column_whose_pieces_changed_is_not_compared(
    home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """New pieces may read worse than the old ones did: that is no loss of the reader's."""
    _publish(home, "1.4.2", _read(home / "run"))
    _define(home / "benchmark.json", monkeypatch, ("open-other",))
    assert _publish(home, "1.4.3", _read(home / "later", placed=50)) == 1, "the rest still fell"
    before, now = release_record.load_all(home / "releases")[0], None
    now = release_record.record_of("1.4.3", home / "later", "abc1234", "2026-12-28")
    changed = release_record.changed_pieces(before, now)
    assert changed == ["Train PDF, as scans", "Train PDF, own signs"]
    assert not [loss for loss in release_record.losses(before, now) if loss[0] in changed]
