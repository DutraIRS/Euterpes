"""The LilyPond text is coloured by its tokens, also right after the text is set at once."""

import pytest

pytest.importorskip("PySide6.QtWidgets")

from euterpes.ui.editor import LilyPondEditor


def _block_formats(editor, number):
    block = editor.document().findBlockByNumber(number)
    return block.layout().formats()


def test_text_set_at_once_is_highlighted(qt):
    """A wholesale setPlainText (opening a score) must not leave the text colourless."""
    editor = LilyPondEditor()
    editor.setPlainText('\\version "2.26.0"\n% a comment\nc d e f\n')
    editor.show()
    qt.processEvents()
    command = _block_formats(editor, 0)
    comment = _block_formats(editor, 1)
    plain = _block_formats(editor, 2)
    assert command, "the commands and strings of the first line keep no colour"
    assert comment, "the comment keeps no colour"
    assert not plain, "plain music takes no colour"
    colours = {f.format.foreground().color().name() for f in (*command, *comment)}
    assert len(colours) > 1, "everything is painted in one colour"


def test_every_replace_is_highlighted_afresh(qt):
    editor = LilyPondEditor()
    editor.show()
    editor.setPlainText("\\relative c' { c4 }\n")
    qt.processEvents()
    assert _block_formats(editor, 0)
    editor.setPlainText("% just a comment\n")
    qt.processEvents()
    assert _block_formats(editor, 0)
