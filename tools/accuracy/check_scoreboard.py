"""Tests of the scoreboard. Run: ``python -m pytest tools/accuracy/check_scoreboard.py``."""

import json

import pytest

from tools.accuracy import omr_accuracy, scan_damage, scoreboard

RESULT = {
    "source": "saved reads",
    "corpus": None,
    "split": "train",
    "pieces": [
        {
            "name": "a",
            "staves": [1, 1],
            "notes": 10,
            "pitch": 9,
            "length": 8,
            "extra": 2,
            "grace": [0, 0],
            "seconds": 12.0,
            "marks": {"articulation": [3, 4, 1], "dynamic": [1, 1, 0]},
            "bars": {"bars": 4, "right_notes": 3, "right": 2, "edits": 5},
        }
    ],
    "all": {
        "notes": 10,
        "pitch": 9,
        "length": 8,
        "extra": 2,
        "bars": {"bars": 4, "right_notes": 3, "right": 2, "edits": 5},
    },
}


def _list(tmp_path, entries):
    path = tmp_path / "list.json"
    path.write_text(json.dumps(entries), encoding="utf-8")
    return path


def _fake_reader(monkeypatch, code=0, write=True):
    calls = []

    def fake(*args):
        calls.append(args)
        if write and code == 0:
            target = args[8]
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(json.dumps(RESULT), encoding="utf-8")
        return code

    monkeypatch.setattr(omr_accuracy, "main", fake)
    return calls


def test_a_row_holds_the_numbers_of_its_result(tmp_path):
    path = tmp_path / "result.json"
    path.write_text(json.dumps(RESULT), encoding="utf-8")
    made = scoreboard.row("x", "ok", path)
    assert made["pieces"] == 1 and made["notes"] == 10
    assert made["pitch"] == 0.9 and made["length"] == 0.8 and made["precision"] == 0.8
    assert made["bars_right"] == 0.5 and made["edits"] == 125.0
    assert made["marks"] == 0.8 and made["seconds"] == 12


def test_an_absent_corpus_is_reported_and_the_rest_goes_on(tmp_path, monkeypatch):
    here = tmp_path / "here"
    here.mkdir()
    entries = [
        {"name": "gone", "kind": "corpus", "folder": str(tmp_path / "gone")},
        {"name": "present", "kind": "corpus", "folder": str(here)},
    ]
    _fake_reader(monkeypatch)
    out = tmp_path / "out"
    assert scoreboard.main(out, None, None, False, _list(tmp_path, entries)) == 0
    text = (out / "scoreboard.txt").read_text(encoding="utf-8")
    assert "absent" in text and "present" in text and "90.0%" in text


def test_a_failed_corpus_makes_the_exit_code_one(tmp_path, monkeypatch):
    here = tmp_path / "here"
    here.mkdir()
    entries = [{"name": "bad", "kind": "corpus", "folder": str(here)}]
    _fake_reader(monkeypatch, code=1)
    out = tmp_path / "out"
    assert scoreboard.main(out, None, None, False, _list(tmp_path, entries)) == 1
    assert "failed" in (out / "scoreboard.txt").read_text(encoding="utf-8")


def test_a_damaged_corpus_is_built_once_and_scored_as_a_corpus(tmp_path, monkeypatch):
    source = tmp_path / "source"
    source.mkdir()
    split = tmp_path / "split.json"
    split.write_text(json.dumps({"train": ["a"], "test": []}), encoding="utf-8")
    monkeypatch.setattr(omr_accuracy, "SPLIT_FILE", split)
    made = []

    def fake_damage(folder, out, dpi, damage, names, seed):
        made.append((dpi, damage, names))
        for name in names:
            (out / name).mkdir(parents=True, exist_ok=True)
        return 0

    monkeypatch.setattr(scan_damage, "main", fake_damage)
    calls = _fake_reader(monkeypatch)
    entries = [
        {
            "name": "d",
            "kind": "damaged",
            "folder": str(source),
            "split": "train",
            "dpi": 200,
            "damage": "heavy",
        }
    ]
    out = tmp_path / "out"
    listed = _list(tmp_path, entries)
    assert scoreboard.main(out, None, None, False, listed) == 0
    assert scoreboard.main(out, None, None, False, listed) == 0
    assert made == [(200, "heavy", ["a"])]
    assert calls[0][5] is True and str(calls[0][7]).endswith("reads")


def test_only_limits_the_corpora_and_an_unknown_name_is_refused(tmp_path):
    listed = _list(
        tmp_path,
        [
            {"name": "mutopia-file", "kind": "split", "folder": "x", "split": "train"},
            {"name": "other", "kind": "corpus", "folder": "y"},
        ],
    )
    assert len(scoreboard.corpora(listed, ["mutopia-file"])) == 1
    with pytest.raises(ValueError):
        scoreboard.corpora(listed, ["nope"])


def test_the_shipped_list_names_six_corpora():
    names = [entry["name"] for entry in scoreboard.corpora(scoreboard.DEFAULT_LIST, None)]
    assert names == [
        "mutopia-file",
        "mutopia-300-light",
        "mutopia-200-heavy",
        "mutopia-150-light",
        "library",
        "variety",
    ]
