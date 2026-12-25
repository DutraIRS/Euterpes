"""Staves and boxes of words read side by side: each answer where it belongs."""

import sys
import threading
import time
import types

import pytest

from euterpes.omr_staves import (
    THREADS_VARIABLE,
    SideBySide,
    at_once,
    share_processors,
    shared,
    side_by_side,
    triangles_of,
)


@pytest.fixture(autouse=True)
def two_at_once(monkeypatch):
    monkeypatch.setenv(THREADS_VARIABLE, "4")


@pytest.mark.parametrize(("threads", "together"), [("1", 1), ("2", 1), ("4", 2), ("32", 4)])
def test_half_as_many_are_read_at_once_as_there_are_threads(monkeypatch, threads, together):
    monkeypatch.setenv(THREADS_VARIABLE, threads)
    assert at_once() == together


def test_the_answers_come_in_the_order_asked_for():
    def slow_first(number):
        time.sleep(0.05 if number == 0 else 0)
        return number

    assert list(side_by_side(slow_first, range(6))) == list(range(6))


def test_two_are_worked_on_at_the_same_time():
    both_here = threading.Barrier(2, timeout=10)
    assert list(side_by_side(lambda _each: both_here.wait() >= 0, range(4))) == [True] * 4


def test_what_is_not_begun_when_one_fails_is_left_alone():
    begun = []

    def work(number):
        begun.append(number)
        time.sleep(0.02)
        raise ValueError(number)

    with pytest.raises(ValueError, match="0"):
        list(side_by_side(work, range(50)))
    assert len(begun) < 10


def _homr(read):
    """A ``parse_staffs`` as homr's: it asks for each staff, and skips those with nothing read."""

    def parse_staffs(staves, end):
        return [read_staff(staff, end=end) for staff in staves]

    read_staff = SideBySide(read, lambda: done.append(len(done)))
    done = []
    return read_staff, parse_staffs, done


def test_homr_is_given_each_staffs_own_answer_page_after_page():
    read_staff, parse_staffs, done = _homr(lambda staff, end: [staff, end])
    assert read_staff.all_of(parse_staffs, "abc", end="|") == [["a", "|"], ["b", "|"], ["c", "|"]]
    assert read_staff.all_of(parse_staffs, "d", end="") == [["d", ""]]
    assert done == [0, 1, 2, 3]


def test_a_reading_that_is_stopped_after_a_staff_reads_no_further():
    begun = []

    def stop():
        raise KeyboardInterrupt

    read_staff = SideBySide(lambda staff: begun.append(staff) or time.sleep(0.02), stop)
    with pytest.raises(KeyboardInterrupt):
        read_staff.all_of(lambda staves: [read_staff(staff) for staff in staves], range(50))
    assert len(begun) < 10


class _Reader:
    """homr's ``Staff2Score``: what goes in and out of a model is bound to one place."""

    made = 0

    def __init__(self, config):
        type(self).made += 1
        session = types.SimpleNamespace(io_binding=object)
        self.session = session
        self.encoder = types.SimpleNamespace(generate=self._taken_in)
        self.decoder = types.SimpleNamespace(net=session, io_binding=object())
        self.within, self.crowded = [], False

    def _taken_in(self, image):
        self.within.append(image)
        time.sleep(0.02)
        self.crowded |= len(self.within) > 1
        self.within.pop()
        return self.crowded

    def predict(self, both_here):
        both_here.wait()
        return self.session, self.decoder.io_binding, self.encoder.generate("staff")


def test_threads_share_the_models_with_places_of_their_own_and_one_picture_at_a_time():
    make = shared(_Reader)
    both_here = threading.Barrier(2, timeout=10)
    answers = list(side_by_side(lambda _each: make("config").predict(both_here), range(2)))
    assert _Reader.made == 1
    (session, first, _), (same_session, second, _) = answers
    assert session is same_session
    assert first is not second
    assert not any(crowded for *_, crowded in answers)


@pytest.mark.parametrize(("told", "asked", "threads"), [("3", 0, 3), ("3", 1, 1), ("", 0, 0)])
def test_a_model_that_waits_leaves_the_processors_to_the_others(monkeypatch, told, asked, threads):
    made = []

    class Options:
        intra_op_num_threads = 0

        def __init__(self):
            self.entries = {}

        def add_session_config_entry(self, name, value):
            self.entries[name] = value

    class Session:
        def __init__(self, path, sess_options=None, providers=None):
            made.append((path, sess_options, providers))

    runtime = types.SimpleNamespace(InferenceSession=Session, SessionOptions=Options)
    monkeypatch.setitem(sys.modules, "onnxruntime", runtime)
    monkeypatch.setenv(THREADS_VARIABLE, told)
    share_processors()
    own = Options()
    own.intra_op_num_threads = asked
    Session("given", own, providers=["CPU"])
    Session("without")
    assert [(path, providers) for path, _own, providers in made] == [
        ("given", ["CPU"]),
        ("without", None),
    ]
    assert made[0][1] is own and own.intra_op_num_threads == threads
    for _path, options, _providers in made:
        assert options.entries == {"session.intra_op.allow_spinning": "0"}


def test_a_point_is_in_the_triangle_homr_finds():
    """All triangles asked at once say what homr's own search, one after the other, says."""
    np = pytest.importorskip("numpy")
    homr = pytest.importorskip("homr.staff_dewarping")
    drawn = np.random.default_rng(7)
    grid = [(x * 40, y * 12) for x in range(12) for y in range(7)]
    bent = np.array(grid, dtype=np.float32) + drawn.uniform(-3, 3, (len(grid), 2))
    triangles = homr.DelaunayTriangulation(bent)
    among = drawn.uniform((-20, -20), (480, 100), (300, 2)).astype(np.float32)
    points = np.concatenate([among, triangles.points])  # a corner is in several triangles
    found = triangles_of(triangles, points)
    assert found.tolist() == triangles.find_simplex(points).tolist()
    assert -1 in found
    assert len(set(found.tolist())) > 50


def test_a_flat_triangle_holds_no_point():
    np = pytest.importorskip("numpy")
    flat = types.SimpleNamespace(
        points=np.array([(0, 0), (1, 1), (2, 2), (0, 2)], dtype=np.float32),
        simplices=np.array([(0, 1, 2), (0, 2, 3)]),
    )
    assert triangles_of(flat, np.array([(0.5, 0.5), (1, 1.5), (5, 0)])).tolist() == [1, 1, -1]
    flat.simplices = None
    assert triangles_of(flat, np.array([(0.5, 0.5)])).tolist() == [-1]
