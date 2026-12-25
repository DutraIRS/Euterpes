"""Census of every command and setting in the corpora.

Reads every LilyPond file of some folders and writes one table: each command, setting, override
and property found, how often and in how many files, and what Euterpes' parser says of it.
It only reads; it changes no engraver or parser code.

Usage::

    python tools/census/constructs.py FOLDER [FOLDER]... --out FILE.md [--json FILE.json]
"""

from __future__ import annotations

import argparse
import datetime
import json
import re
import sys
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from euterpes.core.lilypond import parse
from euterpes.core.lilypond.parser import LAYOUT_ONLY
from euterpes.core.lilypond.syntax import Severity

_SKIPPED = re.compile(r'%\{.*?%\}|"(?:[^"\\]|\\.)*"|%[^\n]*', re.S)
_CONTEXTS = frozenset(
    {
        "Score",
        "Staff",
        "Voice",
        "PianoStaff",
        "GrandStaff",
        "StaffGroup",
        "ChoirStaff",
        "Lyrics",
        "Dynamics",
        "DrumStaff",
        "TabStaff",
        "ChordNames",
        "FiguredBass",
        "RhythmicStaff",
        "Timing",
        "Global",
        "Devnull",
        "NullVoice",
        "CueVoice",
    }
)
_NAME = re.compile(r"\\([A-Za-z]+(?:-[A-Za-z]+)*)")
_OVERRIDE = re.compile(r"\\(override|revert)\s+([A-Za-z]+(?:\.[A-Za-z-]+)+)")
_SET = re.compile(r"\\(set|unset)\s+([A-Za-z]+(?:\.[A-Za-z-]+)*)")
_TWEAK = re.compile(r"\\tweak\s+([A-Za-z]+(?:\.[A-Za-z-]+)*)")
_SCHEME = re.compile(r"#\(([a-z][a-z0-9!?*<>=:-]*)")
_BLOCK = re.compile(r"\\(paper|layout|header)\s*\{")
_ASSIGNMENT = re.compile(r"(?<![\w.-])([A-Za-z][A-Za-z-]*)\s*=(?!=)")
_SKIPPED_FILES = ("-truth", "-score")


@dataclass(frozen=True)
class Found:
    """One construct met in a text: its key and where it starts."""

    key: str
    start: int


def cleaned(text: str) -> str:
    """The text with comments and strings blanked, every other character where it was."""
    return _SKIPPED.sub(lambda m: re.sub(r"[^\n]", " ", m.group()), text)


def _without_context(path: str) -> str:
    parts = path.split(".")
    return ".".join(parts[1:]) if len(parts) > 1 and parts[0] in _CONTEXTS else path


def _blocks(clean: str) -> list[Found]:
    r"""The assignments directly inside each ``\paper``, ``\\layout`` and ``\\header`` block."""
    found: list[Found] = []
    for block in _BLOCK.finditer(clean):
        depth, flat = 1, []
        end = block.end()
        while end < len(clean) and depth:
            char = clean[end]
            depth += {"{": 1, "}": -1}.get(char, 0)
            flat.append(char if depth == 1 and char not in "{}" else " ")
            end += 1
        inside = "".join(flat)
        for each in _ASSIGNMENT.finditer(inside):
            found.append(Found(f"{block.group(1)} {each.group(1)}", block.end() + each.start()))
    return found


def constructs(text: str) -> list[Found]:
    """Every construct of a LilyPond text, in the order they occur."""
    clean = cleaned(text)
    found = [Found("\\" + m.group(1), m.start()) for m in _NAME.finditer(clean)]
    for m in _OVERRIDE.finditer(clean):
        found.append(Found(f"{m.group(1)} {_without_context(m.group(2))}", m.start()))
    for m in _SET.finditer(clean):
        found.append(Found(f"{m.group(1)} {_without_context(m.group(2))}", m.start()))
    found += [Found(f"tweak {m.group(1)}", m.start()) for m in _TWEAK.finditer(clean)]
    found += [Found(f"scheme {m.group(1)}", m.start()) for m in _SCHEME.finditer(clean)]
    found += _blocks(clean)
    return sorted(found, key=lambda each: each.start)


@dataclass
class Tally:
    """What is known of one construct over all files."""

    count: int = 0
    files: int = 0
    kept: int = 0
    unknown: int = 0


def _kept_key(found: list[Found], start: int, end: int) -> str | None:
    inside = [each for each in found if start <= each.start < end]
    others = [each for each in inside if not each.key.startswith("\\")]
    chosen = others or inside
    return chosen[0].key if chosen else None


def _count_file(text: str, tallies: dict[str, Tally]) -> tuple[list[Found], str]:
    """Count a file's constructs and what the parser says; returns them and a problem summary."""
    found = constructs(text)
    seen: set[str] = set()
    for each in found:
        tally = tallies.setdefault(each.key, Tally())
        tally.count += 1
        if each.key not in seen:
            seen.add(each.key)
            tally.files += 1
    try:
        document = parse(text)
    except Exception as error:
        return found, f"could not be parsed: {error}"
    return found, _said_by_parser(document, found, tallies)


def _said_by_parser(document: Any, found: list[Found], tallies: dict[str, Tally]) -> str:
    """Add what the parser reports to the tallies; returns the file's problem summary."""
    problems: list[str] = []
    counts: Counter[str] = Counter()
    for diagnostic in document.diagnostics:
        if diagnostic.message == "Kept as written but not shown: {what}":
            key = _kept_key(found, diagnostic.span.start, diagnostic.span.end)
            if key is not None:
                tallies[key].kept += 1
        elif diagnostic.message.startswith("Unknown command"):
            name = dict(diagnostic.arguments).get("name", "")
            tallies.setdefault("\\" + name, Tally()).unknown += 1
        if diagnostic.severity in (Severity.WARNING, Severity.ERROR):
            counts[diagnostic.severity.value] += 1
            if len(problems) < 3:
                problems.append(diagnostic.text())
    if not counts:
        return ""
    head = ", ".join(f"{number} {kind}" for kind, number in counts.items())
    return f"{head}: " + " | ".join(problems)


def _wanted(path: Path) -> bool:
    name = path.name
    return (
        path.suffix in (".ly", ".ily")
        and not name.endswith(".read.ly")
        and not any(mark in name for mark in _SKIPPED_FILES)
    )


def census(paths: Sequence[Path]) -> tuple[dict[str, Tally], list[tuple[Path, str]]]:
    """Count the constructs of these files, and list the files with problems."""
    tallies: dict[str, Tally] = {}
    problems: list[tuple[Path, str]] = []
    for path in paths:
        text = path.read_text(encoding="utf-8", errors="replace")
        _found, problem = _count_file(text, tallies)
        if problem:
            problems.append((path, problem))
    return tallies, problems


def said(key: str, tally: Tally) -> str:
    """What the parser says of a construct: dropped silently, reported, partly or nothing."""
    if key.startswith("\\") and key[1:] in LAYOUT_ONLY:
        return "dropped silently"
    if tally.kept + tally.unknown == tally.count:
        return "reported"
    if tally.kept + tally.unknown > 0:
        return "partly reported"
    return "nothing said"


def _ordered(tallies: dict[str, Tally]) -> list[tuple[str, Tally]]:
    return sorted(tallies.items(), key=lambda item: (-item[1].count, item[0]))


def _table(items: list[tuple[str, Tally]]) -> list[str]:
    lines = ["| construct | count | files | kept | unknown |", "|---|---:|---:|---:|---:|"]
    for key, tally in items:
        lines.append(
            f"| `{key}` | {tally.count} | {tally.files} | {tally.kept} | {tally.unknown} |"
        )
    return lines


def as_markdown(
    tallies: dict[str, Tally],
    problems: list[tuple[Path, str]],
    folders: Sequence[Path],
    files: int,
    date: str,
) -> str:
    """The census as a Markdown report."""
    groups: dict[str, list[tuple[str, Tally]]] = {
        name: [] for name in ("dropped silently", "nothing said", "partly reported", "reported")
    }
    for key, tally in _ordered(tallies):
        groups[said(key, tally)].append((key, tally))
    lines = [
        "# Census of constructs",
        "",
        f"Folders: {', '.join(str(f) for f in folders)}. {files} files. {date}.",
        "",
        "## Summary",
        "",
        "| said | constructs | occurrences |",
        "|---|---:|---:|",
    ]
    for name, items in groups.items():
        lines.append(f"| {name} | {len(items)} | {sum(t.count for _, t in items)} |")
    for name, items in groups.items():
        lines += ["", f"## {name.capitalize()}", ""]
        if name == "nothing said":
            commands = [item for item in items if item[0].startswith("\\")]
            settings = [item for item in items if not item[0].startswith("\\")]
            lines += ["### Commands", "", *_table(commands), "", "### Settings", ""]
            lines += _table(settings)
        else:
            lines += _table(items)
    lines += ["", "## Files with problems", ""]
    lines += [f"- `{path}`: {text}" for path, text in problems] or ["None."]
    return "\n".join(lines) + "\n"


def main(folders: Sequence[Path], out: Path, as_json: Path | None) -> int:
    """Write the census of the folders' files. Returns the exit code."""
    paths = sorted(
        path for folder in folders for path in folder.rglob("*") if path.is_file() and _wanted(path)
    )
    if not paths:
        print("census: no LilyPond file found", file=sys.stderr)
        return 1
    tallies, problems = census(paths)
    print(f"{len(paths)} files, {len(tallies)} constructs")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        as_markdown(tallies, problems, folders, len(paths), datetime.date.today().isoformat()),
        encoding="utf-8",
    )
    if as_json is not None:
        as_json.parent.mkdir(parents=True, exist_ok=True)
        rows = [
            {
                "key": key,
                "count": tally.count,
                "files": tally.files,
                "kept": tally.kept,
                "unknown": tally.unknown,
                "said": said(key, tally),
            }
            for key, tally in _ordered(tallies)
        ]
        as_json.write_text(
            json.dumps({"files": len(paths), "constructs": rows}, indent=2) + "\n",
            encoding="utf-8",
        )
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", type=Path, nargs="+")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--json", type=Path, default=None)
    args = parser.parse_args()
    sys.exit(main(args.folders, args.out, args.json))
