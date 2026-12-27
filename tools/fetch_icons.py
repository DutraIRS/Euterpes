"""Fetch the Fluent UI System Icons that stand in for the Windows icon fonts elsewhere.

Run with:  .venv/Scripts/python tools/fetch_icons.py

Downloads the pinned release of Microsoft's Fluent UI System Icons (MIT licence) from the npm
registry, checks it against its published sha512, and writes the icons that
``euterpes.ui.icons.FLUENT`` names, in their 20 and 16 px designs and minified, to
``euterpes/resources/icons/fluent/`` with the licence. Files no longer named are removed, so
running it again after changing FLUENT or the version leaves exactly the subset in use.
"""

from __future__ import annotations

import ast
import base64
import hashlib
import io
import re
import tarfile
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

VERSION = "1.1.345"
INTEGRITY = (
    "sha512-Mz5e5BFKtvRN5Yiwrs5JqZRKgd8Rt8S3YiCAuwOWudmm7NA14Y8Ijr8"
    "QzMrE6gtNdoUP6/om7ue0lBQJLL57Mw=="
)
TARBALL = f"https://registry.npmjs.org/@fluentui/svg-icons/-/svg-icons-{VERSION}.tgz"
LICENCE = (
    "https://raw.githubusercontent.com/microsoft/fluentui-system-icons/"
    "73ec879377b1f412f33aca4a128aa967e6c238f0/LICENSE"  # the release's commit
)
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "euterpes" / "resources" / "icons" / "fluent"
SVG_NS = "http://www.w3.org/2000/svg"


def wanted() -> list[str]:
    """The 20 px icon names FLUENT lists, read from the source without importing Qt.

    An icon without a size in its name, such as the hand, is the project's own drawing.
    """
    tree = ast.parse((ROOT / "euterpes" / "ui" / "icons.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == "FLUENT" for target in node.targets
        ):
            return sorted(
                {name for name in ast.literal_eval(node.value).values() if "_20_" in name}
            )
    raise SystemExit("FLUENT not found in euterpes/ui/icons.py")


def download(url: str) -> bytes:
    """The bytes at a fixed https URL."""
    request = urllib.request.Request(url, headers={"User-Agent": "euterpes-fetch-icons"})
    with urllib.request.urlopen(request, timeout=60) as response:  # fixed https URLs
        return response.read()


def minify(svg: bytes, name: str) -> str:
    """The icon as one line: its view box and paths, with no colour (the app tints it)."""
    root = ET.fromstring(svg)  # a pinned, checksummed upstream file
    view_box = root.get("viewBox", "")
    if root.tag != f"{{{SVG_NS}}}svg" or not re.fullmatch(r"0 0 \d+ \d+", view_box):
        raise SystemExit(f"{name}: not a plain square SVG")
    paths = []
    for element in root.iter(f"{{{SVG_NS}}}path"):
        data = element.get("d", "")
        if not re.fullmatch(r"[-0-9A-Za-z .,]+", data):
            raise SystemExit(f"{name}: unexpected path data")
        paths.append(f'<path d="{data}"/>')
    if len(paths) != sum(1 for _ in root.iter()) - 1:
        raise SystemExit(f"{name}: elements other than paths")
    size = view_box.split()[2]
    return (
        f'<svg xmlns="{SVG_NS}" width="{size}" height="{size}" viewBox="{view_box}">'
        + "".join(paths)
        + "</svg>\n"
    )


def read_icons(tarball: bytes, names: list[str]) -> dict[str, str]:
    """Each named icon and its 16 px design, when the release has one, minified."""
    icons: dict[str, str] = {}
    with tarfile.open(fileobj=io.BytesIO(tarball), mode="r:gz") as archive:
        members = set(archive.getnames())
        for name in names:
            for variant in (name, name.replace("_20_", "_16_", 1)):
                path = f"package/icons/{variant}.svg"
                if path not in members:
                    if variant == name:
                        raise SystemExit(f"{name} is not in @fluentui/svg-icons {VERSION}")
                    continue  # no 16 px design: the 20 px one is scaled
                member = archive.extractfile(path)  # read, never unpacked
                assert member is not None
                icons[variant] = minify(member.read(), variant)
    return icons


def main() -> None:
    """Download, check and write the icon subset and its licence."""
    tarball = download(TARBALL)
    digest = "sha512-" + base64.b64encode(hashlib.sha512(tarball).digest()).decode()
    if digest != INTEGRITY:
        raise SystemExit(f"{TARBALL} does not match the pinned sha512")
    icons = read_icons(tarball, wanted())
    licence = download(LICENCE).decode("utf-8").replace("\r\n", "\n").strip()
    if "MIT License" not in licence:
        raise SystemExit("unexpected licence text")
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.svg"):
        if old.stem not in icons and re.search(r"_(16|20)_", old.stem):
            old.unlink()
    for name, svg in icons.items():
        (OUT / f"{name}.svg").write_text(svg, encoding="utf-8", newline="\n")
    (OUT / "LICENSE.txt").write_text(
        f"Fluent UI System Icons {VERSION} (subset)\n"
        "https://github.com/microsoft/fluentui-system-icons\n"
        "Written by tools/fetch_icons.py; do not edit by hand.\n\n" + licence + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"Wrote {len(icons)} icons to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
