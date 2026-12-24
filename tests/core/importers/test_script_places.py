"""Articulations, ornaments and fingerings set where a page has them."""

from fractions import Fraction
from xml.etree import ElementTree

import pytest

from euterpes.core.engraving import Glyph, LayoutOptions, layout_score, metrics
from euterpes.core.importers import partwise, read_musicxml
from euterpes.core.importers.writing import write_score
from euterpes.core.lilypond import parse

PAGE = """<score-partwise>
<defaults><scaling><millimeters>7</millimeters><tenths>40</tenths></scaling>
<page-layout><page-height>1697</page-height><page-width>1200</page-width><page-margins>
<left-margin>60</left-margin><right-margin>60</right-margin><top-margin>60</top-margin>
<bottom-margin>60</bottom-margin></page-margins></page-layout></defaults>
<part-list><score-part id="P1"><part-name/></score-part></part-list><part id="P1">
<measure number="1" width="1000"><print new-page="yes"><system-layout><system-margins>
<left-margin>0</left-margin><right-margin>0</right-margin></system-margins>
<top-system-distance>200</top-system-distance></system-layout></print>
<attributes><divisions>1</divisions><time><beats>4</beats><beat-type>4</beat-type></time>
<clef><sign>G</sign><line>2</line></clef></attributes>{notes}</measure></part></score-partwise>"""
NOTE = """<note default-x="{x}">{chord}<pitch><step>{step}</step><octave>5</octave></pitch>
<duration>2</duration><type>half</type><stem>down</stem><notations>{marks}</notations></note>"""


def _note(marks, x=200, step="C", chord=""):
    return NOTE.format(x=x, step=step, marks=marks, chord=chord)


def _read(*notes):
    return read_musicxml(PAGE.format(notes="".join(notes)).encode())


def _accent(where=""):
    return f"<articulations><accent placement='above' {where}/></articulations>"


def _finger(digit, where=""):
    return f"<technical><fingering {where}>{digit}</fingering></technical>"


def _set(score, name):
    """How far the middle of a sign is right of its head's and over the middle of the staff."""
    line = layout_score(parse(write_score(score)).score, LayoutOptions(width=108.0)).systems[0]
    glyphs = [item for item in line.items if isinstance(item, Glyph)]
    sign = next(item for item in glyphs if item.name == name)
    heads = [g for g in glyphs if g.name == "noteheadHalf" and g.event_id == sign.event_id]
    (x, y), (head, _y) = _middle(sign), _middle(heads[0])
    return x - head, line.staff_tops[0] + 2.0 - y


def _middle(glyph):
    box = metrics.box(glyph.name)
    return glyph.x + (box.left + box.right) / 2, glyph.y + (box.top + box.bottom) / 2


@pytest.mark.parametrize("where", [(0.0, 6.0), (0.0, -5.5), (1.5, 4.0), (-1.0, 3.5)])
def test_an_accent_stands_where_the_page_has_it(where):
    right, up = where
    at = f'relative-x="{10 * right}" default-y="{10 * (up - 2)}"'
    score = _read(_note(_accent(at)), _note("", 600))
    assert "extra-offset" in write_score(score)
    assert _set(score, "articAccentAbove") == pytest.approx(where, abs=0.06)


def test_a_mark_that_stands_there_by_itself_is_not_moved():
    (_right, up) = _set(_read(_note(_accent()), _note("", 600)), "articAccentAbove")
    for off in (-0.3, 0.0, 0.3):
        at = f'relative-x="{10 * off}" default-y="{10 * (up + off - 2)}"'
        score = _read(_note(_accent(at)), _note("", 600))
        assert "extra-offset" not in write_score(score)


def test_a_place_that_is_told_by_half_is_left_to_the_engraver():
    for at in ('relative-x="30"', 'default-y="60"', ""):
        assert "extra-offset" not in write_score(_read(_note(_accent(at)), _note("", 600)))


def test_each_finger_of_a_chord_stands_where_the_page_has_it():
    low = _note(_finger(1, 'relative-x="0" default-y="60"'))
    high = _note(_finger(3, 'relative-x="0" default-y="80"'), step="E", chord="<chord/>")
    score = _read(low, high, _note("", 600))
    assert _set(score, "fingering1")[1] == pytest.approx(8.0, abs=0.06)
    assert _set(score, "fingering3")[1] == pytest.approx(10.0, abs=0.06)


def test_two_fingers_alike_at_one_note_are_not_moved():
    """Their file could not tell which of them it moves."""
    low = _note(_finger(1, 'relative-x="0" default-y="60"'))
    high = _note(_finger(1, 'relative-x="0" default-y="80"'), step="E", chord="<chord/>")
    assert "extra-offset" not in write_score(_read(low, high, _note("", 600)))


@pytest.mark.parametrize(("stem", "sign"), [("up", "Above"), ("down", "Above")])
def test_a_mark_at_a_second_is_told_from_the_head_it_is_nearer_to(stem, sign):
    """Its two heads stand side by side, one on either side of the stem."""
    low = _note(_accent()).replace("<stem>down", f"<stem>{stem}")
    high = _note("", step="D", chord="<chord/>").replace("<stem>down", f"<stem>{stem}")
    plain = _read(low, high, _note("", 600))
    line = layout_score(parse(write_score(plain)).score, LayoutOptions(width=108.0)).systems[0]
    glyphs = [item for item in line.items if isinstance(item, Glyph)]
    x, y = _middle(next(g for g in glyphs if g.name == f"articAccent{sign}"))
    heads = [_middle(g)[0] for g in glyphs if g.name == "noteheadHalf"][:2]
    aside = min((x - head for head in heads), key=abs)
    at = f'relative-x="{10 * aside}" default-y="{10 * (line.staff_tops[0] - y)}"'
    there = _note(_accent(at)).replace("<stem>down", f"<stem>{stem}")
    assert "extra-offset" not in write_score(_read(there, high, _note("", 600)))


def test_notes_alike_in_two_voices_have_the_mark_nearest_to_where_each_is_printed():
    two = _accent() + "<fermata/>"
    lower = _note(two.replace("above", "below").replace("<fermata/>", "<fermata type='inverted'/>"))
    back = "<backup><duration>2</duration></backup>"
    lower = lower.replace("<type>", "<voice>2</voice><type>")
    plain = _read(_note(two), back, lower, _note("", 600))
    line = layout_score(parse(write_score(plain)).score, LayoutOptions(width=108.0)).systems[0]
    places = {
        g.name: 10 * (line.staff_tops[0] - _middle(g)[1])
        for g in line.items
        if isinstance(g, Glyph) and g.name.startswith("artic")
    }
    over, under = max(places.values()), min(places.values())
    assert over > under + 20
    printed = [f'relative-x="0" default-y="{y}"' for y in (over, under)]
    upper = _note(two.replace("above' ", f"above' {printed[0]}"))
    lower = lower.replace("below' ", f"below' {printed[1]}")
    assert "extra-offset" not in write_score(_read(upper, back, lower, _note("", 600)))


def test_the_same_mark_at_two_notes_is_moved_at_the_one_that_has_it_elsewhere():
    far = _accent('relative-x="0" default-y="60"')
    score = _read(_note(_accent()), _note(far, 600))
    assert write_score(score).count("extra-offset") == 1
    assert score.staves[0].voices[0].events[1].offsets


def test_a_page_reader_says_where_it_saw_the_marks():
    """The fingers of a chord are seen from the top: the higher the note, the higher its own."""
    (staff,) = parse("{ <c'' e'' g''>4 }").score.staves
    note = partwise.Sounding(
        length=Fraction(1, 4),
        pitches=tuple(note.pitch for note in staff.voices[0].events[0].notes),
        marks=("accent", "trill"),
        marks_below=("accent",),
        mark_spots=(("accent", 0.5, 5.0), ("1", 0.0, -4.0), ("3", 0.0, -3.0), ("1", 0.1, -2.0)),
        fingers=((1, False), (3, False), (1, False)),
    )
    part = partwise.Part(bars=[partwise.Bar({"1": [note]})])
    root = ElementTree.fromstring(partwise.to_musicxml([part], {}))
    (accent,), (trill,) = root.findall(".//accent"), root.findall(".//trill-mark")
    assert (accent.get("relative-x"), accent.get("default-y")) == ("5.0", "-50.0")
    assert "default-y" not in trill.attrib
    heights = [each.get("default-y") for each in root.findall(".//fingering")]
    assert heights == ["20.0", "30.0", "40.0"], "from the lowest note up"


DYNAMIC = """<direction placement="below"><direction-type>
<dynamics halign="center" relative-x="0" default-y="{y}"><f/></dynamics></direction-type>
</direction>"""
LOW = """<articulations><accent placement='below'/></articulations>"""


def _line_of_the_f(score):
    """How high over the middle of the staff the letters of the f stand."""
    line = layout_score(parse(write_score(score)).score, LayoutOptions(width=108.0)).systems[0]
    sign = next(i for i in line.items if isinstance(i, Glyph) and i.name == "dynamicForte")
    return line.staff_tops[0] + 2.0 - sign.y


@pytest.mark.parametrize("y", [-55, -65])
def test_a_dynamic_printed_nearer_than_the_ink_lets_it_is_moved_there(y):
    low = _note(LOW, step="C").replace("<octave>5<", "<octave>4<")
    score = _read(DYNAMIC.format(y=y), low, _note("", 600))
    assert r"\tweak extra-offset #'(0 . " in write_score(score)
    assert _line_of_the_f(score) == pytest.approx(y / 10 + 2.0, abs=0.06)


def test_a_dynamic_with_room_where_it_is_printed_has_the_height_of_its_line_said_alone():
    score = _read(DYNAMIC.format(y=-75), _note(""), _note("", 600))
    text = write_score(score)
    assert "DynamicLineSpanner.Y-offset" in text and "extra-offset" not in text
    assert _line_of_the_f(score) == pytest.approx(-5.5, abs=0.06)
