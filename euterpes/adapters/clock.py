"""The system clock behind the ``Clock`` port."""

from __future__ import annotations

import time


class SystemClock:
    """A ``Clock`` reading ``time.monotonic``."""

    def now(self) -> float:
        """Seconds since an arbitrary start; never goes back."""
        return time.monotonic()
