"""A command's name is written in the ASCII letters LilyPond reads; lyrics take any letter."""

from euterpes.core.lilypond import tokenize
from euterpes.core.lilypond.lexer import TokenKind


def _texts(text):
    return [(token.kind, token.text) for token in tokenize(text)]


def test_an_accented_letter_after_an_underscore_does_not_extend_a_command_name():
    tokens = _texts("\\fermata_\u00e9")
    assert tokens[0] == (TokenKind.COMMAND, "\\fermata")
    assert "".join(text for _kind, text in tokens) == "\\fermata_\u00e9"


def test_a_command_before_an_accented_letter_ends_there():
    assert _texts("\\\u00e9")[0][0] is TokenKind.ERROR


def test_a_lyric_word_keeps_its_accented_letters():
    assert (TokenKind.WORD, "\u00e9t\u00e9_nuit") in _texts("\u00e9t\u00e9_nuit")


def test_names_with_underscores_between_ascii_letters_stay_whole():
    assert _texts("\\guitar_staff")[0] == (TokenKind.COMMAND, "\\guitar_staff")
