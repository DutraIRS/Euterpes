"""Tests of the accuracy table. Run: ``pytest tools/accuracy/check_benchmark_table.py``."""

import json
from pathlib import Path
from typing import Any

from tools.accuracy import benchmark_table as table


def piece(
    notes: int, pitch: int, length: int, placed: int, extra: int, **marks: list[int]
) -> dict[str, Any]:
    """A piece as ``omr_accuracy --json`` writes it."""
    return {
        "notes": notes,
        "pitch": pitch,
        "length": length,
        "placed": placed,
        "extra": extra,
        "marks": marks,
    }


def test_counts_of_a_piece() -> None:
    """A piece gives its counts per column, and only the known marks."""
    found = table.counts(piece(10, 9, 8, 7, 2, slur=[3, 4, 1], bogus=[1, 1, 0]))
    assert found["pitch"] == (9, 10)
    assert found["length"] == (8, 10)
    assert found["placed"] == (7, 10)
    assert found["precision"] == (8, 10)
    assert found["slur"] == (3, 4)
    assert "bogus" not in found


def test_total_sums_and_intersects() -> None:
    """Totals add up, over all pieces or only the chosen ones."""
    a = table.counts(piece(10, 10, 10, 10, 0, tie=[1, 2, 0]))
    b = table.counts(piece(10, 5, 5, 5, 0))
    pieces = {"a": a, "b": b}
    assert table.total(pieces)["pitch"] == (15, 20)
    assert table.total(pieces, {"a"})["pitch"] == (10, 10)
    assert table.total(pieces)["tie"] == (1, 2)


def test_percent_and_full() -> None:
    """A share has one decimal, a dash for nothing written; full means all found."""
    assert table.percent((1, 3)) == "33.3"
    assert table.percent((0, 0)) == "-"
    assert table.percent(None) == "-"
    assert table.is_full((4, 4))
    assert not table.is_full((0, 0))
    assert not table.is_full((999, 1000))


def test_cell_text() -> None:
    """A cell shows before and now, or now alone."""
    assert table.cell_text((1, 2), (2, 2)) == "50.0 -> 100.0"
    assert table.cell_text(None, (2, 2)) == "100.0"
    assert table.cell_text((0, 0), (0, 0)) == "- -> -"


def test_markdown_counts_full_cells_and_shows_na() -> None:
    """The table counts its cells at 100 % and shows n/a."""
    full = {column: (3, 3) for column in table.COLUMNS}
    part = {column: (1, 2) for column in table.COLUMNS}
    part["slur"] = (0, 0)
    out = table.markdown([("train", 2, part, full), ("Kallimacheia", 0, None, None)])
    lines = out.splitlines()
    assert lines[0].startswith("| corpus | pieces | pitch | pitch+length | in place |")
    assert "| train | 2 | 50.0 -> 100.0 |" in lines[2]
    assert "- -> 100.0" in lines[2]  # nothing written before: shown as a dash
    assert "n/a" in lines[3]
    assert (
        lines[-1]
        == f"Cells at 100 %, with nothing invented: {len(table.COLUMNS)} of {len(table.COLUMNS)}"
    )


def test_rows_use_only_pieces_both_trees_read() -> None:
    """Before and now are summed over the pieces both read."""
    old = {"train": {"a": table.counts(piece(10, 5, 5, 5, 0))}}
    new = {
        "train": {
            "a": table.counts(piece(10, 10, 10, 10, 0)),
            "b": table.counts(piece(10, 1, 1, 1, 0)),
        }
    }
    (name, count, before, now), _scans = table.rows_of(new, old, None)
    assert (name, count) == ("train", 1)
    assert before is not None
    assert before["pitch"] == (5, 10)
    assert now is not None
    assert now["pitch"] == (10, 10)
    assert table.rows_of(new, None, None)[0][1] == 2


def test_kallimacheia_file(tmp_path: Path) -> None:
    """The scans file is read when there, ignored when not."""
    file = tmp_path / "k.json"
    assert table.read_scans(file) == (None, None)
    file.write_text(json.dumps({"now": {"pitch": [9, 10], "nonsense": [1, 1]}}), encoding="utf-8")
    before, now = table.read_scans(file)
    assert before is None
    assert now == {"pitch": (9, 10)}


def test_a_tree_reads_with_its_own_code(tmp_path: Path) -> None:
    """The script puts its own root on sys.path: before and after must not share one."""
    old, new = tmp_path / "old", table.REPO
    args_old, env_old = table.command(old, Path("x"), "train", "p", tmp_path / "o.json")
    args_new, env_new = table.command(new, Path("x"), "train", "p", tmp_path / "n.json")
    assert Path(args_old[1]).resolve().parents[2] == old.resolve()
    assert Path(args_new[1]).resolve().parents[2] == new.resolve()
    assert env_old["PYTHONPATH"] != env_new["PYTHONPATH"]


def test_held_out_only_when_asked() -> None:
    """The held-out splits are never measured unless asked."""
    assert set(table.corpora(False)) == {
        "train4",
        "synthetic3",
        "train3",
        "synthetic2",
        "train",
        "train2",
        "synthetic",
    }
    assert not set(table.UNREADABLE) & set(table.corpora(False)["synthetic"][2])


def test_under_the_table_counts_born_digital_pieces_read_as_pictures() -> None:
    """Each piece read as a picture is listed with its reason; the ceilings follow."""
    routes = {"train": {"a": ("signs", ""), "b": ("picture", "no signs")}, "train2": {}}
    out = table.under_the_table(routes)
    assert "born-digital pieces read as pictures: 1\n  train/b: no signs" in out
    assert "Mazurka-Op6-No1" in out and "`line`" in out
    assert "not recorded" in table.under_the_table(None)


def test_an_invented_mark_keeps_its_cell_under_100():
    """What is invented is not found, so its cell is not full."""
    piece = {"notes": 1, "length": 1, "pitch": 1, "placed": 1, "extra": 0}
    marks = {"slur": [2, 2, 1], "tie": [3, 3, 0]}
    found = table.counts({**piece, "marks": marks})
    assert found["slur"] == (2, 2) and found["slur read"] == (2, 3)
    text = table.markdown([("train", 1, None, found)])
    assert "Cells at 100 %, with nothing invented: 5 of 6" in text


def test_pieces_whose_beams_cannot_be_told_are_named_with_the_reason():
    """They are left out of the beam cell in the open, with how many beams that takes away."""
    piece = {"notes": 1, "length": 1, "pitch": 1, "placed": 1, "extra": 0}
    untold = table.counts({**piece, "marks": {"beam": [0, 0, 0]}, "beams_untold": {"why": 7}})
    told = table.counts({**piece, "marks": {"beam": [2, 2, 0]}, "beams_untold": {}})
    now = {"train": {"a": untold, "b": told}}
    assert table.total(now["train"])["beam"] == (2, 2)
    out = table.under_the_table({}, now)
    assert "left out, as their rule is not known: 1\n  train/a: 7 beams, why" in out
