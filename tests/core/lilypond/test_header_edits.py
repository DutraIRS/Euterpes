"""The dedication, title, subtitle and composer, changed in the text's header as one edit."""

from euterpes.core.lilypond import parse
from euterpes.core.lilypond.header_edits import set_titles

MUSIC = "\\score { \\new Staff { c'4 d' e' f' } }\n"


def _changed(text, **fields):
    edit = set_titles(text, fields)
    assert edit is not None
    return edit.apply(text)


def test_a_string_field_has_its_string_replaced():
    text = '\\version "2.24.0"\n\\header {\n  title = "Old"\n  composer = "Anon"\n}\n' + MUSIC
    new = _changed(text, title="New song")
    assert '  title = "New song"\n  composer = "Anon"' in new
    assert parse(new).score.header_field("title") == "New song"


def test_the_dedication_joins_the_fields_the_dialog_changes():
    text = '\\header {\n  title = "Song"\n}\n' + MUSIC
    new = _changed(text, dedication="To Clara")
    assert '  title = "Song"\n  dedication = "To Clara"' in new
    assert parse(new).score.header_field("dedication") == "To Clara"


def test_a_missing_field_is_added_to_the_header():
    text = '\\header {\n  title = "Song"\n}\n' + MUSIC
    new = _changed(text, subtitle="for voice")
    assert '  title = "Song"\n  subtitle = "for voice"\n}' in new
    assert parse(new).score.header_field("subtitle") == "for voice"


def test_a_missing_header_comes_after_the_version():
    text = '\\version "2.24.0"\n' + MUSIC
    new = _changed(text, title="Song", composer="Me")
    assert new.startswith('\\version "2.24.0"\n\n\\header {\n  title = "Song"\n')
    score = parse(new).score
    assert (score.header_field("title"), score.header_field("composer")) == ("Song", "Me")


def test_an_empty_value_takes_the_field_and_its_line_away():
    text = '\\header {\n  title = "Song"\n  subtitle = "Old"\n}\n' + MUSIC
    new = _changed(text, subtitle="")
    assert new == '\\header {\n  title = "Song"\n}\n' + MUSIC


def test_a_composer_under_a_picture_keeps_the_picture():
    text = (
        '\\header {\n  composer = \\markup \\center-column { \\image #Y #16 "seikilos.png" '
        '"Seikilos" }\n}\n' + MUSIC
    )
    new = _changed(text, composer="Seikilos, son of Euterpes")
    assert '\\image #Y #16 "seikilos.png" "Seikilos, son of Euterpes" }' in new
    score = parse(new).score
    assert score.header_field("composer") == "Seikilos, son of Euterpes"
    assert score.header_field("image:composer").endswith("seikilos.png")


def test_quotes_and_backslashes_are_escaped():
    text = '\\header {\n  title = "Song"\n}\n' + MUSIC
    new = _changed(text, title='The "Big" one')
    assert 'title = "The \\"Big\\" one"' in new


def test_a_header_inside_a_score_is_left_alone():
    text = '\\header {\n  title = "Top"\n}\n\\score { \\header { piece = "P" } { c\'4 } }\n'
    new = _changed(text, title="Changed")
    assert 'piece = "P"' in new and 'title = "Changed"' in new


def test_nothing_to_change_is_no_edit():
    text = '\\header {\n  title = "Song"\n}\n' + MUSIC
    assert set_titles(text, {"title": "Song"}) is None


TWO_PARTS = (
    '\\header {\n  composer = \\markup { "Sergei Rachmaninoff" \\small "(1873-1943)" }\n}\n' + MUSIC
)


def test_words_given_back_unchanged_leave_a_markup_as_written():
    """OK in the Titles dialog wrote the whole name into the last part, twice over."""
    shown = parse(TWO_PARTS).score.header_field("composer")
    assert set_titles(TWO_PARTS, {"composer": shown}) is None


def test_a_change_within_one_part_of_a_markup_changes_that_part_alone():
    for wanted, written in (
        ("Sergei Rachmaninoff (1873-1944)", '"Sergei Rachmaninoff" \\small "(1873-1944)"'),
        ("S. Rachmaninoff (1873-1943)", '"S. Rachmaninoff" \\small "(1873-1943)"'),
    ):
        new = _changed(TWO_PARTS, composer=wanted)
        assert written in new
        assert parse(new).score.header_field("composer") == wanted


def test_a_change_across_the_parts_of_a_markup_is_written_plainly():
    new = _changed(TWO_PARTS, composer="Anonymous")
    assert 'composer = "Anonymous"\n}' in new
    assert parse(new).score.header_field("composer") == "Anonymous"


def test_words_outside_the_strings_of_a_markup_are_not_doubled():
    text = '\\header {\n  composer = \\markup { Sergei \\bold "Rachmaninoff" }\n}\n' + MUSIC
    new = _changed(text, composer="Anonymous")
    assert parse(new).score.header_field("composer") == "Anonymous"


def test_several_fields_are_one_edit():
    text = '\\header {\n  title = "A"\n  composer = "B"\n}\n' + MUSIC
    edit = set_titles(text, {"title": "C", "composer": "D"})
    assert edit is not None
    assert edit.apply(text) == '\\header {\n  title = "C"\n  composer = "D"\n}\n' + MUSIC
