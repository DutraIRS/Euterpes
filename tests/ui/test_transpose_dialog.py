"""The Transpose dialog: by interval or to a key, for the selection or the whole score."""

from euterpes.core.pitch import Interval, Key
from euterpes.ui.transpose_dialog import TransposeDialog, key_name


def test_an_interval_up_or_down(qt):
    dialog = TransposeDialog(Key(0), has_selection=True)
    dialog._interval.setCurrentIndex(6)  # perfect fifth
    assert dialog.interval() == Interval(4, 7)
    dialog._direction.setCurrentIndex(1)
    assert dialog.interval() == Interval(-4, -7)


def test_to_a_key_takes_the_nearest_way(qt):
    dialog = TransposeDialog(Key(0), has_selection=False)
    dialog._to_key.setChecked(True)
    names = [dialog._key.itemText(i) for i in range(dialog._key.count())]
    assert "G major" in names and "E flat major" in names
    dialog._key.setCurrentIndex(names.index("G major"))
    assert dialog.interval() in (Interval(4, 7), Interval(-3, -5))
    assert dialog.whole_score()  # nothing is selected, so the whole score


def test_a_minor_piece_is_offered_minor_keys(qt):
    dialog = TransposeDialog(Key(-3, "minor"), has_selection=True)
    assert dialog._key.currentText() == "C minor"
    assert not dialog.whole_score()
    assert key_name(Key(2, "minor")) == "B minor"
