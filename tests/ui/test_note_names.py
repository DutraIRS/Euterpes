"""Solfège names where the interface names a note, chosen in Options and shown at once."""

import pytest

pytest.importorskip("PySide6.QtWidgets")

from euterpes import settings
from euterpes.core.pitch import Key, Pitch
from euterpes.ui import names


@pytest.fixture(autouse=True)
def letters_again(qt):
    yield
    settings.put(settings.NOTE_NAMES, "letters")
    names.refresh()


def _solfege():
    settings.put(settings.NOTE_NAMES, "solfege")
    names.refresh()


def test_letters_are_the_default():
    names.refresh()
    assert names.system() == "letters" and names.display("F♯5") == "F♯5"


def test_the_dragged_note_the_keys_and_the_lists_name_notes_in_solfege(qt):
    from euterpes.core.lilypond.words import tonic_of  # noqa: F401 - the key names use it
    from euterpes.ui.staff_writing import shown
    from euterpes.ui.transpose_dialog import key_name

    _solfege()
    assert shown(Pitch(3, 1, 5)) == "Fa♯5"
    assert key_name(Key(0)) == "Do major"
    assert key_name(Key(1)).startswith("Sol")


def test_german_letters_call_b_h_and_b_flat_b_in_the_lists_and_the_key_tips(qt):
    from euterpes.core.symbols import GROUPS
    from euterpes.ui.palette import symbol_tip
    from euterpes.ui.transpose_dialog import key_name
    from euterpes.ui.tuner_dial import label

    settings.put(settings.NOTE_NAMES, "german")
    names.refresh()
    assert key_name(Key(-2)) == "B major"  # B♭ major
    assert key_name(Key(5)) == "H major"
    assert key_name(Key(-3, "minor")) == "C minor"
    assert label(71).startswith("H4") and label(70) == "A♯4/B4"
    b_flat = next(s for group in GROUPS for s in group.symbols if s.command == "key bes \\major")
    assert symbol_tip(b_flat).startswith("B major")


def test_the_tuner_wheel_shows_its_notes_in_solfege_and_back(qt):
    from euterpes.ui.tuner_dial import label

    assert label(69) == "A4"
    _solfege()
    assert label(69) == "La4" and label(61) == "Do♯4/Re♭4"
    settings.put(settings.NOTE_NAMES, "letters")
    names.refresh()
    assert label(69) == "A4"


def test_the_piano_keys_mark_the_c_in_solfege(qt):
    from euterpes.ui.keyboard import PianoKeyboard

    assert PianoKeyboard.octave_label(60) == "C4"
    _solfege()
    assert PianoKeyboard.octave_label(60) == "Do4"


def test_options_chooses_the_names_and_labels_follow_at_once(qt):
    from euterpes.ui.settings_dialog import OptionsDialog

    dialog = OptionsDialog()
    heard = []
    dialog.note_names_changed.connect(lambda: heard.append(names.system()))
    labels = [label for label, _letter in dialog._name_labels]
    assert [label.text() for label in labels] == list("CDEFGAB")
    dialog.note_names.setCurrentIndex(dialog.note_names.findData("solfege"))
    assert heard == ["solfege"]
    assert [label.text() for label in labels] == ["Do", "Re", "Mi", "Fa", "Sol", "La", "Si"]
    assert settings.get(settings.NOTE_NAMES) == "solfege"


def test_the_tuners_a4_is_named_as_options_chooses(qt):
    from euterpes.dsp.tone import ReferenceTone
    from euterpes.ui.settings_dialog import OptionsDialog
    from euterpes.ui.tuner import TunerPage

    tuner = TunerPage(ReferenceTone())
    dialog = OptionsDialog()
    captions = [label for label, _caption in dialog._name_captions]
    assert captions and all("A4" in label.text() for label in captions)
    assert tuner._reference_label.text() == "A4 ="
    dialog.note_names.setCurrentIndex(dialog.note_names.findData("solfege"))
    tuner.refresh_names()
    assert all("La4" in label.text() for label in captions)
    assert tuner._reference_label.text() == "La4 ="
    assert "La4" in tuner._play.toolTip()


def test_the_key_group_of_the_ribbon_names_its_tonics_in_solfege(qt):
    from euterpes.core.symbols import GROUPS
    from euterpes.ui.palette import symbol_glyph, symbol_tip

    keys = next(s for g in GROUPS for s in g.symbols if s.command == r"key g \major")
    assert symbol_glyph(keys) == "G"
    _solfege()
    assert symbol_glyph(keys) == "Sol"
    assert symbol_tip(keys).startswith("Sol major or Mi minor")
    flat = next(s for g in GROUPS for s in g.symbols if s.command == r"key bes \major")
    assert symbol_glyph(flat) == "Si♭"
    assert symbol_tip(flat).startswith("Si♭ major or Sol minor")
    other = next(s for g in GROUPS for s in g.symbols if s.command == "key other")
    assert symbol_glyph(other) == "…"
