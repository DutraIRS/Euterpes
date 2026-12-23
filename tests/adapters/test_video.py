"""Video through ffmpeg: optional, and its failures said plainly."""

import sys

import pytest

from euterpes.adapters.video import FfmpegEncoder


def test_without_ffmpeg_there_is_no_video(monkeypatch, tmp_path):
    monkeypatch.setattr("shutil.which", lambda _name: None)
    encoder = FfmpegEncoder()
    assert not encoder.available()
    with pytest.raises(RuntimeError, match="not installed"):
        encoder.encode([], (2, 2), 25, tmp_path / "a.wav", tmp_path / "a.mp4")


def test_a_program_that_fails_is_reported(tmp_path):
    encoder = FfmpegEncoder(sys.executable)  # it knows none of ffmpeg's options
    with pytest.raises(RuntimeError, match="ffmpeg failed"):
        encoder.encode([b"\0" * 12], (2, 2), 25, tmp_path / "a.wav", tmp_path / "a.mp4")


def test_a_program_that_gives_up_among_the_pictures_says_why(tmp_path):
    """Windows tells of the broken pipe with another error than Linux."""
    encoder = FfmpegEncoder(sys.executable)
    frames = (b"\0" * 100_000 for _picture in range(200))
    with pytest.raises(RuntimeError, match="ffmpeg failed"):
        encoder.encode(frames, (2, 2), 25, tmp_path / "a.wav", tmp_path / "a.mp4")


def test_a_program_that_cannot_start_is_reported(tmp_path):
    encoder = FfmpegEncoder(str(tmp_path / "missing"))
    with pytest.raises(RuntimeError, match="could not be started"):
        encoder.encode([], (2, 2), 25, tmp_path / "a.wav", tmp_path / "a.mp4")
