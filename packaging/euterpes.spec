# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for the Euterpes one-folder build."""

import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files

block_cipher = None
root = Path(SPECPATH).parent  # Go up one level to project root

datas = [(str(root / "euterpes" / "resources"), "euterpes/resources")]

a = Analysis(
    [str(root / "packaging" / "launcher.py")],
    pathex=[str(root)],
    binaries=[],
    datas=datas,
    hiddenimports=["mido.backends.rtmidi", "rtmidi"],
    hookspath=[],
    runtime_hooks=[],
    excludes=["tkinter", "PySide6.QtWebEngineCore", "PySide6.QtQml", "PySide6.QtQuick"],
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Euterpes",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    icon=str(root / "euterpes" / "resources" / "icon.ico") if (root / "euterpes" / "resources" / "icon.ico").exists() else None,
    version=str(root / "build" / "version_info.txt"),
)
coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    name="Euterpes",
)
