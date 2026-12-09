"""The phone's playback in the player's own soundfont: rendered to WAV, kept, cancelled."""

from __future__ import annotations

import json
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
import pytest

from euterpes import mobile, paths
from euterpes import mobile_sound as sound
from tests.dsp.sf2_builder import simple_font


def test_the_app_starts_without_loading_numpy():
    code = "import sys, euterpes.mobile; sys.exit('numpy' in sys.modules)"
    assert subprocess.run([sys.executable, "-c", code], check=False).returncode == 0


@pytest.fixture
def home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(mobile, "_state", mobile._MobileState())
    mobile.bootstrap(str(tmp_path))
    yield tmp_path
    paths.set_android_home(None)


def _samples(path: Path) -> tuple[int, np.ndarray]:
    with wave.open(str(path)) as reader:
        return reader.getframerate(), np.frombuffer(reader.readframes(-1), dtype=np.int16)


def test_a_soundfont_tells_its_presets_and_the_one_to_start_with(tmp_path):
    font = simple_font(tmp_path / "test.sf2")
    about = json.loads(mobile.soundfont_about(str(font)))
    assert about["presets"] == [["0:0", "Test Piano"], ["0:19", "Test Organ"]]
    assert about["first"] == "0:0"

    (tmp_path / "bad.sf2").write_bytes(b"not a soundfont")
    assert "error" in json.loads(mobile.soundfont_about(str(tmp_path / "bad.sf2")))


def test_the_offers_are_the_desktops(home):
    offers = json.loads(mobile.soundfont_offers())
    assert [offer["key"] for offer in offers][:3] == ["light", "standard", "best"]
    assert all(
        offer["url"].startswith("https://") and len(offer["sha256"]) == 64 for offer in offers
    )
    assert any(offer["playful"] for offer in offers)


def test_the_score_is_rendered_with_the_soundfont_and_kept(home, tmp_path):
    font = simple_font(tmp_path / "test.sf2")
    folder = tmp_path / "sounds"
    mobile.open_text("{ \\tempo 4 = 120 c'4 d' e' f' }")
    made = json.loads(mobile.prepare_sound(str(folder), str(font), "0:0"))
    assert not made["ready"] and made["seconds"] == 2 and made["lead"] == 0
    assert mobile.sound_progress(made["token"]) == 0
    assert mobile.render_sound(made["token"]) == ""
    rate, samples = _samples(Path(made["file"]))
    assert rate == sound.RATE
    assert len(samples) >= 2 * rate and np.abs(samples).max() > 1000

    again = json.loads(mobile.prepare_sound(str(folder), str(font), "0:0"))
    assert again["ready"] and again["file"] == made["file"]  # played again at once

    slower = json.loads(mobile.prepare_sound(str(folder), str(font), "0:0", 50, False, 1))
    assert not slower["ready"] and slower["seconds"] == 4 and slower["lead"] == 4
    assert [row[0] for row in slower["clicks"]] == [0, 1, 2, 3]
    assert mobile.render_sound(slower["token"]) == ""
    _, counted = _samples(Path(slower["file"]))
    assert np.abs(counted[: rate // 10]).max() > 1000  # the count-in's first click


def test_the_keys_sound_is_rendered_once_per_soundfont_and_sound(tmp_path, monkeypatch):
    font = simple_font(tmp_path / "test.sf2")
    folder = tmp_path / "keys"
    monkeypatch.setattr(sound, "KEY_HIGH", 27)  # three notes are enough to tell
    made = json.loads(mobile.key_sounds(str(folder), str(font), "0:0"))
    assert (made["low"], made["step"], made["count"], made["rate"]) == (21, 3, 3, sound.RATE)
    rate, samples = _samples(Path(made["file"]))
    assert rate == sound.RATE and len(samples) >= 3 * made["span"] - rate
    for number in range(3):  # each note sounds from the start of its span
        start = number * made["span"]
        assert np.abs(samples[start : start + rate // 10]).max() > 1000

    renders = []
    real = sound._render
    monkeypatch.setattr(sound, "_render", lambda *args: renders.append(args))
    assert json.loads(mobile.key_sounds(str(folder), str(font), "0:0")) == made
    assert renders == []  # kept: the keys sound at once the next time

    monkeypatch.setattr(sound, "_render", real)
    other = json.loads(mobile.key_sounds(str(folder), str(font), "0:1"))  # the font's piano
    assert other["file"] != made["file"]
    assert not Path(made["file"]).exists()  # the folder keeps only the sound in use


def test_the_keys_sound_says_what_went_wrong(tmp_path):
    made = json.loads(mobile.key_sounds(str(tmp_path / "keys"), str(tmp_path / "gone.sf2"), "0:0"))
    assert "error" in made


def test_the_sound_is_the_desktops_offline_render(home, tmp_path):
    from euterpes.dsp.sf2 import SoundFont
    from euterpes.dsp.soundfont import SoundfontSynth
    from euterpes.dsp.stem_render import render_notes
    from euterpes.mobile_practice import hearing

    path = simple_font(tmp_path / "test.sf2")
    mobile.open_text("{ \\tempo 4 = 120 <c' e'>4 d' e'2 r4 g'8 a' }")
    made = json.loads(mobile.prepare_sound(str(tmp_path / "sounds"), str(path), "0:0"))
    assert mobile.render_sound(made["token"]) == ""
    _, phone = _samples(Path(made["file"]))

    font = SoundFont(path)
    preset = font.find_preset(0, 0)
    assert preset is not None
    desktop = render_notes(
        hearing().notes, sound.RATE, lambda rate: SoundfontSynth(font, preset, rate)
    )
    assert np.array_equal(phone, (np.clip(desktop, -1.0, 1.0) * 32767.0).astype(np.int16))


def test_a_newer_preparation_cancels_the_render(home, tmp_path):
    font = simple_font(tmp_path / "test.sf2")
    folder = tmp_path / "sounds"
    mobile.open_text("{ c'4 d' }")
    first = json.loads(mobile.prepare_sound(str(folder), str(font), "0:0"))
    mobile.open_text("{ e'4 f' }")
    second = json.loads(mobile.prepare_sound(str(folder), str(font), "0:0"))
    assert mobile.render_sound(first["token"]) == "cancelled"
    assert not Path(first["file"]).exists()
    mobile.cancel_sound()
    assert mobile.render_sound(second["token"]) == "cancelled"


def test_only_the_latest_sounds_are_kept(home, tmp_path):
    font = simple_font(tmp_path / "test.sf2")
    folder = tmp_path / "sounds"
    for pitch in ["c'", "d'", "e'", "f'", "g'"]:
        mobile.open_text(f"{{ {pitch}4 }}")
        made = json.loads(mobile.prepare_sound(str(folder), str(font), "0:19"))
        assert mobile.render_sound(made["token"]) == ""
    assert len(list(folder.glob("*.wav"))) == sound.KEPT


def test_a_missing_soundfont_is_said_not_raised(home, tmp_path):
    mobile.open_text("{ c'4 }")
    made = json.loads(mobile.prepare_sound(str(tmp_path), str(tmp_path / "gone.sf2"), "0:0"))
    problem = mobile.render_sound(made["token"])
    assert problem and problem != "cancelled"


def test_any_failure_of_the_render_is_said_and_leaves_no_half_written_file(
    home, tmp_path, monkeypatch
):
    # A soundfont whose header reads but whose zones are damaged trips the synthesiser midway.
    def tripping(job, font, target, told):
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"half a sound")
        raise IndexError("list index out of range")

    monkeypatch.setattr(sound, "_render", tripping)
    font = simple_font(tmp_path / "test.sf2")
    folder = tmp_path / "sounds"
    mobile.open_text("{ c'4 }")
    made = json.loads(mobile.prepare_sound(str(folder), str(font), "0:0"))
    assert mobile.render_sound(made["token"]) == "list index out of range"
    assert list(folder.iterdir()) == []
    assert mobile.sound_progress(made["token"]) == 1.0  # the job is gone


def test_an_export_is_not_cancelled_by_playback_prepared_meanwhile(home, tmp_path):
    font = simple_font(tmp_path / "test.sf2")
    folder = tmp_path / "sounds"
    mobile.open_text("{ c'4 d' }")
    export = json.loads(sound.prepare_sound(str(folder), str(font), "0:0", keep=True))
    mobile.open_text("{ e'4 f' }")  # typed while the export renders
    playing = json.loads(mobile.prepare_sound(str(folder), str(font), "0:0", 100, True))
    mobile.cancel_sound()  # the built-in sound chosen meanwhile
    assert mobile.render_sound(export["token"]) == ""
    assert Path(export["file"]).is_file()
    assert mobile.render_sound(playing["token"]) == "cancelled"

    # Nor does an export cancel playback; the app going away stops both.
    playing = json.loads(mobile.prepare_sound(str(folder), str(font), "0:0", 50))
    export = json.loads(sound.prepare_sound(str(folder), str(font), "0:0", 75, keep=True))
    assert mobile.sound_progress(playing["token"]) == 0
    mobile.cancel_sound(True)
    assert mobile.render_sound(playing["token"]) == "cancelled"
    assert mobile.render_sound(export["token"]) == "cancelled"


def test_a_sound_rendered_meanwhile_is_not_rendered_again(home, tmp_path, monkeypatch):
    font = simple_font(tmp_path / "test.sf2")
    folder = tmp_path / "sounds"
    mobile.open_text("{ c'4 }")
    playing = json.loads(mobile.prepare_sound(str(folder), str(font), "0:0"))
    export = json.loads(sound.prepare_sound(str(folder), str(font), "0:0", keep=True))
    assert export["file"] == playing["file"] and not export["ready"]
    assert mobile.render_sound(playing["token"]) == ""

    def never(*_args):
        raise AssertionError("rendered twice")

    monkeypatch.setattr(sound, "_render", never)
    assert mobile.render_sound(export["token"]) == ""


def test_an_update_of_the_app_renders_the_sound_afresh(home, tmp_path, monkeypatch):
    font = simple_font(tmp_path / "test.sf2")
    folder = tmp_path / "sounds"
    mobile.open_text("{ c'4 }")
    made = json.loads(mobile.prepare_sound(str(folder), str(font), "0:0"))
    assert mobile.render_sound(made["token"]) == ""
    monkeypatch.setattr(sound, "__version__", "99.0.0")
    updated = json.loads(mobile.prepare_sound(str(folder), str(font), "0:0"))
    assert not updated["ready"] and updated["file"] != made["file"]


def test_a_sound_gone_meanwhile_is_rendered_again_not_raised(home, tmp_path, monkeypatch):
    font = simple_font(tmp_path / "test.sf2")
    folder = tmp_path / "sounds"
    mobile.open_text("{ c'4 }")
    made = json.loads(mobile.prepare_sound(str(folder), str(font), "0:0"))
    assert mobile.render_sound(made["token"]) == ""
    Path(made["file"]).unlink()  # Android trimmed its cache
    again = json.loads(mobile.prepare_sound(str(folder), str(font), "0:0"))
    assert not again["ready"]
    assert mobile.render_sound(again["token"]) == ""


def test_pruning_passes_over_a_file_that_vanishes_and_never_fails_the_render(
    home, tmp_path, monkeypatch
):
    font = simple_font(tmp_path / "test.sf2")
    folder = tmp_path / "sounds"
    folder.mkdir()
    ghost = folder / "ghost.wav"
    ghost.write_bytes(b"")
    real_stat = Path.stat

    def stat(path, *args, **kwargs):
        if path.name == ghost.name:
            raise FileNotFoundError(path)  # trimmed between the listing and the look
        return real_stat(path, *args, **kwargs)

    monkeypatch.setattr(Path, "stat", stat)
    mobile.open_text("{ c'4 }")
    made = json.loads(mobile.prepare_sound(str(folder), str(font), "0:0"))
    assert mobile.render_sound(made["token"]) == ""
    assert Path(made["file"]).is_file()
