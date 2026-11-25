"""The bottom bar's Tempo box: how slow and how fast playing can go (C15)."""

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtWidgets import QSpinBox

from euterpes.ui.transport_bar import TEMPO_RANGE, TransportBar


def test_the_tempo_goes_up_to_four_times_the_written_tempo(qt):
    bar = TransportBar()
    box = bar.tempo_box
    assert isinstance(box, QSpinBox)
    heard: list[int] = []
    bar.tempo_changed.connect(heard.append)
    box.setValue(400)
    assert bar.tempo == 400 and heard == [400]
    box.setValue(1000)
    assert bar.tempo == TEMPO_RANGE[1] == 400
    box.setValue(1)
    assert bar.tempo == TEMPO_RANGE[0] == 25


def test_a_typed_tempo_applies_only_on_enter_and_lets_go_of_the_box(qt):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest

    bar = TransportBar()
    bar.show()
    box = bar.tempo_box
    assert isinstance(box, QSpinBox)
    heard: list[int] = []
    bar.tempo_changed.connect(heard.append)
    box.setFocus()
    box.lineEdit().selectAll()
    QTest.keyClicks(box, "120")
    assert heard == []
    QTest.keyClick(box, Qt.Key.Key_Return)
    assert heard == [120]
    assert not box.lineEdit().hasSelectedText()
    assert not box.hasFocus()


def test_the_tempo_box_is_only_as_wide_as_its_longest_value_needs(qt):
    bar = TransportBar()
    box = bar.tempo_box
    wide = box.fontMetrics().horizontalAdvance("400 %")
    assert box.width() == box.minimumWidth() == box.maximumWidth()
    assert wide < box.width() <= wide + 60
    assert box.width() < 110
