"""Turning an imported file into a library piece: the metadata guess and the rendered files."""

from euterpes.ui.library_add import guess_piece, render_piece_files
from euterpes.ui.score_view import load_music_font

A_NAMED_LY = """\\version "2.26.0"
\\header { title = "Nocturne" composer = "Chopin" }
\\score { \\new Staff { c'4 d'4 e'4 f'4 } }
"""

AN_UNNAMED_LY = "\\version \"2.26.0\"\n\\score { \\new Staff { c'4 d'4 e'4 f'4 } }\n"


def test_guess_piece_reads_title_and_composer_from_the_header():
    piece = guess_piece(A_NAMED_LY, fallback_title="fallback")
    assert piece.title == "Nocturne"
    assert piece.composer == "Chopin"
    assert piece.slug == "chopin-nocturne"


def test_guess_piece_falls_back_to_the_given_title_when_there_is_no_header():
    piece = guess_piece(AN_UNNAMED_LY, fallback_title="A Scan")
    assert piece.title == "A Scan"
    assert piece.composer == ""


def test_render_piece_files_writes_every_format(tmp_path, qt):
    piece = guess_piece(A_NAMED_LY, fallback_title="fallback")
    files = render_piece_files(piece, A_NAMED_LY, load_music_font(), tmp_path)
    assert set(files) == {"ly", "pdf", "mid", "wav"}
    for path in files.values():
        assert path.is_file() and path.stat().st_size > 0
    assert files["ly"].read_text(encoding="utf-8") == A_NAMED_LY
