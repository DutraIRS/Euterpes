"""Debug builds only: checks run on the phone or the emulator, on files pushed into the app.

``SelfCheckActivity`` calls :func:`main` with the app's files folder. What is there decides what
is checked:

- ``cv2_cases.json`` (``android/make_cv2_cases.py``): each OpenCV call of :mod:`cv2_cases`
  again with the app's ``cv2``, against the desktop's results.
- ``scan.png`` or ``scan.jpg`` with a ``models`` folder: the page read as the app reads a
  photograph (``euterpes.mobile_library.scan_picture``); the score is written to
  ``scan-read.json`` to compare with the desktop's reading, and the app's memory before and
  after is told, with any model session still loaded (there should be none), and, with a file
  named ``time``, where the time went (:mod:`where_time_goes`). Without a ``models`` folder,
  the copy the app's first scan made is used.
- ``bench/<piece>/page<n>.png`` (the pages of a piece of the accuracy test set, drawn by the
  desktop's PDF import): each piece's pages read in one run, as the desktop reads a PDF's,
  with the same models; homr's MusicXML is written beside them as ``read.musicxml``, for the
  desktop to finish and score as it does its own (``tools/accuracy``). The report gives the
  memory before, at most and after. A phone reads one page at a time: a folder of one page
  each measures what a scan takes (two pages in one run outgrew an emulator of 2.5 GB).
- ``try/``: Python modules used in place of the app's own, to try a change without building the
  app again; and ``try/check.py``, whose ``main(folder)`` gives lines for the report.

The report goes to ``selfcheck.txt`` beside them and is returned.
"""

from __future__ import annotations

import contextlib
import io
import json
import shutil
import sys
import time
import traceback
from pathlib import Path


def main(folder: str) -> str:
    """Run the checks the files in ``folder`` call for; the report, one line a result."""
    base = Path(folder)
    lines: list[str] = []
    if (base / "try").is_dir():
        sys.path.insert(0, str(base / "try"))
    if (base / "try" / "check.py").is_file():
        import check

        lines += check.main(folder)
    if (base / "cv2_cases.json").is_file():
        lines += _check_cv2(base / "cv2_cases.json")
    pictures = sorted(base.glob("scan.*"))
    models = base / "models"  # the app keeps none of its own once a page is read
    if pictures and models.is_dir():
        lines += _check_scan(
            pictures[0], models, base / "scan-read.json", timed=(base / "time").exists()
        )
    if (base / "bench").is_dir() and models.is_dir():
        lines += _check_bench(base / "bench", models)
    if not lines:
        lines.append("nothing to check: push cv2_cases.json, scan.png or bench/, and models/")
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


def _check_scan(picture: Path, models: Path, output: Path, timed: bool = False) -> list[str]:
    from where_time_goes import Sampler

    from euterpes import mobile_library

    before = _resident()
    started = time.perf_counter()
    sampler = Sampler()
    try:
        with sampler if timed else contextlib.nullcontext():
            result = mobile_library.scan_picture(str(picture), str(models))
    except Exception:
        return ["scan: ERROR", *traceback.format_exc().splitlines()]
    took = time.perf_counter() - started
    output.write_text(result, encoding="utf-8")
    read = json.loads(result)
    memory = [f"scan: memory {before} MB before, {_resident()} MB after", *_sessions_left()]
    if timed:
        memory += sampler.report()
    if read.get("error"):
        return [f"scan: error after {took:.0f} s: {read['error']}", *memory]
    return [
        f"scan: read in {took:.0f} s, {len(read.get('text', ''))} characters of LilyPond",
        *memory,
    ]


def _check_bench(folder: Path, models: Path) -> list[str]:
    """Read each piece's pages in one run, as ``PhoneHomr.recognise`` reads a single page."""
    from euterpes import mobile_scan, omr_worker

    if not mobile_scan._pointed:  # what PhoneHomr does before its first page
        mobile_scan._refusing_what_the_phone_lacks()
        omr_worker.point_homr_at(models)
        mobile_scan._pointed.append(models)
    words = "read" if omr_worker._words is not None else "NOT read (no word reader)"
    lines = [f"bench: words {words}"]
    for piece in sorted(path for path in folder.iterdir() if path.is_dir()):
        pages = sorted(piece.glob("page*.png"), key=lambda path: int(path.stem[4:]))
        work = piece / "work"
        shutil.rmtree(work, ignore_errors=True)
        work.mkdir()
        copies = []
        for number, page in enumerate(pages):  # homr writes beside each picture
            copies.append(str(shutil.copyfile(page, work / f"page{number}.png")))
        output = piece / "read.musicxml"
        output.unlink(missing_ok=True)
        said = io.StringIO()
        with contextlib.suppress(OSError):  # the peak is measured from here
            Path("/proc/self/clear_refs").write_text("5")
        before, started = _resident(), time.perf_counter()
        try:
            with mobile_scan._homr_as_it_was(models):
                read = omr_worker.read(copies, output, said)
        except Exception:
            lines += [f"bench {piece.name}: ERROR", *traceback.format_exc().splitlines()]
            continue
        finally:
            shutil.rmtree(work, ignore_errors=True)
        took = time.perf_counter() - started
        (piece / "said.txt").write_text(said.getvalue(), encoding="utf-8")
        state = "read" if read and output.is_file() else "NOT read"
        lines.append(
            f"bench {piece.name}: {state}, {len(pages)} pages in {took:.0f} s, "
            f"memory {before} MB before, {_resident('VmHWM')} MB at most, {_resident()} MB after"
        )
        told = [line for line in said.getvalue().splitlines() if line and not line[0].isdigit()]
        lines += [f"bench {piece.name}:   {line}" for line in told[-6:]]
    return lines


def _resident(field: str = "VmRSS") -> int:
    """The app's resident memory (or, with ``VmHWM``, its peak), in MB."""
    for line in Path("/proc/self/status").read_text().splitlines():
        if line.startswith(f"{field}:"):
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
