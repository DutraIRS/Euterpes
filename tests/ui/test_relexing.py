"""The tokens kept up to date change by change are those of lexing the whole text."""

import random

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtGui import QTextCursor

from euterpes.core.lilypond import tokenize
from euterpes.ui import relexing
from euterpes.ui.editor import LilyPondEditor
from euterpes.ui.relexing import LOOKAHEAD, Tokens

PIECES = (
    *("c4 ", "d'8. ", "<c e g>2 ", "r1 | ", "{ ", "} ", "<< ", ">> ", "<", ">", "\\\\ "),
    *("\n", " ", "  \n\n", "c", "is", "b", "-sharp", "-flatflat", "-sharpsharp", "-", "^", "_"),
    *("%", "%{", "%}", "% a note\n", '"', '\\"', "\\", "\\relative ", "\\new Staff "),
    *("#", "$", "#(", "(", ")", "[", "]", "#{", "#}", ";", "'", "`", ",", "#t ", "##f "),
    *('#(define (f x) "a)" ; b)\n x)\n', "%{\n c d e\n%}\n", '"two\nlines"', "~", "=", "12", "."),
    *("é", "𝄞", "😀", " ", "a" * 100, " " * 90, "%{" + "x " * 400 + "%}"),
)


def _whole(text):
    tokens = tokenize(text)
    return [token.kind for token in tokens], [token.end for token in tokens]


def _changed(text, chance):
    """The text with one stretch of it taken out, put in or replaced."""
    start = chance.randrange(len(text) + 1)
    removed = chance.choice((0, 0, 0, 1, 2, 5, 40, 600))
    added = "".join(chance.choice(PIECES) for _piece in range(chance.choice((0, 1, 1, 1, 3))))
    return text[:start] + added + text[start + removed :]


@pytest.mark.parametrize("window", [1, 13, relexing.WINDOW])
def test_tokens_after_each_change_are_those_of_the_whole_text(window, monkeypatch):
    monkeypatch.setattr(relexing, "WINDOW", window)
    for seed in range(120):
        chance = random.Random(seed)
        text = "".join(chance.choice(PIECES) for _piece in range(chance.randrange(120)))
        tokens = Tokens()
        for step in range(40):
            tokens.update(text)
            assert (tokens.kinds, tokens.ends) == _whole(text), (seed, step, text)
            text = "" if chance.random() < 0.01 else _changed(text, chance)


def test_a_letter_some_way_after_a_word_can_lengthen_it():
    tokens = Tokens()
    for text in ("{ c-sharpshar d }", "{ c-sharpsharp d }", "{ c-sharpsharpx d }"):
        tokens.update(text)
        assert (tokens.kinds, tokens.ends) == _whole(text), text


def test_the_lexer_looks_no_further_than_assumed():
    chance = random.Random(1)
    for _text in range(300):
        text = "".join(chance.choice(PIECES) for _piece in range(80))
        for token in tokenize(text):
            alone = tokenize(text[token.start : token.end + LOOKAHEAD])[0]
            assert (alone.kind, alone.end) == (token.kind, token.end - token.start), token


def _colours(editor):
    found = []
    block = editor.document().firstBlock()
    while block.isValid():
        found.append(
            [
                (span.start, span.length, span.format.foreground().color().name())
                for span in block.layout().formats()
            ]
        )
        block = block.next()
    return found


def test_typed_text_is_coloured_as_text_set_at_once(qt):
    chance = random.Random(2)
    typed, whole = LilyPondEditor(), LilyPondEditor()
    for _step in range(150):
        text = typed.toPlainText()
        if "𝄞" in text or "😀" in text:  # Qt counts these twice, a matter of its own
            text = ""
            typed.setPlainText(text)
        start = chance.randrange(len(text) + 1)
        cursor = QTextCursor(typed.document())
        cursor.setPosition(start)
        cursor.setPosition(
            min(start + chance.choice((0, 0, 3)), len(text)), QTextCursor.MoveMode.KeepAnchor
        )
        cursor.insertText(chance.choice(PIECES))
        typed.refresh_colours()  # every line, also those a change above them has recoloured
        whole.setPlainText(typed.toPlainText())
        whole.refresh_colours()
        assert _colours(typed) == _colours(whole), typed.toPlainText()


def test_a_whole_text_set_at_once_is_lexed_once(qt, monkeypatch):
    taken = []
    update = Tokens.update
    monkeypatch.setattr(
        Tokens, "update", lambda self, text: taken.append(text) or update(self, text)
    )
    editor = LilyPondEditor()
    taken.clear()
    editor.setPlainText("c4 d e f |\n" * 200)
    qt.processEvents()
    assert len(taken) <= 2  # the emptied text in between, and the new one


def test_places_are_counted_as_qt_counts_them(qt):
    chance = random.Random(3)
    editor = LilyPondEditor()
    for _text in range(60):
        text = "".join(chance.choice(("a", "é", "\n", "𝄞", "😀", "bc d")) for _n in range(30))
        text = text[: chance.randrange(len(text) + 1)]
        editor.setPlainText(text)
        units = [0]
        for character in text:
            units.append(units[-1] + (2 if ord(character) > 0xFFFF else 1))
        for offset, unit in enumerate(units):
            assert editor.position(offset) == unit
            assert editor.offset(unit) == offset
        for position in range(-2, units[-1] + 3):  # also between the two halves, and beyond
            expected = next((i for i, unit in enumerate(units) if unit >= position), len(text))
            assert editor.offset(position) == expected, (text, position)
