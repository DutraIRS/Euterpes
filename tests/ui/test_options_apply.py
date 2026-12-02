"""Options with OK, Cancel and Apply: nothing changes until Apply or OK, Cancel forgets."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6.QtWidgets")

from euterpes import settings


def _stored(key):
    """What is really kept, past anything held back."""
    return settings.store().value(key)


def test_a_staged_change_is_read_back_but_not_kept_until_committed():
    settings.stage()
    settings.put(settings.SCORE_PAGE_SCALE, 150)
    assert settings.get(settings.SCORE_PAGE_SCALE) == 150, "what is chosen reads back"
    assert _stored(settings.SCORE_PAGE_SCALE) is None, "but is not kept yet"
    assert settings.staged()
    settings.commit_staged()
    assert int(_stored(settings.SCORE_PAGE_SCALE)) == 150
    assert not settings.staged(), "nothing waits after Apply, and holding goes on"
    settings.put(settings.SCORE_PAGE_SCALE, 120)
    assert int(_stored(settings.SCORE_PAGE_SCALE)) == 150
    settings.discard_staged()
    assert settings.get(settings.SCORE_PAGE_SCALE) == 150, "Cancel forgets the rest"
    settings.put(settings.SCORE_PAGE_SCALE, 90)
    assert int(_stored(settings.SCORE_PAGE_SCALE)) == 90, "and changes are kept at once again"


def test_put_now_is_kept_at_once_and_wins_over_a_held_change():
    settings.stage()
    settings.put(settings.SOUNDFONT_PATH, "held.sf2")
    settings.put_now(settings.SOUNDFONT_PATH, "copied.sf2")
    assert _stored(settings.SOUNDFONT_PATH) == "copied.sf2"
    settings.discard_staged()
    assert settings.get(settings.SOUNDFONT_PATH) == "copied.sf2", "Cancel cannot undo a file action"


def test_lists_and_colours_read_held_changes_too():
    settings.stage()
    settings.put(settings.SOUNDFONT_KNOWN, ["a.sf2", "b.sf2"])
    settings.put(settings.NOTES_COLOUR + "sharp", "#123456")
    assert settings.get_list(settings.SOUNDFONT_KNOWN) == ["a.sf2", "b.sf2"]
    assert settings.note_colour("sharp") == "#123456"
    assert settings.has(settings.SOUNDFONT_KNOWN)
    settings.discard_staged()
    assert settings.get_list(settings.SOUNDFONT_KNOWN) == []
    assert not settings.has(settings.SOUNDFONT_KNOWN)


@pytest.fixture
def held(qt):
    from euterpes.ui.settings_dialog import OptionsDialog

    dialog = OptionsDialog()
    laid_out = []
    dialog.spacing_changed.connect(dialog.later(lambda: laid_out.append(True)))
    dialog.hold()
    yield dialog, laid_out
    dialog.deleteLater()


def test_stepping_the_printed_size_lays_out_once_on_apply(held):
    dialog, laid_out = held
    assert not dialog.apply_button.isEnabled(), "Apply is grey until something changes"
    for value in (105, 110, 115, 120):
        dialog.page_scale.setValue(value)
    assert laid_out == [], "nothing is laid out while stepping"
    assert _stored(settings.SCORE_PAGE_SCALE) is None
    assert dialog.apply_button.isEnabled()
    dialog.apply()
    assert laid_out == [True], "once, for the last value"
    assert int(_stored(settings.SCORE_PAGE_SCALE)) == 120
    assert not dialog.apply_button.isEnabled()


def test_cancel_forgets_what_was_chosen(held):
    dialog, laid_out = held
    dialog.page_scale.setValue(140)
    dialog.reject()
    assert laid_out == [] and _stored(settings.SCORE_PAGE_SCALE) is None
    assert settings.get(settings.SCORE_PAGE_SCALE) == 100
    assert not settings.staged()


def test_ok_keeps_what_was_chosen(held):
    dialog, laid_out = held
    dialog.page_scale.setValue(140)
    dialog.accept()
    assert laid_out == [True]
    assert int(_stored(settings.SCORE_PAGE_SCALE)) == 140
    settings.put(settings.SCORE_PAGE_SCALE, 90)
    assert int(_stored(settings.SCORE_PAGE_SCALE)) == 90, "after OK, changes are kept at once"
