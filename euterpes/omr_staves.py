"""The staves of a page, and its words, read side by side, and the processors shared among them.

homr reads a page's staves one after the other, and reading one is a long row of small steps that
keep hardly more than one processor busy. Here homr is first asked which staves it reads, these are
read several at a time, and homr is then given each answer in its own order: what a staff is read
as does not change, only when. The boxes of words found on a page are read so too.
"""

from __future__ import annotations

import copy
import os
import threading
from collections import deque
from collections.abc import Callable, Generator, Iterable
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from typing import Any

THREADS_VARIABLE = "EUTERPES_OMR_THREADS"
"""How many threads each model may use in a worker that shares the computer with others."""

MOST_AT_ONCE = 4
"""The most that is read at once: past it they wait for the memory, not for a processor."""

NO_ROOM = 1e-10
"""homr's own bound for a triangle without an inside, and for a point on a triangle's edge."""


def at_once() -> int:
    """How many staves or boxes to read at once.

    Half as many as there are threads to use: they are mostly two to a core, and reading keeps a
    core's arithmetic busy.
    """
    threads = int(os.environ.get(THREADS_VARIABLE) or 0) or os.cpu_count() or 1
    return max(1, min(MOST_AT_ONCE, threads // 2))


def share_processors() -> None:
    """Have the models made from now on leave a processor free when they have nothing for it.

    onnxruntime has the threads of a model that waits for its next step turn round and round
    meanwhile, to be quick to begin: with several models at work these take the processors from
    one another. Each model also has as many threads as the computer has cores; readers that run
    side by side are told how many to use by :data:`THREADS_VARIABLE`, unless a model asks for its
    own number.
    """
    import onnxruntime

    count = int(os.environ.get(THREADS_VARIABLE) or 0)
    made = onnxruntime.InferenceSession.__init__

    def sharing(self: Any, path: Any, sess_options: Any = None, *args: Any, **kwargs: Any) -> None:
        options = sess_options or onnxruntime.SessionOptions()
        options.add_session_config_entry("session.intra_op.allow_spinning", "0")
        if count > 0 and not options.intra_op_num_threads:
            options.intra_op_num_threads = count
        made(self, path, options, *args, **kwargs)

    onnxruntime.InferenceSession.__init__ = sharing


def side_by_side[Item, Answer](
    work: Callable[[Item], Answer], items: Iterable[Item]
) -> Generator[Answer, None, None]:
    """What ``work`` makes of each item, in order, several of them worked on at a time.

    Whoever stops asking, or an item that fails, has those not yet begun left alone.
    """
    pool = ThreadPoolExecutor(at_once(), "reading")
    try:
        yield from pool.map(work, items)
    finally:
        pool.shutdown(cancel_futures=True)


class SideBySide:
    """What homr calls to read a staff, given the answers of all of a page's staves at once.

    Args:
        read: homr's own ``parse_staff_image``.
        done: Called after each staff, by the thread that called :meth:`all_of`; what it raises
            stops the reading.
    """

    def __init__(self, read: Callable[..., Any], done: Callable[[], None]) -> None:
        self._read, self._done = read, done
        self._asked: list[Callable[[], Any]] = []
        self._answers: deque[Any] | None = None

    def __call__(self, *args: Any, **kwargs: Any) -> Any:
        """What a staff is read as: nothing the first time round, when it is only noted."""
        if self._answers is not None:
            return self._answers.popleft()
        self._asked.append(partial(self._read, *args, **kwargs))
        return []

    def all_of(self, parse_staffs: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
        """What homr's ``parse_staffs`` gives for these arguments."""
        self._asked, self._answers = [], None
        parse_staffs(*args, **kwargs)
        answers: deque[Any] = deque()
        for answer in side_by_side(lambda staff: staff(), self._asked):
            answers.append(answer)
            self._done()
        self._answers = answers
        return parse_staffs(*args, **kwargs)


def triangles_of(triangulation: Any, points: Any) -> Any:
    """The first triangle each point is in, by its number; -1 for a point in none.

    What homr's own ``DelaunayTriangulation.find_simplex`` finds, by the same sums: it asks one
    triangle after the other, over a million times for a page, and holds up the staves read beside
    this one meanwhile. Here all the triangles are asked at once.
    """
    import numpy as np

    points = np.atleast_2d(points)
    if triangulation.simplices is None or not len(triangulation.simplices):
        return np.full(len(points), -1, dtype=np.int32)
    corners = triangulation.points[triangulation.simplices]
    (x0, y0), (x1, y1), (x2, y2) = (corners[:, corner].T for corner in range(3))
    size = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
    flat = np.abs(size) < NO_ROOM
    size = np.where(flat, np.float32(1), size)
    found = np.full(len(points), -1, dtype=np.int32)
    for index, (x, y) in enumerate(points):
        a = ((y1 - y2) * (x - x2) + (x2 - x1) * (y - y2)) / size
        b = ((y2 - y0) * (x - x2) + (x0 - x2) * (y - y2)) / size
        inside = ~flat & (a >= -NO_ROOM) & (b >= -NO_ROOM) & (1 - a - b >= -NO_ROOM)
        first = int(inside.argmax())
        if inside[first]:
            found[index] = first
    return found


def shared(make: Callable[..., Any]) -> Callable[..., Any]:
    """The maker of homr's staff reader, its models loaded once and used by several threads.

    A staff's picture is taken in by one model, which keeps every processor busy and a third of a
    gigabyte: one staff at a time. The words that come of it are spelled out by another, whose
    small steps several threads may run at once, given places of their own for what goes in and
    comes out: homr binds these to one place a model.
    """
    lock = threading.Lock()
    made: list[_EachItsOwn] = []

    def reader(*args: Any, **kwargs: Any) -> _EachItsOwn:
        with lock:
            if not made:
                made.append(_EachItsOwn(make(*args, **kwargs)))
        return made[0]

    return reader


class _EachItsOwn:
    """homr's staff reader for any thread."""

    def __init__(self, reader: Any) -> None:
        self._reader = copy.copy(reader)
        self._reader.encoder = _OneAtATime(reader.encoder)
        self._own = threading.local()

    def predict(self, image: Any) -> Any:
        if not hasattr(self._own, "reader"):
            self._own.reader = own = copy.copy(self._reader)
            own.decoder = copy.copy(own.decoder)
            own.decoder.io_binding = own.decoder.net.io_binding()
        return self._own.reader.predict(image)


class _OneAtATime:
    """homr's ``Encoder``, for one thread at a time."""

    def __init__(self, encoder: Any) -> None:
        self._encoder = encoder
        self._free = threading.Lock()

    def generate(self, image: Any) -> Any:
        with self._free:
            return self._encoder.generate(image)
