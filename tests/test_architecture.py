"""The layering rules of the package, checked from its import statements.

| Layer      | May import                                                        |
|------------|-------------------------------------------------------------------|
| core       | the standard library                                              |
| dsp        | numpy and core                                                    |
| adapters   | their input and output libraries, core and dsp. Never Qt.         |
| services   | core                                                              |
| ui         | anything                                                          |

Only ``euterpes.app`` and ``euterpes.__main__`` may import ``euterpes.ui``, and ``euterpes.cli``
(with ``cli_tools``), which paints pictures (PDF, PNG, SVG) with the engraver's painter,
offscreen. Any layer may import the bare ``euterpes`` package, which holds only names and
addresses. ``euterpes.mobile``, the Android app's facade, may import core, dsp, services and
``paths``, and ``omr_worker`` with homr for the camera scan, latex2mathml for LaTeX blocks, and
never Qt nor the interface.
"""

from __future__ import annotations

import ast
import subprocess
import sys
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[1] / "euterpes"

# layer -> (layers of this package it may import, third-party packages it may import)
RULES: dict[str, tuple[set[str], set[str]]] = {
    "core": ({"core"}, set()),
    "dsp": ({"core", "dsp"}, {"numpy"}),
    "adapters": (
        {"core", "dsp", "adapters"},
        {
            "numpy",
            "sounddevice",
            "mido",
            "rtmidi",
            "lameenc",
            "miniaudio",
            "pypdfium2",
            "fontTools",
            "soundfile",
        },
    ),
    "services": ({"core", "services"}, set()),
}
MAY_IMPORT_UI = {"app", "__main__", "cli", "cli_tools"}

# module at the root of the package -> the same kind of rule as a layer's
MODULE_RULES: dict[str, tuple[set[str], set[str]]] = {
    # The Android app's facade: what Chaquopy can load, never Qt nor the desktop interface.
    # (lameenc is imported where the MP3 is written: Chaquopy has it built for Android.
    # i18n imports Qt only for type checking, so the facade can show the phone's language.
    # The camera scan runs omr_worker, and so homr, in the app's own process. latex2mathml
    # writes a LaTeX block's formulas for the phone's web view.)
    "mobile": (
        {"core", "dsp", "services", "paths", "i18n", "omr_worker"},
        {"numpy", "lameenc", "homr", "latex2mathml"},
    ),
}

# Single imports past the rules above, each for a reason: (layer or root module, module).
EXCEPTIONS: set[tuple[str, str]] = {
    # The phone listens to an imported recording as the desktop does; the Android build copies
    # this one adapter (numpy only) and no other.
    ("mobile", "euterpes.adapters.sound_files"),
    # The scan adapter reads its worker's exit code and sweeps the folders a killed worker left;
    # both live with the worker, which the phone runs without the adapters.
    ("adapters", "euterpes.omr_worker"),
    # It also tells its workers how many threads to use, by the name the worker reads.
    ("adapters", "euterpes.omr_staves"),
}


def imported_modules(path: Path, package_root: Path) -> set[str]:
    """Every module a file imports, as absolute dotted names."""
    relative = path.relative_to(package_root.parent).with_suffix("")
    own_package = list(relative.parts[:-1])
    found: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            found.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            base = own_package[: len(own_package) - node.level + 1] if node.level else []
            module = ".".join([*base, *(node.module.split(".") if node.module else [])])
            for alias in node.names:
                submodule = f"{module}.{alias.name}"
                found.add(submodule if _is_module(submodule, package_root) else module)
    return found


def _is_module(dotted: str, package_root: Path) -> bool:
    """Whether a dotted name is a module or package of the tree under test.

    ``from euterpes import settings`` imports a module and ``from euterpes import APP_NAME``
    a constant. Only the file system tells them apart.
    """
    target = package_root.parent.joinpath(*dotted.split("."))
    return target.is_dir() or target.with_suffix(".py").is_file()


def violations(package_root: Path) -> list[str]:
    """Every import that breaks a rule, as ``file: imports module``."""
    name = package_root.name
    problems = []
    for path in sorted(package_root.rglob("*.py")):
        parts = path.relative_to(package_root).parts
        layer = parts[0] if len(parts) > 1 else ""
        for module in sorted(imported_modules(path, package_root)):
            top, _, rest = module.partition(".")
            target_layer = rest.split(".")[0] if top == name else None
            facade = "mobile" if layer == "" and path.stem.startswith("mobile") else layer
            if (facade, module) in EXCEPTIONS:
                continue
            if not _allowed(layer, path.stem, top, target_layer, top == name):
                problems.append(f"{path.relative_to(package_root.parent)}: imports {module}")
    return problems


def _allowed(layer: str, stem: str, top: str, target_layer: str | None, internal: bool) -> bool:
    if (
        internal
        and layer == ""
        and (stem == "mobile" or stem.startswith("mobile_"))
        and target_layer
        and target_layer.startswith("mobile_")
    ):
        return True
    if internal and target_layer == "ui":
        return layer == "ui" or (layer == "" and stem in MAY_IMPORT_UI)
    facade_rule = "mobile" if layer == "" and stem.startswith("mobile_") else stem
    rules = MODULE_RULES.get(facade_rule) if layer == "" else RULES.get(layer)
    if rules is None:
        return True  # ui and the modules at the root of the package may import anything else
    layers, third_party = rules
    if internal:
        return target_layer == "" or target_layer in layers
    return top in sys.stdlib_module_names or top in third_party


def test_the_package_follows_its_layering_rules():
    assert violations(PACKAGE) == []


def test_every_layer_exists():
    for layer in [*RULES, "ui"]:
        assert (PACKAGE / layer).is_dir(), f"missing layer: {layer}"


def test_mobile_facade_imports_without_qt():
    subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys; import euterpes.mobile; "
            "assert not any(m == 'PySide6' or m.startswith('PySide6.') for m in sys.modules)",
        ],
        check=True,
    )


def _write(root: Path, relative: str, source: str) -> None:
    target = root / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(source, encoding="utf-8")


def test_the_check_catches_each_kind_of_forbidden_import(tmp_path):
    package = tmp_path / "euterpes"
    _write(package, "__init__.py", "")
    _write(
        package,
        "core/ok.py",
        "import fractions\nfrom euterpes.core import other\nimport euterpes\n",
    )
    _write(package, "core/uses_numpy.py", "import numpy\n")
    _write(package, "core/uses_qt.py", "from PySide6.QtCore import QObject\n")
    _write(package, "core/uses_dsp.py", "from euterpes.dsp import synth\n")
    _write(package, "core/relative.py", "from ..ui import theme\n")
    _write(package, "dsp/ok.py", "import numpy\nfrom euterpes.core import model\n")
    _write(package, "dsp/uses_adapter.py", "from euterpes.adapters import audio\n")
    _write(package, "services/uses_adapter.py", "import sounddevice\n")
    _write(
        package,
        "services/uses_settings.py",
        "from euterpes import settings\nimport euterpes.paths\n",
    )
    _write(package, "adapters/uses_qt.py", "import PySide6.QtCore\n")
    _write(
        package,
        "ui/ok.py",
        "from PySide6.QtWidgets import QWidget\nfrom euterpes.services import x\n",
    )
    _write(package, "settings.py", "from euterpes.ui import theme\n")
    _write(package, "app.py", "from euterpes.ui import main_window\nimport PySide6\n")
    _write(
        package,
        "mobile.py",
        "import json\nimport numpy\nfrom euterpes.core import model\nfrom euterpes import paths\n"
        "from euterpes.ui import theme\nimport PySide6.QtCore\nfrom euterpes import settings\n"
        "from euterpes.adapters import audio\n",
    )
    _write(package, "mobile_score.py", "import euterpes.mobile_runtime\nimport PySide6\n")
    _write(package, "mobile_runtime.py", "")
    _write(package, "core/mobile_helper.py", "import euterpes.mobile_runtime\n")

    found = {problem.replace("\\", "/") for problem in violations(package)}

    assert found == {
        "euterpes/core/uses_numpy.py: imports numpy",
        "euterpes/core/uses_qt.py: imports PySide6.QtCore",
        "euterpes/core/uses_dsp.py: imports euterpes.dsp",
        "euterpes/core/relative.py: imports euterpes.ui",
        "euterpes/dsp/uses_adapter.py: imports euterpes.adapters",
        "euterpes/services/uses_adapter.py: imports sounddevice",
        "euterpes/services/uses_settings.py: imports euterpes.paths",
        "euterpes/services/uses_settings.py: imports euterpes.settings",
        "euterpes/adapters/uses_qt.py: imports PySide6.QtCore",
        "euterpes/settings.py: imports euterpes.ui",
        "euterpes/mobile.py: imports euterpes.ui",
        "euterpes/mobile.py: imports PySide6.QtCore",
        "euterpes/mobile.py: imports euterpes.settings",
        "euterpes/mobile.py: imports euterpes.adapters",
        "euterpes/mobile_score.py: imports PySide6",
        "euterpes/core/mobile_helper.py: imports euterpes.mobile_runtime",
    }


def names_of(path: Path) -> set[str]:
    """Every name a module has once it is imported."""
    found: set[str] = set()
    waiting: list[ast.AST] = [ast.parse(path.read_text(encoding="utf-8"))]
    while waiting:
        node = waiting.pop()
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
            found.add(node.name)
            continue  # what is inside is its own
        if isinstance(node, ast.Import | ast.ImportFrom):
            found |= {alias.asname or alias.name.split(".")[0] for alias in node.names}
        elif isinstance(node, ast.TypeAlias):
            found.add(node.name.id)
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            found.add(node.id)
        waiting += ast.iter_child_nodes(node)
    return found


def missing_names(package: Path) -> list[str]:
    """What the package's files import from one another that is not there."""
    names: dict[Path, set[str]] = {}
    missing = []
    for path in sorted(package.rglob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if not isinstance(node, ast.ImportFrom) or node.level or not node.module:
                continue
            first, *rest = node.module.split(".")
            if first != package.name:
                continue
            folder = package.joinpath(*rest)
            source = folder / "__init__.py" if folder.is_dir() else folder.with_suffix(".py")
            if not source.is_file():
                missing.append(f"{path.name}: {node.module}")
                continue
            has = names.setdefault(source, names_of(source))
            for alias in node.names:
                inside = folder / alias.name
                if alias.name not in has and not (
                    inside.is_dir() or inside.with_suffix(".py").is_file()
                ):
                    missing.append(f"{path.name}: {alias.name} from {node.module}")
    return missing


def test_every_name_imported_from_the_package_is_there():
    """Only the core is type-checked; elsewhere a name moved to another module breaks at a click."""
    assert missing_names(PACKAGE) == []


def test_a_name_that_moved_away_is_caught(tmp_path):
    package = tmp_path / "euterpes"
    package.mkdir()
    (package / "__init__.py").touch()
    (package / "here.py").write_text("KEPT = 1\nif KEPT:\n    also: int = 2\n", encoding="utf-8")
    (package / "asks.py").write_text(
        "from euterpes import here\n"
        "from euterpes.here import KEPT, also\n"
        "def late():\n"
        "    from euterpes.here import MOVED\n"
        "from euterpes.gone import anything\n",
        encoding="utf-8",
    )
    assert missing_names(package) == ["asks.py: euterpes.gone", "asks.py: MOVED from euterpes.here"]


def test_the_program_gives_no_file_to_pillow():
    """In the program's own code Pillow only draws our digits with our font, and opens no file.

    It comes with homr, in a version whose known faults are mended only in a later one that
    homr 0.7.1 does not accept: the audit of ``.github/workflows/ci.yml`` passes them over on
    the ground that no file of the user's reaches Pillow. A picture's resolution is read by
    ``core/picture_dpi.py`` and a TIFF file's pages are parted by OpenCV, in the worker. (The
    word reader opens with it the lines of handwriting that the program has drawn itself.)
    """
    users = {
        path.relative_to(PACKAGE).as_posix()
        for path in PACKAGE.rglob("*.py")
        if any(name.split(".")[0] == "PIL" for name in imported_modules(path, PACKAGE))
    }
    assert users == {"omr_metre.py"}
    assert "Image.open" not in (PACKAGE / "omr_metre.py").read_text(encoding="utf-8")
