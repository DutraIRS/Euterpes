"""The PyInstaller entry point: run Euterpes from the frozen bundle.

Delaying the Qt imports keeps the bootloader fast and lets ``--self-test`` run headless.
"""

from __future__ import annotations

import sys

from euterpes.app import main

if __name__ == "__main__":
    sys.exit(main())
