"""What RapidOCR uses of ``colorlog``: its log's formatter, without the colours.

The app's log goes to logcat, which shows no terminal colours, so the formatter drops them.
"""

from __future__ import annotations

import logging
from typing import Any


class ColoredFormatter(logging.Formatter):
    """A plain formatter that takes colorlog's arguments and leaves its colour out."""

    def __init__(self, fmt: str | None = None, *args: Any, **kwargs: Any) -> None:
        for name in ("log_colors", "reset", "secondary_log_colors", "no_color", "force_color"):
            kwargs.pop(name, None)
        if fmt is not None:
            fmt = fmt.replace("%(log_color)s", "").replace("%(reset)s", "")
        super().__init__(fmt, *args, **kwargs)
