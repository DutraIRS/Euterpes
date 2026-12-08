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


def _coloured(editor):
    """Each line's coloured stretches, as Qt places them."""
    document = editor.document()
    return [
        [
            (f.start, f.length, f.format.foreground().color().name())
            for f in block.layout().formats()
        ]
        for block in (document.findBlockByNumber(n) for n in range(document.blockCount()))
    ]


def _fresh(text):
    editor = LilyPondEditor()
    editor.setPlainText(text)
    return _coloured(editor)


def _type(editor, qt, offset, remove, insert):
    cursor = editor.textCursor()
    cursor.setPosition(editor.position(offset))
    cursor.setPosition(editor.position(offset + remove), cursor.MoveMode.KeepAnchor)
    cursor.insertText(insert)
    qt.processEvents()


@pytest.mark.parametrize("opening, closing", [("%{", "%}"), ('"', '"'), ("#(", ")")])
def test_typing_what_goes_on_for_lines_recolours_them(qt, opening, closing):
    editor = LilyPondEditor()
    editor.setPlainText("c4 d\n\\bar 12\n{ e4 }\n\\fine\n")
    editor.show()
    qt.processEvents()
    for offset, remove, insert in [
        (0, 0, opening),  # all that follows is inside it
        (len(opening) + 13, 0, closing),  # which ends two lines down
        (0, len(opening), ""),  # and is taken away again
    ]:
        _type(editor, qt, offset, remove, insert)
        assert _coloured(editor) == _fresh(editor.toPlainText()), editor.toPlainText()


def test_a_bracket_that_moves_where_scheme_ends_recolours_to_there(qt):
    editor = LilyPondEditor()
    editor.setPlainText("#(a\nb\nc)\n\\bar\nd)\n\\fine\n")
    editor.show()
    qt.processEvents()
    for offset, remove, insert in [(4, 0, "("), (4, 1, "")]:
        _type(editor, qt, offset, remove, insert)
        assert _coloured(editor) == _fresh(editor.toPlainText()), editor.toPlainText()


def test_colours_stay_in_place_after_a_character_qt_counts_twice(qt):
    editor = LilyPondEditor()
    editor.setPlainText('% \U0001d11e \U0001f3b5\n"\U0001f3b5" \\bar 12\n\\fine % \U0001f3b5 end\n')
    editor.show()
    qt.processEvents()
    string, command, number = _coloured(editor)[1]
    assert string[:2] == (0, 4)  # the quotes and the two units of the note between them
    assert command[:2] == (5, 4)
    assert number[:2] == (10, 2)
    fine, comment = _coloured(editor)[2]
    assert fine[:2] == (0, 5)
    assert comment[:2] == (6, 8)
    _type(editor, qt, 0, 0, "\U0001f3b5 ")
    assert _coloured(editor) == _fresh(editor.toPlainText())


def test_every_replace_is_highlighted_afresh(qt):
    editor = LilyPondEditor()
    editor.show()
    editor.setPlainText("\\relative c' { c4 }\n")
    qt.processEvents()
    assert _block_formats(editor, 0)
    editor.setPlainText("% just a comment\n")
    qt.processEvents()
    assert _block_formats(editor, 0)
