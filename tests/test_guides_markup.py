"""Every guide's bold and italics show as such, in every language: no ``*`` stands in the text.

CommonMark closes ``**`` and ``*`` after punctuation only before a space or more punctuation,
so a label such as ``**变更…**`` runs on as text when a Chinese, Japanese or Korean word
follows it directly. Such a label ends with an invisible word joiner (U+2060) before its
``**`` or ``*``, or its colon goes outside: ``**播放**：``.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from tools.build_site import renderer

DOCS = Path(__file__).resolve().parents[1] / "docs"
GUIDES = sorted(DOCS.glob("*.md")) + sorted(DOCS.glob("locales/*/*.md"))


def _stray_asterisks(path: Path) -> list[int]:
    """The lines of paragraphs whose ``*`` show as text."""
    markdown = renderer()
    found = []
    for token in markdown.parse(path.read_text(encoding="utf-8")):
        if token.type != "inline" or "*" not in token.content or token.map is None:
            continue
        html = markdown.renderer.render(token.children or [], markdown.options, {})
        if "*" in re.sub(r"<code>.*?</code>", "", html, flags=re.S):
            found.append(token.map[0] + 1)
    return found


@pytest.mark.parametrize("path", GUIDES, ids=lambda path: path.relative_to(DOCS).as_posix())
def test_bold_and_italics_show_as_such(path: Path) -> None:
    assert _stray_asterisks(path) == []
