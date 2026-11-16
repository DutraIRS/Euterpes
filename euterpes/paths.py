"""Where the program keeps its files: data and logs, per platform.

Everything the program writes goes under one place given by the operating system, so a user
never finds stray folders. The directories are made on demand and never at import time.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from euterpes import APP_NAME


def _base_dir() -> Path:
    """The per-user application-data directory the platform recommends."""
    if sys.platform == "win32":
        local = os.environ.get("LOCALAPPDATA")
        if local:
            return Path(local)
        return Path.home() / "AppData" / "Local"
    return Path.home() / ".local" / "share"


def data_dir() -> Path:
    """The directory for the program's data, created on first use."""
    directory = _base_dir() / APP_NAME
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def log_dir() -> Path:
    """The directory for log files, created on first use."""
    directory = data_dir() / "logs"
    directory.mkdir(parents=True, exist_ok=True)
    return directory
