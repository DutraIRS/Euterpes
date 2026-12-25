r"""Held chords: diamond heads (``\harmonic``, ``NoteHead.style``), whole grace notes with no
stem, and a chord's fingerings set to its left (``fingeringOrientations``)."""

from euterpes.core.engraving import Glyph, LayoutOptions, Line, layout_score
from euterpes.core.lilypond import parse

HELD = r"""{
  \set fingeringOrientations = #'(left)
  \grace <d''\harmonic-2 f''\harmonic-4 a''\harmonic-5>1
  c''4^1 e'' c'' e''
}"""


def _items(text: str):
    (system,) = layout_score(parse(text).score, LayoutOptions(width=120.0, title=False)).systems
    return system.items


def test_a_held_grace_chord_has_diamond_heads_no_stem_and_its_fingers_to_the_left():
    score = parse(HELD).score
    grace = next(event for event in score.events() if event.grace)
    assert [(n.harmonic, n.finger, n.finger_left) for n in grace.notes] == [
        (True, 2, True),
        (True, 4, True),
        (True, 5, True),
    ]
    after = next(event for event in score.events() if not event.grace)
    assert not after.notes[0].finger_left  # ^1 after a note: not a chord's fingering
    items = _items(HELD)
    heads = [
        g for g in items if isinstance(g, Glyph) and g.event_id == grace.id and "Diamond" in g.name
    ]
    assert len(heads) == 3
    fingers = [g for g in items if isinstance(g, Glyph) and g.name.startswith("fingering")]
    left = [g for g in fingers if g.event_id == grace.id]
    assert len(left) == 3 and all(g.x < min(h.x for h in heads) for g in left)
    stems = [i for i in items if isinstance(i, Line) and i.event_id == grace.id]
    assert not stems  # a whole note: heads alone


def test_a_grace_chord_s_fingerings_stand_above_it_small_the_lowest_note_s_lowest():
    text = r"{ \grace <d''^2 f''^4 a''^5>1 c''4 e'' c'' e'' }"  # written over: all over it
    grace = next(event for event in parse(text).score.events() if event.grace)
    fingers = [
        g
        for g in _items(text)
        if isinstance(g, Glyph) and g.event_id == grace.id and g.name.startswith("fingering")
    ]
    heads = [g for g in _items(text) if isinstance(g, Glyph) and g.name == "noteheadWhole"]
    assert [g.name for g in sorted(fingers, key=lambda g: -g.y)] == [
        "fingering2",
        "fingering4",
        "fingering5",
    ]
    assert all(g.scale < 1.0 and g.y < min(h.y for h in heads) for g in fingers)


def test_fingerings_go_left_once_or_until_set_otherwise_unless_written_up_or_down():
    r"""As LilyPond 2.26: ``\once`` holds for the next chord; ``^1`` keeps its side."""
    text = r"""{ \once \set fingeringOrientations = #'(left) <a'-1 e''-5>4 <a'-1 e''-5>4
  \set fingeringOrientations = #'(left) <a'^1 e''^5>4 <a'-1 e''-5>4 }"""
    events = [event for event in parse(text).score.events() if event.notes]
    assert [[n.finger_left for n in e.notes] for e in events] == [
        [True, True],
        [False, False],
        [False, False],
        [True, True],
    ]


def test_fingerings_go_right_until_set_otherwise_and_a_lone_note_keeps_no_side():
    r"""As LilyPond 2.26: ``#'(right)`` holds until set otherwise; a mix with ``up`` or ``down``
    sets no side; and a single note's finger takes no side from the orientations at all."""
    text = r"""{ \set fingeringOrientations = #'(right) <a'-1 e''-5>4 <a'-1 e''-5>4
      \set fingeringOrientations = #'(up left) <a'-1 e''-5>4
      \set fingeringOrientations = #'(left) cis''4-1 }"""
    events = [event for event in parse(text).score.events() if event.notes]
    assert [[n.finger_right for n in e.notes] for e in events] == [
        [True, True],
        [True, True],
        [False, False],
        [False],
    ]
    assert [[n.finger_left for n in e.notes] for e in events] == [
        [False, False],
        [False, False],
        [False, False],
        [False],
    ]


def test_a_chord_s_fingerings_split_over_and_under_it_as_lilypond_sets_them():
    r"""``'(up down)``, LilyPond's default: lower half under, the rest over; in voices, no split."""
    text = r"""{ <a'-1 e''-5>4 <c'-1 e'-2 g'-3>4 <c'-1 e'-2 g'-3 c''-5>4 <c'-1 e'>4 |
  <a' e''>-1-5 << { \voiceOne <a'-1 e''-5>2 } \\ { \voiceTwo <c'-1 e'-3>2 } >> }"""
    events = [event for event in parse(text).score.events() if event.notes]
    below = [[n.finger_below for n in e.notes if n.finger is not None] for e in events]
    assert below == [
        [True, False],
        [True, False, False],
        [True, True, False, False],
        [False],
        [False, False],  # written after the chord: both over it
        [False, False],  # \voiceOne: over
        [True, True],  # \voiceTwo: under
    ]
    grace = r"{ \grace <d''-2 f''-4 a''-5>1 c''1 }"  # a grace chord's too, as LilyPond 2.26
    (held,) = [event for event in parse(grace).score.events() if event.grace]
    assert [n.finger_below for n in held.notes] == [True, False, False]


def test_a_note_head_style_sets_diamonds_once_or_until_reverted():
    text = r"""{ \once \override NoteHead.style = #'harmonic c''4 d''
  \override NoteHead.style = #'harmonic e'' f'' \revert NoteHead.style g''1 }"""
    events = [event for event in parse(text).score.events() if event.notes]
    assert [event.notes[0].harmonic for event in events] == [True, False, True, True, False]
    names = {g.name for g in _items(text) if isinstance(g, Glyph)}
    assert "noteheadDiamondHalf" in names and "noteheadWhole" in names
