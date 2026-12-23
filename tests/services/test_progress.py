"""The practice history file: merged per piece, bounded, private and forgettable."""

import json
from pathlib import Path

from euterpes.core.practice import Verdict
from euterpes.services.progress import FILE_NAME, MAX_PIECES, Progress
from tests.builders import simple_score


def leapy():
    return simple_score(" ".join(["C4:1/4 D4:1/4 B4:1/4 C5:1/4"] * 6))


def leap_verdicts(built):
    """Wrong on every note that leaps from the one before (the third of each four)."""
    ids = [event.id for event in built.staves[0].voices[0].events]
    return [
        (i, Verdict.WRONG if index % 4 == 2 else Verdict.CORRECT) for index, i in enumerate(ids)
    ]


def test_runs_merge_and_give_suggestions_after_a_restart(tmp_path):
    built = leapy()
    progress = Progress(tmp_path)
    assert progress.suggestions(built) == []
    for _ in range(2):
        progress.record(built, leap_verdicts(built))
    found = Progress(tmp_path).suggestions(built)
    assert found and found[0].message.startswith("Leaps")


def test_a_run_of_another_piece_still_gives_overall_advice(tmp_path):
    progress = Progress(tmp_path)
    built = leapy()
    for _ in range(2):
        progress.record(built, leap_verdicts(built))
    other = simple_score("C4:1/4")
    assert progress.suggestions(other)[0].message.startswith("Leaps")
    assert progress.suggestions(None)[0].message.startswith("Leaps")


def test_the_file_holds_counts_and_no_names(tmp_path):
    built = simple_score("C4:1/4 A4:1/4", header=(("title", "Secret Title"),))
    Progress(tmp_path).record(built, [(0, Verdict.CORRECT), (1, Verdict.WRONG)])
    text = (tmp_path / FILE_NAME).read_text(encoding="utf-8")
    assert "Secret" not in text
    assert json.loads(text)["version"] == 1


def test_forgetting_deletes_the_file_and_the_advice(tmp_path):
    built = leapy()
    progress = Progress(tmp_path)
    for _ in range(2):
        progress.record(built, leap_verdicts(built))
    progress.forget()
    assert not (tmp_path / FILE_NAME).exists()
    assert progress.suggestions(built) == []
    assert Progress(tmp_path).suggestions(built) == []


def test_only_the_newest_pieces_are_kept(tmp_path):
    progress = Progress(tmp_path)
    for number in range(MAX_PIECES + 20):
        progress.record(simple_score(" ".join(["C4:1/4"] * (number + 1))), [(0, Verdict.WRONG)])
    data = json.loads((tmp_path / FILE_NAME).read_text(encoding="utf-8"))
    assert len(data["pieces"]) == MAX_PIECES


def test_a_damaged_file_is_ignored_and_replaced(tmp_path):
    (tmp_path / FILE_NAME).write_text("{not json", encoding="utf-8")
    progress = Progress(tmp_path)
    assert progress.suggestions(None) == []
    progress.record(simple_score("C4:1/4"), [(0, Verdict.CORRECT)])
    assert json.loads((tmp_path / FILE_NAME).read_text(encoding="utf-8"))["version"] == 1


def test_a_history_another_program_has_hold_of_is_not_written_over(tmp_path, monkeypatch):
    first = Progress(tmp_path)
    built = leapy()
    for _run in range(2):
        first.record(built, leap_verdicts(built))
    kept = (tmp_path / FILE_NAME).read_text(encoding="utf-8")

    def held(*_args, **_kwargs):
        raise PermissionError(13, "Permission denied")

    with monkeypatch.context() as during:
        during.setattr(Path, "read_text", held)
        second = Progress(tmp_path)
    second.record(built, leap_verdicts(built))
    assert (tmp_path / FILE_NAME).read_text(encoding="utf-8") == kept


def test_a_run_with_no_judged_notes_is_not_recorded(tmp_path):
    Progress(tmp_path).record(simple_score("C4:1/4"), [])
    assert not (tmp_path / FILE_NAME).exists()
