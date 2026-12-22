"""The phone's stand-in for OpenCV has every function and constant the page readers use.

A reader that calls one it lacks fails on the phone alone, and quietly: the notes go on without
what it would have found.
"""

import ast
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
STAND_IN = ROOT / "android" / "app" / "src" / "main" / "python" / "cv2" / "__init__.py"
READERS = sorted((ROOT / "euterpes").glob("omr_*.py"))


def _tree(path: Path) -> ast.Module:
    return ast.parse(path.read_text(encoding="utf-8"))


def _names() -> set[str]:
    """What the stand-in defines: its functions, classes and constants."""
    names: set[str] = set()
    for node in _tree(STAND_IN).body:
        if isinstance(node, ast.FunctionDef | ast.ClassDef):
            names.add(node.name)
        elif isinstance(node, ast.Assign):
            names |= {
                each.id
                for target in node.targets
                for each in ast.walk(target)
                if isinstance(each, ast.Name)
            }
    return names


@pytest.mark.parametrize("reader", READERS, ids=lambda path: path.stem)
def test_the_phone_has_what_a_page_reader_asks_of_opencv(reader: Path) -> None:
    used = {
        node.attr
        for node in ast.walk(_tree(reader))
        if isinstance(node, ast.Attribute)
        and isinstance(node.value, ast.Name)
        and node.value.id == "cv2"
    }
    assert used <= _names()


def test_the_music_font_goes_to_the_phone_with_the_readers() -> None:
    build = (ROOT / "android" / "app" / "build.gradle.kts").read_text(encoding="utf-8")
    left_out = build.split("exclude(", 1)[1].split(")", 1)[0]
    assert "Bravura.otf" not in left_out
