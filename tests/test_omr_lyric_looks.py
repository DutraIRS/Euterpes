"""How a scanned page's lyrics are printed: measured from their ink, and written on its notes."""

from xml.etree import ElementTree

import pytest

numpy = pytest.importorskip("numpy")
pytest.importorskip("cv2")

from euterpes.omr_geometry import PageLayout, write_layout  # noqa: E402
from euterpes.omr_lyric_looks import write_lyric_looks  # noqa: E402
from euterpes.omr_lyrics import Syllable, Verse  # noqa: E402
from euterpes.omr_words import Line, Staff  # noqa: E402

SPACE = 20.0
LEFT, RIGHT = 100, 1500
STAFF_TOPS = 200, 600


def _words(page, base, size=60.0, stroke=0.1, lean=0.0):
    """Eight stems as high as capitals, standing on a line of the page."""
    high, wide = round(0.74 * size), round(stroke * size)
    for letter in range(8):
        for up in range(high):
            at = round(300 + 0.6 * size * letter + up * numpy.tan(numpy.radians(lean)))
            page[base - up, at : at + wide] = 0
    return Line("HILDHILD", 296, base - 0.8 * size, 300 + 5 * size, base + 0.1 * size)


def _score(measures=2, verses=(1,)):
    lyrics = "".join(f"<lyric number='{verse}'><text>a</text></lyric>" for verse in verses)
    note = (
        "<note><pitch><step>C</step><octave>5</octave></pitch><duration>4</duration>"
        f"<type>whole</type>{lyrics}</note>"
    )
    bars = "".join(
        f"<measure number='{at + 1}'>"
        + (
            "<print new-system='yes'/>"
            if at
            else "<attributes><divisions>1</divisions></attributes>"
        )
        + f"{note}</measure>"
        for at in range(measures)
    )
    return ElementTree.fromstring(
        "<score-partwise><part-list><score-part id='P1'><part-name/></score-part></part-list>"
        f"<part id='P1'>{bars}</part></score-partwise>"
    )


def _layout(dpi=300.0, size=1):
    lines = [
        [Staff(LEFT, top + 150 * at, RIGHT, top + 150 * at + 4 * SPACE) for at in range(size)]
        for top in STAFF_TOPS
    ]
    return PageLayout(1600, 1200, dpi, SPACE, lines, [[RIGHT], [RIGHT]])


def _verse(line, note, number=1, size=1, staff=0):
    return Verse((line,), size, staff, number, ((note, Syllable("a", 300, 320)),))


def _written(verses, page, layout, numbers=(1,)):
    score = _score(verses=numbers)
    notes = list(score.iter("note"))
    write_layout(score, layout, [[(0, (400.0, 900.0)), (1, (400.0, 900.0))]], first_page=True)
    write_lyric_looks(score, verses(page), notes, page, layout)
    return score


@pytest.fixture
def page():
    return numpy.full((1200, 1600), 255, numpy.uint8)


def test_each_verse_is_as_far_under_its_own_staff_as_its_letters_stand(page):
    def verses(page):
        return [
            _verse(_words(page, 350), 0),
            _verse(_words(page, 410), 0, number=2),
            _verse(_words(page, 770), 1),
        ]

    score = _written(verses, page, _layout(), numbers=(1, 2))
    heights = [float(lyric.get("default-y", "0")) for lyric in score.iter("lyric")]
    assert heights == pytest.approx([-75, -105, -85, 0], abs=1)  # tenths of a staff space


@pytest.mark.parametrize(
    ("drawn", "said"),
    [
        ({}, {}),
        ({"stroke": 0.2}, {"font-weight": "bold"}),
        ({"lean": 14}, {"font-style": "italic"}),
    ],
)
def test_the_letters_are_said_once_for_the_score(page, drawn, said):
    score = _written(
        lambda page: [_verse(_words(page, 350, **drawn), 0), _verse(_words(page, 770, **drawn), 1)],
        page,
        _layout(),
    )
    (font,) = score.findall("defaults/lyric-font")
    size = float(font.attrib.pop("font-size"))
    assert size == pytest.approx(60 * 72 / 300, rel=0.06)
    assert font.attrib == said


def test_a_verse_under_the_lower_staff_is_measured_from_it(page):
    score = _written(
        lambda page: [_verse(_words(page, 500), 0, size=2, staff=1)], page, _layout(size=2)
    )
    assert float(score.find(".//lyric").get("default-y")) == pytest.approx(-75, abs=1)


def test_a_page_of_unknown_resolution_says_only_the_heights(page):
    score = _written(lambda page: [_verse(_words(page, 350), 0)], page, _layout(dpi=None))
    assert score.find("defaults/lyric-font") is None
    assert score.find(".//lyric").get("default-y") is not None


def test_words_without_ink_say_nothing(page):
    score = _written(lambda _page: [_verse(Line("a", 300, 300, 400, 350), 0)], page, _layout())
    assert score.find("defaults/lyric-font") is None
    assert score.find(".//lyric").get("default-y") is None
