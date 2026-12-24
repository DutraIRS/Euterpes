"""Tests of the table kept ready. Run: ``pytest tools/accuracy/check_accuracy_table.py``."""

from pathlib import Path

from tools.accuracy import accuracy_table as kept


def test_a_cell_says_what_is_found_and_what_is_invented() -> None:
    """Only all of them make 100; what is not printed has no share."""
    assert kept.cell((9999, 10000)) == "99.9"
    assert kept.cell((3, 3), (3, 5)) == "100 +2"
    assert kept.cell((0, 0)) == kept.cell(None) == "-"


def test_a_new_run_takes_the_place_of_the_same_set_only(tmp_path: Path) -> None:
    """The other columns stay, in the table's own order."""
    file = tmp_path / "table.csv"
    kept.record("PDF train4", 20, {"pitch": (9, 10)}, file, when="then", commit="a")
    kept.record("Scan train4", 20, {"pitch": (8, 10)}, file, when="then", commit="a")
    kept.record("PDF train4", 19, {"pitch": (10, 10)}, file, when="now", commit="b")
    table = kept.load(file)
    assert list(table) == ["Scan train4 (20)", "PDF train4 (19)"]
    assert table["Scan train4 (20)"]["Pitch"] == "80.0"
    assert table["PDF train4 (19)"]["Pitch"] == "100"
    assert table["PDF train4 (19)"]["Measured"] == "now"
    assert [each.name for each in tmp_path.iterdir()] == ["table.csv"]


def test_low_cells_are_bold_and_counted() -> None:
    """The printed table shows at a glance where the work is."""
    table = {"PDF a (1)": {"Pitch": "94.9 +1", "Rests": "95.0", "Keys": "100", "Measured": "x"}}
    shown = kept.markdown(table)
    assert "| Pitch | **94.9** +1 |" in shown
    assert "| Rests | 95.0 |" in shown
    assert shown.endswith("3 cells: 1 at 100, 1 under 95")
