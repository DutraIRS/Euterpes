"""A stand-in for LilyPond, run as a program by the tests. The real LilyPond is never run.

It reads the score file it is given and acts on words in it:

* ``FAIL`` makes it print an error at line 2 of the score and exit with status 1;
* ``SLEEP`` makes it wait far longer than any test's time limit;
* ``PAGES3`` makes it write three pages;
* ``NOTHING`` makes it exit well but write no file.

It appends one JSON line per run to the file named by FAKE_LILYPOND_LOG: its arguments and the
folder it ran in.

Like the real program it answers ``--version`` (as the version in FAKE_LILYPOND_VERSION, 2.26.0
unless set; not logged as a run) and, from 2.23.12 on, stops with LilyPond's own fatal error
when asked for the safe mode it no longer has.
"""

import json
import os
import sys
import time
from pathlib import Path

SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
    'width="210mm" height="297mm" viewBox="0 0 210 297">'
    '<g transform="translate(10, 20)">{links}</g></svg>'
)
LINK = (
    '<a xlink:href="textedit://{source}:{line}:{char}:{char}">'
    '<path transform="translate({x}, {y})" d="M0 0 L1 1"/></a>'
)


SAFE_MODE_GONE = (
    "fatal error: Due to security vulnerabilities deemed unfixable\n"
    "by the developers, LilyPond's safe mode was removed in\n"
    "version 2.23.12 in order not to provide a false sense of\n"
    "security."
)


def main(arguments: list[str]) -> int:
    version = os.environ.get("FAKE_LILYPOND_VERSION", "2.26.0")
    if arguments == ["--version"]:
        print(f"GNU LilyPond {version} (running Guile 3.0)\n\nCopyright (c) 1996--2025 by fakes")
        return 0
    if "-dsafe" in arguments and tuple(int(p) for p in version.split(".")) >= (2, 23, 12):
        print(f"GNU LilyPond {version} (running Guile 3.0)\n{SAFE_MODE_GONE}")
        return 1
    source = Path(arguments[-1])
    text = source.read_text(encoding="utf-8")
    prefix = Path(arguments[arguments.index("--output") + 1])
    form = next(a.split("=", 1)[1] for a in arguments if a.startswith("--format="))
    log = os.environ.get("FAKE_LILYPOND_LOG")
    if log:
        with open(log, "a", encoding="utf-8") as stream:
            record = {"args": arguments, "cwd": os.getcwd(), "pid": os.getpid()}
            stream.write(json.dumps(record) + "\n")
    if "SLEEP" in text:
        time.sleep(60)
    if "FAIL" in text:
        print(f"GNU LilyPond 2.24.0 (fake)\n{source}:2:5: error: syntax error, unexpected FAIL")
        print("  second line\n  with FAIL", file=sys.stderr)
        return 1
    if "NOTHING" in text:
        return 0
    pages = 3 if "PAGES3" in text else 1
    for number in range(1, pages + 1):
        name = f"{prefix}.{form}" if pages == 1 else f"{prefix}-{number}.{form}"
        Path(name).write_bytes(page(form, arguments, source))
    return 0


def page(form: str, arguments: list[str], source: Path) -> bytes:
    if form == "pdf":
        return b"%PDF-1.4\n% fake\n"
    if form == "png":
        return b"\x89PNG\r\n\x1a\n fake"
    links = ""
    if "-dpoint-and-click" in arguments:
        links = LINK.format(source=source.as_posix(), line=1, char=4, x=30, y=40)
        links += LINK.format(source=source.as_posix(), line=2, char=0, x=130, y=140)
    return SVG.format(links=links).encode("utf-8")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
