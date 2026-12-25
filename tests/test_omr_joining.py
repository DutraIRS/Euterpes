"""The pages of a scanned score joined, each with what it begins with where that is a change."""

from xml.etree import ElementTree

import pytest

from euterpes import omr_worker
from euterpes.core.importers import read_musicxml_book
from euterpes.omr_joining import joined_pages

KEYS = {"C": 0, "G": 1}
CLEFS = {"treble": ("G", 2), "bass": ("F", 4)}


def _bar(number, unit=None, key=None, time=None, clefs=(), kind="quarter", units=1):
    """A bar of four equal notes, with what is printed or counted anew at its beginning."""
    own = f"<divisions>{unit}</divisions>" if unit else ""
    own += f"<key><fifths>{KEYS[key]}</fifths></key>" if key else ""
    if time:
        beats, of = time.split("/")
        own += f"<time><beats>{beats}</beats><beat-type>{of}</beat-type></time>"
    for staff, name in clefs:
        sign, line = CLEFS[name]
        own += f"<clef number='{staff}'><sign>{sign}</sign><line>{line}</line></clef>"
    note = (
        "<note><pitch><step>C</step><octave>4</octave></pitch>"
        f"<duration>{units}</duration><type>{kind}</type></note>"
    )
    return f"<measure number='{number}'><attributes>{own}</attributes>{note * 4}</measure>"


def _page(*bars, parts=1):
    inside = "".join(f"<part id='P{part + 1}'>{''.join(bars)}</part>" for part in range(parts))
    names = "".join(
        f"<score-part id='P{part + 1}'><part-name/></score-part>" for part in range(parts)
    )
    return ElementTree.fromstring(
        f"<score-partwise version='4.0'><part-list>{names}</part-list>{inside}</score-partwise>"
    )


def _said(score, part=0):
    """What each bar of the joined score says at its beginning, by name."""
    return [
        [
            (child.tag, child.get("number"), "".join(child.itertext()))
            for child in bar.iterfind("attributes/*")
        ]
        for bar in score.findall("part")[part].findall("measure")
    ]


def _first(**own):
    return _bar(1, **{"unit": 1, "key": "C", "time": "4/4", "clefs": [(1, "treble")], **own})


def test_a_page_counted_in_the_unit_of_the_first_after_one_in_another_keeps_its_lengths():
    pages = [_page(_first(unit=unit, units=unit)) for unit in (2, 4, 2)]
    joined = ElementTree.tostring(joined_pages(pages))
    (score,) = read_musicxml_book(joined, fit_bars=True)
    lengths = {event.duration.length for staff in score.staves for event in staff.voices[0].events}
    assert len(score.bars) == 3
    assert len(lengths) == 1


def _unprinted(page):
    """A page that prints no metre, with the one homr worked out from its bars."""
    for time in page.iter("time"):
        time.set("print-object", "no")
    return page


def test_what_goes_on_from_the_page_before_is_not_said_again():
    later = [_unprinted(_page(_first())) for _again in range(2)]
    assert _said(joined_pages([_page(_first()), *later]))[1:] == [[], []]


def test_a_metre_printed_again_is_said_again():
    """As where a new piece begins in the metre of the one before."""
    joined = joined_pages([_page(_first()), _page(_first())])
    assert _said(joined)[1:] == [[("time", None, "44")]]
    (score,) = read_musicxml_book(ElementTree.tostring(joined), fit_bars=True)
    assert [change.position for change in score.times] == [0, 1]


def test_a_key_that_comes_back_a_page_after_another_is_kept():
    joined = joined_pages([_unprinted(_page(_first(key=key))) for key in ("C", "G", "C")])
    assert _said(joined)[1:] == [[("key", None, "1")], [("key", None, "0")]]


def test_a_page_that_prints_no_metre_goes_on_in_the_one_before():
    later = [_unprinted(_page(_first(time=time))) for time in ("3/4", "4/4")]
    joined = joined_pages([_page(_first(time="6/8")), *later, _page(_first(time="6/8"))])
    assert _said(joined)[1:] == [[], [], [("time", None, "68")]]


def test_a_metre_not_printed_on_the_first_page_is_all_there_is():
    joined = joined_pages([_unprinted(_page(_first())), _page(_first(time="3/4"))])
    assert [name for name, _, _ in _said(joined)[0]] == ["divisions", "key", "time", "clef"]
    assert _said(joined)[1] == [("time", None, "34")]


def test_a_change_within_a_page_goes_on_over_the_turn():
    first = _page(_first(), _bar(2, key="G", time="3/4"))
    same = _unprinted(_page(_first(key="G", time="3/4")))
    back = _page(_first())
    assert _said(joined_pages([first, same, back]))[2:] == [
        [],
        [("key", None, "0"), ("time", None, "44")],
    ]


def test_each_staff_has_a_clef_of_its_own_to_go_on_with():
    first = _page(
        _first(clefs=[(1, "treble"), (2, "bass")]),
        _bar(2, clefs=[(1, "bass")]),
        _bar(3, clefs=[(2, "treble")]),
    )
    later = _unprinted(_page(_first(clefs=[(1, "treble"), (2, "treble")])))
    assert _said(joined_pages([first, later]))[3] == [("clef", "1", "G2")]


def test_a_clef_that_changes_within_the_first_bar_and_back_again_changes_twice():
    later = _unprinted(_page(_first()))
    bar = later.find("part/measure")
    for sign, line in (CLEFS["bass"], CLEFS["treble"]):
        again = ElementTree.SubElement(bar, "attributes")
        again.append(
            ElementTree.fromstring(
                f"<clef number='1'><sign>{sign}</sign><line>{line}</line></clef>"
            )
        )
    joined = joined_pages([_page(_first()), later])
    assert _said(joined)[1] == [("clef", "1", "F4"), ("clef", "1", "G2")]


def test_the_bars_are_numbered_on_and_each_part_goes_on_with_its_own():
    pages = [_page(_first(), _bar(2), parts=2), _page(_first(key="G"), _bar(2), parts=2)]
    joined = joined_pages(pages)
    for part in joined.findall("part"):
        assert [bar.get("number") for bar in part.findall("measure")] == ["1", "2", "3", "4"]
    assert _said(joined, 0) == _said(joined, 1)


def test_a_part_short_of_a_bar_is_with_the_others_again_on_the_next_page():
    short = _page(_first(), _bar(2), _bar(3), parts=2)
    part = short.findall("part")[0]
    part.remove(part.findall("measure")[2])
    joined = joined_pages([short, _page(_first(), _bar(2), parts=2), _page(_first(), parts=2)])
    numbers = [
        [bar.get("number") for bar in part.findall("measure")] for part in joined.findall("part")
    ]
    assert numbers == [["1", "2", "4", "5", "6"], ["1", "2", "3", "4", "5", "6"]]
    (score,) = read_musicxml_book(ElementTree.tostring(joined), fit_bars=True)
    sounding = [
        {int(event.onset) for event in staff.voices[0].events if event.notes}
        for staff in score.staves
    ]
    assert sounding == [{0, 1, 3, 4, 5}, {0, 1, 2, 3, 4, 5}]  # each bar is a semibreve long


@pytest.mark.parametrize("missing", ["key", "time", "clefs"])
def test_a_page_of_which_something_was_not_read_is_joined_all_the_same(missing):
    empty = [] if missing == "clefs" else None
    whole = _page(_first())
    later = whole if missing == "time" else _unprinted(whole)
    joined = joined_pages([_page(_first(**{missing: empty})), later])
    said = [name for name, _staff, _text in _said(joined)[1]]
    assert said == ["clef" if missing == "clefs" else missing]


def test_a_page_without_bars_or_parts_adds_nothing():
    joined = joined_pages([_page(_first()), _page(), ElementTree.Element("score-partwise")])
    assert len(joined.findall("part/measure")) == 1


def _short_of_a_bar(bars: int = 4, line: int = 2) -> ElementTree.Element:
    """A page of two parts and two lines of music; the first part lacks its second bar."""
    page = _page(_first(), *(_bar(at) for at in range(2, bars + 1)), parts=2)
    for part in page.findall("part"):
        measures = part.findall("measure")
        measures[line].insert(0, ElementTree.Element("print", {"new-system": "yes"}))
    part.remove(measures[1])
    return page


def _numbers(score: ElementTree.Element) -> list[list[str | None]]:
    return [[bar.get("number") for bar in part.iter("measure")] for part in score.iter("part")]


def test_a_part_short_of_a_bar_is_with_the_others_again_on_the_next_line():
    joined = joined_pages([_short_of_a_bar(), _page(_first(), parts=2)])
    assert _numbers(joined) == [["1", "2", "3", "4", "5"], ["1", "3", "4", "5"]]


def test_the_lines_of_a_score_of_one_page_begin_together_too(tmp_path):
    page, output = tmp_path / "page.xml", tmp_path / "score.xml"
    ElementTree.ElementTree(_short_of_a_bar()).write(page)
    omr_worker._join([str(page)], output)
    assert _numbers(ElementTree.parse(output).getroot()) == [["1", "2", "3", "4"], ["1", "3", "4"]]
