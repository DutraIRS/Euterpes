"""The PyInstaller entry point of ``euterpes-cli.exe``: the command line, in a console."""

from __future__ import annotations

import sys

if __name__ == "__main__":
    if sys.argv[1:2] == ["--read-music"]:  # euterpes.adapters.omr.WORKER_SWITCH
        from euterpes.omr_worker import main as read_music

        sys.exit(read_music(sys.argv[2:]))
    from euterpes.cli import main

    sys.exit(main())
