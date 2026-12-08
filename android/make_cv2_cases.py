"""Run the OpenCV cases with the desktop's OpenCV and save inputs and results, for the phone.

The debug build's self-check runs the same cases (``app/src/debug/python/cv2_cases.py``) with
the app's ``cv2`` stand-in and compares. Usage, from the repository's virtual environment:

    python android/make_cv2_cases.py OUT.json

then push ``OUT.json`` into the app as ``files/cv2_cases.json`` and start ``SelfCheckActivity``
(``docs/android.md``).
"""

import json
import sys
from pathlib import Path

import cv2

sys.path.insert(0, str(Path(__file__).resolve().parent / "app" / "src" / "debug" / "python"))

import cv2_cases


def main() -> int:
    """Write the cases' inputs and the desktop's results to the file named."""
    inputs = cv2_cases.inputs(cv2)
    results = {
        label: cv2_cases.encode(case(cv2, inputs)) for label, case in cv2_cases.CASES.items()
    }
    saved = {"opencv": cv2.__version__, "inputs": cv2_cases.encode(inputs), "results": results}
    Path(sys.argv[1]).write_text(json.dumps(saved), encoding="utf-8")
    print(f"{len(results)} cases, OpenCV {cv2.__version__}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
