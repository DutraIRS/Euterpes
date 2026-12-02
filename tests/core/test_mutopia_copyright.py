"""Mutopia's copyright block reads as the two lines it prints, not as one line with holes."""

from euterpes.core.lilypond import parse
from euterpes.core.lilypond.mutopia import copyright_lines

FLAT = (
    "Mutopia  Project  Typeset using  LilyPond  by      Placed in the  public domain  by the "
    "typesetter   free to distribute, modify, and perform"
)


def test_the_block_becomes_two_lines_with_the_maintainer_and_the_reference():
    assert copyright_lines(FLAT, "Nicolas Morant", "Mutopia-2016/11/30-1770") == (
        "Typeset using LilyPond by Nicolas Morant — Mutopia-2016/11/30-1770\n"
        "Placed in the public domain by the typesetter — free to distribute, modify, and perform"
    )


def test_the_year_of_a_licence_block_is_kept():
    flat = (
        "Mutopia Project Typeset using LilyPond 2015 by Creative Commons Attribution "
        "ShareAlike 4.0 International License free to distribute, modify, and perform"
    )
    assert copyright_lines(flat, "P. K.", "Mutopia-2015/07/09-2033").startswith(
        "Typeset using LilyPond © 2015 by P. K. — Mutopia-2015"
    )


def test_other_words_are_not_a_block():
    assert copyright_lines("Public Domain") is None


def test_the_mozart_menuet_of_the_library_prints_two_lines_and_no_second_reference():
    from euterpes.paths import resource_path

    folder = resource_path("library_seed", "mozart-menuet-kv-2")
    score = parse(next(folder.glob("*.ly")).read_text(encoding="utf-8")).score
    lines = score.header_field("copyright").splitlines()
    assert lines[0] == "Typeset using LilyPond by Nicolas Morant — Mutopia-2016/11/30-1770"
    assert lines[1].startswith("Placed in the public domain by the typesetter")
