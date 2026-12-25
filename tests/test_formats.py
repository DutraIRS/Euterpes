"""What is written to disk, frozen at the first beta (v0.9.0).

The files in ``fixtures/formats`` are as 0.9.0 writes them, and every later version must read
them. A change that breaks one of these tests needs a migration: give the format its next
number, read the old one, and add a fixture for the new one beside the old.
"""

import json
import shutil
from pathlib import Path

from euterpes import settings
from euterpes.core import take as takes
from euterpes.core.files import write_safely
from euterpes.core.library import METADATA_FORMAT
from euterpes.services.library import Library
from euterpes.services.progress import FILE_NAME, Progress
from euterpes.services.takes import TakeStore

FORMATS = Path(__file__).parent / "fixtures" / "formats"


def _kept(name: str) -> str:
    return (FORMATS / name).read_text(encoding="utf-8")


def test_a_library_piece_of_0_9_0_is_read(tmp_path):
    folder = tmp_path / "Baroque" / "bach-minuet"
    folder.mkdir(parents=True)
    shutil.copy(FORMATS / "metadata.json", folder / "metadata.json")
    [(parts, piece)] = Library(tmp_path).entries()
    assert parts == ("Baroque",)
    assert (piece.title, piece.composer, piece.catalogue) == ("Minuet", "Bach", "BWV Anh. 114")
    assert piece.formats == {"ly", "mid"} and piece.character == ("calm",)
    assert piece.to_mapping() == json.loads(_kept("metadata.json"))
    assert METADATA_FORMAT == 1


def test_a_piece_without_a_format_number_is_read_and_keeps_what_others_added(tmp_path):
    folder = tmp_path / "bach-minuet"
    folder.mkdir()
    (folder / "metadata.json").write_text(
        json.dumps({"slug": "bach-minuet", "title": "Minuet", "composer": "Bach", "mine": 1}),
        encoding="utf-8",
    )
    new = Library(tmp_path).rename_piece("bach-minuet", "Minuet in G")
    data = json.loads((tmp_path / new / "metadata.json").read_text(encoding="utf-8"))
    assert (data["title"], data["mine"], data["format"]) == ("Minuet in G", 1, 1)


def test_the_practice_history_of_0_9_0_is_read(tmp_path):
    shutil.copy(FORMATS / FILE_NAME, tmp_path / FILE_NAME)
    assert Progress(tmp_path).suggestions(None)
    assert json.loads(_kept(FILE_NAME))["version"] == 1


def test_a_later_versions_practice_history_is_left_alone(tmp_path):
    later = json.dumps({"version": 2, "anything": []})
    (tmp_path / FILE_NAME).write_text(later, encoding="utf-8")
    progress = Progress(tmp_path)
    progress._save()
    assert (tmp_path / FILE_NAME).read_text(encoding="utf-8") == later


def test_an_unreadable_practice_history_is_set_aside_not_lost(tmp_path):
    (tmp_path / FILE_NAME).write_text("{half", encoding="utf-8")
    Progress(tmp_path)
    assert (tmp_path / "practice-progress.unreadable").read_text(encoding="utf-8") == "{half"


def test_a_recording_of_0_9_0_is_read(tmp_path):
    folder = tmp_path / "Minuet" / "2026-11-30 10.00.00"
    folder.mkdir(parents=True)
    shutil.copy(FORMATS / "take.json", folder / "take.json")
    store = TakeStore(tmp_path)
    [kept] = store.kept()
    take = store.load(kept.folder)
    assert (kept.name, kept.created, kept.duration) == (take.name, take.created, take.duration)
    assert take.title == "Minuet" and take.name and take.marks and take.keys and take.sounds
    assert json.loads(json.dumps(takes.to_data(take))) == json.loads(_kept("take.json"))
    assert takes.FORMAT == 1


def test_no_preference_of_0_9_0_is_gone_or_changed_its_kind():
    """A new preference may be added; add it to the fixture when the format is next frozen."""
    for key, kind in json.loads(_kept("settings.json")).items():
        assert key in settings.DEFAULTS, f"{key} is gone: migrate what people had stored"
        assert type(settings.DEFAULTS[key]).__name__ == kind, f"{key} changed its kind"


def test_a_file_is_written_whole_or_not_at_all(tmp_path, monkeypatch):
    path = tmp_path / "score.ly"
    write_safely(path, "{ c''4 }\n")
    assert path.read_bytes() == b"{ c''4 }\n"

    def full(*_arguments):
        raise OSError("No space left on device")

    monkeypatch.setattr("euterpes.core.files.os.replace", full)
    try:
        write_safely(path, "{ d''4 }\n")
    except OSError:
        pass
    else:
        raise AssertionError("the failure must be said")
    assert path.read_bytes() == b"{ c''4 }\n"
    assert [file.name for file in tmp_path.iterdir()] == ["score.ly"]
