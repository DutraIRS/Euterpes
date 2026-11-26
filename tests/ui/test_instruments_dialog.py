"""The composition page: adding a staff, checking its range, extracting a part."""

from euterpes.ui.instruments_dialog import InstrumentsDialog

from ..builders import melody, score, staff


def test_set_score_lists_the_staves_by_name_or_number(qt):
    page = InstrumentsDialog()
    whole = score(
        staff(melody("C4:1"), number=0, name="Flute"),
        staff(melody("C3:1"), number=1),
    )
    page.set_score(whole)
    assert [page._staff.itemText(i) for i in range(page._staff.count())] == ["Flute", "Staff 2"]


def test_set_score_of_none_clears_the_staff_list(qt):
    page = InstrumentsDialog()
    page.set_score(score(staff(melody("C4:1"), number=0)))
    page.set_score(None)
    assert page._staff.count() == 0
    assert not page._extract_button.isEnabled()


def test_insert_clicked_asks_for_a_staff_for_the_chosen_instrument(qt):
    page = InstrumentsDialog()
    page._add_instrument.setCurrentText("Cello")
    received = []
    page.insert_requested.connect(received.append)
    page._insert_clicked()
    assert received == ["Cello"]


def test_check_clicked_lists_notes_outside_the_chosen_instruments_range(qt):
    page = InstrumentsDialog()
    whole = score(staff(melody("C4:1/4 C8:1/4 C4:1/4"), number=0))
    page.set_score(whole)
    page._check_instrument.setCurrentText("Flute")

    page._check_clicked()

    assert page._results.count() == 1
    assert "C8" in page._results.item(0).text()


def test_check_clicked_reports_when_everything_fits(qt):
    page = InstrumentsDialog()
    whole = score(staff(melody("C5:1/4 D5:1/4"), number=0))
    page.set_score(whole)
    page._check_instrument.setCurrentText("Flute")

    page._check_clicked()

    assert page._results.count() == 0
    assert "fits" in page._status.text()


def test_activating_a_result_emits_its_event_id(qt):
    page = InstrumentsDialog()
    whole = score(staff(melody("C8:1/4"), number=0))
    page.set_score(whole)
    page._check_instrument.setCurrentText("Flute")
    page._check_clicked()

    received = []
    page.event_clicked.connect(received.append)
    page._result_activated(page._results.item(0))

    assert received == [whole.staves[0].voices[0].events[0].id]


def test_extract_clicked_emits_the_chosen_staff_number(qt):
    page = InstrumentsDialog()
    whole = score(
        staff(melody("C4:1"), number=0),
        staff(melody("C3:1"), number=1),
    )
    page.set_score(whole)
    page._staff.setCurrentIndex(1)

    received = []
    page.extract_requested.connect(received.append)
    page._extract_clicked()

    assert received == [1]


def test_the_order_buttons_follow_the_chosen_staffs_place(qt):
    page = InstrumentsDialog()
    whole = score(
        staff(melody("C4:1"), number=0),
        staff(melody("C3:1"), number=1),
        staff(melody("C2:1"), number=2),
    )
    page.set_score(whole)
    page._staff.setCurrentIndex(0)
    assert not page._up_button.isEnabled() and page._down_button.isEnabled()
    page._staff.setCurrentIndex(2)
    assert page._up_button.isEnabled() and not page._down_button.isEnabled()


def test_the_last_staff_cannot_be_removed(qt):
    page = InstrumentsDialog()
    page.set_score(score(staff(melody("C4:1"), number=0)))
    assert not page._remove_button.isEnabled()


def test_move_and_remove_emit_the_chosen_staff(qt):
    page = InstrumentsDialog()
    whole = score(
        staff(melody("C4:1"), number=0),
        staff(melody("C3:1"), number=1),
    )
    page.set_score(whole)
    page._staff.setCurrentIndex(1)

    moves, removed = [], []
    page.move_requested.connect(lambda number, step: moves.append((number, step)))
    page.remove_requested.connect(removed.append)
    page._up_button.click()
    page._remove_button.click()

    assert moves == [(1, -1)]
    assert removed == [1]


def test_rename_emits_the_chosen_staff_and_the_written_name(qt, monkeypatch):
    from PySide6.QtWidgets import QInputDialog

    page = InstrumentsDialog()
    whole = score(
        staff(melody("C4:1"), number=0, name="Flute"),
        staff(melody("C3:1"), number=1),
    )
    page.set_score(whole)
    page._staff.setCurrentIndex(0)
    monkeypatch.setattr(QInputDialog, "getText", lambda *a, **k: ("Flute I", True))

    received = []
    page.rename_requested.connect(lambda number, name: received.append((number, name)))
    page._rename_button.click()

    assert received == [(0, "Flute I")]
