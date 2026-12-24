"""Pictures a score names, resized to the pixels they cover as they are painted."""

from PySide6.QtGui import QColor, QImage, QPainter

from euterpes.core.engraving.primitives import Picture
from euterpes.ui.score_painter import ScorePainter
from euterpes.ui.score_view import load_music_font


def _saved(path, colour):
    image = QImage(40, 60, QImage.Format.Format_RGB32)
    image.fill(QColor(colour))
    assert image.save(str(path))
    return str(path)


def _painted(music, path, zoom):
    canvas = QImage(300, 300, QImage.Format.Format_RGB32)
    canvas.fill(QColor("white"))
    painter = QPainter(canvas)
    music._picture(painter, Picture(10.0, 1.0, 4.0, path), zoom)
    painter.end()
    return canvas.pixelColor(round(10.0 * zoom), round(3.0 * zoom))


def test_resized_pictures_are_not_kept_from_one_zoom_to_the_next(qt, tmp_path):
    music = ScorePainter(load_music_font())
    path = _saved(tmp_path / "mark.png", "red")
    for zoom in (8.0, 9.0, 10.0, 11.0, 12.0, 8.0):
        assert _painted(music, path, zoom) == QColor("red")
        assert len(music._scaled) == 1


def test_pictures_of_one_name_in_two_folders_are_told_apart(qt, tmp_path, monkeypatch):
    from euterpes.ui import score_painter

    music = ScorePainter(load_music_font())
    for folder, colour in (("one", "red"), ("two", "blue")):
        (tmp_path / folder).mkdir()
        _saved(tmp_path / folder / "cover.png", colour)
        monkeypatch.setattr(score_painter, "image_folders", [tmp_path / folder])
        assert _painted(music, "cover.png", 8.0) == QColor(colour)


def test_a_picture_changed_on_the_disk_is_shown_as_it_is_now(qt, tmp_path):
    from euterpes.ui.score_painter import picture_ratio

    music = ScorePainter(load_music_font())
    path = tmp_path / "cover.png"
    path.write_bytes(b"half written")
    assert _painted(music, str(path), 8.0) == QColor("white")
    _saved(path, "red")
    assert _painted(music, str(path), 8.0) == QColor("red")
    wide = QImage(90, 30, QImage.Format.Format_RGB32)
    wide.fill(QColor("blue"))
    assert wide.save(str(path))
    assert _painted(music, str(path), 8.0) == QColor("blue")
    assert picture_ratio(str(path)) == 3.0


def test_the_pictures_of_every_score_opened_are_not_all_kept(qt, tmp_path):
    from euterpes.ui import score_painter

    music = ScorePainter(load_music_font())
    for number in range(3 * score_painter.PICTURES_KEPT):
        path = _saved(tmp_path / f"{number}.png", "red")
        assert _painted(music, path, 8.0) == QColor("red")
    assert score_painter._read_image.cache_info().currsize == score_painter.PICTURES_KEPT
    assert len(music._scaled) <= score_painter.PICTURES_KEPT
