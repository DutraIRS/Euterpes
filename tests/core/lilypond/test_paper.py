r"""The sheet and staff size a file asks for, read from ``\paper`` and Scheme."""

import pytest

from euterpes.core.lilypond import parse
from euterpes.core.lilypond.paper import (
    first_page_number,
    numbers_first_page,
    paper_size,
    staff_size,
)
from euterpes.core.page_scale import staff_space_mm


@pytest.mark.parametrize(
    ("text", "size"),
    [
        (r"paper-width=258\mmpaper-height=347\mm", (258.0, 347.0)),
        (r"paper-width = #(* 25.8 cm) paper-height = #(* 34.7 cm)", (258.0, 347.0)),
        ('#(set-paper-size "a5")', (148.0, 210.0)),
        ('#(set-paper-size "a4landscape")', (297.0, 210.0)),
        ('#(set-paper-size "letter" \'landscape)', (279.4, 215.9)),
        ("#(set-paper-size '(cons (* 100 mm) (* 200 mm)))", (100.0, 200.0)),
        (r'#(set-paper-size "a5") paper-height = 230\mm', (148.0, 230.0)),
        ("indent = 0", None),
    ],
)
def test_the_sheet_is_read_as_written(text, size):
    found = paper_size(text)
    assert found == size if size is None else found == pytest.approx(size)


def test_a_staff_size_is_read_and_a_wild_one_ignored():
    assert staff_size("#(set-global-staff-size 18)") == 18.0
    assert staff_size("#(layout-set-staff-size 15.5)") == 15.5
    assert staff_size("#(set-global-staff-size 1000)") is None


def test_a_file_s_paper_and_staff_reach_the_score():
    score = parse(
        "#(set-global-staff-size 16)\n"
        r"\paper { paper-width = 258\mm paper-height = 347\mm first-page-number = 2 }"
        "\n{ c'1 }"
    ).score
    assert score.paper_mm == pytest.approx((258.0, 347.0))
    assert score.staff_size == 16.0
    assert score.first_page == 2 and score.first_page_numbered is None
    assert staff_space_mm(score) == pytest.approx(16 * 25.4 / 72.27 / 4)
    plain = parse("{ c'1 }").score
    assert plain.paper_mm is None and plain.staff_size is None and plain.first_page is None
    assert staff_space_mm(plain) == 1.75


def test_the_first_page_number_and_whether_it_is_printed():
    assert first_page_number("first-page-number=12print-first-page-number=##t") == 12
    assert numbers_first_page("first-page-number=12print-first-page-number=##t") is True
    assert first_page_number("print-first-page-number=##f") is None
    assert numbers_first_page("print-first-page-number=##f") is False
