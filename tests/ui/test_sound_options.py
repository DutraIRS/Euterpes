"""Options > Sound: adding, choosing and removing the user's own soundfont."""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtWidgets import QApplication, QMessageBox

from euterpes import settings
from euterpes.dsp.switching import SwitchingSynth, SwitchingTone
from euterpes.dsp.synth import AdditiveSynth
from euterpes.dsp.tone import ReferenceTone
from euterpes.ui import soundfonts
from euterpes.ui.settings_dialog import OptionsDialog
from tests.dsp.sf2_builder import simple_font

RATE = 22050


@pytest.fixture
def qt():
    return QApplication.instance() or QApplication(["test"])


@pytest.fixture
def options(qt):
    soundfonts._listeners.clear()
    soundfonts._opened = None
    dialog = OptionsDialog()
    yield dialog.sound
    dialog.deleteLater()


def test_with_no_soundfont_the_built_in_sound_is_shown(options):
    assert "built-in" in options.file_name.text()
    assert options.use_buttons[""].text() == "In use"
    assert not options.playback.isEnabled()
    assert options.presets.count() == 0
    assert soundfonts.render_factory() is None


def test_adding_a_soundfont_lists_it_and_plays_its_first_preset(options, tmp_path):
    path = simple_font(tmp_path / "mine.sf2")
    assert options.add_soundfont(path)

    assert settings.get(settings.SOUNDFONT_PATH) == str(path)
    assert settings.get(settings.SOUNDFONT_PLAYBACK) == "0:0"
    assert settings.get(settings.SOUNDFONT_TUNER) == "0:0"  # the tuner follows playback
    assert options.presets.count() == 2
    assert "Test Organ (bank 0, program 19)" in options.presets.item(1).text()
    assert options.playback.count() == 3  # built-in + two presets
    assert options.use_buttons[str(path)].text() == "In use"
    assert path.exists()  # the file stays where it is
    assert soundfonts.render_factory() is not None


def test_sound_options_dropdowns_are_in_alphabetical_order(options, tmp_path):
    path = simple_font(tmp_path / "mine.sf2")
    options.add_soundfont(path)
    playback_options = [options.playback.itemText(i) for i in range(1, options.playback.count())]
    assert playback_options == ["Test Organ", "Test Piano"]


def test_choosing_presets_is_kept_and_announced(options, tmp_path):
    calls = []
    soundfonts.on_change(lambda: calls.append(1) or "")
    options.add_soundfont(simple_font(tmp_path / "mine.sf2"))
    calls.clear()

    options.tuner.setCurrentIndex(options.tuner.findData("0:19"))
    options.tuner.activated.emit(options.tuner.currentIndex())
    options.playback.setCurrentIndex(0)
    options.playback.activated.emit(0)

    assert settings.get(settings.SOUNDFONT_TUNER) == "0:19"
    assert settings.get(settings.SOUNDFONT_PLAYBACK) == ""
    assert len(calls) == 2
    assert soundfonts.render_factory() is None  # built-in chosen for playback


def test_a_damaged_file_is_explained_and_changes_nothing(options, tmp_path):
    bad = tmp_path / "bad.sf2"
    bad.write_bytes(b"this is not a soundfont")

    assert not options.add_soundfont(bad)

    assert "not a SoundFont" in options.status.text()
    assert settings.get(settings.SOUNDFONT_PATH) == ""


def test_a_font_that_goes_missing_is_reported_and_playback_falls_back(options, tmp_path):
    path = simple_font(tmp_path / "mine.sf2")
    options.add_soundfont(path)
    path.unlink()
    switch, tone = SwitchingSynth(AdditiveSynth(RATE)), SwitchingTone(ReferenceTone(RATE))

    message = soundfonts.apply(switch, tone)
    options.refresh()

    assert "cannot be found" in message
    assert "cannot be found" in options.status.text()
    assert isinstance(switch.current, AdditiveSynth)
    switch.note_on(60, 100, 0, 0.0)
    assert np.any(switch.render(2048))  # the program still sounds


def test_a_copy_goes_into_the_program_folder_and_is_deleted_on_delete(
    options, tmp_path, monkeypatch
):
    from PySide6.QtWidgets import QMessageBox

    monkeypatch.setattr(QMessageBox, "question", lambda *_args: QMessageBox.StandardButton.Yes)
    options.copy.setChecked(True)
    path = simple_font(tmp_path / "mine.sf2")
    options.add_soundfont(path)

    kept = settings.get(settings.SOUNDFONT_PATH)
    assert kept != str(path)
    assert (soundfonts.copies_dir() / "mine.sf2").is_file()

    options.delete_font(Path(kept))

    assert not (soundfonts.copies_dir() / "mine.sf2").exists()
    assert path.exists()  # the user's own file is never touched
    assert settings.get(settings.SOUNDFONT_PATH) == ""  # deleting the one in use falls back


def test_using_the_built_in_sound_leaves_the_file_in_place(options, tmp_path):
    path = simple_font(tmp_path / "mine.sf2")
    options.add_soundfont(path)
    options.use_builtin()
    assert path.exists()
    assert options.use_buttons[""].text() == "In use"
    assert options.use_buttons[str(path)].text() == "Use"  # kept in the list, not deleted
    assert settings.get(settings.SOUNDFONT_PLAYBACK) == ""


def test_apply_switches_playback_and_tone_to_the_chosen_presets(options, tmp_path):
    options.add_soundfont(simple_font(tmp_path / "mine.sf2"))
    settings.put(settings.SOUNDFONT_TUNER, "0:19")
    switch, tone = SwitchingSynth(AdditiveSynth(RATE)), SwitchingTone(ReferenceTone(RATE))

    assert soundfonts.apply(switch, tone) == ""

    assert not isinstance(switch.current, AdditiveSynth)
    tone.play(440.0)
    assert np.any(tone.render(RATE // 2))


def test_adding_a_soundfont_gives_the_tuner_the_playback_preset(options, tmp_path):
    path = simple_font(tmp_path / "mine.sf2")

    assert options.add_soundfont(path)

    assert settings.get(settings.SOUNDFONT_TUNER) == "0:0"


def _kept_alone(tmp_path, monkeypatch):
    """Options opened on a list of one soundfont, as an earlier start left it.

    An INI file holds a list of one as plain text, which the next start reads as a string.
    """
    monkeypatch.setattr(soundfonts, "copies_dir", lambda: tmp_path / "copies")
    soundfonts._listeners.clear()
    soundfonts._opened = None
    font = simple_font(tmp_path / "kept.sf2")
    written = str(font).replace("\\", "\\\\")
    stored = Path(os.environ[settings.SETTINGS_FILE_VARIABLE])
    stored.write_text(f"[sound]\nknownFiles={written}\n", encoding="utf-8")
    return str(font), OptionsDialog()


def test_a_single_soundfont_kept_from_an_earlier_start_stays_listed(qt, tmp_path, monkeypatch):
    kept, dialog = _kept_alone(tmp_path, monkeypatch)
    assert kept in dialog.sound.use_buttons
    second = simple_font(tmp_path / "second.sf2")
    assert dialog.sound.add_soundfont(second)
    assert settings.get_list(settings.SOUNDFONT_KNOWN) == [kept, str(second)]
    dialog.deleteLater()


def test_removing_the_only_soundfont_of_the_list_empties_it(qt, tmp_path, monkeypatch):
    monkeypatch.setattr(QMessageBox, "question", lambda *_args: QMessageBox.StandardButton.Yes)
    kept, dialog = _kept_alone(tmp_path, monkeypatch)
    dialog.sound.delete_font(Path(kept))
    assert settings.get_list(settings.SOUNDFONT_KNOWN) == []
    assert Path(kept).is_file()
    dialog.deleteLater()


def test_the_tuner_preset_survives_adding_another_soundfont(options, monkeypatch, tmp_path):
    monkeypatch.setattr(soundfonts, "copies_dir", lambda: tmp_path / "copies")
    options.add_soundfont(simple_font(tmp_path / "one.sf2"))
    options.tuner.setCurrentIndex(options.tuner.findData("0:19"))
    options.tuner.activated.emit(options.tuner.currentIndex())
    assert settings.get(settings.SOUNDFONT_TUNER) == "0:19"

    options.add_soundfont(simple_font(tmp_path / "two.sf2"))

    assert settings.get(settings.SOUNDFONT_TUNER) == "0:19"


def test_a_tuner_preset_the_new_font_lacks_falls_back_to_playback(options, monkeypatch, tmp_path):
    monkeypatch.setattr(soundfonts, "copies_dir", lambda: tmp_path / "copies")
    options.add_soundfont(simple_font(tmp_path / "one.sf2"))
    settings.put(settings.SOUNDFONT_TUNER, "9:9")

    options.add_soundfont(simple_font(tmp_path / "two.sf2"))

    assert settings.get(settings.SOUNDFONT_TUNER) == settings.get(settings.SOUNDFONT_PLAYBACK)
