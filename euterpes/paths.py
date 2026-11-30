"""Where the program keeps its files, on each platform.

- Scores are the user's documents. They default to a folder inside Documents, which on
  Windows may be redirected to OneDrive and on Linux may have a translated name, so it is
  asked of the system and not guessed.
- Logs and caches are local to the machine: ``%LOCALAPPDATA%`` on Windows, the XDG data
  folder elsewhere.
- Preferences are not files of ours: :mod:`euterpes.settings` gives them to QSettings.
- On Android everything lives in the app's private storage, which the Android shell hands over
  at start-up with :func:`set_android_home`: Python inside the app cannot find it on its own.

Nothing is created at import time. Callers use :func:`ensure_dir` when they need a folder.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from euterpes import APP_NAME

IS_ANDROID = sys.platform == "android" or hasattr(sys, "getandroidapilevel")
"""Whether the program runs inside the Android app (Python 3.12 there still says ``linux``)."""

_android_home: Path | None = None


def set_android_home(folder: str | Path | None) -> None:
    """Register the Android app's private files folder, or forget it with None."""
    global _android_home
    _android_home = Path(folder) if folder else None


def _windows_documents() -> Path | None:
    """The Documents known folder on Windows, or None elsewhere or on failure."""
    if sys.platform != "win32":
        return None
    import ctypes
    from ctypes import wintypes

    class GUID(ctypes.Structure):
        _fields_ = (
            ("Data1", wintypes.DWORD),
            ("Data2", wintypes.WORD),
            ("Data3", wintypes.WORD),
            ("Data4", ctypes.c_ubyte * 8),
        )

    # FOLDERID_Documents {FDD39AD0-238F-46AF-ADB4-6C85480369C7}
    folder_id = GUID(
        0xFDD39AD0,
        0x238F,
        0x46AF,
        (ctypes.c_ubyte * 8)(0xAD, 0xB4, 0x6C, 0x85, 0x48, 0x03, 0x69, 0xC7),
    )
    found = ctypes.c_wchar_p()
    try:
        result = ctypes.windll.shell32.SHGetKnownFolderPath(
            ctypes.byref(folder_id), 0, None, ctypes.byref(found)
        )
        return Path(found.value) if result == 0 and found.value else None
    except OSError:
        return None
    finally:
        if found:
            ctypes.windll.ole32.CoTaskMemFree(found)


def _xdg_documents() -> Path | None:
    """The XDG Documents folder from ``user-dirs.dirs``, or None when it names none."""
    config = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    try:
        lines = (config / "user-dirs.dirs").read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    for line in lines:
        key, _, value = line.partition("=")
        if key.strip() == "XDG_DOCUMENTS_DIR":
            folder = value.strip().strip('"').replace("$HOME", str(Path.home()))
            # A folder set to the home itself means "no Documents folder" in the spec.
            return Path(folder) if folder and Path(folder) != Path.home() else None
    return None


def documents_dir() -> Path:
    """The user's Documents folder; the app's private folder on Android."""
    if _android_home is not None:
        return _android_home
    found = _windows_documents() if sys.platform == "win32" else _xdg_documents()
    return found or Path.home() / "Documents"


def default_scores_dir() -> Path:
    """Where the file dialogs start the first time: a folder of ours inside Documents."""
    return documents_dir() / APP_NAME


def default_library_dir() -> Path:
    """Where the piece library goes the first time: a folder of ours inside Documents."""
    return documents_dir() / APP_NAME / "Library"


def default_takes_dir() -> Path:
    """Where recorded practice runs are kept: a folder of ours inside Documents."""
    return documents_dir() / APP_NAME / "Recordings"


def local_data_dir() -> Path:
    """The folder for files that belong to this machine: logs and caches."""
    if _android_home is not None:
        return _android_home / "Local"
    if sys.platform == "win32":
        base = os.environ.get("LOCALAPPDATA")
        root = Path(base) if base else Path.home() / "AppData" / "Local"
    else:
        base = os.environ.get("XDG_DATA_HOME")
        root = Path(base) if base else Path.home() / ".local" / "share"
    return root / APP_NAME


def runtime_dir() -> Path:
    """The private per-user folder for sockets: ``$XDG_RUNTIME_DIR/Euterpes`` on Linux.

    The kernel empties it when the user's last session ends, and no other account can enter
    it, unlike ``/tmp``. A Flatpak shares only ``$XDG_RUNTIME_DIR/app/<app id>`` between the
    app's instances, so that part is used there. Without a runtime folder (Windows, or rare
    Linux setups), :func:`local_data_dir`.
    """
    base = os.environ.get("XDG_RUNTIME_DIR")
    if sys.platform == "win32" or not base or not os.path.isdir(base):
        return local_data_dir()
    flatpak_id = os.environ.get("FLATPAK_ID")
    root = Path(base) / "app" / flatpak_id if flatpak_id else Path(base)
    return root / APP_NAME


def logs_dir() -> Path:
    """The folder of the log files."""
    return local_data_dir() / "Logs"


def ensure_dir(path: Path) -> Path:
    """Create ``path`` and its parents if they are missing, and return it."""
    path.mkdir(parents=True, exist_ok=True)
    return path


def engines_dir() -> Path:
    """The programs and data that come with Euterpes for it to run, in ``engines``.

    Beside the program in a package; in the source tree, where ``tools/fetch_engines.py``
    puts them.
    """
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent / "engines"
    return Path(__file__).resolve().parent.parent / "engines"


def resource_path(*parts: str) -> Path:
    """The path of a bundled resource, from source and in a PyInstaller build alike."""
    bundle = getattr(sys, "_MEIPASS", None)
    root = Path(bundle) / "euterpes" if bundle else Path(__file__).resolve().parent
    return root.joinpath("resources", *parts)
