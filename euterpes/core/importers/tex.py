r"""Finding the LilyPond music inside a LaTeX document written for ``lilypond-book``.

Such documents hold music in ``\begin{lilypond} ... \end{lilypond}`` environments and in inline
``\lilypond{...}`` commands, each with optional ``[options]``. Every fragment is a piece of
LilyPond text that can be opened as a score.
"""

from __future__ import annotations

import re

_ENVIRONMENT = re.compile(r"\\begin\{lilypond\}(?:\[[^\]]*\])?(.*?)\\end\{lilypond\}", re.DOTALL)
_INLINE = re.compile(r"\\lilypond(?:\[[^\]]*\])?\{")


def lilypond_fragments(text: str) -> list[str]:
    """Every LilyPond fragment of a LaTeX document, in the order they appear, trimmed."""
    found: list[tuple[int, str]] = [
        (match.start(), match.group(1)) for match in _ENVIRONMENT.finditer(text)
    ]
    for match in _INLINE.finditer(text):
        body = _braced(text, match.end())
        if body is not None:
            found.append((match.start(), body))
    return [fragment.strip() for _, fragment in sorted(found) if fragment.strip()]


def _braced(text: str, start: int) -> str | None:
    """The text up to the brace that closes the one opened just before ``start``."""
    depth = 1
    for position in range(start, len(text)):
        if text[position] == "{":
            depth += 1
        elif text[position] == "}":
            depth -= 1
            if depth == 0:
                return text[start:position]
    return None
