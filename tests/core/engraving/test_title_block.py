r"""The titles of a file that places its own lines, as LilyPond's ``bookTitleMarkup`` sets them.

The numbers are LilyPond 2.26's, read from its PDF in staff spaces under the top margin.
"""

from math import log2

import pytest

from euterpes.core.engraving import LayoutOptions, Text, TextStyle, layout_score
from euterpes.core.engraving.manner import WORDS
from euterpes.core.engraving.primitives import BOLD_WIDTH
from euterpes.core.importers.writing import write_score
from euterpes.core.lilypond import parse
from euterpes.core.model import FieldLook

PLACED = (
    r"\once \override Score.NonMusicalPaperColumn.line-break-system-details = #'((Y-offset . 30))"
)
WIDTH = 100.0


def _score(header: str, paper: str = ""):
    read = parse(
        f"\\version \"2.26.0\"\n\\paper {{ {paper} }}\n\\header {{ {header} }}\n{{ {PLACED} c''1 }}"
    )
    assert not [d for d in read.diagnostics if d.severity.value == "error"]
    return read.score


def _titles(header: str, paper: str = "") -> dict[str, Text]:
    layout = layout_score(_score(header, paper), LayoutOptions(width=WIDTH))
    return {item.text: item for item in layout.header if isinstance(item, Text)}


def _lines(header: str, paper: str = "") -> dict[str, float]:
    return {words: round(text.y, 2) for words, text in _titles(header, paper).items()}


ALL = " ".join(
    f'{name} = "{words}"'
    for name, words in {
        "dedication": "Dedxgn",
        "title": "Titlxgn",
        "subtitle": "Subxgn",
        "subsubtitle": "Susxgn",
        "poet": "Poexgn",
        "instrument": "Insxgn",
        "composer": "Comxgn",
        "meter": "Metxgn",
        "arranger": "Arrxgn",
        "piece": "Piexgn",
        "opus": "Opuxgn",
    }.items()
)


def test_every_row_stands_where_lilypond_puts_it():
    expected = {
        "Dedxgn": 5.62,
        "Titlxgn": 9.12,
        "Subxgn": 12.62,
        "Susxgn": 16.12,
        **dict.fromkeys(("Poexgn", "Insxgn", "Comxgn"), 19.62),
        **dict.fromkeys(("Metxgn", "Arrxgn"), 23.12),
        **dict.fromkeys(("Piexgn", "Opuxgn"), 25.69),
    }
    assert _lines(ALL) == pytest.approx(expected, abs=0.05)


def test_their_sizes_and_weights_are_lilyponds():
    set_as = {words: (round(t.size, 2), t.style) for words, t in _titles(ALL).items()}
    bold, plain = TextStyle.BOLD, TextStyle.REGULAR
    assert set_as["Titlxgn"] == (3.49, bold)
    assert set_as["Subxgn"] == set_as["Insxgn"] == (2.47, bold)
    assert set_as["Susxgn"] == (1.96, bold)
    others = set(set_as) - {"Titlxgn", "Subxgn", "Insxgn", "Susxgn"}
    assert {set_as[words] for words in others} == {(2.2, plain)}


def test_they_stand_at_the_edges_and_in_the_middle_of_the_lines_of_music():
    titles = _titles(ALL)
    left, right = titles["Poexgn"].x, titles["Comxgn"].x
    assert right - left == WIDTH
    assert titles["Titlxgn"].x == titles["Insxgn"].x == (left + right) / 2


@pytest.mark.parametrize(
    ("header", "expected"),
    [
        ('title = "Titlxgn" composer = "Comxgn"', {"Titlxgn": 6.57, "Comxgn": 10.07}),
        ('subtitle = "Subxgn" composer = "Comxgn"', {"Subxgn": 5.82, "Comxgn": 9.32}),
        ('title = "Titlxgn" opus = "Opuxgn"', {"Titlxgn": 6.57, "Opuxgn": 9.40}),
        ('title = "aces" composer = "nnn"', {"aces": 5.70, "nnn": 9.20}),  # by their own letters
        (
            r'title = \markup \normal-weight \fontsize #2 "Titlxgn" composer = "Comxgn"',
            {"Titlxgn": 7.24, "Comxgn": 10.74},
        ),
        (
            r'title = "Titlxgn" composer = \markup \raise #-1.2 \fontsize #1 "Comxgn" '
            r'arranger = "Arrxgn"',
            {"Titlxgn": 6.57, "Comxgn": 11.27, "Arrxgn": 13.57},
        ),
        (  # so low that the row under it makes room
            r'title = \markup \raise #-2 "Titlxgn" composer = "Comxgn"',
            {"Titlxgn": 6.57, "Comxgn": 8.90},
        ),
    ],
)
def test_the_rows_there_are_stand_one_under_another(header, expected):
    assert _lines(header) == pytest.approx(expected, abs=0.05)


def test_the_file_says_how_far_under_the_top_they_begin():
    paper = "top-markup-spacing.basic-distance = #7.5"
    assert _lines('title = "Titlxgn"', paper) == pytest.approx({"Titlxgn": 10.07}, abs=0.03)


@pytest.mark.parametrize(
    ("padding", "line"), [("#1", 5.23), ("#0", 4.23), ("#-1.5", 2.73), ("#-9", 2.57)]
)
def test_the_file_says_how_near_the_header_they_may_stand(padding, line):
    paper = "top-markup-spacing.basic-distance = #0 top-markup-spacing.padding = " + padding
    lines = _lines('title = "Titlxgn"', paper + r' oddHeaderMarkup = \markup "Abc"')
    assert lines == pytest.approx({"Titlxgn": line}, abs=0.03)


@pytest.mark.parametrize(("padding", "line"), [("#3", 15.14), ("#-1", 11.14)])
def test_the_file_says_how_far_under_them_the_piece_stands(padding, line):
    paper = "markup-markup-spacing.padding = " + padding
    header = r'title = "Titlxgn" composer = "Comxgn" piece = "Piexgn" opus = \markup \raise #-2 "O"'
    lines = _lines(header, paper)
    assert (lines["Piexgn"], lines["O"]) == pytest.approx((line, line + 2), abs=0.05)


@pytest.mark.parametrize(
    ("head", "line"),
    [
        (r'\markup "Abc"', 6.57),
        (r'\markup \fontsize #6 "Abc"', 6.88),
        (r'\markup \column { "Abc" "Def" }', 8.23),
        (r'\markup \fill-line { "Abc" "Def" }', 6.57),
        (r'\markup \unless \on-first-page \fontsize #6 "Abc"', 6.57),
    ],
)
def test_they_stand_clear_of_the_pages_header(head, line):
    lines = _lines('title = "Titlxgn"', f"oddHeaderMarkup = {head}")
    assert lines == pytest.approx({"Titlxgn": line}, abs=0.06)


def test_a_file_that_leaves_its_lines_to_the_program_keeps_the_programs_titles():
    read = parse('\\header { title = "Titlxgn" } { c1 }').score
    layout = layout_score(read, LayoutOptions(width=WIDTH))
    (title,) = (item for item in layout.header if isinstance(item, Text))
    assert title.size == 3.0


class TestLooks:
    """How a field's own markup sets it, against LilyPond's usual look."""

    @pytest.mark.parametrize(
        ("markup", "look"),
        [
            (r'"Words"', FieldLook(4.0, bold=True)),
            (r'\markup "Words"', FieldLook(4.0, bold=True)),
            (r'\markup \normal-weight "Words"', FieldLook(4.0)),
            (r'\markup \medium "Words"', FieldLook(4.0)),  # its name before 2.24
            (r'\markup \normal-text \italic "Words"', FieldLook(4.0, italic=True)),
            (r'\markup \bold "Words"', FieldLook(4.0, bold=True)),
            (r'\markup \fontsize #-1.5 "Words"', FieldLook(2.5, bold=True)),
            (r'\markup \large "Words"', FieldLook(1.0, bold=True)),  # whatever it stands in
            (r'\markup \raise #-1.2 "Words"', FieldLook(4.0, bold=True, lower=1.2)),
            (r'\markup \lower #1.2 "Words"', FieldLook(4.0, bold=True, lower=1.2)),
        ],
    )
    def test_it_is_read_and_written_back(self, markup, look):
        score = _score(f"title = {markup}")
        assert score.title == "Words"
        assert score.header_look("title") == look
        again = parse(write_score(score)).score
        assert again.title == "Words"
        assert again.header_look("title") == look

    def test_a_field_set_as_plain_words_is_read_from_their_size(self):
        score = _score(r'composer = \markup \bold \fontsize #2 "Words"')
        assert score.header_look("composer") == FieldLook(2.0, bold=True)
        assert r'composer = \markup \bold \fontsize #2 "Words"' in write_score(score)

    def test_the_nearest_header_sets_a_field_whole(self):
        r"""A plain string in a score's own ``\header`` is not set as the file's markup was."""
        read = parse(
            r'\header { title = \markup \italic "File" composer = \markup \italic "Who" }'
            r'\score { { c1 } \header { title = "Own" } }'
        ).score
        assert (read.title, read.header_look("title")) == ("Own", FieldLook(4.0, bold=True))
        assert read.header_look("composer") == FieldLook(italic=True)

    def test_raising_a_field_is_not_reported_as_left_out(self):
        read = parse(r'\header { title = \markup \raise #1 "Words" } { c1 }')
        assert not read.diagnostics
        assert parse(r"{ c1^\markup \raise #1 Words }").diagnostics

    def test_a_field_without_a_look_is_written_as_a_string(self):
        assert 'title = "Words"' in write_score(_score(r'title = \markup "Words"'))

    def test_the_room_about_the_titles_is_written_back(self):
        settings = [
            "top-markup-spacing.basic-distance = #7.5",
            "top-markup-spacing.padding = #-0.5",
            "markup-markup-spacing.padding = #3",
        ]
        score = _score('title = "Words"', " ".join(settings))
        assert (score.title_top, score.title_padding, score.paragraph_padding) == (7.5, -0.5, 3)
        written = write_score(score)
        assert all(setting in written for setting in settings)


@pytest.mark.parametrize("command", ["bold", "italic"])
def test_a_line_of_the_header_without_braces_keeps_how_it_is_set(command):
    (line,) = _score("", rf'oddHeaderMarkup = \markup \{command} \fontsize #-1 "Abc"').head
    assert (line.style, line.size) == (command, -1.0)


def test_titles_with_a_picture_are_set_by_the_program():
    titles = _titles(r'title = "Titlxgn" dedication = \markup \image #Y #6 "x.png"')
    assert titles["Titlxgn"].size == 3.0


COLUMNS = (
    r'title = "Titlxgn" composer = \markup \right-column { "Felix Horetzky" "1796-1870" } '
    r'arranger = "Arrxngd" poet = \markup \center-column { "Words and more" "by me" }'
)


def test_a_name_on_several_lines_has_them_under_one_another():
    """The second line is 3.5 spaces lower; what follows stands clear of its letters."""
    titles = _titles(COLUMNS)
    first, second = titles["Felix Horetzky"], titles["1796-1870"]
    assert second.y - first.y == pytest.approx(3.5)
    assert (first.anchor, first.x) == (second.anchor, second.x)
    assert titles["Arrxngd"].y - second.y == pytest.approx(2.04, abs=0.06)


def test_centred_lines_have_their_middle_under_the_widest():
    layout = layout_score(
        _score(COLUMNS), LayoutOptions(width=WIDTH, text_width=lambda words, size: len(words))
    )
    found = {item.text: item for item in layout.header if isinstance(item, Text)}
    left = found["Words and more"].x - len("Words and more") / 2
    edge = found["Felix Horetzky"].x - WIDTH
    assert left == pytest.approx(edge)
    assert found["by me"].x == found["Words and more"].x


def test_bold_lines_are_wider_than_plain_ones():
    def middle(command):
        header = rf'poet = \markup {command} \center-column {{ "Words" "by" }}'
        options = LayoutOptions(width=WIDTH, text_width=lambda words, size: 10.0 * len(words))
        items = layout_score(_score(header), options).header
        return next(item.x for item in items if isinstance(item, Text) and item.text == "by")

    assert middle(r"\bold") - middle("") == pytest.approx(25.0 * (BOLD_WIDTH - 1.0))


APART = (
    r'title = "Titlxgn" composer = \markup \raise #-1 \right-column '
    r'{ \bold \fontsize #3 "Franz" \italic \fontsize #-1 "1797-1828" "Wien" } '
    r'subtitle = \markup \fontsize #2 \column { "Two" \normal-weight "of them" }'
)


def test_each_line_of_a_name_is_set_in_its_own_way():
    titles = _titles(APART)
    looks = {
        words: (item.style, round(6 * log2(item.size / WORDS), 1))
        for words, item in titles.items()
        if words != "Titlxgn"
    }
    assert looks == {
        "Franz": (TextStyle.BOLD, 3.0),
        "1797-1828": (TextStyle.ITALIC, -1.0),
        "Wien": (TextStyle.REGULAR, 0.0),
        "Two": (TextStyle.BOLD, 3.0),  # a subtitle is bold, and a step larger, by itself
        "of them": (TextStyle.REGULAR, 3.0),
    }
    assert titles["1797-1828"].y - titles["Franz"].y == pytest.approx(3.5)


def test_lines_each_set_in_its_own_way_are_written_back():
    score = _score(APART)
    text = write_score(score)
    again = parse(text).score
    assert (again.header, again.header_looks) == (score.header, score.header_looks)
    assert score.header_look("composer").lower == 1.0
    assert r'\right-column { \bold \fontsize #3 "Franz"' in text


@pytest.mark.parametrize(
    ("field", "column", "bold"),
    [
        ("poet", r'\bold \column { "Words" \normal-text "by me" }', (True, False)),
        ("title", r'\normal-weight \column { "Words" \bold "by me" }', (False, True)),
    ],
)
def test_a_line_may_be_told_otherwise_than_its_column(field, column, bold):
    look = _score(rf"{field} = \markup {column}").header_look(field)
    assert tuple(own.bold for own in look.line_looks) == bold


def test_lines_set_alike_say_so_once():
    look = _score(r'poet = \markup \bold \column { "Words" "by me" }').header_look("poet")
    assert (look.bold, look.line_looks) == (True, ())


def test_the_widest_line_is_told_by_its_own_letters():
    """Where the lines are centred, a large name is wider than longer words under it."""

    def left(words):
        options = LayoutOptions(width=WIDTH, text_width=lambda words, size: size * len(words))
        items = layout_score(_score(f"poet = {words}"), options).header
        return next(item.x for item in items if isinstance(item, Text))

    column = left(r'\markup \center-column { \fontsize #6 "Franz" "von Wien" }')
    assert column - left('"Franz"') == pytest.approx(5 * 2 * WORDS / 2, abs=0.01)


def test_the_lines_of_a_name_are_written_back():
    score = _score(COLUMNS)
    look = score.header_look("composer")
    assert (look.lines, look.align) == (("Felix Horetzky", "1796-1870"), "right")
    assert score.header_field("composer") == "Felix Horetzky 1796-1870"
    again = parse(write_score(score)).score
    assert (again.header, again.header_looks) == (score.header, score.header_looks)
