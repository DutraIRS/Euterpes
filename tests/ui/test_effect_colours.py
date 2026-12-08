"""Practice effects in groups, with a palette for their particles."""

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtGui import QColor
from PySide6.QtWidgets import QGroupBox

from euterpes import settings
from euterpes.ui import burst_effects
from euterpes.ui.option_pages import PAGES
from euterpes.ui.settings_dialog import OptionsDialog


@pytest.fixture(autouse=True)
def rainbow_again(qt):
    yield
    burst_effects.use_palette(())
    settings.put(settings.PRACTICE_EFFECT_PALETTE, "rainbow")


def test_the_rainbow_is_the_default_and_a_palette_replaces_it():
    plain = {burst_effects.hue(seed, i, 12).name() for seed in range(4) for i in range(12)}
    assert len(plain) > 8
    burst_effects.use_palette(burst_effects.PALETTES["warm"])
    warm = {burst_effects.hue(seed, i, 12).name() for seed in range(4) for i in range(12)}
    assert warm == {QColor(c).name() for c in burst_effects.PALETTES["warm"]}
    burst_effects.use_palette(())
    assert len({burst_effects.hue(0, i, 12).name() for i in range(12)}) > 4


def test_an_invalid_colour_is_left_out_of_a_palette():
    burst_effects.use_palette(["#ff0000", "not a colour"])
    assert {burst_effects.hue(s, 0, 1).name() for s in range(5)} == {"#ff0000"}


def test_the_practice_page_has_a_group_for_each_subject(qt):
    dialog = OptionsDialog()
    page = dialog.pages.widget([name for name, _ in PAGES].index("Practice"))
    titles = [box.title() for box in page.findChildren(QGroupBox)]
    assert titles == [
        "A practice run",
        "A slow loop",
        "Timing",
        "The note you hit",
        "Bursts from each note you hit",
        "Fireworks",
        "Effect colours",
        "The cursor",
    ]
    boxes = dialog._effect_boxes
    by_group = {
        box.title(): [k for k, c in boxes.items() if box.isAncestorOf(c)]
        for box in page.findChildren(QGroupBox)
    }
    assert by_group["The note you hit"] == ["head", "shake"]
    assert by_group["Bursts from each note you hit"] == [
        "halo",
        "glow",
        "sparks",
        "stars",
        "hearts",
    ]
    assert by_group["Fireworks"] == ["fireworks"], "fireworks stand apart from the other effects"


def test_choosing_a_palette_applies_at_once_and_own_colours_show_only_for_custom(qt):
    dialog = OptionsDialog()
    heard = []
    dialog.effects_changed.connect(
        lambda: heard.append(settings.get(settings.PRACTICE_EFFECT_PALETTE))
    )
    assert dialog._own_colours.isHidden()
    dialog.effect_palette.setCurrentIndex(dialog.effect_palette.findData("custom"))
    assert not dialog._own_colours.isHidden() and heard[-1] == "custom"
    dialog.effect_palette.setCurrentIndex(dialog.effect_palette.findData("cool"))
    assert dialog._own_colours.isHidden() and heard[-1] == "cool"


def test_the_window_colours_the_particles_from_the_chosen_palette(qt):
    from euterpes.services.player import Player
    from euterpes.services.session import Session
    from euterpes.ui.main_window import MainWindow
    from euterpes.ui.score_view import load_music_font
    from tests.builders import minuet
    from tests.fakes import FakeClock, RecordingSynth

    shown = MainWindow(
        Session(minuet()), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    try:
        settings.put(settings.PRACTICE_EFFECT_PALETTE, "custom")
        settings.put(settings.PRACTICE_EFFECT_COLOUR + "1", "#123456")
        shown.display.apply_effect_palette()
        used = {burst_effects.hue(s, i, 4).name() for s in range(6) for i in range(4)}
        assert "#123456" in used and len(used) == 3
        settings.put(settings.PRACTICE_EFFECT_PALETTE, "rainbow")
        shown.display.apply_effect_palette()
        assert len({burst_effects.hue(0, i, 12).name() for i in range(12)}) > 4
    finally:
        shown._session.set_text(shown._session._saved)
        shown.close()
