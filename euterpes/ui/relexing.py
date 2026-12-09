"""The tokens of the editor's text, kept up to date as it is typed.

Lexing a large score again on every key press takes tenths of a second. A token depends only on
the text from where it starts to at most :data:`LOOKAHEAD` characters past its end, or to the end
of the text: the lexer never looks back past a token's start. So after a change,

* the tokens that end at least that far before it are as they were, and
* lexing goes on from the last of them until, past the change, it reaches a place where a token
  began before: the text from there on is the same, so the old tokens are too, only moved.

The result is exactly that of lexing the whole text, which the tests compare after every change.
"""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from collections.abc import Iterator

from euterpes.core.lilypond import TokenKind, tokenize

LOOKAHEAD = 64
"""More characters past a token's end than the lexer looks at, which is twelve at most."""

WINDOW = 256
"""The characters lexed first while looking for where the old tokens fit again, doubled after."""


class Tokens:
    """The tokens of a text, as their kinds and ends: each starts where the one before ends."""

    def __init__(self) -> None:
        self.text = ""
        self.kinds: list[TokenKind] = []
        self.ends: list[int] = []

    def update(self, text: str) -> None:
        """Take the tokens of ``text``, lexing only what differs from the text held."""
        old = self.text
        if text == old:
            return
        self.text = text
        if not old:
            tokens = tokenize(text)
            self.kinds = [token.kind for token in tokens]
            self.ends = [token.end for token in tokens]
            return
        head = _shared_start(old, text)
        tail = _shared_end(old, text, min(len(old), len(text)) - head)
        first = bisect_right(self.ends, head - LOOKAHEAD)  # the tokens before it stand
        offset = self.ends[first - 1] if first else 0
        kinds, ends, resume = self._relex(text, offset, len(text) - tail, len(text) - len(old))
        moved = len(text) - len(old)
        if moved:
            self.ends[resume:] = map(moved.__add__, self.ends[resume:])
        self.ends[first:resume] = ends
        self.kinds[first:resume] = kinds

    def _relex(
        self, text: str, offset: int, settled: int, moved: int
    ) -> tuple[list[TokenKind], list[int], int]:
        """Lex ``text`` from ``offset`` until the old tokens fit again.

        From ``settled`` on, the text is the old text, ``moved`` characters further on.

        Returns:
            The new kinds and ends, and which of the old tokens is the first to keep after them.
        """
        kinds: list[TokenKind] = []
        ends: list[int] = []
        width = WINDOW
        while offset < len(text):
            window = text[offset : offset + width]
            whole = offset + width >= len(text)
            done = 0  # how far into the window the tokens are sure
            for token in tokenize(window):
                if not whole and token.end + LOOKAHEAD > len(window):
                    break  # it may have been cut short by the window's end
                done = token.end
                kinds.append(token.kind)
                end = offset + done
                ends.append(end)
                if end >= settled:
                    index = bisect_left(self.ends, end - moved)
                    if index < len(self.ends) and self.ends[index] == end - moved:
                        return kinds, ends, index + 1
            offset += done
            width *= 2
        return kinds, ends, len(self.ends)

    def overlapping(self, begin: int, end: int) -> Iterator[tuple[TokenKind, int, int]]:
        """The kind, start and end of each token with characters from ``begin`` up to ``end``."""
        index = bisect_right(self.ends, begin)
        start = self.ends[index - 1] if index else 0
        while index < len(self.ends) and start < end:
            stop = self.ends[index]
            yield self.kinds[index], start, stop
            start = stop
            index += 1


def _shared_start(old: str, new: str) -> int:
    """How many characters two texts have in common at their start."""
    low, high = 0, min(len(old), len(new))
    while low < high:  # halving, so that long stretches are compared at the speed of memory
        middle = (low + high + 1) // 2
        if old[low:middle] == new[low:middle]:
            low = middle
        else:
            high = middle - 1
    return low


def _shared_end(old: str, new: str, most: int) -> int:
    """How many characters two texts have in common at their end, up to ``most``."""
    low, high = 0, most
    while low < high:
        middle = (low + high + 1) // 2
        if old[len(old) - middle : len(old) - low] == new[len(new) - middle : len(new) - low]:
            low = middle
        else:
            high = middle - 1
    return low
