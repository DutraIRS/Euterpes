"""Waiting for what a window does a moment later, for as long as a busy machine takes."""

import time
from collections.abc import Callable

from PySide6.QtWidgets import QApplication


def wait_until(qt: QApplication, condition: Callable[[], bool], seconds: float = 10.0) -> bool:
    """Run the event loop until the condition holds. Returns whether it did within the time."""
    end = time.monotonic() + seconds
    while not condition() and time.monotonic() < end:
        qt.processEvents()
        time.sleep(0.01)
    return condition()
