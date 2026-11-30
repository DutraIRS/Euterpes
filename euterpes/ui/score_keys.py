"""The keys of the score view: which edit a key asks for, and how many sheets it turns."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeyEvent

_ARROW_PAGES = {
    Qt.Key.Key_Left: -1,
    Qt.Key.Key_Up: -1,
    Qt.Key.Key_Right: 1,
    Qt.Key.Key_Down: 1,
}

_KEYS = {
    Qt.Key.Key_Up: "up",
    Qt.Key.Key_Down: "down",
    Qt.Key.Key_Left: "previous",
    Qt.Key.Key_Right: "next",
    Qt.Key.Key_Delete: "rest",
    Qt.Key.Key_Insert: "bar insert",
    Qt.Key.Key_Backspace: "rest",
    Qt.Key.Key_Period: "dot",
    Qt.Key.Key_Plus: "sharp",
    Qt.Key.Key_Minus: "flat",
    Qt.Key.Key_Equal: "natural",
    Qt.Key.Key_Escape: "cancel",
}


_CONTROL_KEYS = {
    Qt.Key.Key_C: "copy",
    Qt.Key.Key_X: "cut",
    Qt.Key.Key_V: "paste",
    Qt.Key.Key_D: "duplicate",
    Qt.Key.Key_A: "select all",
}


def key_command(key: int, modifiers: Qt.KeyboardModifier, text: str) -> str | None:
    """The editing command of a key, or None for a key that does not edit."""
    control = bool(modifiers & Qt.KeyboardModifier.ControlModifier)
    if key in (Qt.Key.Key_Up, Qt.Key.Key_Down) and control:
        return "octave up" if key == Qt.Key.Key_Up else "octave down"
    if control:
        return _CONTROL_KEYS.get(Qt.Key(key))
    if key in _KEYS:
        return _KEYS[Qt.Key(key)]
    # The key's text, or, for a key event that carries none, the key itself.
    typed = (text or _TYPED.get(key, "")).lower()
    if typed and typed in "123456":
        return f"value {int(typed) - 1}"
    if typed == "e":
        return "toggle edit"  # E switches Read and Edit (ADR 9 §1); it no longer writes a note
    if typed and typed in "abcdfg":
        return f"add {typed}"
    return None


def page_step(event: QKeyEvent, page: int, pages: int, selected: bool) -> int | None:
    """How many sheets a key turns in page mode, or None if it is not a page key.

    Page Up and Down always turn one; Home and End go to the first and last. With no note
    selected the arrow keys turn too (left and up back, right and down on); with one
    selected they stay what they are, edits to that note.

    Args:
        event: The key pressed.
        page: The sheet shown, from 0.
        pages: How many sheets there are.
        selected: Whether a note is selected.
    """
    key = event.key()
    modifiers = event.modifiers() & ~Qt.KeyboardModifier.KeypadModifier
    if modifiers == Qt.KeyboardModifier.AltModifier:  # Alt and an arrow always turn
        return _ARROW_PAGES.get(Qt.Key(key))
    if modifiers:
        return None
    if key == Qt.Key.Key_Home:
        return -page
    if key == Qt.Key.Key_End:
        return max(pages - 1, 0) - page
    if key in (Qt.Key.Key_PageDown, Qt.Key.Key_PageUp):
        return 1 if key == Qt.Key.Key_PageDown else -1
    if selected:
        return None
    return _ARROW_PAGES.get(Qt.Key(key))


_TYPED = {
    **{int(Qt.Key.Key_A) + index: letter for index, letter in enumerate("abcdefg")},
    **{int(Qt.Key.Key_1) + index: digit for index, digit in enumerate("123456")},
}
