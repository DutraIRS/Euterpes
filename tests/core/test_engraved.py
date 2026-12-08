"""Reading LilyPond's messages and click links, and spotting scores that run code."""

from euterpes.core.engraved import (
    Link,
    nearest_link,
    offset_at,
    parse_problems,
    runs_code,
    text_links,
)

SVG = """<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"
 viewBox="0 0 100 100">
 <g transform="translate(10, 20)">
  <a xlink:href="textedit:///tmp/x/score.ly:3:4:5"><path transform="translate(5 6)" d=""/></a>
  <a xlink:href="textedit:///tmp/x/other.ly:1:0:0"><path transform="translate(1 1)" d=""/></a>
  <g transform="scale(2)">
   <a href="textedit:///C:/Users/me%20x/score.ly:7:2:2"><g transform="translate(3, 4)"/></a>
  </g>
 </g>
</svg>"""


def test_problems_point_into_the_users_file_only():
    output = (
        "C:\\Temp\\x\\score.ly:2:5: error: syntax error\n  context\n"
        "other.ly:1:1: error: elsewhere\n"
        "score.ly:4:1: warning: odd bar\n"
        "score.ly:5:1: something without a kind\n"
    )
    found = parse_problems(output, "score.ly")
    assert [(p.line, p.column, p.kind, p.message) for p in found] == [
        (2, 5, "error", "syntax error"),
        (4, 1, "warning", "odd bar"),
        (5, 1, "error", "something without a kind"),
    ]


def test_scheme_and_includes_count_as_code():
    assert runs_code('\\include "x.ly"')
    assert runs_code("#(display 1)")
    assert runs_code("$(ly:foo)")
    assert not runs_code("\\relative c' { c4 } % #1 in the list")


def test_offsets_stay_within_their_line():
    text = "ab\ncdef\ng"
    assert offset_at(text, 1, 1) == 1
    assert offset_at(text, 2, 2) == 5
    assert offset_at(text, 2, 99) == 7
    assert offset_at(text, 9, 0) == len(text)


def test_links_are_read_with_their_places_and_other_files_left_out():
    links = text_links(SVG, "score.ly")
    assert links == (Link(15.0, 26.0, 3, 4), Link(16.0, 28.0, 7, 2))


def test_nearest_link_needs_a_click_near_it():
    links = text_links(SVG, "score.ly")
    assert nearest_link(links, 14.0, 25.0, 3.0) == links[0]
    assert nearest_link(links, 16.5, 28.5, 3.0) == links[1]
    assert nearest_link(links, 60.0, 60.0, 3.0) is None


def test_broken_or_hostile_pages_give_no_links():
    assert text_links("not xml", "score.ly") == ()
    assert text_links('<!DOCTYPE a [<!ENTITY b "c">]><a/>', "score.ly") == ()


def test_pages_with_entities_are_refused_as_the_importers_refuse_them():
    """A page is read by the importers' parser, so an entity hidden in UTF-16 is refused too."""
    link = '<a href="textedit:///x/score.ly:1:0:0"><g transform="translate(1 1)"/></a>'
    hostile = (
        '<?xml version="1.0"?><!DOCTYPE svg [<!ENTITY a "aaaaaaaaaa">'
        '<!ENTITY b "&a;&a;&a;&a;&a;&a;&a;&a;&a;&a;">]>'
        f'<svg xmlns="http://www.w3.org/2000/svg">{link}&b;</svg>'
    )
    assert text_links(hostile, "score.ly") == ()
    assert (
        text_links(hostile.replace("1.0", '1.0" encoding="utf-16').encode("utf-16"), "score.ly")
        == ()
    )
    assert text_links(f'<svg xmlns="http://www.w3.org/2000/svg">{link}</svg>', "score.ly") == (
        Link(1.0, 1.0, 1, 0),
    )
