"""Light or dark from the desktop: GNOME's own dark style setting, else Qt's report."""

import subprocess
import sys

import pytest

pytestmark = pytest.mark.skipif(sys.platform != "linux", reason="Linux desktops only")


@pytest.fixture
def gnome(monkeypatch):
    """A GNOME session whose portal (gdbus) and gsettings answer what the test sets."""
    from PySide6.QtWidgets import QApplication

    from euterpes.ui import theme

    QApplication.instance() or QApplication(["test"])
    monkeypatch.setattr(theme, "_NO_DESKTOP", set())
    monkeypatch.setenv("XDG_CURRENT_DESKTOP", "ubuntu:GNOME")
    answers: dict[str, str] = {}
    asked: list[str] = []

    def run(argv, **_kwargs):
        asked.append(argv[0])
        out = answers.get(argv[0])
        return subprocess.CompletedProcess(argv, 0 if out is not None else 1, out or "", "")

    monkeypatch.setattr(subprocess, "run", run)
    return type("Gnome", (), {"answers": answers, "asked": asked})


@pytest.mark.parametrize(
    ("portal", "gsettings", "dark"),
    [
        ("(<uint32 1>,)\n", "'default'\n", True),  # the portal wins
        ("(<uint32 2>,)\n", "'prefer-dark'\n", False),
        (None, "'prefer-dark'\n", True),  # no portal: gsettings
        (None, "'prefer-light'\n", False),
    ],
)
def test_gnome_dark_style_decides(gnome, portal, gsettings, dark):
    """GNOME's Qt theme reports Light at start with the Adwaita GTK theme even when the dark
    style is on (Debian 13, GNOME 48)."""
    from euterpes.ui import theme

    if portal is not None:
        gnome.answers["gdbus"] = portal
    gnome.answers["gsettings"] = gsettings
    assert theme.system_prefers_dark() is dark
    assert (theme.build_theme("system") is theme._DARK) is dark


def test_gnome_default_style_is_light(gnome):
    """GNOME offers "default" (light) and "dark"; the portal answers 0 for "default"."""
    from euterpes.ui import theme

    gnome.answers["gdbus"] = "(<uint32 0>,)\n"
    assert theme.system_prefers_dark() is False
    gnome.answers.pop("gdbus")
    gnome.answers["gsettings"] = "'default'\n"
    assert theme.system_prefers_dark() is False


def test_other_desktops_are_not_asked(gnome, monkeypatch):
    from euterpes.ui import theme

    monkeypatch.setenv("XDG_CURRENT_DESKTOP", "XFCE")
    gnome.answers["gsettings"] = "'prefer-dark'\n"
    theme.system_prefers_dark()
    assert gnome.asked == []


def test_the_portal_watch_reacts_only_to_the_color_scheme(gnome, monkeypatch):
    """Qt misses GNOME's switch to light when it guessed light at start, so the portal's
    SettingChanged is followed directly; other settings are ignored."""
    from PySide6.QtCore import QObject
    from PySide6.QtDBus import QDBusMessage

    from euterpes.ui import theme

    calls = []
    watch = theme._GnomeStyleWatch(lambda: calls.append(1), QObject())
    for namespace, key in [
        ("org.freedesktop.appearance", "color-scheme"),
        ("org.gnome.desktop.interface", "color-scheme"),
        ("org.freedesktop.appearance", "accent-color"),
    ]:
        message = QDBusMessage.createSignal(
            "/p", "org.freedesktop.portal.Settings", "SettingChanged"
        )
        message.setArguments([namespace, key, 1])
        watch.changed(message)
    assert calls == [1]
    monkeypatch.setenv("XDG_CURRENT_DESKTOP", "XFCE")
    assert theme.watch_gnome_dark_style(lambda: None, QObject()) is False


@pytest.mark.parametrize(
    ("desktop", "chosen", "during"),
    [
        ("KDE", None, "xdgdesktopportal"),  # KDE's file dialogs through the portal
        ("ubuntu:GNOME", None, None),  # Qt's GTK theme already gives GTK's dialogs
        ("XFCE", None, None),
        ("KDE", "kde", "kde"),  # the user's choice wins
    ],
)
def test_kde_gets_its_file_dialogs_through_the_portal(desktop, chosen, during):
    from euterpes.ui import theme

    environ = {"XDG_CURRENT_DESKTOP": desktop}
    if chosen:
        environ["QT_QPA_PLATFORMTHEME"] = chosen
    with theme.kde_file_dialogs(environ):
        assert environ.get("QT_QPA_PLATFORMTHEME") == during
    # Removed once Qt has read it: programs the app starts keep their own theme.
    assert environ.get("QT_QPA_PLATFORMTHEME") == chosen
