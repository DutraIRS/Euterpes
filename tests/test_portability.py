"""What keeps the core running on Windows, Linux and Android, checked from its source."""

from __future__ import annotations

import ast
from pathlib import Path

CORE = Path(__file__).resolve().parents[1] / "euterpes" / "core"
SOURCES = sorted(CORE.rglob("*.py"))
PLATFORM_CHECKS = {("sys", "platform"), ("os", "name"), ("os", "startfile")}


def _trees():
    for path in SOURCES:
        yield path.relative_to(CORE.parent), ast.parse(path.read_text(encoding="utf-8"))


def _opens_text_without_encoding(call: ast.Call) -> bool:
    """Whether a call reads or writes text in the encoding the platform picks."""
    func = call.func
    keywords = {each.arg: each.value for each in call.keywords}
    if isinstance(func, ast.Attribute) and func.attr in ("read_text", "write_text"):
        # Path.read_text(encoding), Path.write_text(data, encoding): the encoding may be positional.
        positional = 0 if func.attr == "read_text" else 1
        return "encoding" not in keywords and len(call.args) <= positional
    is_open = (isinstance(func, ast.Name) and func.id == "open") or (
        isinstance(func, ast.Attribute)
        and func.attr == "open"
        and not (isinstance(func.value, ast.Name) and func.value.id == "os")
    )
    if not is_open:
        return False
    place = 0 if isinstance(func, ast.Attribute) else 1  # open(path, mode) vs path.open(mode)
    mode = keywords.get("mode") or (call.args[place] if len(call.args) > place else None)
    binary = isinstance(mode, ast.Constant) and "b" in str(mode.value)
    return not binary and "encoding" not in keywords


def test_core_never_reads_or_writes_text_in_the_platforms_own_encoding():
    found = [
        f"{path}:{node.lineno}"
        for path, tree in _trees()
        for node in ast.walk(tree)
        if isinstance(node, ast.Call) and _opens_text_without_encoding(node)
    ]
    assert not found, f"open, read_text or write_text without encoding=: {found}"


def test_core_never_asks_which_platform_it_runs_on():
    found = [
        f"{path}:{node.lineno}"
        for path, tree in _trees()
        for node in ast.walk(tree)
        if isinstance(node, ast.Attribute)
        and isinstance(node.value, ast.Name)
        and (node.value.id, node.attr) in PLATFORM_CHECKS
    ]
    assert not found, f"platform checks in core (they belong to adapters): {found}"
