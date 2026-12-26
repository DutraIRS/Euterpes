"""Tests of the table kept ready. Run: ``pytest tools/accuracy/check_accuracy_table.py``."""

from pathlib import Path

from tools.accuracy import accuracy_table as kept


def test_a_cell_says_what_is_found_and_what_is_invented() -> None:
    """Only all of them make 100; what is not printed has no share."""
    assert kept.cell((9999, 10000)) == "99.9"
    assert kept.cell((3, 3), (3, 5)) == "100 +2"
    assert kept.cell((0, 0)) == kept.cell(None) == "-"


def test_the_table_has_five_columns_a_set_and_a_scan_is_read_one_way() -> None:
    """Train before test; in a set the scans, then what is read as one, then the own signs."""
    assert kept.ORDER[:5] == [
        "Train scans",
        "Train synthetic, as scans",
        "Train PDF, as scans",
        "Train synthetic, own signs",
        "Train PDF, own signs",
    ]
    assert kept.ORDER[5] == "Test scans" and len(kept.ORDER) == 10


def test_a_new_run_takes_the_place_of_the_same_column_only(tmp_path: Path) -> None:
    """The other columns stay, in the table's own order."""
    file = tmp_path / "table.csv"
    signs, scans = kept.name_of("train", "pdf", "signs"), kept.name_of("train", "pdf", "scan")
    kept.record(signs, 20, {"pitch": (9, 10)}, file, when="then", commit="a")
    kept.record(scans, 20, {"pitch": (8, 10)}, file, when="then", commit="a")
    kept.record(signs, 19, {"pitch": (10, 10)}, file, when="now", commit="b")
    table = kept.load(file)
    assert list(table) == ["Train PDF, as scans (20)", "Train PDF, own signs (19)"]
    assert table["Train PDF, as scans (20)"]["Pitch"] == "80.0"
    assert table["Train PDF, own signs (19)"]["Pitch"] == "100"
    assert table["Train PDF, own signs (19)"]["Measured"] == "now"
    assert [each.name for each in tmp_path.iterdir()] == ["table.csv"]


def test_a_column_read_in_part_says_how_many_of_its_pieces(tmp_path: Path) -> None:
    """A head never passes a part of a column for the whole; the rows of the pieces are kept."""
    file = tmp_path / "table.csv"
    name = kept.name_of("test", "scans", "scan")
    kept.record(name, 6, {"pitch": (1, 1)}, file, of=8, more={kept.RIGHT: "4", kept.FAILED: "2"})
    cells = kept.load(file)["Test scans (6 of 8)"]
    assert cells[kept.RIGHT] == "4" and cells[kept.FAILED] == "2" and cells[kept.BROKEN] == "-"
    kept.record(name, 8, {"pitch": (1, 1)}, file, of=8)
    assert list(kept.load(file)) == ["Test scans (8)"]


def test_low_cells_are_bold_and_counted() -> None:
    """The printed table shows at a glance where the work is; a count of pieces is no share."""
    cells = {"Pitch": "94.9 +1", "Rests": "95.0", "Keys": "100", "Measured": "x", kept.RIGHT: "3"}
    shown = kept.markdown({"Train scans (9)": cells, "Test scans (8)": {"Pitch": "100"}})
    assert "| Pitch | **94.9** +1 |" in shown
    assert "| Rests | 95.0 |" in shown
    assert f"| {kept.RIGHT} | 3 |" in shown
    assert shown.index("Train scans (9)") < shown.index("Test scans (8)")
    assert shown.count("|---|---|") == 2, "each set has a block of its own"
    assert shown.endswith("4 cells: 2 at 100, 1 under 95")
