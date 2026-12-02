"""Options > Sound: the free soundfonts, downloaded, used and deleted, with no network."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtWidgets import QApplication, QLabel

from euterpes import PLAYFUL_SOUNDFONT_DOWNLOADS, SOUNDFONT_DOWNLOADS, settings
from euterpes.adapters.downloads import DownloadCancelledError, DownloadError
from euterpes.ui import soundfont_downloads, soundfonts
from euterpes.ui.background import wait_for_background
from euterpes.ui.settings_dialog import OptionsDialog
from tests.dsp.sf2_builder import simple_font


@pytest.fixture
def qt():
    return QApplication.instance() or QApplication(["test"])


@pytest.fixture
def sound(qt):
    soundfonts._listeners.clear()
    soundfonts._opened = None
    dialog = OptionsDialog()
    yield dialog.sound
    dialog.deleteLater()


@pytest.fixture
def fetched(monkeypatch):
    """Downloads write a small real soundfont where they were asked to, and say so."""
    asked = []

    def fake(url, target, sha256, progress=None, cancelled=lambda: False):
        asked.append((url, target.name, sha256))
        progress(50, 100)
        return simple_font(target)

    monkeypatch.setattr(soundfont_downloads, "download", fake)
    return asked


def settle(qt):
    wait_for_background()
    qt.processEvents()


def test_the_three_are_offered_lightest_first_with_pinned_hashes(sound):
    names = [offer.name for offer in soundfont_downloads.OFFERS]
    assert names[0].startswith("Light") and names[len(SOUNDFONT_DOWNLOADS) - 1].startswith("Best")
    assert len(names) == len(SOUNDFONT_DOWNLOADS) + len(PLAYFUL_SOUNDFONT_DOWNLOADS)
    everything = (*SOUNDFONT_DOWNLOADS, *PLAYFUL_SOUNDFONT_DOWNLOADS)
    assert all(len(entry[-1]) == 64 for entry in everything)
    assert all(entry[5].startswith("https://") for entry in everything)
    assert len({entry[0] for entry in everything}) == len(everything)
    for key, button in sound.downloads.action_buttons.items():
        assert button.text() == "Download", key
        assert not sound.downloads.delete_buttons[key].isEnabled()


def test_a_download_is_kept_used_and_listed(sound, fetched, qt):
    sound.downloads.action_buttons["light"].click()
    settle(qt)

    light = soundfonts.copies_dir() / "TimGM6mb.sf2"
    assert fetched[0][1] == "TimGM6mb.sf2"
    assert settings.get(settings.SOUNDFONT_PATH) == str(light)
    assert settings.get(settings.SOUNDFONT_PLAYBACK) == "0:0"
    assert sound.downloads.action_buttons["light"].text() == "In use"
    assert sound.downloads.delete_buttons["light"].isEnabled()
    assert sound.use_buttons[str(light)].text() == "In use"
    texts = [label.text() for label in sound.own.findChildren(QLabel)]
    assert any("TimGM6mb.sf2" in text and "MB)" in text for text in texts)


def test_switching_keeps_the_other_download_and_delete_falls_back(sound, fetched, qt, monkeypatch):
    for key in ("light", "standard"):
        sound.downloads.action_buttons[key].click()
        settle(qt)
    light = soundfonts.copies_dir() / "TimGM6mb.sf2"
    assert light.is_file()  # using Standard kept Light on the disk
    assert sound.downloads.action_buttons["light"].text() == "Use"

    sound.downloads.action_buttons["light"].click()  # use it again, no download
    assert len(fetched) == 2
    assert settings.get(settings.SOUNDFONT_PATH) == str(light)

    monkeypatch.setattr(sound.downloads, "confirm_delete", lambda offer: True)
    sound.downloads.delete_buttons["light"].click()
    assert not light.exists()
    assert settings.get(settings.SOUNDFONT_PATH) == ""  # the built-in sound plays again
    assert sound.downloads.action_buttons["light"].text() == "Download"


def test_a_delete_not_agreed_to_keeps_the_file(sound, fetched, qt, monkeypatch):
    sound.downloads.action_buttons["light"].click()
    settle(qt)
    monkeypatch.setattr(sound.downloads, "confirm_delete", lambda offer: False)
    sound.downloads.delete_buttons["light"].click()
    assert (soundfonts.copies_dir() / "TimGM6mb.sf2").is_file()


@pytest.mark.parametrize(
    ("error", "said"),
    [(DownloadCancelledError("cancelled"), "cancelled"), (DownloadError("no route"), "no route")],
)
def test_a_failed_or_cancelled_download_changes_nothing(sound, qt, monkeypatch, error, said):
    def fail(*args, **kwargs):
        raise error

    monkeypatch.setattr(soundfont_downloads, "download", fail)
    sound.downloads.action_buttons["standard"].click()
    settle(qt)
    assert said in sound.downloads.status.text()
    assert settings.get(settings.SOUNDFONT_PATH) == ""
    assert sound.downloads.action_buttons["standard"].text() == "Download"
    assert sound.downloads.action_buttons["standard"].isEnabled()


def test_a_file_of_ones_own_is_still_welcome(sound, tmp_path):
    assert sound.add_button.isEnabled()
    assert sound.add_soundfont(simple_font(tmp_path / "found-online.sf2"))
    assert settings.get(settings.SOUNDFONT_PATH).endswith("found-online.sf2")
