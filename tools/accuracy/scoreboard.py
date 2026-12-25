"""One command, one table for all corpora.

Reads every corpus of a list, keeps the readings and prints one row for each corpus, so that
every change to the reader shows its worth. Usage::

    python tools/accuracy/scoreboard.py --out FOLDER [--only NAME]... [--piece NAME]...
        [--cached] [--list FILE]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tools.accuracy import omr_accuracy, scan_damage  # noqa: E402

DEFAULT_LIST = Path(__file__).with_name("scoreboard.json")
HEADER = (
    f"{'corpus':22} {'pieces':>6} {'notes':>7} {'pitch':>7} {'+length':>8} {'precis.':>8} "
    f"{'bars ok':>8} {'edits/100':>10} {'marks':>7} {'seconds':>8}"
)


def corpora(list_file: Path, only: list[str] | None) -> list[dict[str, Any]]:
    """The corpora to score, from the list; an unknown name in ``only`` raises ValueError."""
    listed: list[dict[str, Any]] = json.loads(list_file.read_text(encoding="utf-8"))
    if only:
        unknown = sorted(set(only) - {entry["name"] for entry in listed})
        if unknown:
            raise ValueError(f"no corpus named {', '.join(unknown)}")
        listed = [entry for entry in listed if entry["name"] in only]
    return listed


def _folder(corpus: dict[str, Any]) -> Path:
    folder = Path(corpus["folder"])
    return folder if folder.is_absolute() else ROOT / folder


def run_corpus(corpus: dict[str, Any], out: Path, cached: bool, selected: list[str] | None) -> str:
    """Read and score one corpus into its folder under ``out``. Returns ok, absent or failed."""
    folder = _folder(corpus)
    if not folder.is_dir():
        return "absent"
    home = out / corpus["name"]
    reads, result = home / "reads", home / "result.json"
    kind = corpus["kind"]
    if kind == "split":
        code = omr_accuracy.main(
            folder, corpus["split"], cached, selected, False, False, None, reads, result
        )
    elif kind == "damaged":
        names = json.loads(omr_accuracy.SPLIT_FILE.read_text(encoding="utf-8"))[corpus["split"]]
        if selected:
            names = [name for name in names if name in selected]
        pages = home / "pages"
        if not cached and not all((pages / name).is_dir() for name in names):
            scan_damage.main(folder, pages, corpus["dpi"], corpus["damage"], names, 1)
        code = omr_accuracy.main(pages, "train", cached, selected, False, True, None, reads, result)
    else:
        code = omr_accuracy.main(
            folder, "train", cached, selected, False, True, None, reads, result
        )
    return "ok" if code == 0 and result.is_file() else "failed"


def _ratio(top: float, bottom: float) -> float | None:
    return top / bottom if bottom else None


def row(name: str, state: str, result: Path) -> dict[str, Any]:
    """One corpus's numbers for the table, from its result file; only its state when not ok."""
    if state != "ok":
        return {"name": name, "state": state}
    data = json.loads(result.read_text(encoding="utf-8"))
    total, bars = data["all"], data["all"]["bars"]
    found = written = 0
    for piece in data["pieces"]:
        for kind_found, kind_written, _invented in piece["marks"].values():
            found += kind_found
            written += kind_written
    seconds = [piece["seconds"] for piece in data["pieces"] if piece["seconds"] is not None]
    return {
        "name": name,
        "state": "ok",
        "pieces": len(data["pieces"]),
        "notes": total["notes"],
        "pitch": _ratio(total["pitch"], total["notes"]),
        "length": _ratio(total["length"], total["notes"]),
        "precision": _ratio(total["length"], total["length"] + total["extra"]),
        "bars_right": _ratio(bars["right"], bars["bars"]),
        "edits": 100 * bars["edits"] / bars["bars"] if bars["bars"] else None,
        "marks": _ratio(found, written),
        "seconds": round(sum(seconds)) if seconds else None,
    }


def _cell(value: Any, style: str = "") -> str:
    if value is None:
        return "-"
    return f"{value:{style}}" if style else str(value)


def table(rows: list[dict[str, Any]]) -> str:
    """The scoreboard as text: one line a corpus under a header."""
    lines = [HEADER]
    for item in rows:
        if item["state"] != "ok":
            cells = ["-"] * 9
            cells[8] = item["state"]
        else:
            cells = [
                _cell(item["pieces"]),
                _cell(item["notes"]),
                _cell(item["pitch"], ".1%"),
                _cell(item["length"], ".1%"),
                _cell(item["precision"], ".1%"),
                _cell(item["bars_right"], ".1%"),
                _cell(item["edits"], ".1f"),
                _cell(item["marks"], ".1%"),
                _cell(item["seconds"]),
            ]
        lines.append(
            f"{item['name']:22} {cells[0]:>6} {cells[1]:>7} {cells[2]:>7} {cells[3]:>8} "
            f"{cells[4]:>8} {cells[5]:>8} {cells[6]:>10} {cells[7]:>7} {cells[8]:>8}"
        )
    return "\n".join(lines)


def main(
    out: Path,
    only: list[str] | None,
    selected: list[str] | None,
    cached: bool,
    list_file: Path,
) -> int:
    """Score the corpora of a list into ``out``. Returns the exit code."""
    try:
        chosen = corpora(list_file, only)
    except (OSError, ValueError) as error:
        print(f"scoreboard: {error}", file=sys.stderr)
        return 1
    rows = []
    for corpus in chosen:
        print(f"== {corpus['name']} ==", flush=True)
        state = run_corpus(corpus, out, cached, selected)
        rows.append(row(corpus["name"], state, out / corpus["name"] / "result.json"))
    text = table(rows)
    print(text)
    out.mkdir(parents=True, exist_ok=True)
    (out / "scoreboard.txt").write_text(text + "\n", encoding="utf-8")
    (out / "scoreboard.json").write_text(
        json.dumps(rows, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    states = {item["state"] for item in rows}
    return 0 if "ok" in states and "failed" not in states else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--only", action="append", default=None)
    parser.add_argument("--piece", action="append", default=None)
    parser.add_argument("--cached", action="store_true")
    parser.add_argument("--list", type=Path, default=DEFAULT_LIST)
    args = parser.parse_args()
    sys.exit(main(args.out, args.only, args.piece, args.cached, args.list))
