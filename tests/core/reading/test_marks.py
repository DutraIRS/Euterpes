"""Marks read from a system's signs and strokes."""

from pathlib import Path

from euterpes.core.reading.marks import read_marks
from euterpes.core.reading.notes import read_chords
from euterpes.core.reading.page import Box, Glyph, Page, Stroke, Word, from_json
from euterpes.core.reading.staves import find_systems

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures" / "pdf"


def _fixture():
    page = from_json((FIXTURES / "marks.page.json").read_text(encoding="utf-8"))
    systems = find_systems(page)
    found = read_chords(page, systems, 0)
    upper = [n for n, chord in enumerate(found.chords) if chord.staff == 0]
    lower = [n for n, chord in enumerate(found.chords) if chord.staff == 1]
    return found, read_marks(page, systems, 0, found), upper, lower


def _line(x1, y1, x2, y2, width=0.18, dashed=False):
    return Stroke("ML", ((x1, y1), (x2, y2)), width=width, dashed=dashed)


def _whole(x, y):
    box = Box(x, y - 0.95, x + 2.3, y + 0.95)
    return Glyph("noteheads.s0", box, x, y, 20.0, "Emmentaler-20")


def _sign(name, x, y, size=20.0, width=1.5):
    return Glyph(name, Box(x, y - 1, x + width, y + 1), x, y, size, "Emmentaler-20")


def _made(glyphs, extra=(), words=()):
    lines = [_line(20, 40 + n * 1.75, 180, 40 + n * 1.75) for n in range(5)]
    page = Page(0, 210, 297, tuple(glyphs), tuple(words), strokes=(*lines, *extra))
    systems = find_systems(page)
    found = read_chords(page, systems, 0)
    return found, read_marks(page, systems, 0, found)


def test_scripts_go_to_their_notes():
    _, marks, upper, _ = _fixture()
    assert marks.scripts == (
        (upper[0], "staccato"),
        (upper[1], "accent"),
        (upper[2], "tenuto"),
        (upper[4], "fermata"),
    )


def test_letters_side_by_side_are_one_dynamic():
    _, marks, upper, _ = _fixture()
    assert marks.dynamics == ((upper[0], "p"), (upper[4], "mf"), (upper[-1], "pp"))


def test_two_lines_from_one_point_are_a_hairpin():
    found, marks, upper, _ = _fixture()
    assert (upper[1], "crescendo") in marks.hairpins and (upper[3], "stop") in marks.hairpins
    chord = next(n for n, c in enumerate(found.chords) if len(c.heads) == 3)
    assert (chord, "diminuendo") in marks.hairpins
    assert (upper[-1], "stop") in marks.hairpins


def test_small_digits_are_fingers_given_from_the_outside_in():
    found, marks, upper, _ = _fixture()
    chord = next(n for n, c in enumerate(found.chords) if len(c.heads) == 3)
    given = {(head, finger) for n, head, finger, _ in marks.fingers if n == chord}
    assert given == {(0, 1), (1, 3), (2, 5)}
    after = upper[upper.index(chord) + 1]
    assert [finger for n, _, finger, _ in marks.fingers if n == after] == [2]
    assert len(marks.fingers) == 4


def test_pedal_signs_go_to_the_lower_staff():
    _, marks, _, lower = _fixture()
    assert marks.pedals == ((lower[0], "start"), (lower[1], "stop"))


def test_an_octave_word_with_its_dashed_line_is_an_octave_sign():
    found, marks, upper, _ = _fixture()
    (sign,) = marks.octaves
    assert sign.staff == 0 and sign.octaves == 1 and not sign.open
    under = [n for n in upper if sign.left <= found.chords[n].x <= sign.right]
    assert under == [upper[5], upper[6]]


def test_letters_that_spell_no_dynamic_are_dropped():
    _, marks = _made([_whole(50, 45.25), _sign("z", 50, 50), _sign("z", 51.6, 50)])
    assert marks.dynamics == ()


def test_a_full_size_digit_is_not_a_finger():
    _, marks = _made([_whole(50, 45.25), _sign("four", 50.4, 37, size=20.0)])
    assert marks.fingers == ()


def test_a_dashed_line_after_another_word_is_no_octave_sign():
    word = Word("cresc.", Box(30, 30, 40, 33), 9.0, "CenturySchL-Ital", False, True)
    _, marks = _made([_whole(50, 45.25)], [_line(41, 31.5, 70, 31.5, dashed=True)], words=[word])
    assert marks.octaves == ()


def test_an_octave_word_without_a_line_is_no_octave_sign():
    word = Word("8", Box(60, 30, 62, 33), 11.0, "CenturySchL-Ital", False, True)
    _, marks = _made([_whole(50, 45.25)], words=[word])
    assert marks.octaves == ()


def test_a_dashed_line_that_opens_a_system_continues_a_sign():
    _, marks = _made([_whole(50, 45.25)], [_line(20.5, 32, 45, 32, dashed=True)])
    assert len(marks.octaves) == 1
    sign = marks.octaves[0]
    assert sign.octaves == 0 and sign.left <= 20.5


def test_a_hairpin_with_no_note_under_its_start_is_dropped():
    lines = [_line(100, 52, 130, 53.2), _line(100, 52, 130, 50.8)]
    _, marks = _made([_whole(50, 45.25)], lines)
    assert marks.hairpins == ()
