"""Accents, hats, wedges and strokes: told by their shapes, and given to the notes they stand by."""

import io
from xml.etree import ElementTree

import pytest

from euterpes import omr_worker
from euterpes.omr_articulations import (
    Articulation,
    find_articulations,
    on_their_notes,
    write_articulations,
)
from euterpes.omr_lines import Lines
from euterpes.omr_words import Line, Staff

SPACE = 20
STAFF = Staff(20.0, 200.0, 580.0, 280.0)
LINES = Lines(STAFF, (300.0,), (200.0,), SPACE)


@pytest.fixture(autouse=True)
def cv2():
    return pytest.importorskip("cv2")


@pytest.fixture
def ink():
    numpy = pytest.importorskip("numpy")
    return numpy.zeros((500, 600), numpy.uint8)


def _shape(ink, *points) -> None:
    import cv2
    import numpy

    cv2.fillPoly(ink, [numpy.array(points)], 1)


def _stroke(ink, x, y, wide=24, tall=4) -> None:
    left, top = x - wide // 2, y - tall // 2
    ink[top : top + tall, left : left + wide] = 1


def _wedge(ink, x, y, way=1) -> None:
    """Thick over (x, y) and thin under it, or the other way round."""
    _shape(
        ink, (x - 4, y - way * 10), (x + 4, y - way * 10), (x + 1, y + way * 10), (x, y + 10 * way)
    )


def _accent(ink, x, y) -> None:
    import cv2

    cv2.line(ink, (x - 14, y - 8), (x + 14, y), 1, 3)
    cv2.line(ink, (x - 14, y + 8), (x + 14, y), 1, 3)


def _hat(ink, x, y, way=1) -> None:
    """An angle open to below, its right side thick, or to above."""
    import cv2

    cv2.line(ink, (x - 9, y + way * 11), (x, y - way * 11), 1, 2)
    _shape(
        ink,
        (x - 1, y - way * 11),
        (x + 2, y - way * 11),
        (x + 9, y + way * 11),
        (x + 3, y + way * 11),
    )


def _found(ink, clear=None):
    clear = ink * 255 if clear is None else clear
    signs = find_articulations(ink > 0, clear, SPACE)
    return sorted(((sign.box[0] + sign.box[2]) // 2 // 10 * 10, sign.kind) for sign in signs)


def test_each_sign_is_told_by_its_shape(ink):
    _stroke(ink, 55, 100)
    _wedge(ink, 105, 100)
    _wedge(ink, 155, 100, way=-1)
    _accent(ink, 205, 100)
    _hat(ink, 255, 100)
    _hat(ink, 305, 100, way=-1)
    assert _found(ink) == [
        (50, "tenuto"),
        (100, "staccatissimo"),
        (150, "staccatissimo"),
        (200, "accent"),
        (250, "strong-accent"),
        (300, "strong-accent"),
    ]


def _hook(ink):
    """The end of a bracket: a stroke down and one along."""
    ink[90:111, 100:102] = 1
    ink[109:111, 100:110] = 1


def _arch(ink):
    """A short slur, as wide as a hat and as tall."""
    import cv2

    cv2.ellipse(ink, (100, 110), (9, 20), 0, 180, 360, 1, 2)


def _outline(*points):
    import cv2
    import numpy

    return lambda ink: cv2.polylines(ink, [numpy.array(points)], False, 1, 2)


NO_SIGNS = {
    "a short stroke": lambda ink: _stroke(ink, 100, 100, wide=15),
    "a long one": lambda ink: _stroke(ink, 100, 100, wide=34),
    "a thick one": lambda ink: _stroke(ink, 100, 100, tall=9),
    "a hairline that slopes": _outline((88, 98), (112, 101)),
    "an upright stroke": lambda ink: _stroke(ink, 100, 100, wide=8, tall=22),
    "a tall wedge": lambda ink: _shape(ink, (95, 80), (105, 80), (100, 112)),
    "a wide wedge": lambda ink: _shape(ink, (92, 90), (106, 90), (99, 111)),
    "a low wedge": lambda ink: _shape(ink, (95, 94), (105, 94), (100, 106)),
    "a thin wedge": lambda ink: _shape(ink, (98, 90), (101, 90), (99, 111)),
    "the hook of a bracket": _hook,
    "an open wedge": lambda ink: _hat_of(ink, 4),
    "an accent that points to the left": lambda ink: _accent_to_the_left(ink),
    "a small accent": lambda ink: _angle(ink, 9, 6),
    "a tall accent": lambda ink: _angle(ink, 14, 14),
    "a flat accent": lambda ink: _angle(ink, 14, 3),
    "the end of a hairpin": lambda ink: _angle(ink, 24, 8),
    "a wide hat": lambda ink: _hat_of(ink, 15),
    "a low hat": lambda ink: _hat_of(ink, 9, 6),
    "a tall hat": lambda ink: _hat_of(ink, 9, 16),
    "a triangle": lambda ink: _shape(ink, (90, 111), (100, 90), (110, 111)),
    "an arch": _arch,
    "half a hat": _outline((91, 111), (92, 89), (110, 111)),
    "a frame open to below": _outline((91, 111), (91, 90), (109, 90), (109, 111)),
}


def _hat_of(ink, half, up=10):
    _outline((100 - half, 100 - up), (100, 100 + up), (100 + half, 100 - up))(ink)


def _accent_to_the_left(ink):
    _outline((114, 92), (86, 100), (114, 108))(ink)


def _angle(ink, half, up):
    _outline((100 - half, 100 - up), (100 + half, 100), (100 - half, 100 + up))(ink)


@pytest.mark.parametrize("draw", NO_SIGNS.values(), ids=list(NO_SIGNS))
def test_what_only_looks_like_a_sign_is_none(ink, draw):
    draw(ink)
    assert _found(ink) == []


@pytest.mark.parametrize("other", [(130, 100), (70, 100), (129, 104), (100, 110), (103, 90)])
def test_a_stroke_of_a_dashed_line_or_of_an_equals_sign_is_no_tenuto(ink, other):
    _stroke(ink, 100, 100)
    _stroke(ink, *other, wide=30 if other[0] in (130, 129, 70) else 26)
    assert _found(ink) == []


def test_two_strokes_apart_are_two_tenutos(ink):
    """That of a chord over another's, and that of the note beside it."""
    for place in ((100, 100), (100, 130), (140, 110)):
        _stroke(ink, *place)
    assert [kind for _x, kind in _found(ink)] == ["tenuto"] * 3


def test_a_sign_is_not_joined_to_what_is_close_by(ink):
    """Where the lines of a staff are taken away small gaps are closed, that to a slur as well."""
    _accent(ink, 100, 100)
    clear = ink * 255
    clear[110:114, 86] = 255
    clear[114:116, 40:200] = 255
    ink[114:116, 40:200] = 1
    assert _found(ink, clear) == [(100, "accent")]


def _sign(x, y, kind="accent", wide=28, tall=16):
    half, up = wide // 2, tall // 2
    return Articulation(kind, (x - half, y - up, x + half, y + up))


def _given(ink, sign, *chords):
    """The number of the chord a sign is of."""
    return [index for index, _ in on_their_notes([sign], chords, [LINES], ink > 0, SPACE)]


def _stem(ink, x, y, end):
    ink[min(y, end) : max(y, end), x - 1 : x + 1] = 1


def test_a_sign_is_of_the_nearest_note_over_or_under_it(ink):
    low, high = [(100.0, 290.0)], [(100.0, 210.0)]
    assert _given(ink, _sign(100, 180), low, [], high) == [2]
    assert _given(ink, _sign(100, 320), low, [], high) == [0]


@pytest.mark.parametrize("place", [(110, 180), (100, 199), (100, 95)])
def test_a_sign_beside_a_note_or_on_it_or_far_from_it_is_not_its(ink, place):
    assert _given(ink, _sign(*place), [(100.0, 210.0)]) == []


def test_a_chord_has_its_signs_past_its_outer_notes(ink):
    chord = [(100.0, 270.0), (100.0, 230.0)]
    assert _given(ink, _sign(100, 200), chord) == [0]
    assert _given(ink, _sign(100, 250), chord) == []


def test_past_a_stem_a_sign_may_stand_over_the_stem(ink):
    _stem(ink, 110, 270, 190)
    assert _given(ink, _sign(112, 170), [(100.0, 270.0)]) == [0]
    assert _given(ink, _sign(118, 170), [(100.0, 270.0)]) == []
    assert _given(ink, _sign(112, 230), [(100.0, 270.0)]) == []


def test_how_far_a_sign_is_goes_from_the_end_of_the_stem(ink):
    """A low note's sign over its stem is nearer to it than to the note over the sign."""
    _stem(ink, 110, 300, 200)
    assert _given(ink, _sign(103, 180), [(100.0, 120.0)], [(100.0, 300.0)]) == [1]
    assert _given(ink, _sign(110, 84), [(100.0, 300.0)]) == [0]
    assert _given(ink, _sign(110, 74), [(100.0, 300.0)]) == []


def test_a_ledger_line_between_the_staff_and_a_note_is_no_tenuto(ink):
    ledger = _sign(100, 180, "tenuto", 24, 4)
    assert _given(ink, ledger, [(100.0, 160.0)]) == []
    assert _given(ink, _sign(100, 186, "tenuto", 24, 4), [(100.0, 160.0)]) == [0]
    assert _given(ink, _sign(100, 180, "accent"), [(100.0, 160.0)]) == [0]
    assert _given(ink, ledger, [(100.0, 200.0)]) == [0], "past the note it is a sign"


def test_in_the_staff_or_beside_every_staff_there_are_no_ledger_lines(ink):
    assert _given(ink, _sign(100, 260, "tenuto", 24, 4), [(100.0, 290.0)]) == [0]
    assert _given(ink, _sign(590, 180, "tenuto", 24, 4), [(590.0, 160.0)]) == [0]


def _chords(*marks):
    """Chords of two notes, the second with these articulations."""
    out = []
    for own in marks:
        first, second = ElementTree.Element("note"), ElementTree.Element("note")
        if own:
            into = ElementTree.SubElement(
                ElementTree.SubElement(second, "notations"), "articulations"
            )
            for kind in own:
                ElementTree.SubElement(into, kind)
        out.append([first, second])
    return out


def _marks(chords):
    return [
        [mark.tag for note in chord for mark in note.findall("notations/articulations/*")]
        for chord in chords
    ]


def test_the_signs_of_the_page_are_written_and_what_it_does_not_show_goes():
    chords = _chords([], ["accent", "staccato"], ["accent"], ["tenuto"])
    write_articulations(chords, [(0, _sign(0, 0)), (0, _sign(0, 0, "tenuto")), (2, _sign(0, 0))])
    assert _marks(chords) == [["tenuto", "accent"], ["staccato"], ["accent"], []]


def test_what_the_page_shows_none_of_stays_as_it_was_read():
    """The accents of an old print have another shape than is looked for."""
    chords = _chords(["accent"], ["accent"], [])
    write_articulations(chords, [])
    assert _marks(chords) == [["accent"], ["accent"], []]
    write_articulations(chords, [(2, _sign(0, 0))])
    assert _marks(chords) == [["accent"], ["accent"], ["accent"]]


def test_a_wedge_is_no_dot():
    chords = _chords(["staccato"], ["staccato"])
    write_articulations(chords, [(0, _sign(0, 0, "staccatissimo"))])
    assert _marks(chords) == [["staccatissimo"], ["staccato"]]


OTHERS = ("articulations", "ornaments", "tied")


def _written(tmp_path, ink, notes, **found):
    """What each note has once what a page shows is written: a note is its x and its own marks."""
    import cv2

    ink[200:281:SPACE, 20:580] = 1
    for x, _marks in notes:
        cv2.ellipse(ink, (x, 250), (12, 9), -20, 0, 360, 1, -1)
    picture, written = tmp_path / "page.png", tmp_path / "page.musicxml"
    cv2.imwrite(str(picture), 255 - 255 * ink)
    score = "".join(
        f"<note><!--imgpos: {x}, 250--><pitch><step>A</step><octave>4</octave></pitch>"
        f"<notations>{marks}</notations></note>"
        for x, marks in notes
    )
    written.write_text(
        f"<score-partwise><part id='P1'><measure>{score}</measure></part></score-partwise>",
        encoding="utf-8",
    )
    page = omr_worker.PageFound(
        beams=(SPACE, str(picture)), lines=[[STAFF]], space=float(SPACE), **found
    )
    omr_worker._write_found(page, written, io.StringIO())
    return [
        [mark.tag for mark in note.findall("notations//*") if mark.tag not in OTHERS]
        for note in ElementTree.parse(written).iter("note")
    ]


def test_the_reader_writes_the_signs_the_page_shows(tmp_path, ink):
    import cv2

    _accent(ink, 100, 180)
    _hat(ink, 200, 180)
    cv2.ellipse(ink, (300, 188), (24, 24), 0, 180, 360, 1, 4)  # a fermata
    cv2.circle(ink, (300, 182), 4, 1, -1)
    marks = "<articulations><tenuto/></articulations>"
    notes = [(100, marks), (200, ""), (300, ""), (400, "<fermata/>"), (500, "")]
    word = Line("to", 180, 160, 220, 195, 0.99)
    trill = Line("dr", 484, 140, 516, 175, 0.99)
    assert _written(tmp_path, ink, notes, signs=[word, trill]) == [
        ["tenuto", "accent"],
        [],  # what looks like a sign is a letter of a word
        ["fermata"],
        [],
        ["trill-mark"],
    ]


def test_a_dot_the_page_does_not_show_goes_where_it_shows_others(tmp_path, ink):
    import cv2

    dot = "<articulations><staccato/></articulations>"
    cv2.circle(ink, (100, 228), 4, 1, -1)
    assert _written(tmp_path, ink, [(100, dot), (200, dot), (300, "")]) == [["staccato"], [], []]


def test_a_rest_has_a_fermata_but_no_accent(tmp_path, ink):
    import cv2

    cv2.ellipse(ink, (300, 188), (24, 24), 0, 180, 360, 1, 4)
    cv2.circle(ink, (300, 182), 4, 1, -1)
    _accent(ink, 200, 180)
    rests = "".join(f"<note><!--imgpos: {x}, 240--><rest/></note>" for x in (200, 300))
    comments = ElementTree.XMLParser(target=ElementTree.TreeBuilder(insert_comments=True))
    score = ElementTree.fromstring(f"<score><measure>{rests}</measure></score>", comments)
    picture = tmp_path / "page.png"
    cv2.imwrite(str(picture), 255 - 255 * ink)
    omr_worker._write_articulations(score, str(picture), [STAFF], [], float(SPACE))
    marks = [[mark.tag for mark in note.findall("notations//*")] for note in score.iter("note")]
    assert marks == [[], ["fermata"]]


def test_every_mark_is_written_with_where_the_page_has_it(tmp_path, ink):
    import cv2

    _accent(ink, 104, 170)
    cv2.circle(ink, (200, 230), 4, 1, -1)
    cv2.ellipse(ink, (300, 158), (24, 24), 0, 180, 360, 1, 4)
    cv2.circle(ink, (300, 152), 4, 1, -1)
    trill, thumb = Line("tr", 384, 142, 416, 178, 0.99), Line("1", 495, 300, 505, 320, 0.99)
    notes = [(x, "") for x in (100, 200, 300, 400, 500)]
    written = _written(
        tmp_path, ink, notes, signs=[trill], fingerings=([thumb], [Staff(20, 200, 580, 280)])
    )
    assert written == [
        ["accent"],
        ["staccato"],
        ["fermata"],
        ["trill-mark"],
        ["technical", "fingering"],
    ]
    score = ElementTree.parse(tmp_path / "page.musicxml")
    marks = [
        mark
        for mark in score.iter()
        if mark.tag in ("accent", "staccato", "fermata", "trill-mark", "fingering")
    ]
    # in tenths of a space: beside its head, and over the staff's top line at 200
    aside = [float(mark.get("relative-x")) for mark in marks]
    assert aside == pytest.approx([2.0, 0.0, 0.0, 0.0, 0.0], abs=0.6)
    over = [float(mark.get("default-y")) for mark in marks]
    assert over == pytest.approx([15.0, -15.0, 27.0, 20.0, -55.0], abs=1.5)
