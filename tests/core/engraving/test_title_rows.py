"""Who made the music, in rows under the titles; the room under a running head; plain rests."""

from euterpes.core.engraving import Anchor, Glyph, LayoutOptions, Text, layout_score
from euterpes.core.lilypond import parse

NAMES = r"""\header {
  title = "Song" subtitle = "Old" subsubtitle = "Older"
  poet = "Poet" instrument = "Violin" composer = "Composer"
  meter = "8.7." arranger = "Arranger"
  piece = "Allegro" opus = "Op. 4"
}
{ c'1 }"""


def _header(text, width=120, **options):
    laid = layout_score(parse(text).score, LayoutOptions(width=width, **options))
    return {item.text: item for item in laid.header if isinstance(item, Text)}


def test_the_names_stand_in_the_rows_lilypond_sets_them_in():
    texts = _header(NAMES)
    rows = [("Song",), ("Old",), ("Older",), ("Poet", "Violin", "Composer"), ("8.7.", "Arranger")]
    rows.append(("Allegro", "Op. 4"))
    heights = []
    for row in rows:
        (height,) = {texts[name].y for name in row}
        heights.append(height)
    assert heights == sorted(set(heights))
    left, middle, right = (texts[name] for name in ("Poet", "Violin", "Composer"))
    assert (left.anchor, middle.anchor, right.anchor) == (Anchor.LEFT, Anchor.CENTRE, Anchor.RIGHT)
    assert left.x == texts["8.7."].x == texts["Allegro"].x and middle.x == texts["Song"].x


def test_names_that_do_not_fit_in_a_row_stand_one_under_another():
    texts = _header(NAMES.replace('"Poet"', '"Johann Wolfgang von Goethe"'), width=22)
    names = [texts[name].y for name in ("Johann Wolfgang von Goethe", "Violin", "Composer")]
    assert names == sorted(set(names))


def test_the_titles_leave_room_under_a_line_the_first_page_prints_over_them():
    head = r"\paper { oddHeaderMarkup = \markup \fill-line { %s } } "
    plain = _header(NAMES)["Song"].y
    assert _header(head % '"" "Somebody"' + NAMES)["Song"].y > plain
    number = r"\fromproperty #'page:page-number-string"
    assert _header(head % f'"" {number}' + NAMES)["Song"].y == plain


def test_a_rest_for_a_whole_bar_has_no_dot_whatever_the_metre():
    def dots(rest):
        laid = layout_score(parse(f"{{ \\time 3/2 {rest} }}").score, LayoutOptions(width=60))
        items = [item for system in laid.systems for item in system.items]
        return sum(isinstance(item, Glyph) and item.name == "augmentationDot" for item in items)

    assert (dots("R1."), dots("r1.")) == (0, 1)
