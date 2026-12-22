"""The glyph names of LilyPond's fonts before version 2.4."""

from euterpes.core.reading import names
from euterpes.core.reading.old_names import todays_names


def test_the_signs_of_an_old_font_are_known_by_todays_names():
    font = ["quarthead", "halfhead", "trebleclef", "eighthrest", "deighthflag", "sharp", "dot"]
    new = todays_names(font)
    assert [names.head(new[name]) for name in font[:2]] == [2, 1]
    assert names.clef(new["trebleclef"]) == ("G", False)
    assert names.rest(new["eighthrest"]) == 3
    assert names.flag(new["deighthflag"]) == (3, -1)
    assert names.accidental(new["sharp"]) == 1 and names.is_dot(new["dot"])


def test_a_font_of_letters_that_has_such_a_sign_too_is_left_as_it_is():
    assert todays_names(["sharp", "flat", "a", "b"]) == {}
    assert todays_names(["one", "two"]) == {}
    assert todays_names([]) == {}
