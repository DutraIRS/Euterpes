"""Render a LaTeX text fragment to a transparent image."""

from __future__ import annotations

import base64
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import pypdfium2 as pdfium
from PySide6.QtCore import QBuffer, QByteArray, QIODevice
from PySide6.QtGui import QImage


def render_latex(text: str) -> str:
    """Compile a one-page LaTeX fragment and return its PNG as base64.

    Raises:
        ValueError: If LaTeX is missing, invalid, empty, or exceeds one page.
    """
    compiler = shutil.which("pdflatex")
    if compiler is None:
        raise ValueError("LaTeX annotations require pdflatex to be installed.")
    source = (
        "\\documentclass{article}\n\\pagestyle{empty}\n\\begin{document}\n\\noindent\n"
        + text
        + "\n\\end{document}\n"
    )
    with tempfile.TemporaryDirectory(prefix="euterpes-latex-") as directory:
        root = Path(directory)
        (root / "block.tex").write_text(source, encoding="utf-8")
        try:
            result = subprocess.run(
                [
                    compiler,
                    "-no-shell-escape",
                    "-interaction=nonstopmode",
                    "-halt-on-error",
                    "block.tex",
                ],
                cwd=root,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                timeout=30,
                check=False,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except (OSError, subprocess.TimeoutExpired) as error:
            raise ValueError(f"Could not run LaTeX: {error}") from error
        if result.returncode:
            output = result.stdout.decode("utf-8", errors="replace")
            lines = output.splitlines()
            message = next((line for line in lines if line.startswith("!")), output[-500:])
            raise ValueError(f"LaTeX could not render this block: {message}")
        try:
            document = pdfium.PdfDocument(root / "block.pdf")
            try:
                if len(document) != 1:
                    raise ValueError("A LaTeX annotation must fit on one page.")
                page = document[0]
                try:
                    pixels = page.render(scale=2, rev_byteorder=True).to_numpy().copy()
                finally:
                    page.close()
            finally:
                document.close()
        except pdfium.PdfiumError as error:
            raise ValueError(f"Could not read the LaTeX output: {error}") from error
    alpha = 255 - pixels[:, :, :3].min(axis=2)
    rows, columns = np.nonzero(alpha)
    if not len(rows):
        raise ValueError("The LaTeX block contains no visible text.")
    alpha = alpha[rows.min() : rows.max() + 1, columns.min() : columns.max() + 1]
    rgba = np.zeros((*alpha.shape, 4), dtype=np.uint8)
    rgba[:, :, 3] = alpha
    image = QImage(
        rgba.data, rgba.shape[1], rgba.shape[0], rgba.strides[0], QImage.Format.Format_RGBA8888
    ).copy()
    data = QByteArray()
    buffer = QBuffer(data)
    if not buffer.open(QIODevice.OpenModeFlag.WriteOnly) or not image.save(buffer, "PNG"):
        raise ValueError("Could not encode the LaTeX block.")
    return base64.b64encode(bytes(data)).decode("ascii")
