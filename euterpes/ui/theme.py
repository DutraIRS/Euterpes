"""The colours of the program: one dark palette, one light, dark by default."""

from __future__ import annotations

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

_DARK = {
    QPalette.ColorRole.Window: "#1e1f22",
    QPalette.ColorRole.WindowText: "#e8e8e8",
    QPalette.ColorRole.Base: "#25262a",
    QPalette.ColorRole.AlternateBase: "#2c2d31",
    QPalette.ColorRole.Text: "#e8e8e8",
    QPalette.ColorRole.Button: "#2c2d31",
    QPalette.ColorRole.ButtonText: "#e8e8e8",
    QPalette.ColorRole.ToolTipBase: "#3a3b40",
    QPalette.ColorRole.ToolTipText: "#e8e8e8",
    QPalette.ColorRole.BrightText: "#ffffff",
    QPalette.ColorRole.Highlight: "#3d5a80",
    QPalette.ColorRole.HighlightedText: "#ffffff",
    QPalette.ColorRole.Link: "#8ab4f8",
    QPalette.ColorRole.PlaceholderText: "#888a8f",
}

_LIGHT = {
    QPalette.ColorRole.Window: "#f4f4f4",
    QPalette.ColorRole.WindowText: "#1a1a1a",
    QPalette.ColorRole.Base: "#ffffff",
    QPalette.ColorRole.AlternateBase: "#ececec",
    QPalette.ColorRole.Text: "#1a1a1a",
    QPalette.ColorRole.Button: "#e4e4e4",
    QPalette.ColorRole.ButtonText: "#1a1a1a",
    QPalette.ColorRole.ToolTipBase: "#ffffff",
    QPalette.ColorRole.ToolTipText: "#1a1a1a",
    QPalette.ColorRole.BrightText: "#000000",
    QPalette.ColorRole.Highlight: "#3d5a80",
    QPalette.ColorRole.HighlightedText: "#ffffff",
    QPalette.ColorRole.Link: "#1a5fb4",
    QPalette.ColorRole.PlaceholderText: "#7a7a7a",
}

DISABLED_MULTIPLIER = 0.55


def palette(name: str) -> QPalette:
    """A whole palette for ``"dark"`` or ``"light"``; dark when the name is unknown."""
    colours = _LIGHT if name == "light" else _DARK
    pal = QPalette()
    for role, hex_colour in colours.items():
        colour = QColor(hex_colour)
        pal.setColor(role, colour)
        pal.setColor(QPalette.ColorGroup.Disabled, role, colour.darker(160))
    return pal


def apply_theme(app: QApplication, name: str = "dark") -> None:
    """Apply the named palette to ``app``. Dark is the default of the program."""
    app.setPalette(palette(name))
