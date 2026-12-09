"""Work that takes a while, done on a worker thread so the window never freezes.

:func:`run_in_background` runs a function on Qt's thread pool and hands its result, or the error
it raised, back to a callback on the interface thread. Running tasks are kept until they finish,
so nothing is collected half-way; there are never more than a few at once.
"""

from __future__ import annotations

import contextlib
import logging
from collections.abc import Callable

from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal

log = logging.getLogger(__name__)

_running: set[Task] = set()


class _Signals(QObject):
    finished = Signal(object)


class Task(QRunnable):
    """A function run on a worker thread; its result, or its error, is emitted when done."""

    def __init__(self, work: Callable[[], object]) -> None:
        super().__init__()
        self.setAutoDelete(False)
        self._work = work
        self.signals = _Signals()

    def run(self) -> None:
        """Do the work and hand over what came of it."""
        try:
            result: object = self._work()
        except Exception as error:  # every failure goes back to the interface thread
            log.info("Background work failed", exc_info=True)
            result = error
        with contextlib.suppress(RuntimeError):  # the program has quit: nobody is left to tell
            self.signals.finished.emit(result)


def run_in_background(work: Callable[[], object], done: Callable[[object], None]) -> Task:
    """Run ``work`` on a worker thread, then call ``done`` with its result or error."""
    task = Task(work)

    def finish(result: object) -> None:
        _running.discard(task)
        done(result)

    task.signals.finished.connect(finish)
    _running.add(task)
    QThreadPool.globalInstance().start(task)
    return task


def wait_for_background(milliseconds: int = 30000) -> bool:
    """Wait until every task has finished, as tests and closing the program need."""
    return QThreadPool.globalInstance().waitForDone(milliseconds)
