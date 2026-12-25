"""Whose staff is whose where the staves of the parts that rest are left out."""

import io
import xml.etree.ElementTree as ElementTree
from types import SimpleNamespace

import numpy
import pytest

from euterpes import omr_worker
from euterpes.core.importers.musicxml import read_musicxml_book
from euterpes.omr_joining import joined_pages
from euterpes.omr_parts import Look, slots_of, slots_of_lines, with_the_same_parts

G, TENOR, C, F = (Look(False, clef) for clef in ("G2", "G2_8vb", "C3", "F4"))
UNKNOWN = Look(False)
ORGAN = Look(True, "G2")
CLEFS = {"G": ("G", 2), "C": ("C", 3), "F": ("F", 4)}


@pytest.mark.parametrize(
    ("shown", "every", "slots"),
    [
        ([G, ORGAN], [G, G, G, ORGAN], (0, 3)),  # the upper one, where nothing tells
        ([C, F], [G, G, C, F], (2, 3)),
        ([TENOR, F, ORGAN], [G, G, TENOR, F, ORGAN], (2, 3, 4)),
        ([G, F], [G, G, C, F], (0, 3)),
        ([ORGAN], [G, F, ORGAN], (2,)),
        ([UNKNOWN, F], [G, G, C, F], (0, 3)),
        ([C, UNKNOWN], [G, G, C, F], (2, 3)),  # their order leaves one place
        ([G, C, F], [G, C, F], (0, 1, 2)),
        ([], [G, F], ()),
        ([ORGAN, G], [G, ORGAN], None),
        ([ORGAN, ORGAN], [G, ORGAN], None),
    ],
)
def test_the_staves_shown_are_told_by_their_order_brace_and_clef(shown, every, slots):
    assert slots_of(shown, every) == slots


def test_the_parts_of_a_page_are_those_of_its_fullest_line():
    assert slots_of_lines([[G, ORGAN], [G, G, G, ORGAN]]) == [(0, 3), (0, 1, 2, 3)]
    assert slots_of_lines([[G, ORGAN], [G, F]]) is None


def _page(*parts: str, bars: int = 2, first: int = 1) -> ElementTree.Element:
    """A page whose parts each play one note, of the clef they are given by; ``GF`` is a pair."""
    names = body = ""
    for at, clefs in enumerate(parts, 1):
        names += f'<score-part id="P{at}"><part-name>{clefs}</part-name></score-part>'
        said = "".join(
            f'<clef number="{staff}"><sign>{sign}</sign><line>{line}</line></clef>'
            for staff, (sign, line) in enumerate((CLEFS[clef] for clef in clefs), 1)
        )
        staves = f"<staves>{len(clefs)}</staves>" if len(clefs) > 1 else ""
        body += f'<part id="P{at}">'
        for bar in range(first, first + bars):
            begins = f"<attributes><divisions>2</divisions>{staves}{said}</attributes>"
            note = f"<pitch><step>{'CDEFGAB'[at]}</step><octave>4</octave></pitch>"
            body += (
                f'<measure number="{bar}">{begins if bar == first else ""}'
                f"<note>{note}<duration>8</duration><voice>1</voice><type>whole</type></note>"
                "</measure>"
            )
        body += "</part>"
    return ElementTree.fromstring(
        f"<score-partwise><part-list>{names}</part-list>{body}</score-partwise>"
    )


def _sung(*pages: ElementTree.Element) -> list[tuple[str, list[str | None]]]:
    """Each part of some pages joined: its name, and the note of each bar, None for a rest."""
    with_the_same_parts(pages)
    score = joined_pages(pages)
    names = [each.findtext("part-name", "") for each in score.iter("score-part")]
    listed = [each.get("id") for each in score.iter("score-part")]
    parts = score.findall("part")
    assert listed == [part.get("id") for part in parts]
    return [
        (name, [measure.findtext("note/pitch/step") for measure in part.findall("measure")])
        for name, part in zip(names, parts, strict=True)
    ]


def test_a_part_a_page_does_not_show_rests_there():
    assert _sung(_page("G", "G", "GF"), _page("G", "GF")) == [
        ("G", ["D", "D", "D", "D"]),
        ("G", ["E", "E", None, None]),
        ("GF", ["F", "F", "E", "E"]),
    ]


def test_a_part_that_comes_later_rests_until_then():
    assert _sung(_page("G", "GF"), _page("G", "F", "GF")) == [
        ("G", ["D", "D", "D", "D"]),
        ("F", [None, None, "E", "E"]),
        ("GF", ["E", "E", "F", "F"]),
    ]


def test_pages_that_each_lack_a_part_have_both():
    assert _sung(_page("G", "GF"), _page("GF", "F"), _page("G", "GF", "F")) == [
        ("G", ["D", "D", None, None, "D", "D"]),
        ("GF", ["E", "E", "D", "D", "E", "E"]),
        ("F", [None, None, "E", "E", "F", "F"]),
    ]


def test_as_many_parts_of_the_same_kinds_are_the_same_ones_in_other_clefs():
    assert _sung(_page("G", "F"), _page("G", "C")) == [("G", ["D"] * 4), ("F", ["E"] * 4)]


def test_a_clef_with_an_8_under_it_is_another_clef():
    whole, tenor = _page("G", "G", "GF"), _page("G", "GF")
    for page, part in ((whole, "P2"), (tenor, "P1")):
        clef = page.find(f"part[@id='{part}']/measure/attributes/clef")
        ElementTree.SubElement(clef, "clef-octave-change").text = "-1"
    assert _sung(whole, tenor) == [
        ("G", ["D", "D", None, None]),
        ("G", ["E", "E", "D", "D"]),
        ("GF", ["F", "F", "E", "E"]),
    ]


def test_pages_of_the_same_parts_stay_as_they_are():
    pages = [_page("G", "GF"), _page("G", "GF")]
    before = [ElementTree.tostring(page) for page in pages]
    assert not with_the_same_parts(pages)
    assert [ElementTree.tostring(page) for page in pages] == before


def test_a_part_that_rests_fills_its_bars_when_read():
    pages = [_page("G", "GF"), _page("G", "F", "GF")]
    with_the_same_parts(pages)
    (score,) = read_musicxml_book(ElementTree.tostring(joined_pages(pages)), fit_bars=True)
    assert len(score.staves) == 4
    onsets = [
        [event.onset for event in staff.voices[0].events if event.notes]
        for staff in score.staves[:2]
    ]
    assert onsets == [[0, 1, 2, 3], [2, 3]]


def _staff(top: int, lines: int = 5) -> SimpleNamespace:
    heights = [top + 10 * line for line in range(5)]
    heights += [top + 70 + 10 * line for line in range(lines - 5)]
    grid = [SimpleNamespace(x=x, y=heights) for x in range(60, 561, 10)]
    ends = {"min_x": 60, "max_x": 560, "min_y": top, "max_y": heights[-1]}
    return SimpleNamespace(grid=grid, is_grandstaff=lines > 5, **ends)


def test_homr_is_told_whose_the_staves_of_a_shorter_line_are():
    """It reads every staff of the page on its own where it cannot tell itself."""
    parsing = SimpleNamespace(_assign_parts=lambda _systems: None)
    page = numpy.full((900, 620), 255, "uint8")
    whole = [_staff(50), _staff(150), _staff(250, lines=10)]
    shorter = [_staff(450), _staff(550, lines=10)]
    systems = [SimpleNamespace(staffs=staves) for staves in (whole, shorter)]

    def told(systems: list, picture: object) -> object:
        debug = SimpleNamespace(original_image=picture)
        ((_parsing, _name, assigned),) = omr_worker._hiding_patches(parsing, debug, io.StringIO())
        return assigned(systems)

    assert told(systems, page) == [(0, 1, 2), (0, 2)]
    assert told([*systems, SimpleNamespace(staffs=whole[2:] * 2)], page) is None
    assert told(systems, None) is None  # no page: as homr has it
