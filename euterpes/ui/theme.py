"""The look of the program: five themes in the spirit of Windows 11, as in ZettelApp.

A :class:`Theme` holds every colour the interface uses: the window and its surfaces, text,
the accent, the paper and ink of the score, the marks of practice and the colours of the
LilyPond text. :func:`apply_theme` puts one on the application as a palette and a stylesheet,
and :func:`current` tells widgets which one is in use, so they paint with it.
"""

from __future__ import annotations

import os
import sys
from collections.abc import Callable, Iterator, Mapping, MutableMapping
from contextlib import contextmanager
from dataclasses import dataclass, field, fields, replace
from pathlib import Path

from PySide6.QtCore import SLOT, QObject, QPointF, Qt, Slot
from PySide6.QtDBus import QDBusConnection, QDBusMessage
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontDatabase,
    QGuiApplication,
    QImage,
    QPainter,
    QPainterPath,
    QPalette,
    QPen,
)
from PySide6.QtWidgets import QApplication

from euterpes import settings
from euterpes.i18n import N_

THEMES: dict[str, str] = {
    "system": N_("Follow Windows") if sys.platform == "win32" else N_("Follow the system"),
    "light": N_("Light"),
    "dark": N_("Dark"),
    "sepia": N_("Sepia"),
    "midnight": N_("Midnight"),
    "black": N_("Black"),
    "contrast": N_("High contrast"),
}
"""The themes by setting value, with their names for the interface (translate on display)."""

UI_FONTS = ["Segoe UI Variable Text", "Segoe UI"]
"""Windows' interface fonts. Elsewhere the desktop's own font follows them."""

SCORE_THEMES: dict[str, str] = {
    "match": N_("Match the program"),
    "light": N_("Light"),
    "dark": N_("Dark"),
    "sepia": N_("Sepia"),
    "midnight": N_("Midnight"),
    "black": N_("Black"),
    "contrast": N_("High contrast"),
}
"""The themes the score can have of its own, by setting value, with their names."""

LIGHT_SYNTAX = {
    "comment": "#6e7781",
    "string": "#1a7f37",
    "command": "#5b3fa0",
    "scheme": "#9a3a8c",
    "number": "#b35900",
    "error": "#cf222e",
    "brace": "#8a6d3b",
}
DARK_SYNTAX = {
    "comment": "#8b949e",
    "string": "#7ee2a8",
    "command": "#c4b1f2",
    "scheme": "#f0a6d8",
    "number": "#ffb86b",
    "error": "#ff7b72",
    "brace": "#d8b67a",
}


@dataclass(frozen=True, slots=True)
class Theme:
    """Every colour of one theme, as ``#rrggbb`` or ``#aarrggbb`` text."""

    name: str
    dark: bool
    window: str
    surface: str
    surface_alt: str
    sidebar: str
    hover: str
    pressed: str
    border: str
    border_strong: str
    text: str
    text_secondary: str
    text_muted: str
    accent: str
    accent_hover: str
    on_accent: str
    accent_subtle: str
    link: str
    highlight: str
    """The selection: of text, and of notes on the score."""
    on_highlight: str
    success: str
    warning: str
    danger: str
    missed: str
    paper: str
    ink: str
    cursor: str
    heart: str
    shadow: str
    """The notes played while practicing, drawn over the score: apart from every verdict."""
    syntax: dict[str, str] = field(default_factory=dict)

    def q(self, name: str) -> QColor:
        """A colour of the theme by attribute name, as a ``QColor``."""
        return QColor(getattr(self, name))


_LIGHT = Theme(
    name="light",
    dark=False,
    window="#f3f3f3",
    surface="#ffffff",
    surface_alt="#fafafa",
    sidebar="#ebebeb",
    hover="#0f000000",
    pressed="#08000000",
    border="#e5e5e5",
    border_strong="#cfcfcf",
    text="#1b1b1b",
    text_secondary="#5d5d5d",
    text_muted="#8a8a8a",
    accent="#6b4fa0",
    accent_hover="#7d62b3",
    on_accent="#ffffff",
    accent_subtle="#246b4fa0",
    link="#6b4fa0",
    highlight="#6b4fa0",
    on_highlight="#ffffff",
    success="#1a7f37",
    warning="#b35900",
    danger="#c42b1c",
    missed="#8250df",
    paper="#fbfaf6",
    ink="#1b1b1f",
    cursor="#d04a4a",
    heart="#e0457b",
    shadow="#1f6feb",
    syntax=LIGHT_SYNTAX,
)

_DARK = Theme(
    name="dark",
    dark=True,
    window="#202020",
    surface="#2b2b2b",
    surface_alt="#272727",
    sidebar="#1c1c1c",
    hover="#14ffffff",
    pressed="#0cffffff",
    border="#3a3a3a",
    border_strong="#4d4d4d",
    text="#f3f3f3",
    text_secondary="#c5c5c5",
    text_muted="#9a9a9a",
    accent="#b9a2e0",
    accent_hover="#cbb8ec",
    on_accent="#1b1430",
    accent_subtle="#33b9a2e0",
    link="#b9a2e0",
    highlight="#b9a2e0",
    on_highlight="#1b1430",
    success="#6ccb5f",
    warning="#f0b35a",
    danger="#ff99a4",
    missed="#c297ff",
    paper="#26262b",
    ink="#e9e7e2",
    cursor="#ff6b6b",
    heart="#ff7aa8",
    shadow="#58a6ff",
    syntax=DARK_SYNTAX,
)

_SEPIA = replace(
    _LIGHT,
    name="sepia",
    window="#ece3d0",
    surface="#f7f0e1",
    surface_alt="#f2e9d6",
    sidebar="#e3d8c1",
    hover="#14563c1f",
    pressed="#0c563c1f",
    border="#dccfb4",
    border_strong="#c7b796",
    text="#3b2f22",
    text_secondary="#6b5a45",
    text_muted="#93806a",
    accent="#9c4f2e",
    accent_hover="#b0603c",
    accent_subtle="#249c4f2e",
    link="#9c4f2e",
    highlight="#9c4f2e",
    on_highlight="#ffffff",
    paper="#f6edd8",
    ink="#33281c",
    cursor="#b8452f",
    heart="#b02d62",
    shadow="#2b6f9e",
    syntax={**LIGHT_SYNTAX, "command": "#8a3f22", "string": "#4f7a28", "brace": "#7a5a2e"},
)

_MIDNIGHT = replace(
    _DARK,
    name="midnight",
    window="#0f1724",
    surface="#162133",
    surface_alt="#131d2d",
    sidebar="#0b121d",
    hover="#18a8c7fa",
    pressed="#10a8c7fa",
    border="#22314a",
    border_strong="#31446a",
    text="#e3eaf5",
    text_secondary="#aebbd0",
    text_muted="#7d8ba3",
    accent="#7aa2f7",
    accent_hover="#94b6fa",
    on_accent="#0b1220",
    accent_subtle="#337aa2f7",
    link="#7aa2f7",
    highlight="#7aa2f7",
    on_highlight="#0b1220",
    paper="#121c2b",
    ink="#dde6f3",
    cursor="#ff7a90",
    shadow="#4fd1c5",
)

_CONTRAST = replace(
    _DARK,
    name="contrast",
    window="#000000",
    surface="#000000",
    surface_alt="#0a0a0a",
    sidebar="#000000",
    hover="#33ffffff",
    pressed="#22ffffff",
    border="#ffffff",
    border_strong="#ffffff",
    text="#ffffff",
    text_secondary="#ffffff",
    text_muted="#d0d0d0",
    accent="#ffd400",
    accent_hover="#ffe14d",
    on_accent="#000000",
    accent_subtle="#55ffd400",
    link="#ffd400",
    highlight="#ffd400",
    on_highlight="#000000",
    success="#3ff23f",
    warning="#ffb000",
    danger="#ff4d4d",
    missed="#ff66ff",
    paper="#000000",
    ink="#ffffff",
    cursor="#00e5ff",
    heart="#ff66a3",
    shadow="#66ccff",
    syntax={
        "comment": "#c0c0c0",
        "string": "#3ff23f",
        "command": "#ffd400",
        "scheme": "#ff66ff",
        "number": "#00e5ff",
        "error": "#ff4d4d",
        "brace": "#ffffff",
    },
)

_BLACK = replace(
    _DARK,
    name="black",
    window="#000000",
    surface="#000000",
    surface_alt="#0a0a0a",
    sidebar="#000000",
    hover="#1affffff",
    pressed="#10ffffff",
    border="#262626",
    border_strong="#3a3a3a",
    paper="#000000",
)
"""The dark theme on true black, for OLED screens: black pixels are switched off."""

_BY_NAME = {theme.name: theme for theme in (_LIGHT, _DARK, _SEPIA, _MIDNIGHT, _BLACK, _CONTRAST)}

_current: Theme = _LIGHT
_score_theme: Theme | None = None


def current() -> Theme:
    """The theme in use."""
    return _current


def score_theme() -> Theme:
    """The theme of the score: its own when one is chosen, else the program's."""
    return _score_theme or _current


def apply_score_theme(name: str) -> None:
    """Set the score's theme; ``match`` (or any unknown value) follows the program's.

    A selection colour chosen in Options goes over the score's own theme too.
    """
    global _score_theme
    if name in ("match", "") or name not in _BY_NAME:
        _score_theme = None
    else:
        chosen = settings.theme_colours().get("highlight", "")
        _score_theme = customised(_BY_NAME[name], {"highlight": chosen})


_NO_DESKTOP = {"offscreen", "minimal", "minimalegl"}  # Qt platforms without a desktop


def _gnome_dark_style() -> bool | None:
    """GNOME's dark style setting: True dark, False light, None without an answer.

    The settings portal first (color-scheme: 1 dark; 0, GNOME's "default", and 2 light), then
    gsettings. GNOME's Qt
    platform theme guesses from the GTK theme at start (light for Adwaita, whatever the style)
    and only catches up when the setting changes, so it can't be trusted there.
    """
    import os
    import re
    import subprocess

    desktops = {d.strip().casefold() for d in os.environ.get("XDG_CURRENT_DESKTOP", "").split(":")}
    if sys.platform != "linux" or "gnome" not in desktops:
        return None
    if QGuiApplication.instance() is None or QGuiApplication.platformName() in _NO_DESKTOP:
        return None

    def run(argv: list[str]) -> str:
        try:
            done = subprocess.run(argv, capture_output=True, text=True, timeout=2, check=False)
        except (OSError, subprocess.TimeoutExpired):
            return ""
        return done.stdout if done.returncode == 0 else ""

    reply = run(
        [
            "gdbus",
            "call",
            "--session",
            "--timeout=1",
            "--dest=org.freedesktop.portal.Desktop",
            "--object-path=/org/freedesktop/portal/desktop",
            "--method=org.freedesktop.portal.Settings.ReadOne",
            "org.freedesktop.appearance",
            "color-scheme",
        ]
    )
    match = re.search(r"uint32 (\d+)", reply)
    if match:
        return int(match.group(1)) == 1  # GNOME's "default" (0) is its light style
    key = run(["gsettings", "get", "org.gnome.desktop.interface", "color-scheme"])
    value = key.strip().strip("'\"")
    return value == "prefer-dark" if value else None


class _GnomeStyleWatch(QObject):
    """Calls back when GNOME's dark style changes, as the settings portal announces it."""

    def __init__(self, callback: Callable[[], None], parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.callback = callback

    @Slot(QDBusMessage)
    def changed(self, message: QDBusMessage) -> None:
        """A portal setting changed: call back for the colour scheme only."""
        if message.arguments()[:2] == ["org.freedesktop.appearance", "color-scheme"]:
            self.callback()


def watch_gnome_dark_style(callback: Callable[[], None], parent: QObject) -> bool:
    """On GNOME, call *callback* whenever the dark style is switched; False elsewhere.

    Qt's own colorSchemeChanged misses the switch to light when it started out guessing light
    (see _gnome_dark_style), so the settings portal is listened to directly.
    """
    import os

    desktops = {d.strip().casefold() for d in os.environ.get("XDG_CURRENT_DESKTOP", "").split(":")}
    if sys.platform != "linux" or "gnome" not in desktops:
        return False
    if QGuiApplication.instance() is None or QGuiApplication.platformName() in _NO_DESKTOP:
        return False
    watch = _GnomeStyleWatch(callback, parent)
    connected = QDBusConnection.sessionBus().connect(  # type: ignore[call-overload]
        "org.freedesktop.portal.Desktop",
        "/org/freedesktop/portal/desktop",
        "org.freedesktop.portal.Settings",
        "SettingChanged",
        watch,
        SLOT("changed(QDBusMessage)"),  # PySide6 takes the signature as text; its stubs say bytes
    )
    return bool(connected)


@contextmanager
def kde_file_dialogs(environ: MutableMapping[str, str] | None = None) -> Iterator[None]:
    """Create the QApplication inside this on KDE Plasma to get KDE's file dialogs.

    Qt's KDE platform theme isn't part of PySide6, and without it Qt shows its own dialog. Qt's
    portal theme asks xdg-desktop-portal-kde instead, and keeps the colour scheme, fonts and
    icons Qt reads from KDE. A platform theme the user chose wins. The variable is removed
    again once Qt has read it, so programs the app starts keep their own platform theme.
    """
    environ = os.environ if environ is None else environ
    desktops = {d.strip().casefold() for d in environ.get("XDG_CURRENT_DESKTOP", "").split(":")}
    chosen = sys.platform == "linux" and "kde" in desktops and "QT_QPA_PLATFORMTHEME" not in environ
    if chosen:
        environ["QT_QPA_PLATFORMTHEME"] = "xdgdesktopportal"
    try:
        yield
    finally:
        if chosen:
            environ.pop("QT_QPA_PLATFORMTHEME", None)


def system_prefers_dark() -> bool:
    """Whether the operating system is set to a dark appearance.

    On GNOME its dark style setting, elsewhere what Qt's platform theme reports.
    """
    dark = _gnome_dark_style()
    if dark is not None:
        return dark
    return QGuiApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark


def build_theme(name: str, colours: Mapping[str, str] | None = None) -> Theme:
    """The theme for a setting value; ``system`` follows the operating system's appearance.

    ``colours`` are the person's own over it (G22, G24): ``accent``, ``text``, ``link``
    (links) and ``highlight`` (the selection), as ``#rrggbb``.
    """
    if name == "system" or name not in _BY_NAME:
        base = _DARK if system_prefers_dark() else _LIGHT
    else:
        base = _BY_NAME[name]
    return customised(base, colours or {})


def customised(theme: Theme, colours: Mapping[str, str]) -> Theme:
    """The theme with chosen colours over its own; empty or invalid ones are ignored.

    The shades that go with each are worked out from it: the accent's hover and pale tint, and
    black or white on the accent, whichever reads better; the text's secondary and muted greys.
    Links and the selection that were the theme's accent follow a chosen accent.
    """
    chosen = {k: QColor(v).name() for k, v in colours.items() if v and QColor.isValidColorName(v)}
    if "accent" in chosen:
        accent = chosen["accent"]
        if theme.link == theme.accent:
            chosen.setdefault("link", accent)
        if theme.highlight == theme.accent:
            chosen.setdefault("highlight", accent)
        theme = replace(
            theme,
            accent=accent,
            accent_hover=_mix(accent, theme.window, 0.85),
            accent_subtle=_mix(accent, theme.window, 0.2),
            on_accent=readable_on(accent),
        )
    if "link" in chosen:
        theme = replace(theme, link=chosen["link"])
    if "highlight" in chosen:
        theme = replace(
            theme, highlight=chosen["highlight"], on_highlight=readable_on(chosen["highlight"])
        )
    if "text" in chosen:
        text = chosen["text"]
        theme = replace(
            theme,
            text=text,
            text_secondary=_mix(text, theme.window, 0.75),
            text_muted=_mix(text, theme.window, 0.55),
        )
    return theme


def _mix(colour: str, under: str, share: float) -> str:
    """``share`` of ``colour`` over ``under``, as ``#rrggbb``."""
    top, bottom = QColor(colour), QColor(under)
    channels = (
        round(a * share + b * (1 - share))
        for a, b in zip(top.getRgb()[:3], bottom.getRgb()[:3], strict=True)
    )
    return "#{:02x}{:02x}{:02x}".format(*channels)


def luminance(colour: str) -> float:
    """The relative luminance of a colour, as WCAG measures it."""

    def linear(channel: int) -> float:
        value = channel / 255
        return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4

    red, green, blue = QColor(colour).getRgb()[:3]
    return 0.2126 * linear(red) + 0.7152 * linear(green) + 0.0722 * linear(blue)


def readable_on(colour: str) -> str:
    """Black or white, whichever stands out more on ``colour``."""
    light = luminance(colour)
    return "#000000" if (light + 0.05) / 0.05 >= 1.05 / (light + 0.05) else "#ffffff"


def ui_font(point_size: float = 10.0, weight: QFont.Weight = QFont.Weight.Normal) -> QFont:
    """The interface font at a size."""
    font = QFont()
    font.setFamilies(
        [*UI_FONTS, QFontDatabase.systemFont(QFontDatabase.SystemFont.GeneralFont).family()]
    )
    font.setPointSizeF(point_size)
    font.setWeight(weight)
    return font


def _draw_indicator(name: str, colour: str, path: Path) -> None:
    """Paint a check mark or a chevron into a small PNG that the stylesheet can show."""
    image = QImage(32, 32, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    points = {
        "check": [(8, 17), (13.5, 22.5), (24, 10.5)],
        "down": [(8, 12), (16, 20), (24, 12)],
        "up": [(8, 20), (16, 12), (24, 20)],
    }[name]
    shape = QPainterPath(QPointF(*points[0]))
    for point in points[1:]:
        shape.lineTo(QPointF(*point))
    width = 3.4 if name == "check" else 2.6
    pen = QPen(QColor(colour), width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    painter.drawPath(shape)
    painter.end()
    image.save(str(path), "PNG")


def _indicator_folder(theme: Theme) -> str:
    """The folder of the theme's check mark and chevrons, drawn once into the local cache."""
    from euterpes.paths import local_data_dir

    folder = local_data_dir() / "Cache" / f"theme-{theme.name}"
    folder.mkdir(parents=True, exist_ok=True)
    for name, colour in (
        ("check", theme.on_accent),
        ("down", theme.text_secondary),
        ("up", theme.text_secondary),
    ):
        path = folder / f"{name}.png"
        if not path.exists():
            _draw_indicator(name, colour, path)
    return folder.as_posix()


def _css(colour: str) -> str:
    """A colour for the stylesheet: translucent ones become ``rgba()``."""
    value = QColor(colour)
    if value.alpha() < 255:
        return f"rgba({value.red()}, {value.green()}, {value.blue()}, {value.alpha()})"
    return value.name()


def _css_values(theme: Theme) -> dict[str, str]:
    return {
        item.name: _css(getattr(theme, item.name))
        for item in fields(theme)
        if isinstance(getattr(theme, item.name), str) and item.name != "name"
    } | {
        "tab": str(TAB_PAD_X),
        "ribbon_tab": str(RIBBON_TAB_PAD_X),
        "tab_chosen_weight": str(TAB_CHOSEN_WEIGHT),
    }


TAB_PAD_X = 14
"""The stylesheet paints this many pixels either side of a plain tab's text."""

RIBBON_TAB_PAD_X = 12
"""The stylesheet paints this many pixels either side of a ribbon tab's text."""

TAB_CHOSEN_WEIGHT = 600
"""The weight the stylesheet gives a chosen tab's text, which makes it a little wider."""


_QSS = """
QMainWindow, QDialog {{ background: {window}; }}
QWidget {{ color: {text}; }}
QWidget#Page {{ background: {window}; }}
QWidget#NavRail {{ background: {sidebar}; }}
QWidget#Toolbar, QWidget#TransportBar {{ background: {window}; }}
QWidget#TransportBar {{ border-top: 1px solid {border}; }}
QWidget#Toolbar {{ border-bottom: 1px solid {border}; }}
QWidget#Ribbon {{ background: {window}; border-bottom: 1px solid {border}; }}
QWidget#RibbonPage {{ background: {surface}; border-top: 1px solid {border}; }}
QFrame#RibbonGroup {{ background: transparent; border: none;
    border-right: 1px solid {border}; }}
QLabel#RibbonCaption {{ color: {text_muted}; font-size: 8pt; }}
QFrame#RibbonGroup QToolButton {{ padding: 2px; }}
QToolButton#RibbonLarge {{ padding: 2px 6px; }}
QWidget#Ribbon QTabBar::tab {{ padding: 5px {ribbon_tab}px; }}
QFrame#Card, QWidget#Card {{ background: {surface}; border: 1px solid {border};
    border-radius: 8px; }}
QLabel {{ background: transparent; }}
QLabel[role="title"] {{ font-size: 18pt; font-weight: 600; }}
QLabel[role="heading"] {{ font-size: 12pt; font-weight: 600; }}
QLabel[role="section"] {{ font-weight: 600; color: {text_secondary}; }}
QLabel[role="secondary"] {{ color: {text_secondary}; }}
QLabel[role="secondary"][armed="true"] {{ color: {accent}; }}
QLabel[role="caption"] {{ color: {text_muted}; font-size: 8.5pt; }}
QLabel[role="hero"] {{ font-size: 40pt; font-weight: 600; }}
QLabel[role="danger"] {{ color: {danger}; }}
QLabel#PointerTag {{ background: {surface}; border: 1px solid {border_strong};
    border-radius: 4px; padding: 4px 8px; }}
QLineEdit, QPlainTextEdit, QTextEdit, QSpinBox, QDoubleSpinBox, QComboBox {{
    background: {surface}; border: 1px solid {border}; border-bottom-color: {border_strong};
    border-radius: 4px; padding: 4px 8px; selection-background-color: {highlight};
    selection-color: {on_highlight}; }}
QPlainTextEdit#Editor {{ border: none; border-radius: 0; padding: 6px; }}
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus {{
    border-bottom: 2px solid {accent}; padding-bottom: 3px; }}
QPushButton:focus {{ border: 2px solid {accent}; padding: 4px 13px; }}
QPushButton[accent="true"]:focus {{ border: 2px solid {text}; padding: 4px 13px; }}
QToolButton:focus {{ border-color: {accent}; }}
QToolButton[popupMode="1"]:focus {{ border-color: {accent}; }}
QCheckBox:focus::indicator, QRadioButton:focus::indicator {{ border-color: {accent}; }}
QComboBox::drop-down {{ border: none; width: 22px; }}
QComboBox::down-arrow {{ image: url({images}/down.png); width: 10px; height: 10px; }}
QComboBox QAbstractItemView {{ background: {surface}; border: 1px solid {border};
    selection-background-color: {hover}; selection-color: {text}; outline: 0; }}
QSpinBox, QDoubleSpinBox {{ padding-right: 22px; }}
QSpinBox::up-button, QSpinBox::down-button, QDoubleSpinBox::up-button,
QDoubleSpinBox::down-button {{ border: none; background: transparent; width: 20px; }}
QSpinBox::up-arrow, QDoubleSpinBox::up-arrow {{ image: url({images}/up.png); width: 9px;
    height: 9px; }}
QSpinBox::down-arrow, QDoubleSpinBox::down-arrow {{ image: url({images}/down.png); width: 9px;
    height: 9px; }}
QFrame#Card {{ background: {surface}; border: 1px solid {border}; border-radius: 10px; }}
QFrame#Card QLabel, QFrame#Card QCheckBox {{ background: transparent; }}
QPushButton {{ background: {surface}; border: 1px solid {border};
    border-bottom-color: {border_strong}; border-radius: 4px; padding: 5px 14px;
    min-height: 20px; }}
QPushButton:hover {{ background: {surface_alt}; }}
QPushButton:pressed {{ background: {window}; color: {text_secondary}; }}
QPushButton:disabled {{ color: {text_muted}; }}
QPushButton:checked {{ background: {accent_subtle}; border-color: {accent}; color: {text}; }}
QPushButton[accent="true"] {{ background: {accent}; color: {on_accent}; border: 1px solid {accent};
    font-weight: 600; }}
QPushButton[accent="true"]:hover {{ background: {accent_hover}; border-color: {accent_hover}; }}
QPushButton[tone="go"], QPushButton[tone="go"]:checked {{ background: {success};
    color: {on_success}; border: 1px solid {success}; font-weight: 600; }}
QToolButton {{ background: transparent; border: 2px solid transparent; border-radius: 4px;
    padding: 4px; }}
QToolButton[tone="heart"] {{ color: {heart}; }}
QToolButton:hover {{ background: {hover}; }}
QToolButton:pressed {{ background: {pressed}; }}
QToolButton:checked {{ background: {accent_subtle}; border: 2px inset {accent}; }}
QToolButton:checked:hover {{ background: {accent_subtle}; }}
QToolButton::menu-indicator {{ image: url({images}/down.png); width: 8px; height: 8px;
    subcontrol-origin: padding; subcontrol-position: right center; }}
QToolButton[popupMode="2"] {{ padding-right: 16px; }}
QToolButton[popupMode="1"] {{ padding-right: 20px; border: 1px solid {border}; }}
QToolButton::menu-button {{ border: none; border-left: 1px solid {border}; width: 18px;
    border-top-right-radius: 4px; border-bottom-right-radius: 4px; }}
QToolButton::menu-button:hover {{ background: {hover}; }}
QToolButton::menu-arrow {{ image: url({images}/down.png); width: 10px; height: 10px; }}
QToolButton#NavButton {{ border-radius: 6px; padding: 6px 2px; font-size: 8pt;
    color: {text_secondary}; }}
QToolButton#NavButton:checked {{ background: {surface}; color: {text}; }}
QToolButton#StatusButton {{ padding: 2px; }}
QCheckBox, QRadioButton {{ spacing: 8px; background: transparent; }}
QCheckBox::indicator {{ width: 16px; height: 16px; border: 1px solid {border_strong};
    border-radius: 4px; background: {surface}; }}
QCheckBox::indicator:checked {{ background: {accent}; border-color: {accent};
    image: url({images}/check.png); }}
QRadioButton::indicator {{ width: 16px; height: 16px; border: 1px solid {border_strong};
    border-radius: 9px; background: {surface}; }}
QRadioButton::indicator:checked {{ width: 8px; height: 8px; border: 5px solid {accent};
    background: {on_accent}; }}
QListWidget {{ background: {surface}; border: none; outline: 0; }}
QListWidget::item {{ padding: 4px 6px; border-radius: 4px; }}
QListWidget::item:hover {{ background: {hover}; }}
QListWidget::item:selected {{ background: {accent_subtle}; color: {text}; }}
QScrollArea {{ border: none; background: {paper}; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 2px; }}
QScrollBar::handle {{ background: {border_strong}; border-radius: 3px; min-height: 28px;
    min-width: 28px; }}
QScrollBar::handle:hover {{ background: {text_muted}; }}
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{
    width: 0; height: 0; background: none; }}
QMenuBar {{ background: {window}; padding: 2px 4px; }}
QMenuBar::item {{ padding: 4px 10px; border-radius: 4px; background: transparent; }}
QMenuBar::item:selected {{ background: {hover}; }}
QWidget#TitleBar {{ background: {sidebar}; }}
QWidget#TitleBar QMenuBar {{ background: transparent; padding: 0; }}
QLabel#TitleText {{ color: {text_muted}; }}
QWidget#TitleBar QToolButton {{ border: none; border-radius: 0; background: transparent;
    color: {text}; padding: 0; }}
QWidget#TitleBar QToolButton:hover {{ background: {hover}; }}
QToolButton#TitleButton_close:hover {{ background: #c42b1c; color: #ffffff; }}
QMenu {{ background: {surface}; border: 1px solid {border}; border-radius: 8px; padding: 4px; }}
QMenu::item {{ padding: 6px 28px 6px 12px; border-radius: 4px; }}
QMenu::item:selected {{ background: {hover}; color: {text}; }}
QMenu::item:disabled {{ color: {text_muted}; }}
QMenu::separator {{ height: 1px; background: {border}; margin: 4px 8px; }}
QMenu::indicator {{ width: 14px; height: 14px; margin-left: 6px; }}
QSlider:horizontal {{ min-height: 24px; }}
QSlider::groove:horizontal {{ height: 4px; background: {border_strong}; border-radius: 2px; }}
QSlider::sub-page:horizontal {{ background: {accent}; border-radius: 2px; }}
QSlider::handle:horizontal {{ background: {surface}; border: 4px solid {accent}; width: 10px;
    height: 10px; margin: -7px 0; border-radius: 9px; }}
QSplitter::handle {{ background: {border}; }}
QToolTip {{ background: {surface}; color: {text}; border: 1px solid {border}; padding: 6px 8px; }}
QDockWidget {{ titlebar-close-icon: none; }}
QDockWidget::title {{ background: {window}; padding: 6px; }}
QTabBar::tab {{ background: transparent; border: none; padding: 7px {tab}px;
    color: {text_secondary}; }}
QTabBar::tab:selected {{ color: {text}; border-bottom: 2px solid {accent};
    font-weight: {tab_chosen_weight}; }}
"""


def stylesheet(theme: Theme) -> str:
    """The stylesheet of a theme."""
    return _QSS.format(
        images=_indicator_folder(theme), on_success=on_success(theme), **_css_values(theme)
    )


def on_success(theme: Theme) -> str:
    """The text colour on a green button: white on a dark green, the window's dark on a light."""
    return theme.window if theme.dark else "#ffffff"


def palette(theme: Theme) -> QPalette:
    """The Qt palette of a theme, for widgets the stylesheet does not reach."""
    roles = {
        QPalette.ColorRole.Window: theme.window,
        QPalette.ColorRole.WindowText: theme.text,
        QPalette.ColorRole.Base: theme.surface,
        QPalette.ColorRole.AlternateBase: theme.surface_alt,
        QPalette.ColorRole.Text: theme.text,
        QPalette.ColorRole.Button: theme.surface,
        QPalette.ColorRole.ButtonText: theme.text,
        QPalette.ColorRole.Highlight: theme.highlight,
        QPalette.ColorRole.HighlightedText: theme.on_highlight,
        QPalette.ColorRole.ToolTipBase: theme.surface,
        QPalette.ColorRole.ToolTipText: theme.text,
        QPalette.ColorRole.PlaceholderText: theme.text_muted,
        QPalette.ColorRole.Link: theme.link,
        QPalette.ColorRole.Mid: theme.border_strong,
        QPalette.ColorRole.Midlight: theme.border,
        QPalette.ColorRole.Light: theme.surface,
        QPalette.ColorRole.Dark: theme.border_strong,
        QPalette.ColorRole.BrightText: theme.text,
        QPalette.ColorRole.Accent: theme.accent,
    }
    result = QPalette()
    for role, colour in roles.items():
        result.setColor(role, QColor(colour))
    for role in (
        QPalette.ColorRole.Text,
        QPalette.ColorRole.ButtonText,
        QPalette.ColorRole.WindowText,
    ):
        result.setColor(QPalette.ColorGroup.Disabled, role, QColor(theme.text_muted))
    return result


def apply_theme(
    app: QApplication,
    name: str = "system",
    font_size: float = 10.0,
    colours: Mapping[str, str] | None = None,
) -> Theme:
    """Put a theme on the application and make it the current one. Returns it.

    Without ``colours``, the ones chosen in Options are put over the theme.
    """
    global _current
    theme = build_theme(name, settings.theme_colours() if colours is None else colours)
    _current = theme
    if _score_theme is not None:
        apply_score_theme(_score_theme.name)  # its selection colour may have changed
    app.setStyle("Fusion")
    app.setPalette(palette(theme))
    app.setFont(ui_font(font_size))
    app.setStyleSheet(stylesheet(theme))
    return theme
