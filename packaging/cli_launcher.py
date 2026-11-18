"""The PyInstaller entry point of ``euterpes-cli.exe``: the command line, in a console."""

from __future__ import annotations

import sys

from euterpes.cli import main

if __name__ == "__main__":
    sys.exit(main())
