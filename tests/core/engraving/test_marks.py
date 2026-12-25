"""Slurs, articulations, fermatas, trills and dynamics are drawn on the staff."""

import itertools

import pytest

from euterpes.core.engraving import Curve, Glyph, LayoutOptions, Line, layout_score
from euterpes.core.engraving.arcs import along
from euterpes.core.engraving.notation import y_of
from euterpes.core.engraving.primitives import Text
from euterpes.core.lilypond import parse


def _items(text, width=120.0):
    layout = layout_score(parse(text).score, LayoutOptions(width=width, title=False))
    return [item for system in layout.systems for item in system.items]


def _glyphs(items):
    return [item.name for item in items if isinstance(item, Glyph)]


def test_a_slur_is_one_curve_from_its_first_note_to_its_last():
    plain = _items(r"{ c'4 d' e' f' }")
    slurred = _items(r"{ c'4( d' e' f') }")
    assert (
        sum(isinstance(i, Curve) for i in slurred) == sum(isinstance(i, Curve) for i in plain) + 1
    )


def test_a_slur_sits_on_the_head_side_opposite_the_stems():
    (arc,) = [i for i in _items(r"{ c'4( d' e' f') }") if isinstance(i, Curve)]
    heads = [
        i for i in _items(r"{ c'4 d' e' f' }") if isinstance(i, Glyph) and "notehead" in i.name
    ]
    assert arc.control1[1] > max(head.y for head in heads)  # stems up: the slur is below


def test_a_slur_keeps_its_endpoints_when_the_voice_changes_staff():
    text = r"""
    \new PianoStaff <<
      \new Staff = "upper" {
        \change Staff = "lower" c'4(
        \change Staff = "upper" d'2.)
      }
      \new Staff = "lower" { s1 }
    >>
    """
    assert len([item for item in _items(text) if isinstance(item, Curve)]) == 1


def test_nested_slurs_make_two_curves_and_a_slur_over_a_line_break_two_halves():
    nested = _items(r"{ c'4\( d'( e' f') g'\) }")
    assert sum(isinstance(i, Curve) for i in nested) == 2
    ignored = _items(r"{ c'4( d'( e' f') g') }")  # LilyPond: "already have slur"
    assert sum(isinstance(i, Curve) for i in ignored) == 1
    long = r"{ " + " ".join("c'4" if i else "c'4(" for i in range(40)) + r" c'4) }"
    assert sum(isinstance(i, Curve) for i in _items(long, width=40)) >= 2


def test_articulations_fermata_trill_and_dynamics_are_drawn():
    names = _glyphs(_items(r"{ c'4-. d'->\f e'--\fermata f'\trill g'\pp }"))
    for wanted in (
        "articStaccatoBelow",
        "articAccentBelow",
        "articTenutoBelow",
        "fermataAbove",
        "ornamentTrill",
        "dynamicForte",
        "dynamicPP",
    ):
        assert wanted in names


def test_a_dynamic_written_as_markup_uses_dynamic_glyphs_not_letters():
    score = parse(r"{ c'1_\markup { \dynamic sfff } }").score
    event = next(score.events())
    assert event.dynamic == "sfff"
    assert event.texts == ()
    names = _glyphs(_items(r"{ c'1_\markup { \dynamic sfff } }"))
    assert "dynamicSforzando1" in names
    assert "dynamicFF" in names


def test_unison_heads_shared_by_two_voices_are_not_drawn_twice():
    items = _items(r"<< { c'8 } \\ { c'8 } >>")
    heads = [item for item in items if isinstance(item, Glyph) and "notehead" in item.name]
    assert len(heads) == 1


def test_a_standalone_fermata_rehearsal_mark_is_applied_at_the_end_of_its_staff():
    score = parse(r'{ c\'1 \mark \markup { \musicglyph "scripts.ufermata" } }').score
    event = next(score.events())
    assert "fermata" in event.articulations
    assert "fermataAbove" in _glyphs(
        _items(r'{ c\'1 \mark \markup { \musicglyph "scripts.ufermata" } }')
    )


def test_articulations_go_above_when_the_stem_points_down():
    assert "articStaccatoAbove" in _glyphs(_items(r"{ b''4-. }"))


def test_a_note_without_marks_draws_none():
    names = _glyphs(_items(r"{ c'4 d' }"))
    assert not [n for n in names if n.startswith(("artic", "dynamic", "fermata", "ornament"))]


def _boxes(items, event_id):
    from euterpes.core.engraving import metrics

    return [
        (g.name, g.y + metrics.box(g.name).top, g.y + metrics.box(g.name).bottom)
        for g in items
        if isinstance(g, Glyph) and g.event_id == event_id
    ]


def test_stacked_articulations_never_overlap_each_other():
    boxes = [
        (name, top, bottom)
        for name, top, bottom in _boxes(_items(r"{ c'4-.->-^ r1 }"), 0)
        if name.startswith("artic")
    ]
    nearest_first = sorted(boxes, key=lambda b: b[1])
    for (_, _t, bottom), (_, top, _b) in itertools.pairwise(nearest_first):
        assert top >= bottom  # each mark starts below the previous one ends


def test_a_fermata_sits_clear_above_the_head_side_articulations():
    boxes = _boxes(_items(r"\relative c' { c'4\fermata-.-> r1 }"), 0)
    fermata = next(b for b in boxes if b[0] == "fermataAbove")
    head_side = [b for b in boxes if b[0].startswith("artic")]
    assert all(fermata[2] <= b[1] for b in head_side)  # its lowest edge is above every mark


def test_a_clef_change_inside_a_bar_governs_only_the_notes_after_it():
    score = parse(r"{ \time 4/4 c'4 a f \clef bass d | c1 }").score
    items = [
        i
        for system in layout_score(score, LayoutOptions(width=120, title=False)).systems
        for i in system.items
    ]
    staff_lines = [i for i in items if isinstance(i, Line) and i.x2 - i.x1 > 5]
    top = min(i.y1 for i in staff_lines)
    heads = {i.event_id: i for i in items if isinstance(i, Glyph) and i.name.startswith("notehead")}
    assert heads[2].y == pytest.approx(y_of(-10, top))  # F3 in the treble clef: 3 ledgers down
    assert heads[3].y == pytest.approx(y_of(0, top))  # D3 after the change: the bass middle line
    small = next(i for i in items if isinstance(i, Glyph) and i.name == "fClefChange")
    assert heads[2].x < small.x < heads[3].x  # the small clef stands between the two


# Words at notes: directions, expressions, comments, emoji ------------------------------------


def test_words_written_at_notes_are_read_with_their_side_and_style():
    from euterpes.core.model import TextMark

    score = parse(
        r"""\relative c'' { c4^"Allegro" d-\markup { \italic dolce }
        e_\markup \bold "cresc." f-\markup { 🎵 } g^\markup \musicglyph #"scripts.trill"
        a^\markup { Andante ( \note-by-number #2 #0 #1 = 132 ) } }"""
    ).score
    texts = [event.texts for event in score.events()]
    assert texts[0] == (TextMark("Allegro"),)
    # Written with -, words go below, as LilyPond sets them.
    assert texts[1] == (TextMark("dolce", below=True, italic=True, neutral=True),)
    assert texts[2] == (TextMark("cresc.", below=True, bold=True),)
    assert texts[3] == (TextMark("🎵", below=True, neutral=True),)
    assert texts[4] == ()  # a glyph alone is not words
    assert texts[5] == (TextMark("Andante (♩ = 132)"),)


def test_words_written_with_a_dash_take_the_side_their_voice_gives():
    score = parse(
        r"""<< \new Staff << { c''4-"high" d''-"up"^"over" } \\ { c'4-"low" d'_"under" } >>
        \new Staff { \voiceOne e'4-"one" \voiceTwo f'-"two" \voiceThree g'-"three" } >>"""
    ).score
    sides = {mark.text: mark.below for event in score.events() for mark in event.texts}
    assert sides == {
        "high": False,  # the first voice of << \\ >> is \voiceOne: above
        "up": False,
        "over": False,
        "low": True,
        "under": True,
        "one": False,
        "two": True,
        "three": False,
    }


def test_words_are_drawn_above_or_below_the_staff_in_their_style():
    from euterpes.core.engraving import Text
    from euterpes.core.engraving.primitives import TextStyle

    layout = layout_score(
        parse(r"""{ c''4^"Allegro" d''4_\markup \italic "dolce" }""").score,
        LayoutOptions(width=120.0, title=False),
    )
    (system,) = layout.systems
    top = system.staff_tops[0]
    words = {item.text: item for item in system.items if isinstance(item, Text)}
    assert words["Allegro"].y < top  # above the top line
    assert words["dolce"].y > top + 4  # below the bottom line
    assert words["dolce"].style is TextStyle.ITALIC


def test_words_that_would_run_into_each_other_take_another_line():
    from euterpes.core.engraving import Text

    items = _items(r"""{ c''8^"Allegro con brio" d''8^"dolce" e''2. }""", width=60)
    wanted = ("Allegro con brio", "dolce")
    first, second = (item for item in items if isinstance(item, Text) and item.text in wanted)
    assert first.y != second.y


def test_a_staff_asked_to_go_even_from_the_first_line_is_left_out_while_empty():
    from euterpes.core.engraving import layout_score

    def staves(text):
        layout = layout_score(parse(text).score, LayoutOptions(width=120, title=False))
        return len(layout.systems[0].staff_tops)

    music = r"<< \new Staff { c'1 } \new Staff %s { s1 } >>"
    assert staves(music % "") == 2  # the first line shows every staff
    assert staves(music % r"\with { \override VerticalAxisGroup.remove-first = ##t }") == 1


def test_a_rehearsal_mark_is_its_letter_in_bold_inside_a_frame():
    from euterpes.core.engraving import Text
    from euterpes.core.engraving.primitives import TextStyle

    text = r"""{ c''4-\markup { \box \bold { B } } d''4 e''2 }"""
    (event, *_rest) = parse(text).score.events()
    assert event.texts[0].boxed and event.texts[0].bold
    items = _items(text)
    letter = next(item for item in items if isinstance(item, Text) and item.text == "B")
    assert letter.style is TextStyle.BOLD
    from euterpes.core.engraving.marks import BOX_LINE

    frame = [
        item
        for item in items
        if isinstance(item, Line) and item.width == BOX_LINE and item.event_id == event.id
    ]
    assert len(frame) == 4
    xs = {round(x, 3) for line in frame for x in (line.x1, line.x2)}
    assert min(xs) < letter.x < max(xs)  # the letter is inside the box


@pytest.mark.parametrize(
    ("change", "naturals"),
    [
        (r"\key g \major g'1 \key d \major g'1", 0),  # a sharp added: nothing cancelled
        (r"\key d \major g'1 \key g \major g'1", 1),  # the C sharp dropped
        (r"\key d \major g'1 \key f \major g'1", 2),  # sharps to flats: both cancelled
        (r"\key g \major g'1 \key c \major g'1", 1),
    ],
)
def test_a_key_change_cancels_only_what_the_new_key_drops(change, naturals):
    glyphs = _glyphs(_items("{ " + change + " }", width=200))
    assert glyphs.count("accidentalNatural") == naturals


def _espressivo_lines(text):
    layout = layout_score(parse(text).score, LayoutOptions(width=120.0, title=False))
    events = {e.id: e for e in parse(text).score.events()}
    marked = {i for i, e in events.items() if "espressivo" in e.articulations}
    items = [i for system in layout.systems for i in system.items]
    lines = [i for i in items if isinstance(i, Line) and i.event_id in marked and i.x1 != i.x2]
    heads = [i for i in items if isinstance(i, Glyph) and "notehead" in i.name]
    return lines, heads


def test_espressivo_is_drawn_as_a_little_crescendo_and_diminuendo():
    """A14: \\espressivo was read but not drawn; LilyPond draws it as <> by the head."""
    lines, heads = _espressivo_lines(r"{ c''4\espressivo d'' e'' f'' }")
    assert len(lines) == 4
    left = min(min(i.x1, i.x2) for i in lines)
    right = max(max(i.x1, i.x2) for i in lines)
    middle = (left + right) / 2
    ends = [y for i in lines for x, y in ((i.x1, i.y1), (i.x2, i.y2)) if abs(x - left) < 1e-9]
    widest = [y for i in lines for x, y in ((i.x1, i.y1), (i.x2, i.y2)) if abs(x - middle) < 1e-9]
    assert len(set(ends)) == 1, "both lines start at one point: it opens"
    assert max(widest) - min(widest) > 0.5, "and is widest in the middle"
    head = heads[0]
    assert left < head.x + 1.2 < right, "centred on its note"


def test_espressivo_sits_on_the_head_side_clear_of_the_heads():
    up, heads_up = _espressivo_lines(r"{ c'4\espressivo }")  # stem up: below
    down, heads_down = _espressivo_lines(r"{ c'''4\espressivo }")  # stem down: above
    assert min(min(i.y1, i.y2) for i in up) > max(h.y for h in heads_up)
    assert max(max(i.y1, i.y2) for i in down) < min(h.y for h in heads_down)


def _systems(text, width=120.0):
    layout = layout_score(parse(text).score, LayoutOptions(width=width, title=False))
    return [list(system.items) for system in layout.systems]


def _wave(items, event_id):
    return [
        i
        for i in items
        if isinstance(i, Line) and i.event_id == event_id and i.x1 != i.x2 and i.y1 != i.y2
    ]


def test_a_trill_span_is_tr_and_a_wave_to_the_note_where_it_stops():
    """A14: \\startTrillSpan and \\stopTrillSpan were read and dropped; now drawn."""
    text = r"{ c''2\startTrillSpan d''4 e''4\stopTrillSpan f''1 }"
    events = list(parse(text).score.events())
    assert [e.trill_span for e in events] == [("start",), (), ("stop",), ()]
    (items,) = _systems(text)
    assert _glyphs(items).count("ornamentTrill") == 1
    wave = _wave(items, events[0].id)
    assert len(wave) >= 6
    heads = {round(i.y, 3): i.x for i in items if isinstance(i, Glyph) and "notehead" in i.name}
    stop_x = sorted(heads.values())[2]  # the third note, where the trill stops
    assert max(max(i.x1, i.x2) for i in wave) < stop_x, "the wave ends before the stop note"
    assert max(max(i.y1, i.y2) for i in wave) < min(heads), "and runs above the notes"


def test_a_trill_span_over_a_line_break_goes_on_without_another_tr():
    long = "c''4\\startTrillSpan " + "d''4 " * 30 + "e''4\\stopTrillSpan"
    systems = _systems("{ " + long + " }", width=40)
    assert len(systems) >= 2
    start_id = next(e.id for e in parse("{ " + long + " }").score.events() if e.trill_span)
    assert _glyphs(systems[0]).count("ornamentTrill") == 1
    assert _wave(systems[0], start_id)
    later = [i for s in systems[1:] for i in s]
    assert _glyphs(later).count("ornamentTrill") == 0
    assert any(isinstance(i, Line) and i.x1 != i.x2 and i.y1 != i.y2 for i in later)


def test_a_staccato_sits_by_its_head_inside_the_staff_in_a_space():
    """A14: dots were pushed outside the staff, far from low notes (Chopin bar 7, left hand)."""
    for text in (r"{ b'4-. }", r"{ \clef bass e4-. }", r"{ d'4-- }"):
        layout = layout_score(parse(text).score, LayoutOptions(width=120.0, title=False))
        system = layout.systems[0]
        top = system.staff_tops[0]
        items = list(system.items)
        mark = next(i for i in items if isinstance(i, Glyph) and i.name.startswith("artic"))
        head = next(i for i in items if isinstance(i, Glyph) and "notehead" in i.name)
        assert abs(mark.y - head.y) < 1.6, f"{text}: the mark is by its head"
        if top < mark.y < top + 4:
            offset = mark.y - top
            assert abs(offset - round(offset)) > 0.3, f"{text}: never on a staff line"


def test_an_accent_still_stands_clear_of_the_staff():
    layout = layout_score(parse(r"{ b'4-> }").score, LayoutOptions(width=120.0, title=False))
    system = layout.systems[0]
    accent = next(i for i in system.items if isinstance(i, Glyph) and "Accent" in i.name)
    assert not system.staff_tops[0] < accent.y < system.staff_tops[0] + 4


def test_voices_a_semitone_spelled_two_ways_keep_both_heads():
    items = _items(r"<< { cis''4 } " + "\\" * 2 + " { des''4 } >>")
    assert sum(isinstance(i, Glyph) and "notehead" in i.name for i in items) == 2


def test_the_words_of_a_mark_stand_over_the_note_that_follows():
    score = parse(r"{ \mark " + '"A"' + r" c4 d e f | \mark " + '"B"' + r" g1 }").score
    marked = {e.onset: [t.text for t in e.texts] for e in score.events() if e.texts}
    assert marked == {0: ["A"], 1: ["B"]}


def test_once_hides_the_number_of_the_next_tuplet_only():
    score = parse(
        r"""{ \once \override TupletNumber.stencil = ##f
        \tuplet 3/2 { c8 d e } \tuplet 3/2 { c8 d e } }"""
    ).score
    assert [e.tuplets[0].number for e in score.events() if e.tuplets] == [False] * 3 + [True] * 3


def test_the_words_beside_a_dynamic_in_markup_stay():
    event = next(parse(r"{ c'1_\markup { \dynamic fff \italic pesante } }").score.events())
    assert event.dynamic == "fff"
    assert [mark.text for mark in event.texts] == ["pesante"]


@pytest.mark.parametrize(("command", "below"), [("slurUp", False), ("slurDown", True)])
def test_a_slur_stands_on_the_side_the_score_asks_for(command, below):
    r"""``\slurUp`` and ``\slurDown`` win over the side the stems leave free."""
    # Low notes have stems up, so a free slur goes below them; high ones the reverse.
    pitch = "g'" if not below else "d''"
    items = _items(rf"{{ \{command} {pitch}4( {pitch}4) r2 }}")
    arc = next(item for item in items if isinstance(item, Curve))
    assert (arc.control1[1] > arc.start[1]) is below
    head = next(item for item in items if isinstance(item, Glyph) and "notehead" in item.name)
    assert abs(arc.start[1] - head.y) > 2.5  # past the stem, not through it


def test_a_markup_kept_in_a_variable_is_read_where_it_is_used():
    r"""``_\name`` draws the dynamic and the words of ``name = \markup``."""
    definition = r"soft = \markup { \line { \italic ( \italic più \dynamic p \italic ) } }"
    event = next(iter(parse(definition + r"\n{ c''4_\soft d'' }").score.events()))
    assert event.dynamic == "p"
    assert [(mark.text, mark.below) for mark in event.texts] == [("(più)", True)]


@pytest.mark.parametrize(("style", "signs"), [("default", 2), ("modern", 4), ("piano", 5)])
def test_a_style_with_reminders_prints_them(style, signs):
    r"""After sharps: a plain g an octave up, an f in the next bar, an f on the other staff."""
    upper = r"\new Staff { fis'4 r4 gis'4 g''4 | f'4 r4 r2 }"
    lower = r"\new Staff { r4 f4 r2 | r1 }"
    source = rf"\new PianoStaff << \accidentalStyle Score.{style} {upper} {lower} >>"
    names = [name for name in _glyphs(_items(source)) if name.startswith("accidental")]
    assert len(names) == signs, names


@pytest.mark.parametrize("first", ["upper", "lower"])
def test_of_two_voices_a_step_apart_the_higher_stands_left_and_dots_follow_both(first):
    voices = {"upper": r"{ \voiceOne b'2. }", "lower": r"{ \voiceTwo a'2. }"}
    other = "lower" if first == "upper" else "upper"
    items = _items(rf"\new Staff << \new Voice {voices[first]} \new Voice {voices[other]} >>")
    glyphs = [item for item in items if isinstance(item, Glyph)]
    high, low = sorted((g for g in glyphs if g.name.startswith("notehead")), key=lambda g: g.y)
    dots = [g for g in glyphs if g.name == "augmentationDot"]
    assert high.x < low.x
    assert all(dot.x > low.x + 1.0 for dot in dots)
    assert len({dot.y for dot in dots}) == 2  # one in the space above, one below


def test_a_dynamic_stays_between_staves_whose_notes_crowd_the_gap():
    upper = r"{ c4\p c4 c4 c4 }"
    lower = r"{ \clef bass g'4 g'4 g'4 g'4 }"
    items = _items(rf"<< \new Staff {upper} \new Staff {lower} >>")
    sign = next(g for g in items if isinstance(g, Glyph) and g.name.startswith("dynamic"))
    staves = sorted(
        {
            line.y1
            for line in items
            if isinstance(line, Line) and line.y1 == line.y2 and line.x2 - line.x1 > 20
        }
    )
    assert staves[4] < sign.y < staves[5]  # under the upper staff, above the lower one


def test_staves_move_apart_where_their_notes_would_meet():
    upper = r"{ c4 c4 c4 c4 }"
    lower = r"{ \clef bass g'4 g'4 g'4 g'4 }"
    items = _items(rf"<< \new Staff {upper} \new Staff {lower} >>")
    heads = [g for g in items if isinstance(g, Glyph) and g.name.startswith("notehead")]
    first = sorted(heads, key=lambda g: g.x)[:2]
    assert max(g.y for g in first) - min(g.y for g in first) > 1.0
    upper_head, lower_head = heads[0], heads[4]
    assert lower_head.y - upper_head.y > 1.0  # the low note stays above the high one


def test_a_number_written_apart_from_its_hash_is_not_printed_as_words():
    markup = r"\markup { \hspace # -1.0 \raise # 0.5 dolce \hspace # -1.0 }"
    event = next(iter(parse(rf"{{ c''4_{markup} }}").score.events()))
    assert [mark.text for mark in event.texts] == ["dolce"]


def test_a_new_clef_key_and_time_at_a_bar_line_stand_one_after_another():
    music = r"{ c''1 \clef bass \key d \major \time 3/4 d2. }"
    glyphs = [g for g in _items(music) if isinstance(g, Glyph)]
    clef = next(g for g in glyphs if g.name == "fClefChange")
    sharp = next(g for g in glyphs if g.name == "accidentalSharp")
    digit = [g for g in glyphs if g.name.startswith("timeSig")][-1]
    assert clef.x + 1.5 < sharp.x < digit.x - 1.0


def test_a_hairpin_ends_in_its_own_voice_not_at_another_voices_end():
    source = (
        r"\new Staff << { \voiceOne c''4\< d''\! e'' f'' | g''4\< a''\! g'' f'' } "
        r"\new Voice { \voiceTwo c'1\< | c'4 c'\! c' c' } >>"
    )
    lines = [item for item in _items(source) if isinstance(item, Line) and item.y1 != item.y2]
    hairpins = [line for line in lines if abs(line.x2 - line.x1) > 1 and abs(line.y2 - line.y1) < 2]
    shortest = sorted(line.x2 - line.x1 for line in hairpins)
    assert len(hairpins) == 6 and shortest[3] < shortest[4] / 2  # two short ones above


def test_an_octave_sign_displaces_every_voice_of_its_staff():
    source = (
        r"\new Staff << { \voiceOne \ottava #1 c'''4 d''' \ottava #0 e'' f'' } "
        r"\new Voice { \voiceTwo a''4 b'' c'' d'' } >>"
    )
    voices = parse(source).score.staves[0].voices
    assert [[event.ottava for event in voice.events] for voice in voices] == [[1, 1, 0, 0]] * 2


def test_accidentals_of_two_voices_that_sound_together_do_not_overlap():
    items = _items(r"\new Staff << { \voiceOne ees'4 } \new Voice { \voiceTwo cis'4 } >>")
    signs = [g for g in items if isinstance(g, Glyph) and g.name.startswith("accidental")]
    first, second = sorted(signs, key=lambda g: g.x)
    assert second.x - first.x > 0.8


def test_a_turn_with_accidentals_stacks_them_above_the_note_in_order():
    text = (
        r"{ c'4^\markup { \column { \finger 12121 \tiny \flat "
        r"\musicglyph #"
        '"scripts.turn"'
        r" \tiny \natural } } d' e' f' }"
    )
    items = _items(text)
    stack = [
        i
        for i in items
        if isinstance(i, Glyph)
        and i.name in ("accidentalFlat", "ornamentTurn", "accidentalNatural")
    ]
    assert [i.name for i in sorted(stack, key=lambda g: g.y)] == [
        "accidentalFlat",
        "ornamentTurn",
        "accidentalNatural",
    ], "the flat above the turn, the natural below it, as the page sets them"
    heads = [i for i in items if isinstance(i, Glyph) and "notehead" in i.name]
    assert max(i.y for i in stack) < min(i.y for i in heads)  # all of it over the note


def test_a_turn_set_as_a_sign_in_a_markup_is_the_turn_ornament():
    plain = _glyphs(_items(r"{ c'4\turn d' e' f' }"))
    marked = _glyphs(_items(r"{ c'4^\markup { \musicglyph #" '"scripts.turn"' r" } d' e' f' }"))
    assert "ornamentTurn" in marked and marked.count("ornamentTurn") == plain.count("ornamentTurn")


def _collisions(text, marks=False):
    from euterpes.core.engraving.canvas import ink_box
    from euterpes.core.engraving.primitives import Text

    layout = layout_score(parse(text).score, LayoutOptions(width=120.0, title=False))
    found = 0
    for system in layout.systems:
        curves = [i for i in system.items if isinstance(i, Curve)]
        for item in system.items:
            if marks:
                if not isinstance(item, Glyph) or not (
                    item.name.startswith("accidental") or item.name.startswith("ornament")
                ):
                    continue
            elif not isinstance(item, Text) or not item.text.strip():
                continue
            x1, x2, y1, y2 = ink_box(item)
            for curve in curves:
                for step in range(15):
                    t = step / 14
                    a, b, c, d = (1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t**3
                    x = (
                        a * curve.start[0]
                        + b * curve.control1[0]
                        + c * curve.control2[0]
                        + d * curve.end[0]
                    )
                    y = (
                        a * curve.start[1]
                        + b * curve.control1[1]
                        + c * curve.control2[1]
                        + d * curve.end[1]
                    )
                    if x1 < x < x2 and y1 < y < y2:
                        found += 1
                        break
    return found


def test_words_are_moved_out_of_the_way_of_a_slur_drawn_over_them():
    text = r"{ \stemDown c''''4^\markup { dolce con molto espressivo }( d'''' e'''' f'''') }"
    assert _collisions(text) == 0


def test_tempo_words_are_moved_out_of_the_way_of_a_slur():
    text = r"{ \tempo \"Calmato\" \stemDown c''''4( d'''' e'''' f'''') }"
    assert _collisions(text) == 0


def test_a_slur_clears_a_turn_with_accidentals_inside_its_span():
    text = (
        r"{ c'4( "
        r"d'^\markup { \column { \tiny \flat \musicglyph #"
        '"scripts.turn"'
        r" \tiny \natural } } "
        r"e' f') }"
    )
    assert _collisions(text, marks=True) == 0


def test_a_slur_ending_on_hidden_notes_is_not_drawn():
    laid = _items(r"{ c'4\( d' e' \hideNotes f'4\) \unHideNotes g'4 }")
    assert not any(isinstance(item, Curve) for item in laid)
    assert sum(isinstance(item, Glyph) and "notehead" in item.name for item in laid) == 4


def test_an_octave_sign_over_two_voices_of_one_staff_is_drawn_once():
    r"""\ottava belongs to the staff; LilyPond brackets both voices' signs once (2026-12-01)."""
    score = parse(
        r"\new Staff << \new Voice { \voiceOne \ottava #1 c'''4 d''' e''' f''' \ottava #0 c'4 }"
        r" \new Voice { \voiceTwo \ottava #1 e''4 d'' c'' b' \ottava #0 c'4 } >>"
    ).score
    layout = layout_score(score, LayoutOptions(width=90))
    signs = [
        item
        for system in layout.systems
        for item in system.items
        if isinstance(item, Text) and item.text == "8va"
    ]
    assert len(signs) == 1


def test_an_octave_sign_says_the_words_the_file_gives_it_until_the_next_sign():
    r"""``\set Staff.ottavation = "8"`` after ``\ottava #1``, as Hanon's edition prints it."""
    score = parse(
        r"""{ c''4 \ottava #1 \set Staff.ottavation = "8" d''' e''' f''' | \ottava #0 c''1 |
        \ottava #1 g'''1 \ottava #0 }"""
    ).score
    layout = layout_score(score, LayoutOptions(width=100))
    words = [i.text for s in layout.systems for i in s.items if isinstance(i, Text)]
    assert words == ["8", "8va"]


def test_a_hidden_slur_inside_a_shown_one_keeps_the_outer_slur_whole():
    laid = _items(r"{ c'4( \hideNotes d'4\( e'4\) \unHideNotes f'4) }")
    assert sum(isinstance(item, Curve) for item in laid) == 1


def test_hidden_notes_follow_the_voice_across_staff_changes():
    score = parse(
        r'\new PianoStaff << \new Staff = "upper" { '
        r"\hideNotes c'4 "
        r'\change Staff = "lower" '
        r"d'4 \unHideNotes e'4 "
        r'\change Staff = "upper" '
        r"f'4 } "
        r'\new Staff = "lower" { s1 } >>'
    ).score
    notes = sorted(
        (event for event in score.events() if event.notes), key=lambda event: event.onset
    )
    assert [event.hidden for event in notes] == [True, True, False, False]


def test_hidden_beamed_note_does_not_make_visible_stems_disappear():
    from euterpes.core.engraving import Line, Polygon
    from euterpes.core.engraving.canvas import STEM_THICKNESS

    laid = _items(r"{ c'8[ \hideNotes d' \unHideNotes e' f'] }")
    assert {item.event_id for item in laid if isinstance(item, Polygon)} == {2, 3}
    assert {
        item.event_id for item in laid if isinstance(item, Glyph) and item.name.startswith("flag")
    } == {0}
    assert {
        item.event_id
        for item in laid
        if isinstance(item, Line) and item.x1 == item.x2 and item.width == STEM_THICKNESS
    } == {0, 2, 3}


def test_unsolvable_slur_collision_does_not_create_an_extreme_bow():
    from euterpes.core.engraving import metrics
    from euterpes.core.engraving.canvas import Drawn
    from euterpes.core.engraving.layout import _clear_slur_marks

    curve = Curve((0, 0), (2, -1), (8, -1), (10, 0), 0.1)
    box = metrics.box("accidentalSharp")
    mark = Glyph(-box.left - 0.1, -box.top - 0.1, "accidentalSharp")
    line = Drawn(items=[curve, mark])
    _clear_slur_marks([line])
    assert line.items[0] == curve


def test_solvable_slur_collision_moves_the_curve():
    from euterpes.core.engraving import metrics
    from euterpes.core.engraving.arcs import along
    from euterpes.core.engraving.canvas import Drawn, ink_box
    from euterpes.core.engraving.layout import _clear_slur_marks, _touches

    curve = Curve((0, 0), (2, -1), (8, -1), (10, 0), 0.1)
    box = metrics.box("accidentalSharp")
    mark = Glyph(
        5 - (box.left + box.right) / 2, -0.75 - (box.top + box.bottom) / 2, "accidentalSharp"
    )
    line = Drawn(items=[curve, mark])
    _clear_slur_marks([line], {id(curve)})
    assert line.items[0] is curve, "one that has found its way already is left alone"
    _clear_slur_marks([line])
    moved = line.items[0]
    assert isinstance(moved, Curve) and moved != curve
    ink = ink_box(mark)
    assert ink is not None and not _touches(ink, 0.05, along(moved))


@pytest.mark.parametrize("music", ["{ c'4-.( d' e' f'-.) }", "{ c''4--( d'' e'' f''-.) }"])
def test_a_slur_ends_clear_of_the_dot_or_dash_by_the_head(music):
    """LilyPond keeps both inside the slur: the arc never ends on one."""
    items = _items(music)
    (arc,) = [item for item in items if isinstance(item, Curve)]
    first, *_between, last = [
        item for item in items if isinstance(item, Glyph) and item.name.startswith("artic")
    ]
    outward = 1.0 if first.name.endswith("Below") else -1.0
    assert (arc.start[1] - first.y) * outward > 0.3
    assert (arc.end[1] - last.y) * outward > 0.3


def test_a_slur_on_the_stems_side_starts_and_ends_at_the_stem_tips():
    items = _items(r"{ \stemDown g'4_( a' b' c'') }")
    (arc,) = [item for item in items if isinstance(item, Curve)]
    stems = [item for item in items if isinstance(item, Line) and item.event_id is not None]
    first, *_between, last = [stem for stem in stems if stem.x1 == stem.x2]
    assert 0 < arc.start[1] - max(first.y1, first.y2) < 1
    assert 0 < arc.end[1] - max(last.y1, last.y2) < 1


def test_the_slur_of_a_grace_note_runs_head_to_head():
    r"""Whichever way the stems point: never down to the beam of the main note."""
    items = _items(r"{ \appoggiatura g''16 a''8 g'' r4 r2 }")
    (arc,) = [item for item in items if isinstance(item, Curve)]
    heads = [item for item in items if isinstance(item, Glyph) and "notehead" in item.name]
    assert arc.end[1] - heads[1].y < 2


@pytest.mark.parametrize(
    ("music", "inside"),
    [("{ d''8-1( c'') r4 r2 }", False), ("{ g''8( a'' b'' d''-2 b'' a'' g''4) }", True)],
)
def test_a_fingering_leaves_a_slur_only_where_it_would_run_through_it(music, inside):
    items = _items(music)
    (arc,) = [item for item in items if isinstance(item, Curve)]
    (digit,) = [i for i in items if isinstance(i, Glyph) and i.name.startswith("fingering")]
    over = min(along(arc, 60), key=lambda point: abs(point[0] - digit.x))[1]
    assert (digit.y > over) is inside


def test_an_accent_at_the_end_of_a_slur_stands_beyond_it():
    items = _items(r"{ g''8->( e'') r4 r2 }")
    (arc,) = [item for item in items if isinstance(item, Curve)]
    (accent,) = [i for i in items if isinstance(i, Glyph) and i.name.startswith("articAccent")]
    assert accent.y < arc.start[1]
