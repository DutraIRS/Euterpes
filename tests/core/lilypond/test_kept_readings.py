"""The last two texts read are kept, and no more."""

from euterpes.core.lilypond import document, parse


def test_the_same_text_is_read_once():
    assert parse("{ c'4 d' }") is parse("{ c'4 d' }")
    assert parse("{ c'4 d' }") is not parse("{ c'4 e' }")


def test_only_the_last_two_texts_are_kept():
    first = parse("{ c'1 }")
    parse("{ d'1 }")
    parse("{ e'1 }")
    again = parse("{ c'1 }")
    assert again is not first
    assert [e.notes for e in again.score.events()] == [e.notes for e in first.score.events()]
    assert document._parse.cache_info().currsize <= 2
