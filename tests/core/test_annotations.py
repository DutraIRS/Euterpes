from __future__ import annotations

import itertools

import pytest

from euterpes.core.annotations import Annotation, tightened, written_lines, written_together
from euterpes.services.session import Session


def test_annotation_round_trip_with_score(tmp_path):
    score = tmp_path / "score.ly"
    session = Session('\\version "2.24.0"\n{ c\' }\n')
    session.annotations = [Annotation(0, "text", ((4.0, 8.0),), "hello")]
    session.save(score)

    loaded = Session()
    loaded.open(score)

    assert loaded.annotations == session.annotations
    assert loaded.dirty is False


def test_a_score_without_annotations_has_no_file_beside_it(tmp_path):
    score = tmp_path / "score.ly"
    session = Session("{ c' }\n")
    session.save(score)
    sidecar = tmp_path / "score.ly.annotations.json"
    assert not sidecar.exists()

    session.annotations = [Annotation(0, "text", ((4.0, 8.0),), "hello")]
    session.save(score)
    assert sidecar.exists()

    session.annotations = []  # all taken away again
    session.save(score)
    assert not sidecar.exists()


def test_invalid_sidecar_does_not_replace_open_score(tmp_path):
    path = tmp_path / "bad.ly"
    path.write_text("{ c' }", encoding="utf-8")
    (tmp_path / "bad.ly.annotations.json").write_text("{", encoding="utf-8")
    session = Session("{ d' }")

    with pytest.raises(ValueError, match="invalid annotations"):
        session.open(path)
    assert session.text == "{ d' }"
    assert session.path is None


def _note_of(session):
    """The letter, as a step from 0 for C, of the note the first annotation is on."""
    anchor = session.annotations[0].anchor
    return next(e for e in session.document.score.events() if e.id == anchor).notes[0].pitch.step


def _marked(session, step):
    """Put an annotation on the first note of that letter."""
    event = next(e for e in session.document.score.events() if e.notes[0].pitch.step == step)
    session.annotations = [Annotation(0, "text", ((4.0, 8.0),), "here", anchor=event.id)]


def test_an_annotation_stays_with_its_note_when_music_is_added_before_it(tmp_path):
    path = tmp_path / "score.ly"
    session = Session("{ c'4 d' e' f' }\n")
    session.save(path)
    _marked(session, 2)
    session.save()

    session.set_text("{ g'4 a' c'4 d' e' f' }\n")
    assert _note_of(session) == 2
    session.set_text("{ c'4 d' e' f' }\n")
    assert _note_of(session) == 2
    assert not session.dirty  # back to what was saved

    session.set_text("{ g'4 c'4 d' e' f' }\n")
    session.save()
    reopened = Session()
    reopened.open(path)
    assert _note_of(reopened) == 2


def test_an_annotation_taken_back_after_edits_goes_to_its_note():
    session = Session("{ c'4 d' e' f' }\n")
    _marked(session, 3)
    before = session.marks()
    session.annotations = []
    session.set_text("{ b4 a c'4 d' e' f' }\n")
    session.restore_marks(before)
    assert _note_of(session) == 3


def test_an_annotation_keeps_its_note_through_text_half_typed():
    session = Session("{ c'4 d' e' f' }\n")
    _marked(session, 2)
    session.set_text("{ \\tuplet c'4 d' e' f' }\n")
    other = Annotation(1, "text", ((1.0, 1.0),), "added meanwhile")
    session.annotations = [*session.annotations, other]
    session.set_text("{ g'4 c'4 d' e' f' }\n")
    assert _note_of(session) == 2


def _stroke(number, left, top, right, bottom, pane=0):
    return Annotation(number, "ink", ((left, top), (right, bottom)), pane=pane)


def test_strokes_written_close_together_are_one_piece_of_writing():
    letters = [_stroke(0, 0, 0, 1, 2), _stroke(1, 2, 0, 3, 2), _stroke(2, 4.5, 0, 6, 2)]
    elsewhere = [_stroke(3, 30, 0, 31, 2), _stroke(4, 0, 12, 1, 14), _stroke(5, 0, 0, 1, 2, pane=1)]
    label = Annotation(6, "text", ((0.0, 0.0),), "not a stroke")
    together = written_together([*letters, *elsewhere, label], 0)
    assert sorted(item.number for item in together) == [0, 1, 2]
    assert written_together([label], 6) == []


def test_writing_is_read_line_by_line_and_a_dot_stays_with_its_line():
    strokes = [
        _stroke(0, 0, 3.0, 1, 5.0),  # the second line
        _stroke(1, 0, 0.0, 1, 2.0),
        _stroke(2, 2, 0.0, 3, 2.0),
        _stroke(3, 2, -0.5, 2.1, -0.4),  # a dot over a letter of the first
    ]
    lines = written_lines(strokes)
    assert [sorted(item.number for item in line) for line in lines] == [[1, 2, 3], [0]]


def _letters(*left_edges, height=4.0, width=1.0):
    return [
        Annotation(n, "ink", ((x, 0.0), (x + width, height)))
        for n, x in enumerate(left_edges)
    ]


def test_sparse_writing_has_its_letter_gaps_closed_and_its_spaces_kept():
    strokes = _letters(0.0, 4.0, 8.0, 12.0, 24.0, 28.0)  # gaps of 3 spaces, one of 11
    moved = tightened(strokes)
    lefts = [min(x for x, _y in s.points) for s in moved]
    gaps = [b - (a + 1.0) for a, b in itertools.pairwise(lefts)]
    assert gaps[:3] == pytest.approx([0.6] * 3) and gaps[4] == pytest.approx(0.6)
    assert gaps[3] == pytest.approx(1.6)  # a space between words


def test_ordinary_writing_is_left_as_it_is():
    strokes = _letters(0.0, 1.5, 3.0, 4.5)
    assert tightened(strokes) == strokes
    assert tightened([]) == []
