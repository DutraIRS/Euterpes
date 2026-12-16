"""The live engraver's layout: where notes go, and finding them again from a point."""

from dataclasses import replace
from fractions import Fraction
from pathlib import Path

import pytest

from euterpes.core.engraving import Curve, LayoutOptions, layout_score
from euterpes.core.engraving.notation import pitch_at, staff_position
from euterpes.core.engraving.primitives import Line, Text
from euterpes.core.lilypond import parse
from euterpes.paths import resource_path
from tests.builders import MINUET


def _score(name):
    if name == "minuet":
        return parse(MINUET.read_text(encoding="utf-8")).score
    path = Path(resource_path("library_seed")) / name / f"{name}.ly"
    return parse(path.read_text(encoding="utf-8")).score


@pytest.fixture(
    scope="module", params=["minuet", "mozart-menuet-kv-2", "chopin-nocturne-op-9-no-2"]
)
def laid_out(request):
    score = _score(request.param)
    return score, layout_score(score, LayoutOptions(width=90))


def _heads(score, layout):
    events = {event.id: event for event in score.events()}
    for box, event_id, note in layout.targets:
        if note is not None:
            yield box, events[event_id], events[event_id].notes[note]


def test_system_lookup_rejects_gaps_and_keeps_the_final_endpoint():
    layout = layout_score(parse(r"\new Staff { c'1 }").score, LayoutOptions(width=90))
    first = replace(layout.systems[0], index=0, start=Fraction(0), end=Fraction(1))
    second = replace(first, index=1, start=Fraction(2), end=Fraction(3))
    layout = replace(layout, systems=(first, second))

    assert layout.system_of(Fraction(1, 2)) == 0
    assert layout.system_of(Fraction(1)) is None
    assert layout.system_of(Fraction(3, 2)) is None
    assert layout.system_of(Fraction(2)) == 1
    assert layout.system_of(Fraction(3)) == 1
    assert layout.system_of(Fraction(4)) is None


def test_every_note_head_is_found_again_with_its_pitch_and_moment(laid_out):
    score, layout = laid_out
    checked = 0
    for box, event, note in _heads(score, layout):
        home = next(s for s in score.staves for v in s.voices if event in v.events)
        clef = home.clef_at(event.onset)
        shift = 7 * event.ottava  # under an octave sign a head is printed an octave away
        if event.grace or abs(staff_position(note.pitch, clef) - shift) > 6:
            continue  # grace notes have no moment of their own; far ledger lines near another staff
        place = layout.place_at((box.left + box.right) / 2, (box.top + box.bottom) / 2)
        assert place.staff == home.number
        found = pitch_at(place.step + shift, clef, home.key_at(event.onset))
        assert (found.step, found.octave) == (note.pitch.step, note.pitch.octave)
        assert place.position == event.onset
        checked += 1
    assert checked > 20


@pytest.mark.parametrize("repeat", [False, True])
def test_the_full_name_stands_before_the_first_line_or_every_line(repeat):
    """As LilyPond prints it the full name names the first line only (2026-12-10); the option
    repeats it before every line, as Euterpes did from 2026-11-27."""
    score = parse(
        r'<< \new Staff \with { instrumentName = "Piano" }'
        r" { \time 3/4 c'2. d'2. e'2. f'2. g'2. a'2. } \new Staff { \clef bass c1 } >>"
    ).score
    layout = layout_score(score, LayoutOptions(width=45, repeat_instrument_names=repeat))
    assert len(layout.systems) >= 2, "the piece spans more than one line"
    named = [
        sum(isinstance(item, Text) and item.text == "Piano" for item in system.items)
        for system in layout.systems
    ]
    assert named == [1] + [int(repeat)] * (len(layout.systems) - 1)


LINE_BREAK = chr(10)


def _measure(words, size):
    return len(words) * 0.6 * size


def _named_score(*names):
    staves = " ".join(
        rf'\new Staff \with {{ instrumentName = "{name}" }} {{ c\'1 d\'1 }}' for name in names
    )
    return parse(f"<< {staves} >>").score


def test_a_name_of_several_words_goes_on_two_lines_when_that_narrows_the_column():
    """A long multi-word name is split at the word break that narrows the column most."""
    from euterpes.core.engraving.layout import instrument_names

    score = _named_score("Clarinet in B flat", "Piano", "Violoncello")
    names = {
        name.replace(LINE_BREAK, " "): (name, width)
        for _, name, width in instrument_names(score, LayoutOptions(width=90, text_width=_measure))
    }
    assert names["Clarinet in B flat"][0] == f"Clarinet{LINE_BREAK}in B flat"
    assert names["Piano"][0] == "Piano", "a single word is never split"
    assert names["Violoncello"][0] == "Violoncello"
    assert names["Clarinet in B flat"][1] < _measure("Clarinet in B flat", 1.7)


def test_a_name_that_split_would_not_narrow_stays_on_one_line():
    from euterpes.core.engraving.layout import instrument_names

    score = _named_score("Horn F")
    [(_, name, _width)] = instrument_names(score, LayoutOptions(width=90, text_width=_measure))
    assert name == "Horn F"


def test_beethoven_names_are_centred_on_their_own_staves():
    from euterpes.core.engraving.layout import NAME_LINE, NAME_SIZE, instrument_names

    score = _score("beethoven-symphony-no-5-i-allegro-con-brio")
    options = LayoutOptions(width=90)
    system = layout_score(score, options).systems[0]
    tops = dict(zip(system.staff_numbers, system.staff_tops, strict=True))
    for number, name, _width in instrument_names(score, options):
        lines = name.split("\n")
        for index, line in enumerate(lines):
            expected = tops[number] + 2.6 + NAME_LINE * (2 * index - len(lines) + 1)
            assert any(
                item.text == line and item.y == pytest.approx(expected)
                for item in system.items
                if isinstance(item, Text) and item.size == NAME_SIZE
            ), (number, name, expected)


def test_every_name_is_drawn_inside_the_column_it_was_given():
    """The names end before the staff starts, whatever their length (2026-12-01)."""
    score = _named_score("Violoncello e Contrabasso", "Flute")
    options = LayoutOptions(width=90, text_width=_measure)
    layout = layout_score(score, options)
    for system in layout.systems:
        names = [item for item in system.items if isinstance(item, Text) and item.size == 1.7]
        assert {item.text for item in names} == {"Flute", "Violoncello", "e Contrabasso"}
        for item in names:
            assert item.x - _measure(item.text, item.size) >= 0, "no name runs off the page"


@pytest.mark.parametrize("title", [True, False])
def test_copyright_and_footer_are_drawn_under_the_music(title):
    score = parse(
        r'\header { copyright = "Public domain" footer = "Euterpes" }'
        r" \new Staff { c1 }"
    ).score
    layout = layout_score(score, LayoutOptions(width=45, title=title))
    metadata = [
        item.text
        for item in layout.systems[-1].items
        if isinstance(item, Text) and item.text in {"Public domain", "Euterpes"}
    ]
    assert metadata == ["Public domain", "Euterpes"]
    assert layout.height > layout.systems[-1].bottom


def test_a_titleless_layout_can_explicitly_omit_score_footer():
    score = parse(r'\header { copyright = "Public domain" } \new Staff { c1 }').score
    layout = layout_score(score, LayoutOptions(width=45, title=False, footer=False))

    assert not any(
        isinstance(item, Text) and item.text == "Public domain"
        for system in layout.systems
        for item in system.items
    )


def test_a_higher_pitch_sits_higher_on_its_staff(laid_out):
    score, layout = laid_out
    for _box, event, _note in _heads(score, layout):
        if event.grace or len(event.notes) < 2:
            continue
        boxes = [b for b, e, _n in _heads(score, layout) if e.id == event.id]
        tops = [b.top for b in boxes]
        heights = [n.pitch.diatonic for n in event.notes]
        if len(tops) == len(heights) and len(set(heights)) == len(heights):
            assert sorted(tops, reverse=True) == [
                t for _, t in sorted(zip(heights, tops, strict=True))
            ]


def test_x_grows_with_time_within_a_line(laid_out):
    _score, layout = laid_out
    for system in layout.systems:
        xs = [stop.x for stop in system.stops]
        positions = [stop.position for stop in system.stops]
        assert xs == sorted(xs)
        assert positions == sorted(positions)
        assert system.stops[-1].x <= system.right + 0.01


def test_nothing_is_found_off_the_music(laid_out):
    _score, layout = laid_out
    assert layout.place_at(-50, -50) is None


REMOVE_EMPTY = r"\layout { \context { \Staff \RemoveEmptyStaves } }"


def test_a_line_leaves_out_staves_with_no_note_in_it_but_the_first_line_keeps_all():
    music = " ".join(["c'1"] * 40)
    rests = " ".join(["R1"] * 40)
    staves = rf"<< \new Staff {{ {music} }} \new Staff {{ \clef bass {rests} }} >>"
    score = parse(rf"\score {{ {staves} {REMOVE_EMPTY} }}").score
    layout = layout_score(score, LayoutOptions(width=40, title=False))
    assert len(layout.systems) > 1
    assert len(layout.systems[0].staff_tops) == 2
    assert all(s.staff_numbers == (0,) for s in layout.systems[1:])
    shown_all = layout_score(score, LayoutOptions(width=40, title=False, hide_empty_staves=False))
    assert all(len(s.staff_tops) == 2 for s in shown_all.systems)


def test_an_empty_staff_stays_on_every_line_unless_the_score_asks_to_hide_it():
    music = " ".join(["c'1"] * 40)
    rests = " ".join(["R1"] * 40)
    text = rf"<< \new Staff {{ {music} }} \new Staff {{ \clef bass {rests} }} >>"
    layout = layout_score(parse(text).score, LayoutOptions(width=40, title=False))
    assert len(layout.systems) > 1
    assert all(len(s.staff_tops) == 2 for s in layout.systems)


def test_a_staff_asks_in_its_with_and_remove_all_hides_it_on_the_first_line_too():
    music = " ".join(["c'1"] * 40)
    rests = " ".join(["R1"] * 40)
    for asked, first in (("\\RemoveEmptyStaves", 2), ("\\RemoveAllEmptyStaves", 1)):
        text = (
            rf"<< \new Staff {{ {music} }} "
            rf"\new Staff \with {{ {asked} }} {{ \clef bass {rests} }} >>"
        )
        layout = layout_score(parse(text).score, LayoutOptions(width=40, title=False))
        assert len(layout.systems[0].staff_tops) == first, asked
        assert all(s.staff_numbers == (0,) for s in layout.systems[1:]), asked


def test_clicking_a_line_with_a_hidden_staff_names_the_score_staff():
    staves = r"<< \new Staff { c'1 c'1 c'1 c'1 c'1 c'1 } \new Staff { \clef bass c1 R1*5 } >>"
    text = rf"\score {{ {staves} {REMOVE_EMPTY} }}"
    layout = layout_score(parse(text).score, LayoutOptions(width=14, title=False))
    system = next(s for s in layout.systems if len(s.staff_numbers) == 1)
    place = layout.place_at(system.stops[0].x + 1, system.staff_tops[0] + 2)
    assert place.staff == 0


def test_a_written_region_is_shaded_per_line_and_points_map_back_to_positions():
    from fractions import Fraction

    text = r"\relative c' { c1 d e f g a b c d e f g }"
    score = parse(text).score
    layout = layout_score(score, LayoutOptions(width=20, title=False))
    assert len(layout.systems) > 1
    first, second = layout.systems[0], layout.systems[1]
    bands = layout.bands(first.start, second.end)
    assert len(bands) == 2
    assert bands[0][0] == first.left and bands[0][2] == first.right
    assert layout.bands(Fraction(100), Fraction(101)) == ()
    left, top, right, bottom = layout.bands(first.start, first.start + 1)[0]
    middle = layout.position_at((left + right) / 2, (top + bottom) / 2)
    assert first.start <= middle < first.start + 1
    assert layout.position_at(-50.0, 0.0) is None


def _curves(layout):
    return [sum(isinstance(i, Curve) for i in s.items) for s in layout.systems]


def test_a_tie_across_a_line_break_draws_one_half_in_each_system():
    score = parse(r"{ c1 | c1 | c4 c c2~ | c2 c4 c | c1 }").score
    layout = layout_score(score, LayoutOptions(width=40, title=False))
    assert len(layout.systems) == 2
    assert _curves(layout) == [1, 1]


def test_a_slur_across_a_line_break_draws_one_half_in_each_system_on_the_stem_side():
    score = parse(r"{ c1 | c1 | c4 c c2( | c2) c4 c | c1 }").score
    layout = layout_score(score, LayoutOptions(width=40, title=False))
    assert len(layout.systems) == 2
    assert _curves(layout) == [1, 1]
    halves = [c for s in layout.systems for c in s.items if isinstance(c, Curve)]
    assert all(c.control1[1] > c.start[1] for c in halves)  # stems up: both halves below


def test_tuplet_bracket_omitted_when_single_unbroken_beam_spans_tuplet():
    """EN2: A tuplet bracket is omitted when one unbroken beam spans the whole group."""
    from euterpes.core.engraving.primitives import Glyph, Line

    score = parse(r"{ \tuplet 3/2 { c8[ d8 e8] } }").score
    layout = layout_score(score, LayoutOptions(width=40, title=False))
    system = layout.systems[0]
    # Check that tuplet number "3" is drawn
    numeral = [item for item in system.items if isinstance(item, Glyph) and item.name == "tuplet3"]
    assert len(numeral) == 1
    # Check that no bracket lines are drawn for the tuplet
    # Lines drawn near tuplet y (y = numeral[0].y - 0.75)
    tuplet_y = numeral[0].y - 0.75
    bracket_lines = [
        item for item in system.items if isinstance(item, Line) and abs(item.y1 - tuplet_y) < 0.1
    ]
    assert bracket_lines == []


def test_a_hidden_tuplet_number_and_bracket_are_not_drawn():
    from euterpes.core.engraving.primitives import Glyph

    score = parse(
        r"""{ \override TupletNumber.stencil = ##f
        \override TupletBracket.stencil = ##f
        \tuplet 3/2 { c8 d8 e8 } }"""
    ).score
    assert all(
        not tuplet.number and not tuplet.bracket
        for event in score.events()
        for tuplet in event.tuplets
    )
    layout = layout_score(score, LayoutOptions(width=40, title=False))
    assert not [
        item
        for system in layout.systems
        for item in system.items
        if isinstance(item, Glyph) and item.name.startswith("tuplet")
    ]


def test_tuplet_bracket_drawn_when_beam_is_broken_or_unbeamed():
    """EN2: A tuplet bracket is drawn when beams are broken or notes are unbeamed."""
    from euterpes.core.engraving.primitives import Glyph, Line

    # Unbeamed quarter note triplet
    score = parse(r"{ \tuplet 3/2 { c4 d4 e4 } }").score
    layout = layout_score(score, LayoutOptions(width=40, title=False))
    system = layout.systems[0]
    numeral = [item for item in system.items if isinstance(item, Glyph) and item.name == "tuplet3"]
    assert len(numeral) == 1
    tuplet_y = numeral[0].y - 0.75
    bracket_lines = [
        item for item in system.items if isinstance(item, Line) and abs(item.y1 - tuplet_y) < 0.1
    ]
    assert len(bracket_lines) > 0  # Bracket is drawn!

    # Broken beam tuplet: two 3-note beams inside a 6-note tuplet
    score_broken = parse(r"{ \tuplet 6/4 { c16[ d16 e16] f16[ g16 a16] } }").score
    layout_broken = layout_score(score_broken, LayoutOptions(width=40, title=False))
    system_broken = layout_broken.systems[0]
    numeral_broken = [
        item for item in system_broken.items if isinstance(item, Glyph) and item.name == "tuplet6"
    ]
    assert len(numeral_broken) == 1
    tuplet_y_broken = numeral_broken[0].y - 0.75
    bracket_lines_broken = [
        item
        for item in system_broken.items
        if isinstance(item, Line) and abs(item.y1 - tuplet_y_broken) < 0.1
    ]
    assert len(bracket_lines_broken) > 0  # Bracket is drawn!


@pytest.mark.parametrize("group", ["PianoStaff", "StaffGroup"])
def test_instrument_names_stand_clear_of_a_brace_or_bracket(group):
    """ "Violino I" once ran into the brace of the strings (2026-12-01)."""
    from euterpes.core.engraving import Glyph

    staves = " ".join(
        rf'\new Staff \with {{ instrumentName = "{name}" }} {{ c\'1 }}'
        for name in ("Violino I", "Violino II")
    )
    score = parse(rf"\new {group} << {staves} >>").score
    layout = layout_score(score, LayoutOptions(width=90, text_width=_measure))
    items = layout.systems[0].items
    signs = [i.x for i in items if isinstance(i, Glyph) and i.name == "brace"] + [
        i.x1
        for i in items
        if isinstance(i, Line) and i.x1 == i.x2 and i.x1 < layout.systems[0].left
    ]
    names = [i.x for i in items if isinstance(i, Text) and i.size == 1.7]
    assert signs and names
    assert min(signs) - max(names) >= 0.5, "a name ends before the brace or bracket begins"


def test_bracket_has_curved_font_hooks_outside_the_staff():
    from euterpes.core.engraving import Glyph, metrics

    score = parse(r"\new StaffGroup << \new Staff { c'1 } \new Staff { c'1 } >>").score
    system = layout_score(score, LayoutOptions(width=90)).systems[0]
    hooks = {item.name: item for item in system.items if isinstance(item, Glyph)}
    top, bottom = hooks["bracketTop"], hooks["bracketBottom"]
    assert top.y + metrics.box(top.name).bottom < system.staff_tops[0]
    assert bottom.y + metrics.box(bottom.name).top > system.staff_tops[-1] + 4


def test_beethoven_concerto_has_two_separate_brackets_and_a_piano_brace():
    from euterpes.core.engraving import Glyph
    from euterpes.core.engraving.drawing import group_signs

    score = _score("beethoven-piano-concerto-no-3-i-allegro-con-brio")
    tops = {staff.number: index * 11.0 for index, staff in enumerate(score.staves)}
    signs = group_signs(score, tops)
    lines = sorted(
        (item for item in signs if isinstance(item, Line) and item.x1 == item.x2),
        key=lambda item: item.y1,
    )
    braces = [item for item in signs if isinstance(item, Glyph) and item.name == "brace"]
    assert len(lines) == 2 and len(braces) == 1
    assert lines[0].y2 < tops[7] < tops[8] + 4 < lines[1].y1


@pytest.mark.parametrize("hidden", [False, True])
def test_beethoven_braces_stand_left_of_the_enclosing_bracket(hidden):
    from euterpes.core.engraving import Glyph, metrics
    from euterpes.core.engraving.drawing import group_signs

    score = _score("beethoven-symphony-no-5-i-allegro-con-brio")
    tops = {staff.number: index * 11.0 for index, staff in enumerate(score.staves)}
    if hidden:
        del tops[3]
    signs = group_signs(score, tops)
    braces = [item for item in signs if isinstance(item, Glyph) and item.name == "brace"]
    assert any(
        isinstance(item, Line) and item.x1 == item.x2 and item.y2 - item.y1 > 40 for item in signs
    )
    assert len(braces) == 2
    bracket = next(item for item in signs if isinstance(item, Line))
    for brace in braces:
        right = brace.x + metrics.box("brace").right * brace.scale
        assert right <= bracket.x1 - bracket.width / 2 - 0.5 + 1e-9


def test_beethoven_group_signs_and_names_do_not_overlap_on_any_line():
    from euterpes.core.engraving import Glyph, metrics

    score = _score("beethoven-symphony-no-5-i-allegro-con-brio")
    layout = layout_score(score, LayoutOptions(width=90))
    for system in layout.systems:
        braces = [item for item in system.items if isinstance(item, Glyph) and item.name == "brace"]
        brackets = [
            item
            for item in system.items
            if isinstance(item, Line) and item.x1 == item.x2 and item.x1 < system.left
        ]
        if braces and brackets:
            left = min(item.x1 - item.width / 2 for item in brackets)
            assert all(
                item.x + metrics.box("brace").right * item.scale <= left - 0.5 + 1e-9
                for item in braces
            )
        signs = [item.x + metrics.box(item.name).left * item.scale for item in braces]
        signs.extend(item.x1 - item.width / 2 for item in brackets)
        names = [item.x for item in system.items if isinstance(item, Text) and item.size == 1.7]
        if signs and names:
            assert min(signs) - max(names) >= 0.59


def test_disjoint_braces_share_a_lane_left_of_the_outer_bracket():
    from euterpes.core.engraving import Glyph, metrics
    from euterpes.core.engraving.drawing import group_signs

    score = parse(
        r"\new StaffGroup << "
        r"\new PianoStaff << \new Staff { c'1 } \new Staff { c'1 } >> "
        r"\new PianoStaff << \new Staff { c'1 } \new Staff { c'1 } >> >>"
    ).score
    signs = group_signs(score, {staff.number: i * 11.0 for i, staff in enumerate(score.staves)})
    braces = [item for item in signs if isinstance(item, Glyph) and item.name == "brace"]
    bracket = [item for item in signs if isinstance(item, Line)]
    assert len(braces) == 2 and braces[0].x == pytest.approx(braces[1].x)
    right = max(brace.x + metrics.box("brace").right * brace.scale for brace in braces)
    assert right <= bracket[0].x1 - bracket[0].width / 2 - 0.5 + 1e-9


def test_nested_group_signs_without_names_stay_inside_layout():
    from euterpes.core.engraving import Glyph, metrics

    score = parse(
        r"\new StaffGroup << "
        r"\new PianoStaff << \new Staff { c'1 } \new Staff { c'1 } >> "
        r"\new Staff { c'1 } >>"
    ).score
    layout = layout_score(score, LayoutOptions(width=90))
    for system in layout.systems:
        signs = [
            item.x + metrics.box("brace").left * item.scale
            for item in system.items
            if isinstance(item, Glyph) and item.name == "brace"
        ]
        signs.extend(
            item.x1 - item.width / 2
            for item in system.items
            if isinstance(item, Line) and item.x1 == item.x2 and item.x1 < system.left
        )
        assert signs and min(signs) >= -1e-9
