"""Make a fake ``lilypond`` program for tests, and read what it recorded."""

from __future__ import annotations

import json
import os
import stat
import sys
from pathlib import Path

MAIN = Path(__file__).with_name("fake_lilypond_main.py")


def make_fake_lilypond(folder: Path, monkeypatch, name: str = "lilypond") -> tuple[Path, Path]:
    """Write a fake LilyPond into ``folder``. Returns the program and its log of runs."""
    folder.mkdir(parents=True, exist_ok=True)
    log = folder / "runs.jsonl"
    monkeypatch.setenv("FAKE_LILYPOND_LOG", str(log))
    if os.name == "nt":
        program = folder / f"{name}.cmd"
        program.write_text(f'@"{sys.executable}" "{MAIN}" %*\r\n', encoding="utf-8")
    else:
        program = folder / name
        program.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{MAIN}" "$@"\n', encoding="utf-8")
        program.chmod(program.stat().st_mode | stat.S_IEXEC)
    return program, log


def runs(log: Path) -> list[dict]:
    """Every run the fake recorded."""
    if not log.exists():
        return []
    return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
