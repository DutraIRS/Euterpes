"""Bundle the Bravura music font and the metrics of the glyphs the engraver draws.

Run with:  python tools/make_smufl_subset.py

Bravura is the reference font of the SMuFL standard (https://www.smufl.org), released under the
SIL Open Font License. Its metadata gives the exact box, advance width and stem anchors of every
glyph, in staff spaces. The engraver needs those numbers to place notes without asking Qt, so
this tool copies them, for the glyphs in :data:`GLYPHS` only, into
``euterpes/resources/smufl/bravura.json``. It also copies the font and its licence into
``euterpes/resources/fonts/``.

The upstream files are downloaded once into ``build/smufl/`` and reused from there.
To draw a new glyph, add its SMuFL name to :data:`GLYPHS` and run the tool again.
"""

from __future__ import annotations

import json
import shutil
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "build" / "smufl"
RESOURCES = ROOT / "euterpes" / "resources"

BRAVURA = "https://raw.githubusercontent.com/steinbergmedia/bravura/master/redist/"
SMUFL = "https://raw.githubusercontent.com/w3c/smufl/gh-pages/metadata/"
SOURCES = {
    "Bravura.otf": BRAVURA + "otf/Bravura.otf",
    "OFL.txt": BRAVURA + "OFL.txt",
    "bravura_metadata.json": BRAVURA + "Bravura.json",
    "glyphnames.json": SMUFL + "glyphnames.json",
}

GLYPHS = (
    # Clefs, and the small forms used for a change of clef inside a line.
    "gClef",
    "fClef",
    "cClef",
    "gClef8vb",
    "gClefChange",
    "fClefChange",
    "cClefChange",
    # Time signatures.
    *(f"timeSig{digit}" for digit in range(10)),
    "timeSigCommon",
    "timeSigCutCommon",
    # Note heads.
    "noteheadDoubleWhole",
    "noteheadWhole",
    "noteheadHalf",
    "noteheadBlack",
    "noteheadDiamondWhole",
    "noteheadDiamondHalf",
    # Flags.
    *(
        f"flag{value}{direction}"
        for value in ("8th", "16th", "32nd", "64th", "128th")
        for direction in ("Up", "Down")
    ),
    # Rests.
    "restLonga",
    "restDoubleWhole",
    "restWhole",
    "restHalf",
    "restQuarter",
    "rest8th",
    "rest16th",
    "rest32nd",
    "rest64th",
    "rest128th",
    "restHBar",
    # Accidentals and dots.
    "accidentalDoubleFlat",
    "accidentalFlat",
    "accidentalNatural",
    "accidentalSharp",
    "accidentalDoubleSharp",
    "accidentalParensLeft",
    "accidentalParensRight",
    "augmentationDot",
    # Articulations and ornaments.
    *(
        f"artic{name}{side}"
        for name in ("Staccato", "Staccatissimo", "Accent", "Tenuto", "Marcato")
        for side in ("Above", "Below")
    ),
    "fermataAbove",
    *(
        f"fermata{length}{side}"
        for length in ("", "Short", "Long", "VeryLong", "VeryShort")
        for side in ("Above", "Below")
    ),
    "articTenutoStaccatoAbove",
    "articTenutoStaccatoBelow",
    "ornamentTrill",
    "ornamentShortTrill",
    "ornamentMordent",
    "ornamentTremblement",
    "ornamentPrecompTrillWithMordent",
    "ornamentTurn",
    "ornamentTurnInverted",
    "ornamentTurnSlash",
    "ornamentHaydn",
    # Bowings, harmonics, mutes and snaps.
    "stringsUpBow",
    "stringsUpBowTurned",
    "stringsDownBow",
    "stringsDownBowTurned",
    "stringsHarmonic",
    "stringsThumbPosition",
    "brassMuteOpen",
    "brassMuteClosed",
    "brassMuteHalfClosed",
    "pluckedSnapPizzicatoAbove",
    "pluckedSnapPizzicatoBelow",
    # Tremolo strokes and fingering numbers.
    *(f"tremolo{strokes}" for strokes in (1, 2, 3, 4)),
    *(f"fingering{finger}" for finger in range(6)),
    # Breath marks and navigation.
    "breathMarkComma",
    "caesura",
    "segno",
    "coda",
    "keyboardPedalPed",
    "keyboardPedalUp",
    # Dynamics.
    "dynamicPPP",
    "dynamicPP",
    "dynamicPiano",
    "dynamicMP",
    "dynamicMF",
    "dynamicForte",
    "dynamicFF",
    "dynamicFFF",
    "dynamicSforzando1",
    "dynamicSforzato",
    "dynamicFortePiano",
    "dynamicForzando",
    "dynamicRinforzando2",
    "dynamicSforzando",
    "dynamicSforzandoPiano",
    # Tuplet numbers.
    *(f"tuplet{digit}" for digit in range(10)),
    "tupletColon",
    # Braces, brackets and repeat dots.
    "brace",
    "bracketTop",
    "bracketBottom",
    "repeatDots",
    "repeatDot",
)


def fetch() -> None:
    """Download the upstream files that are not in the cache yet."""
    CACHE.mkdir(parents=True, exist_ok=True)
    for name, url in SOURCES.items():
        target = CACHE / name
        if not target.exists():
            print(f"Downloading {url}")
            with urllib.request.urlopen(url, timeout=60) as response:
                target.write_bytes(response.read())


def subset(metadata: dict, names: dict, glyphs: tuple[str, ...] = GLYPHS) -> dict:
    """The metrics of ``glyphs``, taken from the font metadata and the SMuFL name table.

    Raises:
        SystemExit: If a name is not a SMuFL glyph or the font has no box for it.
    """
    result: dict[str, dict] = {}
    for name in glyphs:
        if name not in names or name not in metadata["glyphBBoxes"]:
            raise SystemExit(f"Bravura has no glyph called {name!r}")
        box = metadata["glyphBBoxes"][name]
        result[name] = {
            "codepoint": int(names[name]["codepoint"].removeprefix("U+"), 16),
            "box": [*box["bBoxSW"], *box["bBoxNE"]],
            "advance": metadata["glyphAdvanceWidths"][name],
            "anchors": metadata["glyphsWithAnchors"].get(name, {}),
        }
    return {
        "font": metadata["fontName"],
        "version": metadata["fontVersion"],
        "defaults": {
            key: value
            for key, value in metadata["engravingDefaults"].items()
            if isinstance(value, int | float)
        },
        "glyphs": result,
    }


def build() -> Path:
    """Write the metrics file and copy the font and its licence. Returns the metrics file."""
    fetch()
    metadata = json.loads((CACHE / "bravura_metadata.json").read_text(encoding="utf-8"))
    names = json.loads((CACHE / "glyphnames.json").read_text(encoding="utf-8"))
    target = RESOURCES / "smufl" / "bravura.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    data = json.dumps(subset(metadata, names), indent=1, sort_keys=True)
    target.write_text(data + "\n", encoding="utf-8", newline="\n")
    fonts = RESOURCES / "fonts"
    fonts.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(CACHE / "Bravura.otf", fonts / "Bravura.otf")
    shutil.copyfile(CACHE / "OFL.txt", fonts / "Bravura-OFL.txt")
    return target


if __name__ == "__main__":
    written = build()
    print(f"Wrote {written.relative_to(ROOT)} with {len(GLYPHS)} glyphs")
    sys.exit(0)
