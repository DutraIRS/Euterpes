"""Icons read their SVG files once, however many pictures are drawn from them."""

import pytest

pytest.importorskip("PySide6.QtWidgets")

from euterpes.ui import icons


def test_each_icon_file_is_read_once(qt, monkeypatch):
    read = []
    real = icons.QSvgRenderer
    monkeypatch.setattr(icons, "QSvgRenderer", lambda file: read.append(file) or real(file))
    monkeypatch.setattr(icons, "_icon_family", lambda: None)  # as where no icon font is found
    icons.clear_cache()
    icons._renderer.cache_clear()
    try:
        for size in (20, 28):
            for colour in ("#000000", "#ff0000"):
                assert not icons.icon(next(iter(icons.FLUENT)), colour, size).isNull()
        assert read and len(read) == len(set(read))
    finally:  # no picture drawn without the font is left for later tests
        icons.clear_cache()
