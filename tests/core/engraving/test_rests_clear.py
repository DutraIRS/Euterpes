"""A rest of one voice keeps clear of the notes another voice sounds on its staff."""

from euterpes.core.engraving import Glyph, layout_score, metrics
from euterpes.core.engraving.options import LayoutOptions
from euterpes.core.lilypond import parse
from euterpes.paths import resource_path


def _box(item):
    b = metrics.box(item.name)
    return item.x + b.left, item.y + b.top, item.x + b.right, item.y + b.bottom


def _overlap(a, b):
    return a[0] < b[2] - 0.05 and b[0] < a[2] - 0.05 and a[1] < b[3] - 0.05 and b[1] < a[3] - 0.05


def _rests_on_heads(text):
    laid = layout_score(parse(text).score, LayoutOptions(width=90))
    found = 0
    for system in laid.systems:
        glyphs = [i for i in system.items if isinstance(i, Glyph)]
        heads = [_box(g) for g in glyphs if g.name.startswith("notehead")]
        rests = [_box(g) for g in glyphs if g.name.startswith("rest")]
        found += sum(1 for rest in rests if any(_overlap(rest, head) for head in heads))
    return found


def test_two_voices_rest_clear_of_each_other():
    text = (
        "\\new Staff << { \\voiceOne r8 a''8 b''4 c'''2 } \\\\ { \\voiceTwo <c'' e''>4 r4 d''2 } >>"
    )
    assert _rests_on_heads(text) == 0


def test_clair_de_lune_has_no_rest_on_a_note():
    path = next(resource_path("library_seed").rglob("*clair*.ly"))
    assert _rests_on_heads(path.read_text(encoding="utf-8")) == 0
