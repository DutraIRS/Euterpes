"""Ad-hoc check: does Euterpes' own OCR import pipeline handle a Mutopia-sourced PDF?

Run with the project venv: .venv/Scripts/python manim_videos/music/ocr_probe.py <path-to-pdf>
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from euterpes.adapters.omr import AudiverisEngine
from euterpes.services.importing import Importer

AUDIVERIS_EXE = Path(
    r"C:\Users\quiia\Desktop\unnamed music app\manim_videos\tools\Audiveris\Audiveris\Audiveris.exe"
)


def main() -> None:
    pdf_path = Path(sys.argv[1])
    engine = AudiverisEngine(executable=AUDIVERIS_EXE)
    print(f"Engine available: {engine.available()}")
    print(f"Engine binary: {engine.find()}")

    importer = Importer(engine=engine)
    imported = importer.read(pdf_path)
    print(f"Imported name: {imported.name}")
    print(f"Fragments: {len(imported.texts)}")
    text = imported.texts[0]
    print(f"LilyPond text length: {len(text)} chars")
    print("--- first 1500 chars of recovered LilyPond ---")
    print(text[:1500])

    out = pdf_path.with_suffix(".ocr-recovered.ly")
    out.write_text(text, encoding="utf-8")
    print(f"\nWritten to: {out}")


if __name__ == "__main__":
    main()
