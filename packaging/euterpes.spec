# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for the Euterpes one-folder build."""

import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

block_cipher = None
root = Path(SPECPATH).parent  # Go up one level to project root

datas = [(str(root / "euterpes" / "resources"), "euterpes/resources")]
# homr, which reads printed music: its tokenizers. Its models are in engines/homr, beside.
datas += collect_data_files("homr")
# RapidOCR, which reads the words of a page: its settings. Its models are in engines/homr.
datas += collect_data_files("rapidocr", excludes=["models/*"])
# RapidOCR runs its models with onnxruntime, as homr does. Its other engines are left out, and
# PyTorch with them: where the build's environment has it for another tool, it would bring
# 450 MB (PyTorch, transformers, tokenizers) the program never runs.
OTHER_ENGINES = ("pytorch", "paddle", "openvino", "mnn", "tensorrt")
OTHER_ENGINE_MODULES = tuple(f"rapidocr.inference_engine.{name}" for name in OTHER_ENGINES)

a = Analysis(
    [str(root / "packaging" / "launcher.py"), str(root / "packaging" / "cli_launcher.py")],
    pathex=[str(root)],
    binaries=[],
    datas=datas,
    hiddenimports=[
        "mido.backends.rtmidi",
        "rtmidi",
        "lameenc",
        "soundfile",  # Ogg Vorbis export; its hook brings libsndfile along
        "miniaudio",
        "euterpes.omr_worker",
        "euterpes.picture_pages",  # the worker asks for it only for a TIFF file
        *collect_submodules("homr"),
        *collect_submodules(
            "rapidocr", filter=lambda name: not name.startswith(OTHER_ENGINE_MODULES)
        ),
    ],
    hookspath=[],
    runtime_hooks=[],
    excludes=[
        "tkinter",
        "PySide6.QtWebEngineCore",
        "PySide6.QtQml",
        "PySide6.QtQuick",
        *OTHER_ENGINE_MODULES,
        "torch",
        "transformers",
    ],
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)
icon = root / "euterpes" / "resources" / "icon.ico"

# Two programs share the folder: the window, and the command line in a console.
window_scripts = [script for script in a.scripts if script[0] != "cli_launcher"]
console_scripts = [script for script in a.scripts if script[0] != "launcher"]

console = EXE(
    pyz,
    console_scripts,
    [],
    exclude_binaries=True,
    name="euterpes-cli",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=True,
    icon=str(icon) if icon.exists() else None,
    version=str(root / "build" / "version_info.txt"),
)

exe = EXE(
    pyz,
    window_scripts,
    [],
    exclude_binaries=True,
    name="Euterpes",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    icon=str(icon) if icon.exists() else None,
    version=str(root / "build" / "version_info.txt"),
)
coll = COLLECT(
    exe,
    console,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    name="Euterpes",
)
