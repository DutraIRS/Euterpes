r"""The files a score names with ``\include`` go with a copy of it."""

from pathlib import Path

import pytest

from euterpes.core.lilypond.parser import MAX_INCLUDED
from euterpes.services.includes import included_files, with_includes


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    for name, text in {
        "parts/tune.ily": '\\include "bars.ily"\ntune = { \\bars c\'4 } % the end',
        "parts/bars.ily": "\ufeffbars = { d'2. }\n",
        "names.ly": "naïve = { e'1 }\n",
    }.items():
        path = tmp_path / "score" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp_path / "score"


def test_included_files_are_written_in_their_places(folder: Path):
    text = '\\include "english.ly" % not a file\n\\include  "parts/tune.ily"{ \\tune }\n'
    assert with_includes(text, folder) == (
        '\\include "english.ly" % not a file\n'
        "bars = { d'2. }\n\n\ntune = { \\bars c'4 } % the end\n{ \\tune }\n"
    )
    assert included_files(text, folder) == [
        (folder / "parts" / name).resolve() for name in ("tune.ily", "bars.ily")
    ]


@pytest.mark.parametrize(
    "named", ["missing.ily", "//elsewhere/share/tune.ily", "", "articulate.ly", "{names}"]
)
def test_what_is_not_the_scores_own_stays_as_written(folder: Path, named: str):
    absolute = (folder / "names.ly").as_posix()
    text = "{ c'1 }\n\\include \"" + named.format(names=absolute) + '"\n% \\include "names.ly"\n'
    assert with_includes(text, folder) == text
    assert included_files(text, folder) == []


def test_a_file_outside_the_folder_is_not_one_to_copy_into_another(folder: Path):
    text = '\\include "../score/names.ly"\\include "../beside.ily"'
    (folder.parent / "beside.ily").write_text("a = 1", encoding="utf-8")
    assert "a = 1" in with_includes(text, folder)
    assert included_files(text, folder) == [(folder / "names.ly").resolve()]


def test_files_that_include_each_other_come_to_an_end(folder: Path):
    (folder / "a.ily").write_text('\\include "b.ily" \\include "b.ily"', encoding="utf-8")
    (folder / "b.ily").write_text('{ c } \\include "a.ily"', encoding="utf-8")
    assert with_includes('\\include "a.ily"', folder).count("{ c }") == 2
    many = '\\include "names.ly"\n' * (MAX_INCLUDED + 5)
    assert with_includes(many, folder).count("\\include") == 5
