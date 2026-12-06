"""Debug builds only: checks run on the phone or the emulator, on files pushed into the app.

``SelfCheckActivity`` calls :func:`main` with the app's files folder. What is there decides what
is checked:

- ``cv2_cases.json`` (``android/make_cv2_cases.py``): each OpenCV call of :mod:`cv2_cases`
  again with the app's ``cv2``, against the desktop's results.
- ``scan.png`` or ``scan.jpg`` with a ``models`` folder: the page read as the app reads a
  photograph (``euterpes.mobile_library.scan_picture``); the score is written to
  ``scan-read.json`` to compare with the desktop's reading, and the app's memory before and
  after is told, with any model session still loaded (there should be none). Without a
  ``models`` folder, the copy the app's first scan made is used.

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
    models = base / "models"
    if not models.is_dir():  # where the app's first scan copied them from its asset pack
        models = base.parent / "no_backup" / "homr"
    if pictures and models.is_dir():
        lines += _check_scan(pictures[0], models, base / "scan-read.json")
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

    before = _resident()
    started = time.perf_counter()
    try:
        result = mobile_library.scan_picture(str(picture), str(models))
    except Exception:
        return ["scan: ERROR", *traceback.format_exc().splitlines()]
    took = time.perf_counter() - started
    output.write_text(result, encoding="utf-8")
    read = json.loads(result)
    memory = [f"scan: memory {before} MB before, {_resident()} MB after", *_sessions_left()]
    if read.get("error"):
        return [f"scan: error after {took:.0f} s: {read['error']}", *memory]
    return [
        f"scan: read in {took:.0f} s, {len(read.get('text', ''))} characters of LilyPond",
        *memory,
    ]


def _resident() -> int:
    """The app's resident memory, in MB."""
    for line in Path("/proc/self/status").read_text().splitlines():
        if line.startswith("VmRSS:"):
            return int(line.split()[1]) // 1024
    return -1


def _sessions_left() -> list[str]:
    """Each model session still alive after a page, and what holds it: there should be none."""
    import gc

    import onnxruntime

    gc.collect()
    left = [found for found in gc.get_objects() if isinstance(found, onnxruntime.InferenceSession)]
    lines = [f"scan: {len(left)} model sessions still loaded"]
    for session in left:
        holders = [type(holder).__qualname__ for holder in gc.get_referrers(session)]
        lines.append(f"scan:   held by {', '.join(holders[:4])}")
    return lines
