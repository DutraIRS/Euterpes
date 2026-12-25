"""The beams the true file is given: those of the LilyPond that engraved the page."""

from pathlib import Path

import pytest

from euterpes.core.engraving.notation import score_beams
from euterpes.core.lilypond import parse
from tools.accuracy import omr_accuracy
from tools.accuracy.page_beams import as_engraved, engraver_of, rule_of


def _pdf(version: str) -> bytes:
    return f"%PDF-1.4 << /Creator (LilyPond {version}) >>".encode()


def _beams(source: str, version: str) -> list[int]:
    """How many notes each beam joins in the page a version made of a source."""
    (score,), untold = as_engraved([parse(source).score], _pdf(version), source)
    assert not untold
    return [len(beam) for beam in score_beams(score)]


def test_the_version_is_the_one_the_pdf_names():
    """A PDF of LilyPond 2.6 names no number: the source's stands in."""
    assert engraver_of(_pdf("2.10.33"), r'\version "2.18.0"') == (2, 10, 33)
    assert engraver_of(b"/Creator (LilyPond)", r'\version "2.6.3"') == (2, 6, 3)
    assert engraver_of(b"/Creator (GPL Ghostscript)", r'\version "2.6.3"') is None


EIGHTHS = r"{ \time 3/4 c'8 d' e' f' g' a' }"
SIXTEENTHS = r"{ \time 4/4 c'8 c' c'16 c' c' c' c'8 c' c' c' }"


@pytest.mark.parametrize(
    ("source", "version", "sizes"),
    [
        (EIGHTHS, "2.24.0", [6]),
        (EIGHTHS, "2.10.33", [6]),
        (r"{ \time 4/4 c'8 c' c' c' c' c' c' c' }", "2.10.33", [4, 4]),
        (SIXTEENTHS, "2.10.33", [2, 4, 4]),
        (SIXTEENTHS, "2.24.0", [2, 4, 4]),
        (r"{ \time 2/2 c'8 c' c' c' c' c' c' c' }", "2.10.33", [4, 4]),
        (r"{ \time 5/8 c'8 c' c' c' c' }", "2.12.3", [3, 2]),
        (r"{ \time 2/4 c'8 c' c' c' }", "2.10.33", [2, 2]),
        (r"{ \time 4/4 c'8 c' c' c'16 c' c'2 }", "2.10.33", [5]),
        (r"{ \time 4/4 c'8 c' c' c'16 c' c'2 }", "2.24.0", [2, 3]),
        (r"{ \time 6/8 c'32 c' c' c' c'8 c' c'4. }", "2.12.3", [4, 2]),
        (r"{ \time 6/8 c'32 c' c' c' c'8 c' c'4. }", "2.24.0", [6]),
    ],
)
def test_beams_follow_the_version(source, version, sizes):
    """The same notes are beamed by the tables of the version that made the page."""
    assert _beams(source, version) == sizes


def test_hand_written_beams_are_the_same_in_every_version():
    """Only the beams of the metre changed."""
    source = r"{ \time 2/4 c'8[ c' c'] c' }"
    assert _beams(source, "2.10.33") == _beams(source, "2.24.0") == [3]


def test_the_settings_of_an_old_file_are_heard():
    """An old file may end beams at places of its own."""
    own = r"""{ #(override-auto-beam-setting '(end * * 3 4) 1 4) \time 3/4 c'8 d' e' f' g' a' }"""
    (score,), untold = as_engraved([parse(EIGHTHS).score], _pdf("2.10.33"), own)
    assert not untold
    assert [len(beam) for beam in score_beams(score)] == [2, 4]
    beat = r"\set beatLength = #(ly:make-moment 1 4)"
    assert not isinstance(rule_of((2, 10, 33), beat), str)


@pytest.mark.parametrize(
    ("version", "source"),
    [
        ((2, 13, 10), ""),
        ((2, 4, 0), ""),
        ((2, 12, 3), r"\set beatGrouping = #'(2 3)"),
        ((2, 10, 33), "#(override-auto-beam-setting '(end 1 8 * *) 1 4)"),  # for any metre
    ],
)
def test_a_rule_that_is_not_known_is_said_so(version, source):
    """A version or a setting that is not known gives a reason, not a guess."""
    assert "LilyPond" in str(rule_of(version, source))
    assert isinstance(rule_of(version, source), str)


def test_beams_that_cannot_be_told_are_left_out_of_the_count(tmp_path: Path):
    """They count neither as missed nor as invented, and the JSON file says why."""
    piece = tmp_path / "old"
    piece.mkdir()
    (piece / "old.ly").write_text(r"{ c'8 d' e' f' g'2 }", encoding="utf-8")
    (piece / "old-a4.pdf").write_bytes(_pdf("2.13.10"))
    truth = omr_accuracy.truth_of(piece)
    read = omr_accuracy.parse_read(r"{ c'8 d' e' f' g'2 }")
    assert omr_accuracy._marks_scored(truth, read)["beam"] == (0, 0, 0)
    assert omr_accuracy._marks_scored(truth, read)["slur"] == (0, 0, 0)
    ((reason, beams),) = omr_accuracy._untold(truth).items()
    assert "2.13.10" in reason and beams == 1
