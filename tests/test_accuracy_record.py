"""Each release publishes how it reads printed music, so that none reads worse unseen."""

from __future__ import annotations

import json

import euterpes
from tools.accuracy import accuracy_table, release_record


def _order(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in version.split(".") if part.isdecimal())


def test_the_release_being_made_has_published_its_numbers():
    """From the first release that publishes them, a version without a record cannot go out."""
    version = euterpes.__version__
    published = (release_record.RELEASES / f"{version}.json").is_file()
    assert published or _order(version) <= _order(release_record.BEFORE), (
        f"release {version} has no record in tools/accuracy/releases: read the benchmark with "
        "its program and publish it (CONTRIBUTING.md, 'Import accuracy')"
    )


def test_the_published_page_is_what_the_records_say():
    """ACCURACY.md is written by the tool, never by hand."""
    written = release_record.PAGE.read_text(encoding="utf-8")
    assert written == release_record.page(release_record.load_all())


def test_a_record_holds_every_column_and_names_no_piece():
    """Both sets, each kind, each way; the pieces of a column only by a mark of them."""
    for record in release_record.load_all():
        assert list(record["columns"]) == accuracy_table.ORDER, record["version"]
        for column in record["columns"].values():
            assert set(column) == {"pieces", "of", "pieces_id", "counts", "more", "measured"}
            assert all(len(cell) == 2 for cell in column["counts"].values())
    names = json.loads(release_record.omr_accuracy.BENCHMARK_FILE.read_text(encoding="utf-8"))
    closed = [name for kind in names["test"].values() for name in kind]
    published = release_record.PAGE.read_text(encoding="utf-8")
    assert not [name for name in closed if name in published]
