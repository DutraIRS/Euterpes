r"""The page setup written into the text: ``\paper`` settings and the staff size."""

from euterpes.core.lilypond import parse
from euterpes.core.lilypond.paper_edits import (
    layout_override,
    paper_value,
    set_layout_override,
    set_paper,
    set_staff_size,
)

GROUPER = "StaffGrouper.staff-staff-spacing.basic-distance"


def _applied(text, edit):
    assert edit is not None
    return text[: edit.start] + edit.text + text[edit.end :]


def test_a_setting_is_replaced_where_it_is_written():
    text = '\\version "2.24.0"\n\\paper {\n  top-margin = 20\\mm\n  indent = 0\\mm\n}\n{ c1 }\n'
    new = _applied(text, set_paper(text, {"top-margin": "12\\mm"}))
    assert new == text.replace("20\\mm", "12\\mm")
    assert parse(new).score.margins_mm is not None


def test_a_missing_setting_is_added_at_the_end_of_the_block():
    text = "\\paper {\n  indent = 0\\mm\n}\n{ c1 }\n"
    new = _applied(text, set_paper(text, {"print-page-number": "##f"}))
    assert new == "\\paper {\n  indent = 0\\mm\n  print-page-number = ##f\n}\n{ c1 }\n"


def test_a_missing_block_is_added_after_the_version_and_the_header():
    text = '\\version "2.24.0"\n\\header { title = "T" }\n{ c1 }\n'
    new = _applied(text, set_paper(text, {"indent": "15\\mm", "short-indent": "0\\mm"}))
    assert new == (
        '\\version "2.24.0"\n\\header { title = "T" }\n'
        "\\paper {\n  indent = 15\\mm\n  short-indent = 0\\mm\n}\n{ c1 }\n"
    )
    assert parse(new).score.indents_mm == (15.0, 0.0)


def test_none_takes_a_setting_away_with_its_line():
    text = "\\paper {\n  indent = 0\\mm\n  top-margin = 5\\mm\n}\n"
    new = _applied(text, set_paper(text, {"indent": None}))
    assert new == "\\paper {\n  top-margin = 5\\mm\n}\n"
    assert set_paper(text, {"left-margin": None}) is None
    assert set_paper("{ c1 }", {"left-margin": None}) is None


def test_names_with_dots_and_markups_are_found_whole():
    text = (
        "\\paper {\n  system-system-spacing.padding = #3\n"
        '  oddFooterMarkup = \\markup \\fill-line { "a" }\n'
        '  #(set-paper-size "a4")\n  paper-width = #(* 2 cm)\n}\n'
    )
    assert paper_value(text, "system-system-spacing.padding") == "#3"
    assert paper_value(text, "oddFooterMarkup") == '\\markup \\fill-line { "a" }'
    assert paper_value(text, "paper-width") == "#(* 2 cm)"
    assert paper_value(text, "spacing.padding") is None
    new = _applied(text, set_paper(text, {"oddFooterMarkup": "\\markup \\null"}))
    assert "oddFooterMarkup = \\markup \\null\n" in new and '"a"' not in new


def test_a_paper_block_inside_a_score_is_not_the_files():
    text = "\\score { { c1 } \\paper { indent = 0\\mm } }\n"
    assert paper_value(text, "indent") is None


def test_the_staff_size_is_written_after_the_version():
    text = '\\version "2.24.0"\n{ c1 }\n'
    new = _applied(text, set_staff_size(text, 18))
    assert new == '\\version "2.24.0"\n#(set-global-staff-size 18)\n{ c1 }\n'
    assert parse(new).score.staff_size == 18
    again = _applied(new, set_staff_size(new, 16.5))
    assert "#(set-global-staff-size 16.5)" in again
    assert _applied(new, set_staff_size(new, None)) == text
    assert set_staff_size(text, None) is None


def test_an_override_goes_in_a_new_layout_block_after_the_paper():
    text = "\\paper {\n  indent = 0\\mm\n}\n{ c1 }\n"
    new = _applied(text, set_layout_override(text, "Score", GROUPER, "#11"))
    assert new == (
        "\\paper {\n  indent = 0\\mm\n}\n"
        "\\layout {\n  \\context {\n    \\Score\n    \\override " + GROUPER + " = #11\n  }\n}\n"
        "{ c1 }\n"
    )
    assert layout_override(new, "Score", GROUPER) == "#11"
    assert parse(new).score.staff_spacing == 11


def test_an_override_is_replaced_added_and_taken_away_in_its_context():
    text = "\\layout {\n  \\context {\n    \\Score\n    \\override " + GROUPER + " = #11\n  }\n}\n"
    again = _applied(text, set_layout_override(text, "Score", GROUPER, "#13"))
    assert again == text.replace("#11", "#13")
    path = "VerticalAxisGroup.default-staff-staff-spacing.basic-distance"
    staff = _applied(text, set_layout_override(text, "Staff", path, "#13"))
    assert staff.count("\\context") == 2 and layout_override(staff, "Staff", path) == "#13"
    assert layout_override(staff, "Score", GROUPER) == "#11"
    gone = _applied(staff, set_layout_override(staff, "Score", GROUPER, None))
    assert "\\Score" not in gone and layout_override(gone, "Staff", path) == "#13"
    assert set_layout_override(gone, "Score", GROUPER, None) is None


def test_an_override_joins_a_layout_that_says_other_things():
    text = (
        '\\layout {\n  indent = 0\\mm\n  \\context { \\Score \\remove "Bar_number_engraver" }\n}\n'
    )
    new = _applied(text, set_layout_override(text, "Score", GROUPER, "#9"))
    assert '\\remove "Bar_number_engraver"' in new and "indent = 0\\mm" in new
    assert layout_override(new, "Score", GROUPER) == "#9"
