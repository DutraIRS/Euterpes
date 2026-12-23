r"""Euterpes' silent commands (ADR 12): no-ops to LilyPond, read by Euterpes' parser.

``\euterpes-bars`` says where the bar lines of a line stand; the block that defines it for
LilyPond is written by :func:`ensure_block`.
"""

from fractions import Fraction
from pathlib import Path

import pytest

from euterpes import cli
from euterpes.core.lilypond import Document, Severity, parse
from euterpes.core.lilypond.extension_edits import ensure_block
from euterpes.core.lilypond.extensions import BARS, BEGIN, END, PLACES, block_text, numbers

FIXTURE = Path(__file__).parents[2] / "fixtures" / "scores" / "extensions.ly"
BLOCK = block_text([BARS])
BAR = "c'4 d' e' f' | "
PLACE = r"\once \override Score.NonMusicalPaperColumn.line-break-system-details #'((Y-offset . 10))"
MISSING = "LilyPond could not run this file: the block that defines \\euterpes-bars is missing"


def _score(music: str, block: str = BLOCK) -> Document:
    return parse(f'\\version "2.24.0"\n{block}\n{{ {music} }}\n')


def _problems(document: Document) -> list[str]:
    return [d.text() for d in document.diagnostics if d.severity is not Severity.INFO]


def test_the_bar_edges_of_a_line_are_read_where_it_begins():
    text = r'\euterpes-bars "12.5 27 40" ' + BAR * 3 + r'\break \euterpes-bars "30" ' + BAR
    document = _score(text)
    assert _problems(document) == []
    places = document.score.system_places
    assert [(p.position, p.bar_edges) for p in places] == [
        (Fraction(0), (12.5, 27.0, 40.0)),
        (Fraction(3), (30.0,)),
    ]
    assert places[0].y_offset is None
    assert len(list(document.score.events())) == 16  # no note is lost to the calls


def test_the_edges_join_the_place_the_file_gives_the_line_either_way_round():
    for order in (f'{PLACE} \\euterpes-bars "20 40"', f'\\euterpes-bars "20 40" {PLACE}'):
        document = _score(order + " " + BAR * 2)
        assert _problems(document) == []
        (place,) = document.score.system_places
        assert (place.y_offset, place.bar_edges) == (10.0, (20.0, 40.0)), order


def test_without_the_block_lilypond_could_not_run_the_file_so_check_fails(tmp_path):
    document = _score(r'\euterpes-bars "20 40" ' + BAR * 2, block="")
    assert _problems(document) == [MISSING]
    assert document.score.system_places[0].bar_edges == (20.0, 40.0)  # read all the same
    path = tmp_path / "bare.ly"
    path.write_text(document.text, encoding="utf-8")
    assert cli.main(["check", str(path)]) == 1


def test_a_command_this_euterpes_does_not_know_is_kept_as_written():
    later = "euterpes-later = #(define-void-function (text) (string?) #t)\n"
    document = _score(r'\euterpes-later "from a newer Euterpes" ' + BAR, block=BLOCK + later)
    assert [d.text() for d in document.diagnostics] == [
        "Kept as written but not shown: euterpes-later"
    ]
    assert len(list(document.score.events())) == 4


def test_bad_arguments_are_a_warning_and_place_nothing():
    for arguments in ('""', '"a b"', '"40 20"', '"0 20"', '"20 20"', '"20" "40"'):
        document = _score(f"\\euterpes-bars {arguments} " + BAR * 2)
        assert [d.severity for d in document.diagnostics] == [Severity.WARNING], arguments
        assert document.score.system_places == (), arguments


def test_the_places_of_the_notes_are_read_bar_by_bar_with_the_edges_and_the_line():
    block = block_text([BARS, PLACES])
    calls = [r'\euterpes-bars "20 40"', r'\euterpes-places "3 5.5 9 12 | "', PLACE]
    for order in (calls, calls[::-1]):
        document = _score(" ".join(order) + " " + BAR * 2, block=block)
        assert _problems(document) == []
        (place,) = document.score.system_places
        assert place.columns == ((3.0, 5.5, 9.0, 12.0), ())
        assert (place.y_offset, place.bar_edges) == (10.0, (20.0, 40.0))
    for arguments in ('"a b"', '"3 2"', '"3 9 | 8 12"', '"3" "4"'):
        document = _score(rf"\euterpes-places {arguments} " + BAR * 2, block=block)
        assert [d.severity for d in document.diagnostics] == [Severity.WARNING], arguments
        assert document.score.system_places == (), arguments


def test_a_count_that_is_not_the_bars_of_its_line_is_a_warning():
    first = _score(r'\euterpes-bars "20 40" ' + BAR * 3 + r"\break " + BAR)
    assert _problems(first) == ["\\euterpes-bars: bar lines given: 2; bars on the line: 3"]
    last = _score(BAR * 3 + r'\break \euterpes-bars "20" ' + BAR * 2)
    assert _problems(last) == ["\\euterpes-bars: bar lines given: 1; bars on the line: 2"]
    right = _score(r'\euterpes-bars "20 40 60" ' + BAR * 3 + r'\break \euterpes-bars "20" ' + BAR)
    assert _problems(right) == []
    unbroken = _score(r'\euterpes-bars "20 40" ' + BAR * 3)  # no \break: no line to count
    assert _problems(unbroken) == []


def test_a_call_outside_the_music_is_kept_and_places_nothing():
    document = parse(f'\\version "2.24.0"\n{BLOCK}\n\\euterpes-bars "20"\n{{ {BAR} }}\n')
    assert [d.text() for d in document.diagnostics] == [
        "Kept as written but not shown: euterpes-bars"
    ]
    assert document.score.system_places == ()
    assert len(list(document.score.events())) == 4


def test_the_block_is_written_after_the_version_once():
    spaced = '\\version "2.24.0"\n\n{ c4 }\n'
    edit = ensure_block(spaced, [BARS])
    assert edit is not None
    written = edit.apply(spaced)
    assert written == '\\version "2.24.0"\n\n' + BLOCK + "\n{ c4 }\n"
    assert ensure_block(written, [BARS]) is None
    assert _problems(parse(written.replace("{ c4 }", r'{ \euterpes-bars "20" c4 }'))) == []
    tight = '\\version "2.24.0"\n{ c4 }\n'
    assert ensure_block(tight, [BARS]).apply(tight) == '\\version "2.24.0"\n' + BLOCK + "\n{ c4 }\n"
    bare = "{ c4 }\n"
    assert ensure_block(bare, [BARS]).apply(bare) == BLOCK + "\n{ c4 }\n"
    unended = '\\version "2.24.0"'
    assert ensure_block(unended, [BARS]).apply(unended) == unended + "\n" + BLOCK + "\n"


def test_a_block_lacking_a_command_gets_it_and_keeps_what_it_holds():
    own = BEGIN + "\nmy-own = #(define-void-function (text) (string?) #t)\n" + END + "\n"
    text = '\\version "2.24.0"\n' + own + "\n{ c4 }\n"
    edit = ensure_block(text, [BARS])
    assert edit is not None
    written = edit.apply(text)
    assert written.index("my-own =") < written.index("euterpes-bars =") < written.index(END)
    assert written.count(BEGIN) == written.count(END) == 1
    assert ensure_block(written, [BARS]) is None
    with pytest.raises(ValueError, match="euterpes-nothing"):
        ensure_block(text, ["euterpes-nothing"])


def test_numbers_are_separated_by_spaces_and_nothing_else():
    assert numbers("12 27.5  -3") == (12.0, 27.5, -3.0)
    assert numbers("") == ()
    assert numbers("12, 27") is None
    assert numbers("1e3") is None
    assert numbers("nan") is None


def test_the_fixture_holds_the_block_as_euterpes_writes_it():
    text = FIXTURE.read_text(encoding="utf-8")
    assert block_text([BARS, PLACES]) in text
    assert ensure_block(text, [BARS]) is None
    (place,) = parse(text).score.system_places
    assert place.bar_edges == (24.0, 48.0)
