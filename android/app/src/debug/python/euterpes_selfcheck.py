"""Debug builds only: checks run on the phone or the emulator, on files pushed into the app.

``SelfCheckActivity`` calls :func:`main` with the app's files folder. What is there decides what
is checked:

- ``cv2_cases.json`` (``android/make_cv2_cases.py``): each OpenCV call of :mod:`cv2_cases`
  again with the app's ``cv2``, against the desktop's results.
- ``scan.png`` or ``scan.jpg`` with a ``models`` folder: the page read as the app reads a
  photograph (``euterpes.mobile_library.scan_picture``); the score is written to
  ``scan-read.json`` to compare with the desktop's reading.

The report goes to ``selfcheck.txt`` beside them and is returned.
"""

from __future__ import annotations

import json
import time
import traceback
from pathlib import Path


def main(folder: str) -> str:
    """Run the checks the files in ``folder`` call for; the report, one line a result."""
    base = Path(folder)
    lines: list[str] = []
    if (base / "cv2_cases.json").is_file():
        lines += _check_cv2(base / "cv2_cases.json")
    pictures = sorted(base.glob("scan.*"))
    if pictures and (base / "models").is_dir():
        lines += _check_scan(pictures[0], base / "models", base / "scan-read.json")
    if not lines:
        lines.append("nothing to check: push cv2_cases.json, or scan.png and models/")
    report = "\n".join(lines)
    (base / "selfcheck.txt").write_text(report + "\n", encoding="utf-8")
    return report


def _check_cv2(path: Path) -> list[str]:
    import cv2
    import cv2_cases

    saved = json.loads(path.read_text(encoding="utf-8"))
    inputs = cv2_cases.decode(saved["inputs"])
    lines, passed = [], 0
    for label, wanted in saved["results"].items():
        started = time.perf_counter()
        try:
            got = cv2_cases.CASES[label](cv2, inputs)
        except Exception as error:
            lines.append(f"cv2 {label}: ERROR {type(error).__name__}: {error}")
            continue
        took = (time.perf_counter() - started) * 1000
        found = cv2_cases.differences(got, cv2_cases.decode(wanted))
        if found:
            lines.append(f"cv2 {label}: DIFFERS {'; '.join(found[:3])}")
        else:
            passed += 1
            lines.append(f"cv2 {label}: ok ({took:.0f} ms)")
    lines.append(f"cv2: {passed} of {len(saved['results'])} cases as on the desktop")
    return lines


def _check_scan(picture: Path, models: Path, output: Path) -> list[str]:
    from euterpes import mobile_library

    started = time.perf_counter()
    try:
        result = mobile_library.scan_picture(str(picture), str(models))
    except Exception:
        return ["scan: ERROR", *traceback.format_exc().splitlines()]
    took = time.perf_counter() - started
    output.write_text(result, encoding="utf-8")
    read = json.loads(result)
    if read.get("error"):
        return [f"scan: error after {took:.0f} s: {read['error']}"]
    return [f"scan: read in {took:.0f} s, {len(read.get('text', ''))} characters of LilyPond"]
