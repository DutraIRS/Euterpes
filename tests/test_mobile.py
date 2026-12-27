"""The Android app's facade: plain values and JSON in and out of the core."""

from __future__ import annotations

import json
import re
from fractions import Fraction
from itertools import pairwise
from pathlib import Path

import pytest

from euterpes import i18n, mobile, paths
from euterpes.core import carrier, files, quest
from euterpes.core.editing.armed import ArmedTools
from euterpes.core.engraving import (
    Anchor,
    Curve,
    Glyph,
    LayoutOptions,
    Line,
    Picture,
    Polygon,
    Text,
    TextStyle,
    codepoint,
    layout_score,
)
from euterpes.core.engraving.pages import page_breaks
from euterpes.core.lilypond.extensions import BARS, block_text
from euterpes.core.model import Section
from euterpes.core.take import PlayedKey, SoundEvent, Take, sounded_notes
from euterpes.core.timing import Timeline
from euterpes.mobile_runtime import _translated_tools, state
from euterpes.services import app_practice
from tests.builders import minuet, simple_score


@pytest.fixture
def home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """The app's private folder in a temporary place, and no score open."""
    monkeypatch.setattr(mobile, "_state", mobile._MobileState())
    names = json.loads(mobile.bootstrap(str(tmp_path)))
    assert names["name"] == "Euterpes"
    yield tmp_path
    paths.set_android_home(None)


def test_bootstrap_puts_the_library_in_the_private_folder(home):
    assert paths.default_library_dir() == home / "Euterpes" / "Library"
    assert paths.local_data_dir() == home / "Local"


def test_extracted_domains_share_the_facade_state(home):
    from euterpes.mobile_runtime import state

    assert state() is mobile._state
    mobile.open_text(minuet())
    assert state().opened is mobile._state.opened
    mobile.engrave()
    assert state().laid is mobile._state.laid


def test_the_first_library_holds_the_seed_in_title_case_folders(home):
    tree = json.loads(mobile.library_tree())

    eras = {folder["name"]: folder for folder in tree["folders"]}
    assert {"Antiquity", "Baroque", "Romantic"} <= set(eras)
    seikilos = eras["Antiquity"]["folders"][0]
    assert seikilos["name"] == "Seikilos"
    assert seikilos["path"] == ["antiquity", "seikilos"]
    piece = seikilos["pieces"][0]
    assert piece["slug"] == "seikilos-epitaph"
    assert piece["title"] == "The Epitaph of Seikilos"
    assert "Public domain" in piece["details"]
    folder = home / "Euterpes" / "Library" / "antiquity" / "seikilos" / "seikilos-epitaph"
    assert (folder / "seikilos-epitaph.ly").is_file()
    assert (folder / "seikilos.png").is_file()  # the picture the score names
    assert not (folder / "seikilos-epitaph.wav").exists()


def test_seeding_again_adds_nothing(home):
    mobile.library_tree()
    assert mobile.seed_library(mobile.library()) == 0


def test_opening_a_library_piece_reads_its_text(home):
    opened = json.loads(mobile.open_piece("petzold-minuet-in-g"))

    assert opened["title"]
    assert opened["text"].lstrip().startswith(("\\", "%"))
    assert opened["seconds"] > 0
    assert opened["problems"] == 0


def test_opening_a_missing_piece_says_so(home):
    with pytest.raises(FileNotFoundError):
        mobile.open_piece("no-such-piece")


def test_engraving_needs_an_open_score(home):
    with pytest.raises(RuntimeError):
        mobile.engrave()


def test_an_a4_sheet_holds_the_music_inside_its_margins(home):
    mobile.open_text(minuet())

    sheets = json.loads(mobile.engrave(210, 297, 20))

    assert sheets["width"] == pytest.approx(120.0)
    assert sheets["height"] == pytest.approx(297 / 1.75, abs=0.01)
    margin = 20 / 1.75
    glyphs = [item for page in sheets["pages"] for item in page["items"] if item[0] == "g"]
    assert glyphs
    assert all(margin - 2 <= item[1] <= 120 - margin for item in glyphs)  # a brace pokes out
    assert all(0 < item[2] < sheets["height"] for item in glyphs)
    assert codepoint("gClef") in {item[3] for item in glyphs}


def test_engraved_pages_carry_dress_metadata_for_the_open_score(home):
    mobile.open_text('\\header { title = "A song" composer = "Ada" } { c\'1 }')
    sheets = json.loads(mobile.engrave(148, 210, 12))
    assert (sheets["title"], sheets["composer"], sheets["rims_mm"]) == ("A song", "Ada", [[12] * 4])
    mobile.open_text("{ c'1 }")
    blank = json.loads(mobile.engrave(148, 210, 7))
    assert (blank["title"], blank["composer"], blank["rims_mm"]) == ("", "", [[7] * 4])


def test_the_pages_are_of_the_sheet_and_margins_the_file_sets(home):
    paper = (
        r'\paper { #(set-paper-size "a5") two-sided = ##t inner-margin = 30\mm '
        r"outer-margin = 8\mm top-margin = 25\mm bottom-margin = 12\mm } "
    )
    mobile.open_text(paper + r"\new Staff { " + "c'4 d' e' f' | " * 120 + "}")
    sheets = json.loads(mobile.engrave(210, 297, 20))  # Options' A4 gives way to the file
    space = sheets["space_mm"]
    assert (sheets["width"] * space, sheets["height"] * space) == pytest.approx((148, 210), abs=0.3)
    # inner, then outer: the inner margin has LilyPond's binding offset, 4 mm on A5
    assert sheets["rims_mm"][:2] == [[25, 12, 34, 8], [25, 12, 8, 34]]
    assert len(sheets["pages"]) > 1
    lefts = [
        min(item[1] for item in page["items"] if item[0] == "l") * space
        for page in sheets["pages"][:2]
    ]
    assert lefts == pytest.approx([34, 8], abs=0.5)  # the staff lines begin at the margin

    phone = json.loads(mobile.engrave(100, 170, 6, None, "pages", 0, False, True, "[]", True))
    assert phone["width"] * phone["space_mm"] == pytest.approx(100, abs=0.3)  # kept as it is
    assert phone["rims_mm"][0] == [6] * 4


def test_a_score_reads_what_it_includes_from_its_own_folder(home, tmp_path):
    from euterpes.mobile_runtime import state

    (tmp_path / "tune.ily").write_text("tune = { c'4 d' e' f' }\n", encoding="utf-8")
    text = '\\include "tune.ily"\n\\new Staff \\tune\n'

    mobile.open_text(text, str(tmp_path))
    beside = len(list(state().opened.score.events()))
    mobile.open_text(text)  # with no folder, the include is kept and not read
    alone = len(list(state().opened.score.events()))

    assert (beside, alone) == (4, 0)


def test_a_file_opened_from_storage_reads_the_included_files_the_app_fetched(home, tmp_path):
    from euterpes.mobile_runtime import state

    picked = tmp_path / "song.ly"  # the app's copy of the one file the player chose
    picked.write_text('\\include "parts/tune.ily"\n\\new Staff \\tune\n', encoding="utf-8")
    fetched = tmp_path / "included"
    (fetched / "parts").mkdir(parents=True)

    first = json.loads(mobile.open_file(str(picked), str(fetched)))
    assert first["missing"] == [["parts/tune.ily"]]

    (fetched / "parts" / "tune.ily").write_text("tune = { c'4 d' }\n", encoding="utf-8")
    again = json.loads(mobile.open_file(str(picked), str(fetched)))
    assert again["missing"] == []
    assert len(list(state().opened.score.events())) == 2

    mobile.set_text(picked.read_text(encoding="utf-8") + "% typed\n")
    assert len(list(state().opened.score.events())) == 2  # edits still find them

    mobile.open_draft(picked.read_text(encoding="utf-8"), "", str(fetched))
    assert len(list(state().opened.score.events())) == 2


def test_the_measurer_sets_the_width_of_words(home):
    class Wide:
        def __init__(self) -> None:
            self.asked: list[str] = []

        def width(self, text: str, size: float) -> float:
            self.asked.append(text)
            return len(text) * size

    measurer = Wide()
    mobile.open_text("\\new Staff \\with { instrumentName = \"Flute\" } { c'4 d'4 e'2 }\n")
    mobile.engrave(measurer=measurer)

    assert "Flute" in measurer.asked


def test_the_cursor_runs_through_the_piece_in_time_order(home):
    opened = json.loads(mobile.open_text(minuet()))

    rows = json.loads(mobile.engrave())["cursor"]

    times = [row[0] for row in rows]
    assert times == sorted(times)
    assert times[0] == 0
    assert times[-1] == pytest.approx(opened["seconds"], abs=0.01)
    for before, after in pairwise(rows):
        if before[2] == after[2]:  # the same line: the cursor moves right
            assert after[3] >= before[3]


def test_a_repeat_brings_the_cursor_back():
    score = simple_score(
        "C4:1/4 D4:1/4 E4:1/4 F4:1/4 G4:1",
        play_order=(Section(Fraction(0), Fraction(1)), Section(Fraction(0), Fraction(2))),
        tempo=60,
    )
    layout = layout_score(score, LayoutOptions(width=80))
    sheets = mobile.Sheets(page_breaks(layout, 150), 0.0, 10.0)

    rows = mobile.cursor_table(score, Timeline(score), layout, sheets)

    times = [row[0] for row in rows]
    assert times == sorted(times)
    starts = [row for row in rows if row[3] == rows[0][3]]
    assert [row[0] for row in starts] == [0.0, 4.0]  # the start, then again after one bar
    assert times[-1] == pytest.approx(12.0)


def test_midi_is_written_at_the_tempo_chosen(home, tmp_path):
    mobile.open_text(minuet())
    target = tmp_path / "played.mid"

    whole = json.loads(mobile.write_midi_file(str(target), 100))
    assert target.read_bytes()[:4] == b"MThd"
    half = json.loads(mobile.write_midi_file(str(target), 50))

    assert half["seconds"] == pytest.approx(whole["seconds"] * 2, abs=0.01)
    assert target.read_bytes()[:4] == b"MThd"


@pytest.mark.parametrize(
    ("item", "expected"),
    [
        (
            Glyph(1.0, 2.0, "noteheadBlack", event_id=4, note=1),
            ["g", 1.0, 2.0, codepoint("noteheadBlack"), 1.0, 4, 1],
        ),
        (Line(0.0, 1.0, 2.0, 1.0, 0.13), ["l", 0.0, 1.0, 2.0, 1.0, 0.13, -1]),
        (Polygon(((0.0, 0.0), (1.0, 0.5), (1.0, 1.0))), ["p", -1, 0.0, 0.0, 1.0, 0.5, 1.0, 1.0]),
        (Polygon(((0.0, 0.0), (1.0, 0.5)), event_id=7), ["p", 7, 0.0, 0.0, 1.0, 0.5]),
        (
            Curve((0.0, 0.0), (1.0, 1.0), (2.0, 1.0), (3.0, 0.0), 0.2),
            ["c", 0.0, 0.0, 1.0, 1.0, 2.0, 1.0, 3.0, 0.0, 0.2],
        ),
        (
            Text(5.0, 6.0, "Minuet", 3.0, Anchor.CENTRE, TextStyle.BOLD),
            ["t", 5.0, 6.0, "Minuet", 3.0, "c", "b", 0.0, "", ""],
        ),
        (
            Text(5.0, 6.0, "dolce", 3.0, Anchor.LEFT, TextStyle.BOLD_ITALIC, colour="#ff0000"),
            ["t", 5.0, 6.0, "dolce", 3.0, "l", "x", 0.0, "", "#ff0000"],
        ),
    ],
)
def test_each_primitive_becomes_a_short_list(item, expected):
    assert mobile.primitive_json(item) == expected


def test_a_picture_is_found_beside_the_score_or_left_out(tmp_path):
    (tmp_path / "drawing.png").write_bytes(b"png")
    found = mobile.primitive_json(Picture(1.0, 2.0, 4.0, "drawing.png"), tmp_path)
    missing = mobile.primitive_json(Picture(1.0, 2.0, 4.0, "nowhere.png"), tmp_path)

    assert found == ["i", 1.0, 2.0, 4.0, str(tmp_path / "drawing.png"), "c"]
    assert missing is None


def test_tap_tempo_and_its_word(monkeypatch):
    monkeypatch.setattr(mobile._state, "taps", mobile.TapTempo())
    assert mobile.tap(10.0) == 0.0
    assert mobile.tap(10.5) == pytest.approx(120.0)
    assert mobile.tempo_word(120) == "Allegro"


def test_the_tuner_knows_the_open_strings():
    strings = json.loads(mobile.tuner_strings(440.0))

    low_e = strings["guitar"][0]
    assert (low_e["name"], low_e["octave"]) == ("E", 2)
    assert low_e["hz"] == pytest.approx(82.407, abs=0.001)
    assert json.loads(mobile.note(69, 442.0))["hz"] == pytest.approx(442.0)


def test_the_palette_is_the_desktop_s():
    shown = json.loads(mobile.palette())
    tabs = {group["tab"] for group in shown["groups"]}
    assert tabs == {"write", "marks", "score"}
    commands = [s[0] for g in shown["groups"] for s in g["symbols"]]
    assert "value 2" in commands and "mark staccato" in commands and r"key d \major" in commands
    assert len(shown["keys"]) == 30
    assert "scribble" not in commands


@pytest.mark.parametrize(
    ("code", "name"), [("en", "Half note"), ("ja", "二分音符"), ("ko", "2분음표")]
)
def test_a_tool_is_named_without_its_key_in_every_script(code, name):
    i18n.load(code)
    try:
        groups = json.loads(mobile.palette())["groups"]
        names = {s[0]: s[3] for group in groups for s in group["symbols"]}
    finally:
        i18n.load("en")
    assert names["value 1"] == name


def test_mobile_keeps_note_groups_on_write_and_moves_the_marks():
    groups = {group["caption"]: group for group in json.loads(mobile.palette())["groups"]}
    assert all(groups[name]["tab"] == "write" for name in ("Note", "Rests", "Accidentals"))
    assert "mark caesura" in [s[0] for s in groups["Ornaments"]["symbols"]]
    assert "mark breathe" in [s[0] for s in groups["Strings and winds"]["symbols"]]
    assert all(
        s[0] not in ("mark caesura", "mark breathe") for s in groups["Annotations"]["symbols"]
    )


class _Words:
    def width(self, text, size):
        return len(text) * size * 0.45


@pytest.fixture
def staff(monkeypatch):
    """A score of four notes and a rest, engraved, with nothing armed; and taps on it."""
    monkeypatch.setattr(mobile._state, "tools", ArmedTools())
    return _Staff(r"\relative c' { c4 d e f | g2 r2 }")


class _Staff:
    def __init__(self, written):
        mobile.open_text(written)
        mobile.engrave(210.0, 297.0, 20.0, None)

    def spot(self, index, line=None):
        """Where on the sheet an event's head is; ``line`` half spaces up from its middle."""
        layout, sheets = mobile._state.laid
        event = list(mobile._current().score.events())[index]
        box = next(box for box, event_id, _note in layout.targets if event_id == event.id)
        x = (box.left + box.right) / 2 + sheets.dx(0)
        if line is None:
            return x, (box.top + box.bottom) / 2 + sheets.dy(0)
        return x, layout.systems[0].staff_tops[0] + 2 - line / 2 + sheets.dy(0)

    def done(self, answer):
        read = json.loads(answer)
        if read["changed"]:
            mobile.engrave(210.0, 297.0, 20.0, None)
        return read

    def tool(self, command):
        return self.done(mobile.staff_tool(command))

    def tap(self, index, line=None, hold=False):
        return self.done(mobile.staff_tap(0, *self.spot(index, line), hold))


def test_a_tool_arms_then_marks_each_note_tapped_and_the_same_tool_stops_it(staff):
    armed = staff.tool("mark staccato")
    assert armed["armed"] == "mark staccato" and not armed["changed"]
    assert staff.tap(0)["text"].count("-.") == 1
    done = staff.tap(2)
    assert done["armed"] == "mark staccato" and done["text"].count("-.") == 2
    assert staff.tool("mark staccato")["armed"] is None
    chosen = staff.tap(1)
    assert not chosen["changed"] and len(chosen["chosen"]) == 1 and chosen["sound"] == 62


def test_the_selection_is_never_what_an_armed_tool_changes(staff):
    staff.tap(3)
    armed = staff.tool("sharp")
    assert not armed["changed"] and armed["armed"] == "sharp"
    done = staff.tap(0)
    assert "cis4" in done["text"] and "fis" not in done["text"]


def test_text_left_empty_clears_the_words_above_a_note(staff):
    # The Text box's prompt, as the desktop's: write words, or leave it empty to clear.
    staff.tool("text dolce")
    assert "dolce" in staff.tap(0)["text"]
    staff.tool("text dolce")  # put down
    staff.tool("text ")
    cleared = staff.tap(0)
    assert cleared["changed"] and "dolce" not in cleared["text"]
    assert "\\markup" not in cleared["text"]
    assert not staff.tap(1)["changed"]  # a note with no words keeps none


@pytest.mark.parametrize(
    ("command", "written"),
    [
        ("legato", "c4( d e f)"),
        ("hairpin cresc", r"c4\< d e f\!"),
        ("ottava 1", r"\ottava #1 c4 d e f \ottava #0"),
    ],
)
def test_a_span_tool_marks_from_the_first_note_tapped_to_the_second(staff, command, written):
    staff.tool(command)
    first = staff.tap(3)  # tapped last note first
    assert first["waiting"] and not first["changed"] and first["message"]
    done = staff.tap(0)
    assert written in done["text"] and not done["waiting"] and done["armed"] == command


def test_an_armed_value_writes_into_a_rest_and_rewrites_a_note(staff):
    staff.tool("value 2")
    written = staff.tap(5, line=0)  # a tap on the rest, on the middle line: a B
    assert "g2 b4 r4" in written["text"] and written["sound"] == 71
    staff.tool("value 3")
    assert "c8" in staff.tap(0)["text"]


def test_the_rest_symbol_turns_the_note_tapped_into_a_rest(staff):
    staff.tool("rest")
    staff.tap(1)
    assert [bool(e.notes) for e in mobile._current().score.events()][:3] == [True, False, True]


def test_holding_adds_to_the_selection_and_commands_act_on_it(staff):
    staff.tap(0)
    both = staff.tap(1, hold=True)
    assert len(both["chosen"]) == 2
    assert staff.tool("copy")["message"] == "Copied 2"
    staff.tap(4)
    assert "g2 c,4 d4" in staff.tool("paste")["text"]  # the same two pitches, after the g
    nothing = staff.done(mobile.staff_stop())
    assert nothing["chosen"] == [] and staff.tool("delete")["message"]


def test_a_box_gives_an_armed_tool_every_note_in_it(staff):
    staff.tool("mark accent")
    (left, top), (right, bottom) = staff.spot(0, line=8), staff.spot(2, line=-8)
    done = staff.done(mobile.staff_box(0, left - 0.5, top, right + 0.5, bottom))
    assert done["text"].count("->") == 3


def test_a_tap_takes_the_nearest_note_as_far_as_the_finger_given_reaches(staff):
    x, y = staff.spot(1)
    assert staff.done(mobile.staff_tap(0, x, y + 3.0))["chosen"] == []
    assert len(staff.done(mobile.staff_tap(0, x, y + 3.0, False, 4.0))["chosen"]) == 1


def test_a_note_is_aimed_at_before_it_is_written(staff):
    x, y = staff.spot(4, line=1)
    assert mobile.staff_aim(0, x, y) == "{}"  # no note value in hand: nothing to write
    staff.tool("value 4")
    aimed = json.loads(mobile.staff_aim(0, x + 0.4, y + 0.1))
    assert aimed["name"] == "C5" and aimed["sound"] == 72
    page, at_x, at_y = aimed["ghost"]
    assert at_y == pytest.approx(y, abs=0.01)  # on its line or space, not where the finger is
    assert mobile._current().text == r"\relative c' { c4 d e f | g2 r2 }"
    written = staff.done(mobile.staff_tap(page, at_x, at_y))
    assert written["sound"] == aimed["sound"]  # let go, it is the note that was shown
    assert mobile.staff_aim(0, *staff.spot(0, line=40)) == "{}"  # off the music


def test_a_tap_far_from_the_music_writes_nothing(staff):
    staff.tool("value 2")
    x, y = staff.spot(0, line=40)
    assert not staff.done(mobile.staff_tap(0, x, y))["changed"]


def test_pitch_and_letter_tools_arm_and_change_the_note_tapped_not_the_one_chosen(staff):
    staff.tap(3)  # chosen, and left alone
    armed = staff.tool("up")
    assert armed["armed"] == "up" and not armed["changed"]
    assert "{ d4 d e f" in staff.tap(0)["text"]
    letter = staff.tool("add g")
    assert letter["armed"] == "add g" and not letter["changed"]
    written = staff.tap(3)
    assert "f g4" in written["text"] and written["sound"] == 67


@pytest.mark.parametrize(("command", "word"), [("repeat", "volta"), ("endings", "alternative")])
def test_a_repeat_tool_takes_the_bars_from_the_first_note_tapped_to_the_last(
    monkeypatch, command, word
):
    monkeypatch.setattr(mobile._state, "tools", ArmedTools())
    held = _Staff(r"\relative c' { c1 | d | e | }")
    assert held.tool(command)["armed"] == command
    assert held.tap(0)["waiting"]
    assert word in held.tap(1)["text"]


def _bars(monkeypatch):
    monkeypatch.setattr(mobile._state, "tools", ArmedTools())
    held = _Staff(r"\relative c' { c1 | d | e | }")
    held.tool("bar all")
    return held


def _notes():
    return [e.notes[0].pitch.midi for e in mobile._current().score.events() if e.notes]


def test_what_the_tools_tell_is_in_the_app_s_language(monkeypatch):
    i18n.load("de")
    try:
        monkeypatch.setattr(mobile._state, "tools", _translated_tools())
        held = _Staff(r"\relative c' { c1 | d | e | }")
        held.tool("bar all")
        assert held.tap(1)["message"] == "Takt 2 von 3"
        held.tool("bar all")  # put down
        assert held.tool("mark accent")["message"] == ""
        assert held.tool("mark accent")["message"] == "Nichts aktiv: Ein Tippen wählt aus"
    finally:
        i18n.load("en")


def test_a_bar_tool_shows_its_signs_and_a_tapped_sign_adds_a_bar(monkeypatch):
    held = _bars(monkeypatch)
    marks = json.loads(mobile.staff_marks())
    assert len(marks["handles"]) == 4 and not marks["tint"]
    page, x, y = marks["handles"][1]
    done = held.done(mobile.staff_tap(int(page), x, y))
    assert done["changed"] and len(mobile._current().score.bars) == 4
    assert held.tool("bar all")["armed"] is None
    assert json.loads(mobile.staff_marks()) == {"handles": [], "tint": []}


def test_a_bar_tapped_is_chosen_tinted_and_deleted_or_duplicated(monkeypatch):
    held = _bars(monkeypatch)
    chosen = held.tap(1)
    assert not chosen["changed"] and chosen["message"] == "Bar 2 of 3"
    assert len(json.loads(mobile.staff_marks())["tint"]) == 1
    held.tool("delete")
    assert _notes() == [60, 64]
    held.tap(0)
    held.tool("duplicate")
    assert _notes() == [60, 60, 64]
    held.tap(0)
    held.tool("bar right")
    assert _notes() == [60, 60, 64] and held.tool("bar insert")["changed"]


def test_a_bar_dragged_onto_another_changes_places_with_it(monkeypatch):
    held = _bars(monkeypatch)
    (x, y), (to, _y) = held.spot(0), held.spot(2)
    done = held.done(mobile.staff_bar_drag(0, x, y, to + 0.5, y))
    assert done["changed"] and _notes() == [62, 64, 60]


def test_the_move_tool_drags_a_note_up_and_along(staff):
    assert staff.tool("move")["armed"] == "move"
    (x, y), (_x, _y) = staff.spot(0), staff.spot(1)
    held = json.loads(mobile.staff_drag(0, x, y, x, y - 1.0))  # two half spaces up
    assert held["name"] == "E4" and held["sound"] == 64 and held["ghost"][0] == 0
    moved = staff.done(mobile.staff_drag(0, x, y, x, y - 1.0, True))
    assert moved["text"].startswith(r"\relative c' { e4") and moved["armed"] == "move"
    (x, y), (to, _to_y) = staff.spot(1), staff.spot(3)
    along = staff.done(mobile.staff_drag(0, x, y, to, y, True))
    assert along["changed"] and along["chosen"]
    assert not list(mobile._current().score.events())[1].notes  # a rest where it was


def test_a_note_moved_with_its_selection_carries_it(staff):
    staff.tap(0)
    staff.tap(1, hold=True)
    staff.tool("move")
    x, y = staff.spot(0)
    done = staff.done(mobile.staff_drag(0, x, y, x, y - 0.5, True))
    assert "d4 e e f" in done["text"] and len(done["chosen"]) == 2


def test_text_changed_elsewhere_forgets_the_selection(staff):
    staff.tap(0)
    mobile.set_text(r"\relative c' { c4 d }")
    assert json.loads(mobile.staff_tool("sharp"))["chosen"] == []


def test_typed_text_is_read_again():
    mobile.open_text(r"\relative c' { c4 d }")
    shown = json.loads(mobile.set_text(r"\relative c' { c4 d e }"))
    assert shown["problems"] == 0
    assert len(list(mobile._current().score.events())) == 3


def test_new_starts_from_the_desktop_s_blank_score(home):
    from euterpes.core.lilypond.blank import BLANK_SCORE

    shown = json.loads(mobile.new_score())
    assert shown["text"] == BLANK_SCORE and shown["problems"] == 0
    with pytest.raises(RuntimeError):
        mobile.save_score(BLANK_SCORE)  # a new score has no place yet: it needs a title


def test_a_score_saved_in_the_library_brings_the_files_it_includes(home, tmp_path):
    folder = tmp_path / "included"
    (folder / "parts").mkdir(parents=True)
    (folder / "parts" / "notes.ily").write_text("melody = { c'4 d' }", encoding="utf-8")
    text = '\\include "parts/notes.ily"\n{ \\melody }\n'
    mobile.open_text(text, str(folder))
    owner = json.loads(mobile.save_new(text, "Tune"))["owner"]
    mobile.open_text("{ g'1 }")  # another score is open while the piece is previewed
    items = json.loads(mobile.preview_piece(owner))["pages"][0]["items"]
    assert sum(item[0] == "g" and item[5] >= 0 for item in items) == 2, "both note heads"
    assert json.loads(mobile.open_piece(owner))["missing"] == []
    assert len(list(mobile._current().score.events())) == 2


def test_a_new_score_saved_under_a_title_joins_the_library_at_its_top_and_saves_back(home):
    mobile.new_score()
    saved = json.loads(mobile.save_new("{ c'1 }", "My First Song"))
    assert saved == {"slug": "my-first-song", "title": "My First Song", "owner": "my-first-song"}
    path = home / "Euterpes" / "Library" / "my-first-song" / "my-first-song.ly"
    assert path.read_text(encoding="utf-8") == "{ c'1 }"
    mobile.save_score("{ d'1 }")
    assert path.read_text(encoding="utf-8") == "{ d'1 }"
    tree = json.loads(mobile.library_tree())
    assert "My First Song" in [piece["title"] for piece in tree["pieces"]]
    assert "My Scores" not in [folder["name"] for folder in tree["folders"]]  # no such shelf
    # Opened again from the library, it still saves back where it is.
    assert json.loads(mobile.open_piece("my-first-song"))["own"] is True
    mobile.save_score("{ e'1 }")
    assert path.read_text(encoding="utf-8") == "{ e'1 }"


def test_annotations_are_saved_reopened_and_follow_a_library_rename(home):
    mobile.new_score()
    marks = json.dumps(
        [
            {"number": 1, "kind": "ink", "points": [[4, 5], [6, 7]], "width": 0.2},
            {"number": 2, "kind": "text", "points": [[8, 9]], "text": "first\nsecond"},
        ]
    )
    mobile.save_new("{ c'1 }", "Song", "", marks)
    opened = json.loads(mobile.open_piece("song"))
    assert [item["kind"] for item in opened["annotations"]] == ["ink", "text"]
    assert opened["annotations"][1]["text"] == "first\nsecond"
    mobile.save_score("{ d'1 }", json.dumps(opened["annotations"][:1]))
    mobile.library().rename_piece("song", "New Song")
    renamed = json.loads(mobile.open_piece("new-song"))
    assert [item["number"] for item in renamed["annotations"]] == [1]


def test_marks_saved_before_the_typing_is_read_stay_with_their_notes(home):
    before, after = "{ c'4 d' e' f' }\n", "{ b4 c'4 d' e' f' }\n"

    def note_marked() -> str:
        """The note the mark kept with the open piece is on."""
        opened = json.loads(mobile.open_piece("song"))
        mark = opened["annotations"][0]["anchor"]
        return next(
            opened["text"][event.span.start]
            for event in mobile._state.opened.score.events()
            if event.id == mark
        )

    mobile.open_text(before)
    on_e = [event.id for event in mobile._state.opened.score.events()][2]
    marks = json.dumps([{"number": 1, "kind": "ink", "points": [[0, 0]], "anchor": on_e}])
    mobile.save_new(before, "Song", "", marks)
    assert note_marked() == "e"
    mobile.save_score(after, marks, before)
    assert note_marked() == "e"
    mobile.new_score()
    mobile.library().remove_piece("song")
    mobile.save_new(after, "Song", "", marks, before)
    assert note_marked() == "e"


def test_invalid_annotations_do_not_replace_the_score(home):
    mobile.new_score()
    mobile.save_new("{ c'1 }", "Song", "", "[]")
    with pytest.raises(ValueError):
        mobile.save_score("{ d'1 }", "not json")
    assert json.loads(mobile.open_piece("song"))["text"] == "{ c'1 }"


def test_mobile_annotations_follow_reflow_and_can_be_moved(home):
    mobile.open_text(minuet())
    mobile.engrave(210, 297, 20)
    layout, sheets = mobile._state.laid
    box = next(iter(layout.boxes.values()))
    x = (box.left + box.right) / 2 + sheets.dx(0)
    y = (box.top + box.bottom) / 2 + sheets.dy(0)
    item = json.loads(mobile.annotation_create(1, "ink", 0, json.dumps([[x, y], [x + 2, y + 1]])))
    assert item["anchor"] is not None
    items = json.dumps([item])
    shown = json.loads(mobile.engrave(140, 297, 10, None, "pages", 0, False, True, items))
    mark = shown["annotations"][0]
    moved = json.loads(mobile.annotation_move(json.dumps(item), 3, 2))
    after = json.loads(
        mobile.engrave(140, 297, 10, None, "pages", 0, False, True, json.dumps([moved]))
    )["annotations"][0]
    assert after["points"][0][0] == pytest.approx(mark["points"][0][0] + 3, abs=0.01)
    assert after["points"][0][1] == pytest.approx(mark["points"][0][1] + 2, abs=0.01)
    assert len(json.loads(mobile.engrave_picture(None, items))["annotations"]) == 1


def test_a_mark_stays_with_its_note_through_edits_of_the_text(home):
    before, after = "{ c'4 d' e' f' }\n", "{ b4 c'4 d' e' f' }\n"
    mobile.open_text(before)
    notes = [event.id for event in mobile._state.opened.score.events()]
    marks = json.dumps(
        [
            {"number": 1, "kind": "ink", "points": [[0, 0]], "anchor": notes[2]},
            {"number": 2, "kind": "ink", "points": [[0, 0]]},
        ]
    )
    mobile.set_text(after)
    now = [event.id for event in mobile._state.opened.score.events()]
    assert json.loads(mobile.annotations_follow(before, marks)) == [now[3], None]
    mobile.set_text(before)
    moved = json.dumps([{"number": 1, "kind": "ink", "points": [[0, 0]], "anchor": now[3]}])
    assert json.loads(mobile.annotations_follow(after, moved)) == [notes[2]]


def test_picture_and_svg_include_annotations_outside_the_score(home):
    mobile.open_text("{ c'1 }")
    annotations = json.dumps(
        [
            {
                "number": 1,
                "kind": "ink",
                "points": [[-5, -4], [-2, -3]],
                "colour": "#ff0000",
                "width": 0.4,
                "opacity": 0.5,
            },
            {"number": 2, "kind": "text", "points": [[2, 3]], "text": "a & b\nsecond"},
        ]
    )
    picture = json.loads(mobile.engrave_picture(None, annotations))
    mark = picture["annotations"][0]
    assert mark["points"][0][0] > 0 and mark["points"][0][1] > 0
    svg = mobile.export_svg(_Squares(), None, annotations)
    assert 'stroke="#ff0000"' in svg and 'stroke-opacity="0.5"' in svg
    assert "a &amp; b" in svg and "second" in svg
    assert 'viewBox="-52 -42 ' in svg


def test_a_new_score_goes_in_the_folder_chosen(home):
    mobile.new_score()
    saved = json.loads(mobile.save_new("{ c'1 }", "Étude", "Romantic/My Études"))
    folder = home / "Euterpes" / "Library" / "romantic" / "my-etudes" / saved["slug"]
    assert (folder / f"{saved['slug']}.ly").is_file()


def test_the_library_is_the_player_s_own_so_a_piece_saves_back(home):
    opened = json.loads(mobile.open_piece("seikilos-epitaph"))
    assert opened["own"] is True
    mobile.save_score(opened["text"] + "% mine\n")
    path = mobile.library().path_of("seikilos-epitaph", "ly")
    assert path.read_text(encoding="utf-8").endswith("% mine\n")
    assert (path.parent / "seikilos.png").is_file()  # its picture stays beside it


def test_opening_new_text_does_not_save_over_a_library_piece(home):
    path = mobile.library().path_of("seikilos-epitaph", "ly")
    original = path.read_text(encoding="utf-8")
    mobile.open_piece("seikilos-epitaph")

    mobile.open_text("{ c'1 }")

    with pytest.raises(RuntimeError, match="not in the library"):
        mobile.save_score("{ d'1 }")
    assert path.read_text(encoding="utf-8") == original


def test_editing_a_library_piece_keeps_its_save_target_but_not_its_old_layout(home):
    opened = json.loads(mobile.open_piece("seikilos-epitaph"))
    mobile.engrave()
    assert mobile._state.laid is not None

    mobile.set_text(opened["text"] + "% changed\n")

    assert mobile._state.owner is not None
    assert mobile._state.laid is None
    mobile.save_score(mobile._current().text)
    assert (
        mobile.library().path_of("seikilos-epitaph", "ly").read_text(encoding="utf-8")
        == mobile._current().text
    )


def test_a_new_score_cannot_be_saved_back_before_it_has_a_title(home):
    mobile.new_score()
    with pytest.raises(RuntimeError):
        mobile.save_score("{ c'1 }")
    first = json.loads(mobile.save_new("{ c'1 }", "Song"))
    mobile.new_score()
    again = json.loads(mobile.save_new("{ d'1 }", "Song"))
    assert (first["slug"], again["slug"]) == ("song", "song-2")  # the first is kept


def test_a_lilypond_file_opens_with_its_own_text_unchanged(home, tmp_path):
    source = tmp_path / "air.ly"
    source.write_bytes("﻿% Étude\r\n{ c'1 }\r\n".encode())

    opened = json.loads(mobile.open_file(str(source)))

    assert opened["error"] == ""
    assert opened["text"] == "﻿% Étude\r\n{ c'1 }\r\n"
    assert mobile._current().text == opened["text"]
    with pytest.raises(RuntimeError):
        mobile.save_score("{ d'1 }")  # a file is not a library piece


def test_a_file_that_is_not_utf8_is_refused_and_the_open_score_stays(home, tmp_path):
    mobile.open_piece("seikilos-epitaph")
    before = (mobile._current().text, mobile._state.owner)
    source = tmp_path / "old.ly"
    source.write_bytes("% Étude\n{ c'1 }\n".encode("latin-1"))

    answer = json.loads(mobile.open_file(str(source)))

    assert answer == {"error": "old.ly is not UTF-8 text"}
    assert (mobile._current().text, mobile._state.owner) == before


def test_a_draft_of_a_library_piece_comes_back_saving_to_it(home):
    owner = json.loads(mobile.open_piece("seikilos-epitaph"))["owner"]
    assert owner == "antiquity/seikilos/seikilos-epitaph"
    mobile.new_score()  # the app was closed and started again: nothing of the piece is left

    shown = json.loads(mobile.open_draft("{ d'1 }", owner))

    assert (shown["text"], shown["owner"]) == ("{ d'1 }", owner)
    assert mobile._current().folder == mobile.library().root / owner  # its pictures
    mobile.save_score("{ d'1 }")
    path = mobile.library().path_of("seikilos-epitaph", "ly")
    assert path.read_text(encoding="utf-8") == "{ d'1 }"


@pytest.mark.parametrize("owner", ["", "songs/gone"])
def test_a_draft_with_no_piece_to_go_back_to_asks_for_a_title(home, owner):
    mobile.open_piece("seikilos-epitaph")

    shown = json.loads(mobile.open_draft("{ d'1 }", owner))

    assert shown["owner"] == ""
    with pytest.raises(RuntimeError, match="not in the library"):
        mobile.save_score("{ d'1 }")


def test_a_library_change_says_where_save_now_writes(home):
    def owner(*change):
        return json.loads(mobile.library_change(*change))["owner"]

    mobile.save_new("{ c'1 }", "Tune")
    assert owner("new category", "", "Songs") == "tune"
    assert owner("move", "tune", "songs") == "songs/tune"
    assert owner("rename piece", "songs/tune", "Air") == "songs/air"
    assert owner("remove piece", "antiquity/seikilos/seikilos-epitaph") == "songs/air"
    assert owner("remove piece", "songs/air") == ""
    # Save asks for a title again, and the score goes to the piece it names.
    assert json.loads(mobile.save_new("{ d'1 }", "Air"))["owner"] == "air"
    mobile.save_score("{ e'1 }")


def test_a_save_that_fails_leaves_the_piece_as_it_was(home, monkeypatch):
    opened = json.loads(mobile.open_piece("petzold-minuet-in-g"))
    folder = mobile.library().find("petzold-minuet-in-g")
    before = sorted(file.name for file in folder.iterdir())
    original = (folder / "petzold-minuet-in-g.ly").read_bytes()

    def full(*_args):
        raise OSError("no space left")

    monkeypatch.setattr(files.os, "replace", full)
    with pytest.raises(OSError, match="no space"):
        mobile.save_score(opened["text"] + "% changed\n")

    assert (folder / "petzold-minuet-in-g.ly").read_bytes() == original
    assert sorted(file.name for file in folder.iterdir()) == before  # its PDF too


class _Squares:
    """Every glyph a unit square, for the SVG export."""

    def outline(self, point: int) -> str:
        return "M0 0L1 0L1 -1L0 -1Z"


def test_the_whole_score_as_one_picture_for_a_png(home):
    mobile.open_text(minuet())
    picture = json.loads(mobile.engrave_picture())
    assert picture["width"] >= mobile.PICTURE_WIDTH - 1
    assert len(picture["pages"]) == 1 and picture["pages"][0]["items"]
    assert all(
        0 <= item[2] <= picture["height"] for item in picture["pages"][0]["items"] if item[0] == "g"
    )


def test_svg_musicxml_and_the_notes_to_render(home):
    json.loads(mobile.open_piece("seikilos-epitaph"))
    svg = mobile.export_svg(_Squares())
    assert svg.startswith("<?xml") and 'd="M0 0L1 0L1 -1L0 -1Z"' in svg
    assert "data:image/png;base64," in svg  # the bust, inside the file
    assert "<score-partwise" in mobile.export_musicxml()
    notes = json.loads(mobile.performance_notes())
    assert notes and all(row[0] < row[1] and 0 < row[3] <= 127 for row in notes)
    assert [row[0] for row in notes] == sorted(row[0] for row in notes)


def test_the_metronome_and_count_in_are_written_into_the_midi(tmp_path):
    mobile.open_text("{ \\time 3/4 \\tempo 4 = 60 c'2. d'2. }")
    plain = json.loads(mobile.write_midi_file(str(tmp_path / "plain.mid")))
    assert plain["lead"] == 0 and plain["clicks"] == []

    ticking = json.loads(mobile.write_midi_file(str(tmp_path / "click.mid"), 100, True))
    assert [row[0] for row in ticking["clicks"]] == [0, 1, 2, 3, 4, 5]
    assert [row[2:] for row in ticking["clicks"][:4]] == [[1, 3], [2, 3], [3, 3], [1, 3]]

    counted = json.loads(mobile.write_midi_file(str(tmp_path / "in.mid"), 200, False, 1))
    assert counted["lead"] == 1.5 and counted["seconds"] == 3
    assert [row[0] for row in counted["clicks"]] == [0, 0.5, 1]
    assert b"\x99\x4c" in (tmp_path / "in.mid").read_bytes()  # a wood block, channel 10


def test_instruments_are_added_and_changed():
    mobile.open_text("\\new Staff { c'1 }")
    assert "Flute" in json.loads(mobile.instruments())["instruments"]

    added = json.loads(mobile.add_instrument("Flute"))
    assert added["changed"] and "Flute" in added["text"]
    assert len(json.loads(mobile.instruments())["staves"]) == 2

    assert json.loads(mobile.change_instrument(0, "Cello"))["changed"]
    assert json.loads(mobile.instruments())["staves"][0]["instrument"] == "Cello"


def test_a_staff_is_taken_out_but_never_the_last():
    mobile.open_text("<< \\new Staff { c'1 } \\new Staff { e'1 } >>")
    taken = json.loads(mobile.remove_instrument(1))
    assert taken["changed"] and "e'1" not in taken["text"]
    kept = json.loads(mobile.remove_instrument(0))
    assert not kept["changed"] and kept["message"] == "The score keeps its last staff."


def test_the_range_check_lists_the_notes_outside_and_where():
    mobile.open_text("\\new Staff \\with { instrumentName = \"Flute\" } { c1 c'''1 c1 }")
    checked = json.loads(mobile.range_check(0))
    assert checked["instrument"] == "Flute"
    assert [words for _event, words in checked["notes"]] == ["C3 in bar 1", "C3 in bar 3"]
    assert "2 notes fall outside Flute's range. Tap one to see it." in checked["message"]
    assert json.loads(mobile.range_check(0, "Piano"))["notes"] == []


def test_notes_are_chosen_moved_and_all_chosen_at_once():
    mobile.open_text("\\new Staff { c'4 d' e' f' }")
    all_of_them = json.loads(mobile.staff_command("select all"))
    every = all_of_them["chosen"]
    assert len(every) == 4 and all_of_them["message"] == "4 selected"
    one = json.loads(mobile.staff_choose(json.dumps(every[:1])))
    assert one["chosen"] == every[:1] and one["armed"] is None
    assert one["message"] == "", "one note is lit, and needs no count"
    up = json.loads(mobile.staff_command("up"))
    assert up["changed"] and "{ d'4 d' e' f' }" in up["text"]
    assert "{ d4 d' e' f' }" in json.loads(mobile.staff_command("octave down"))["text"]


def test_titles_are_read_and_written_as_one_edit():
    mobile.open_text('\\header { title = "Old" }\n\\new Staff { c\'1 }')
    rows = json.loads(mobile.titles())
    assert [row[0] for row in rows] == ["dedication", "title", "subtitle", "composer", "opus"]
    assert rows[1][1:] == ["Title", "Old"]
    written = json.loads(mobile.set_score_titles(json.dumps({"title": "New", "composer": "Me"})))
    assert 'title = "New"' in written["text"] and 'composer = "Me"' in written["text"]


def test_an_edit_that_changes_nothing_keeps_the_engraving_taps_are_read_against():
    mobile.open_text('\\header { title = "Same" }\n\\new Staff { c\'1 }')
    mobile.engrave()
    laid = mobile._state.laid
    done = json.loads(mobile.set_score_titles(json.dumps({"title": "Same"})))
    assert not done["changed"] and mobile._state.laid is laid
    kept = json.loads(mobile.remove_instrument(0))  # refused: the last staff stays
    assert not kept["changed"] and mobile._state.laid is laid


def test_solo_leaves_every_other_staff_out(tmp_path):
    mobile.open_text("<< \\new Staff { c'1 } \\new Staff { \\clef bass c1 } >>")
    both, alone = tmp_path / "both.mid", tmp_path / "alone.mid"
    mobile.write_midi_file(str(both))
    mobile.write_midi_file(str(alone), solo=1)

    def sounds(path, pitch):  # a note-on of the pitch, on whichever channel
        return re.search(b"[\x90-\x9f]" + bytes([pitch]), path.read_bytes()) is not None

    assert sounds(both, 60) and sounds(both, 48)
    assert not sounds(alone, 60) and sounds(alone, 48)


def test_the_loop_repeats_the_bars_of_the_chosen_notes():
    mobile.open_text("\\new Staff { \\tempo 4 = 60 c'1 d'1 e'1 f'1 }")
    ids = json.loads(mobile.staff_command("select all"))["chosen"]
    looped = json.loads(mobile.play_loop(json.dumps([ids[2], ids[1]])))
    assert looped == {"first": 2, "last": 3, "start": 4.0, "end": 12.0}
    assert json.loads(mobile.play_loop("[]")) == {}
    # After an edit the loop is found again by its bars, wherever they now fall.
    mobile.open_text("\\new Staff { \\tempo 4 = 60 c'2 c' d'1 e'1 f'1 }")
    again = json.loads(mobile.play_loop("[]", 3, 2))
    assert again == {"first": 2, "last": 3, "start": 4.0, "end": 12.0}
    assert json.loads(mobile.play_loop("[]", 7, 9)) == {}


def test_transposing_by_an_interval_or_to_a_key_of_the_selection_or_the_score():
    mobile.open_text("\\new Staff { \\key c \\major c'4 d' e' f' }")
    offered = json.loads(mobile.transpose_choices())
    assert offered["intervals"][3] == ["Major third", 2, 4]
    assert offered["keys"][offered["key"]][0] == "C major"
    named = [name for name, _fifths in offered["keys"]]
    assert {"B♭ major", "F♯ major"} <= set(named)
    mobile.score_look(json.dumps({"spelling": "german"}))
    try:
        german = [name for name, _fifths in json.loads(mobile.transpose_choices())["keys"]]
        assert {"B major", "H major", "F♯ major"} <= set(german)
    finally:
        mobile.score_look()
    whole = json.loads(mobile.transpose_by(2, 4))
    assert "\\key e \\major e'4 fis' gis' a'" in whole["text"]
    mobile.open_text("\\new Staff { c'4 d' e' f' }")
    first = json.loads(mobile.staff_command("select all"))["chosen"][:1]
    to_g = json.loads(mobile.transpose_to(1, json.dumps(first)))  # the nearest way: down a fourth
    assert "{ g4 d' e' f' }" in to_g["text"]


def test_a_tuning_session_is_charted_and_summed_up():
    mobile.tuning_end()
    shown = json.loads(mobile.tuning_add(json.dumps([[0, 2], [30, -2], [60, -20]])))
    assert len(shown["readings"]) == 3
    assert shown["summary"]["trend"] == -1
    assert json.loads(mobile.tuning_end())["minutes"] == 1
    assert json.loads(mobile.tuning_end()) is None


def test_note_names_put_the_plain_spelling_first():
    names = json.loads(mobile.note_names())
    assert names[60] == ["C4", "B\u266f3"] and len(names) == 128


def test_instrument_names_stay_on_a_narrow_sheet():
    mobile.open_text(r'\new Staff \with { instrumentName = "Double Bass" } { c1 }')
    items = json.loads(mobile.engrave(100.0, 170.0, 6.0))["pages"][0]["items"]
    lines = [
        item for item in items if item[0] == "t" and item[3] in ("Double Bass", "Double", "Bass")
    ]
    assert lines and "".join(item[3].replace(" ", "") for item in lines) == "DoubleBass"
    for name in lines:
        assert name[5] == "r"  # set right: its words end at x and begin their width before it
        assert name[1] - len(name[3]) * 0.45 * 1.7 > 0


def test_the_library_is_searched_as_the_desktop_searches_it(home):
    tree = json.loads(mobile.library_tree("petzold minuet"))
    pieces, pending = [], [tree]
    while pending:
        node = pending.pop()
        pieces += node["pieces"]
        pending += node["folders"]
    assert [piece["slug"] for piece in pieces] == ["petzold-minuet-in-g"]
    assert pieces[0]["path"].endswith("/petzold-minuet-in-g") and pieces[0]["pdf"]


def test_categories_and_pieces_are_made_renamed_moved_and_removed(home):
    mobile.library_tree()

    def done(*change):
        return json.loads(mobile.library_change(*change))["error"]

    assert done("new category", "", "My Songs") == ""
    assert done("new category", "", "My Songs") == "A folder of that name is already there."
    saved = json.loads(mobile.save_new("{ c'1 }", "Tune"))
    assert done("move", saved["slug"], "my-songs") == ""
    assert done("rename category", "my-songs", "Songs") == ""
    mobile.save_score("{ d'1 }")  # the open piece followed both moves
    assert (mobile.library().root / "songs" / "tune" / "tune.ly").read_text() == "{ d'1 }"
    assert done("rename piece", "songs/tune", "Air") == ""
    mobile.save_score("{ e'1 }")
    assert done("remove category", "songs").startswith("The library could not be changed")
    air = next((mobile.library().root / "songs").iterdir()).name
    assert done("remove piece", f"songs/{air}") == ""
    with pytest.raises(RuntimeError):
        mobile.save_score("{ f'1 }")
    assert done("remove category", "songs") == ""


def test_a_file_is_read_and_added_to_the_library(home, tmp_path):
    source = tmp_path / "waltz.ly"
    source.write_text('\\header { composer = "Anna" } { c\'1 }', encoding="utf-8")
    read = json.loads(mobile.read_import(str(source)))
    assert (read["title"], read["composer"]) == ("waltz", "Anna")
    details = {"title": "Waltz", "composer": "Anna", "character": "calm, slow"}
    added = json.loads(mobile.add_piece(read["text"], json.dumps(details), "My Songs"))
    assert added["path"] == "my-songs/anna-waltz"
    shown = json.loads(mobile.preview_piece(added["path"]))
    assert shown["pages"]
    assert "calm, slow" in json.dumps(json.loads(mobile.library_tree("calm")))
    assert json.loads(mobile.read_import(str(tmp_path / "scan.pdf")))["error"]


def test_a_temporary_folder_android_emptied_is_made_again(home, tmp_path, monkeypatch):
    import tempfile

    gone = tmp_path / "cache" / "chaquopy" / "tmp"  # where Chaquopy keeps it, in the cache
    monkeypatch.setattr(tempfile, "tempdir", str(gone))
    added = json.loads(mobile.add_piece("{ c'1 }", json.dumps({"title": "Air"}), "Songs"))
    assert added["path"] == "songs/air"
    assert gone.is_dir()


def test_each_piece_of_a_file_with_several_is_offered(home, tmp_path):
    source = tmp_path / "book.tex"
    source.write_text(
        '\\begin{lilypond}\n\\header { title = "Air" } { c\'1 }\n\\end{lilypond}\n'
        "Then:\n\\begin{lilypond}\n{ d'1 }\n\\end{lilypond}\n",
        encoding="utf-8",
    )
    read = json.loads(mobile.read_import(str(source)))
    assert read["error"] == ""
    assert [piece["title"] for piece in read["pieces"]] == ["Air", "book"]
    assert "c'1" in read["pieces"][0]["text"] and "d'1" in read["pieces"][1]["text"]
    assert (read["text"], read["title"]) == (read["pieces"][0]["text"], "Air")


def test_saving_over_a_piece_drops_the_pdf_that_showed_it_as_it_was(home):
    opened = json.loads(mobile.open_piece("petzold-minuet-in-g"))
    folder = mobile.library().find("petzold-minuet-in-g")
    mobile.save_score(opened["text"])
    assert (folder / "petzold-minuet-in-g.pdf").is_file()
    mobile.save_score(opened["text"] + "% changed\n")
    assert not (folder / "petzold-minuet-in-g.pdf").is_file()


class _Clock:
    def __init__(self):
        self.time = 100.0

    def now(self):
        return self.time


@pytest.fixture
def practice(home, monkeypatch):
    """A practice session on a clock the test moves, over two staves of one bar each."""
    clock = _Clock()
    session = app_practice.Session(home, home / "takes", clock)
    monkeypatch.setattr(mobile._state, "practice", session)
    mobile.open_text(
        r"<< \new Staff { \tempo 4 = 60 c'4 d' e' f' } \new Staff { \clef bass c1 } >>"
    )
    return clock


def _run(**options):
    chosen = {"staves": [0], "mode": "wait", **options}
    return json.loads(mobile.practice_start(json.dumps(chosen)))


def test_the_music_waits_for_each_note_and_judges_what_is_played(practice):
    about = json.loads(mobile.practice_about())
    assert about["parts"][1] == "Staff 2 (bass clef)" and about["first_bar"] == 1
    state = _run()
    assert state["active"] and state["waiting"] and state["hints"] == [60]
    practice.time += 5  # the music has not moved on
    state = json.loads(mobile.practice_tick())
    assert state["position"] == 0 and state["waiting"]
    state = json.loads(mobile.practice_tick("[[61, 90, 0]]"))
    assert state["last"][0] == "wrong"
    for pitch in (60, 62, 64, 65):
        practice.time += 1.1
        state = json.loads(mobile.practice_tick(f"[[{pitch}, 90, 0]]"))
    assert state["summary"]["found"] == 4 and state["summary"]["wrong"] == 1
    practice.time += 10
    state = json.loads(mobile.practice_tick())
    assert not state["active"] and "suggestions" in state
    assert set(state["marks"].values()) == {"wrong", "correct"}


def test_keeping_tempo_calls_unplayed_notes_missed_and_remembers_them(practice):
    state = _run(mode="tempo", count_in=1, percent=50)
    assert state["position"] == -4 and state["percent"] == 50
    practice.time += 30
    state = json.loads(mobile.practice_tick())
    assert not state["active"] and state["summary"]["missed"] == 4
    assert json.loads(mobile.practice_forget())["suggestions"] == []


def test_notes_let_go_too_soon_are_counted_and_cost_half_as_on_the_desktop(practice):
    state = _run(mode="tempo", keys=True)
    assert state["summary"]["short"] == state["summary"]["long"] == 0
    for pitch in (60, 62, 64, 65):  # each on time, let go after a tenth of its second
        json.loads(mobile.practice_tick(f"[[{pitch}, 90, 0]]"))
        practice.time += 0.1
        json.loads(mobile.practice_tick(f"[[{pitch}, 0, 0]]"))
        practice.time += 0.9
    practice.time += 5
    summary = json.loads(mobile.practice_tick())["summary"]
    assert summary["found"] == 4 and summary["short"] == 4 and summary["long"] == 0
    assert summary["accuracy"] == 50


def test_the_pedal_holds_the_keys_let_go_as_on_the_desktop(practice):
    record = {"title": "Two staves", "text": mobile._current().text, "microphone": False}
    _run(mode="tempo", keys=True, record=record)
    json.loads(mobile.practice_tick("[[-1, 1, 0]]"))
    for pitch in (60, 62, 64, 65):
        json.loads(mobile.practice_tick(f"[[-1, 0, 0], [-1, 1, 0], [{pitch}, 90, 0]]"))
        practice.time += 0.1
        json.loads(mobile.practice_tick(f"[[{pitch}, 0, 0]]"))
        practice.time += 0.9
    practice.time += 5
    summary = json.loads(mobile.practice_tick())["summary"]
    assert (summary["found"], summary["wrong"], summary["short"]) == (4, 0, 0)
    session = mobile._state.practice
    keys = session.takes.load(session.keep()).keys  # the recording holds the keys alone
    assert {key.pitch for key in keys} == {60, 62, 64, 65}


def test_a_loop_repeats_and_speeds_up_until_stopped(practice):
    loop = {"from": 1, "to": 1, "slower": True, "start": 50, "step": 25}
    state = _run(mode="tempo", loop=loop)
    assert state["percent"] == 50
    for _step in range(100):
        practice.time += 0.1
        state = json.loads(mobile.practice_tick())
    assert state["active"] and state["percent"] == 75
    assert not json.loads(mobile.practice_stop())["active"]


def test_the_practiced_staff_is_left_out_of_the_sound(practice, tmp_path):
    mobile.write_midi_file(str(tmp_path / "all.mid"))
    mobile.write_midi_file(str(tmp_path / "rest.mid"), 100, False, 0, "[0]")
    assert (tmp_path / "rest.mid").stat().st_size < (tmp_path / "all.mid").stat().st_size


def test_notes_sung_into_the_microphone_are_judged(practice):
    _run(octave_free=True)

    def sing(hertz):
        frames = [[0.2 - step * 0.02, hertz, 0.2] for step in range(5)]
        practice.time += 1.1  # the music has got to the note: notes struck before are ignored
        return json.loads(mobile.practice_tick("[]", json.dumps(frames)))

    sing(130.8)  # C3: any octave counts
    state = sing(293.7)
    assert state["summary"]["found"] == 2 and state["summary"]["wrong"] == 0


def test_the_input_delay_is_measured_from_taps_with_the_clicks():
    few = json.loads(mobile.practice_calibration(json.dumps([0.65, 1.25])))
    assert few == {"counted": 2, "delay_ms": None}
    enough = json.loads(mobile.practice_calibration(json.dumps([0.65, 1.25, 1.86, 2.45])))
    assert enough == {"counted": 4, "delay_ms": 50}


def test_played_notes_and_note_lengths_are_placed_on_the_sheets(practice):
    mobile.engrave()
    bars = json.loads(mobile.practice_bars())
    assert len(bars) >= 4
    for _event, _page, left, top, right, bottom in bars:
        assert right > left
        assert bottom - top == pytest.approx(1.0, abs=0.1)  # as thick as a note head is high
    met = {left for _event, _page, left, *_ in bars}
    assert sum(right in met for *_, right, _bottom in bars) >= 2, "a bar ends on the next one"
    state = _run()
    assert state["sounding"] if state["position"] >= 0 else "sounding" not in state
    practice.time += 0.5
    state = json.loads(mobile.practice_tick("[[84, 90, 0]]"))  # C6: far above the staff
    page, x, y, _end, ledger = state["shadow"][0]
    assert page == 0 and x > 0 and y > 0 and ledger == 1
    assert state["sounding"]


def test_a_recorded_run_is_kept_watched_and_deleted(practice, tmp_path):
    record = {"title": "Two staves", "text": mobile._current().text, "microphone": True}
    _run(record=record)
    for pitch in (60, 61, 62):
        practice.time += 1.1  # each note is struck once the music has got to it
        mobile.practice_tick(f"[[{pitch}, 90, 0]]")
    mobile.practice_stop()
    sound = tmp_path / "heard.wav"
    sound.write_bytes(b"RIFF")
    # The recording is as long as the run: three notes, 1.1 s each.
    assert json.loads(mobile.practice_keep(str(sound), 3.3)) is True
    assert not sound.exists()  # moved beside the take

    (found,) = json.loads(mobile.recordings())
    assert found["name"] == "Two staves" and found["duration"] > 1
    shown = json.loads(mobile.recording_open(found["folder"], 210.0, 297.0, _Words()))
    assert shown["sheets"]["pages"] and shown["mistakes"][0]["verdict"] == "wrong"
    later = json.loads(mobile.recording_show(found["duration"], 0))
    assert "correct" in later["marks"].values() or "wrong" in later["marks"].values()
    assert later["judged"] and later["shadow"]
    heard = json.loads(mobile.recording_sound(found["folder"]))
    assert heard["microphone"].endswith("microphone.wav") and heard["offset"] == pytest.approx(0)
    mobile.recording_rename(found["folder"], "My best")
    assert json.loads(mobile.recordings())[0]["name"] == "My best"
    mobile.recording_delete(found["folder"])
    assert json.loads(mobile.recordings()) == []
    with pytest.raises(ValueError):
        mobile.recording_delete("../..")


def test_the_notes_of_a_take_pair_their_beginnings_and_ends():
    take = Take(
        "t",
        "now",
        "",
        (0,),
        "wait",
        10.0,
        sounds=(
            SoundEvent(1.0, "on", 60, 90, 1),
            SoundEvent(2.0, "off", 60, 0, 1),
            SoundEvent(3.0, "on", 62, 90, 1),
            SoundEvent(4.0, "silence"),
        ),
        keys=(PlayedKey(5.0, 64, 80),),
    )
    assert sounded_notes(take, True) == (
        (1.0, 2.0, 60, 90),
        (3.0, 4.0, 62, 90),
        (5.0, 10.0, 64, 80),
    )
    assert len(sounded_notes(take, False)) == 2


def test_the_options_of_the_score_change_how_it_is_engraved_and_named() -> None:
    mobile.open_text("\\relative c' { cis4 d e f | g1 | }")
    plain = json.loads(mobile.engrave())
    mobile.score_look(
        json.dumps({"line_space": 20.0, "accidentals": True, "names": True, "spelling": "solfege"})
    )
    try:
        aided = json.loads(mobile.engrave())
        keys = {key for _event, _note, key in aided["tints"]}
        assert plain["tints"] == []
        assert {"sharp", "name:D", "name:G"} <= keys
        assert json.loads(mobile.note(62))["name"] == "Re"
        assert json.loads(mobile.note_names())[60][0] == "Do4"
    finally:
        mobile.score_look()
    assert json.loads(mobile.note(62))["name"] == "D"


def test_an_exported_file_carries_the_score_and_says_what_it_loses(tmp_path: Path) -> None:
    mobile.open_text("\\relative c' { c4( d) e f | }")
    assert "slurs" in " ".join(json.loads(mobile.export_losses("midi")))
    written = tmp_path / "piece.mid"
    mobile.write_midi_file(str(written), 100)
    assert mobile.export_carry(str(written))
    assert carrier.extract_file(written) == "\\relative c' { c4( d) e f | }"
    assert not mobile.export_carry(str(tmp_path / "piece.pdf"))


def _sung(monkeypatch, written):
    monkeypatch.setattr(mobile._state, "tools", ArmedTools())
    return _Staff(written)


def test_lyrics_arm_open_a_box_on_the_note_tapped_and_go_note_by_note(monkeypatch):
    held = _sung(monkeypatch, r"\new Staff { c'4 d'4( e'4) f'4 }")
    armed = held.tool("lyrics")
    assert armed["armed"] == "lyrics" and armed["entry"] is None
    first = held.tap(0)
    assert first["armed"] is None and first["entry"]["text"] == "" and not first["changed"]
    assert json.loads(mobile.staff_entry_place())[0] == 0
    joined = held.done(mobile.staff_word("hel", True, 1))
    assert joined["changed"] and joined["entry"]["text"] == ""
    assert first["message"].startswith("Type the syllable") and joined["message"] == ""
    last = held.done(mobile.staff_word("lo", False, 1))
    assert "hel -- lo" in last["text"]
    assert last["entry"]["event"] != joined["entry"]["event"]
    back = held.done(mobile.staff_word("", False, -1))
    assert back["entry"]["text"] == "lo" and not back["changed"]
    closed = held.done(mobile.staff_word("low", False, 0))
    assert closed["entry"] is None and "hel -- low" in closed["text"]
    assert json.loads(mobile.staff_entry_place()) == []


def test_a_chord_name_is_typed_on_the_note_tapped(monkeypatch):
    held = _sung(monkeypatch, r"\new Staff { c'4 d'4 }")
    held.tool("chord")
    assert held.tap(1)["entry"]["kind"] == "chord"
    written = held.done(mobile.staff_word("Am7", False, 0))
    assert r"\markup { Am7 }" in written["text"] and written["entry"] is None
    held.tool("chord")
    assert held.tap(1)["entry"]["text"] == "Am7"
    assert held.done(mobile.staff_stop())["entry"] is None


def _quest(action, argument="", wide=False):
    return json.loads(mobile.quest_do(action, argument, wide))


def test_the_adventure_is_offered_once_and_keeps_its_progress():
    first = _quest("load")
    assert first["card"]["kind"] == "offer"
    assert Path(first["card"]["image"]).is_file()
    declined = _quest("decline")
    assert declined["card"] is None and declined["saved"]["state"] == "declined"
    assert "Options" in declined["message"]
    assert _quest("load", json.dumps(declined["saved"]))["card"] is None
    assert _quest("open")["card"]["kind"] == "offer"
    begun = _quest("begin")
    assert begun["card"]["chapter"] == "silence" and begun["under_way"]
    again = _quest("load", json.dumps(begun["saved"]))
    assert again["card"]["chapter"] == "silence", "one under way comes back by itself"


def test_the_adventure_speaks_the_phone_language(home):
    """Bootstrap takes the app's locale; the cards come back translated, with no mojibake."""
    try:
        mobile.bootstrap(str(home), "it_IT")
        offer = _quest("load")["card"]
        assert offer["kicker"] == "Un'avventura opzionale · circa 10 minuti"
        assert offer["primary"][0] == "Inizia l'avventura"
        chapter = _quest("begin")["card"]
        assert chapter["kicker"] == "Capitolo 1 di 11" or "11" in chapter["kicker"]
        assert chapter["task"] != quest_words_english(chapter["chapter"])
        assert not any("Â" in text or "â" in text for text in (offer["kicker"], chapter["hint"]))
    finally:
        mobile.bootstrap(str(home), "en")


def quest_words_english(chapter):
    from euterpes.mobile_quest import QUEST_WORDS

    return QUEST_WORDS[chapter][0]


def test_every_chapter_of_the_adventure_has_words_and_can_be_solved():
    values = {"on": (False, True), "changed": (1, 2), "grew": (0, 1, 0)}
    _quest("load")
    shown = _quest("begin")
    for stage in quest.STAGES:
        card = shown["card"]
        assert card["chapter"] == stage.key
        assert card["task"] and card["hint"] and Path(card["image"]).is_file()
        assert _quest("show", wide=True)["card"]["hint"]
        for value in values[stage.rule]:
            shown = _quest("check", json.dumps(value))
        assert stage.key in shown["saved"]["clues"], stage.key
        if shown["card"]["kind"] == "clue":
            shown = _quest("proceed")
    assert shown["card"]["kind"] == "end" and shown["saved"]["state"] == "finished"
    assert shown["card"]["kicker"] == "You learned 11 skills of 11"
    assert _quest("finish")["card"] is None


def test_a_chapter_can_be_skipped_and_the_adventure_paused_and_restarted():
    _quest("load")
    _quest("begin")
    skipped = _quest("skip")
    assert skipped["card"]["chapter"] == "feather"
    assert skipped["card"]["dots"][:2] == ["skipped", "current"]
    paused = _quest("pause")
    assert paused["card"] is None and paused["saved"]["state"] == "paused"
    assert _quest("load", json.dumps(paused["saved"]))["card"] is None
    assert _quest("open")["card"]["chapter"] == "feather"
    restarted = _quest("restart")
    assert restarted["card"]["kind"] == "offer" and restarted["saved"]["clues"] == []


LONG = """\\header { title = "Long" }
\\relative c' { c4 d e f | g a b c | \\key d \\major d c b a | g f e d |
  \\time 3/4 c e g | c2. | c,4 d e | f g a | b c d | c2. }
"""


def test_annotations_in_margins_stay_on_their_page_and_move_between_pages():
    mobile.open_text(LONG)
    initial = json.loads(mobile.engrave(100, 60, 5))
    assert len(initial["pages"]) > 1
    item = json.loads(mobile.annotation_create(1, "ink", 1, "[[3, 1]]"))
    assert item["anchor"] is not None
    shown = json.loads(
        mobile.engrave(100, 60, 5, None, "pages", 0, False, True, json.dumps([item]))
    )["annotations"][0]
    assert shown["pane"] == 1
    assert shown["points"][0] == pytest.approx([3, 1], abs=0.01)
    moved = json.loads(mobile.annotation_move(json.dumps(item), 0, 0, 1, 0))
    shown = json.loads(
        mobile.engrave(100, 60, 5, None, "pages", 0, False, True, json.dumps([moved]))
    )["annotations"][0]
    assert shown["pane"] == 0
    assert shown["points"][0] == pytest.approx([3, 1], abs=0.01)


@pytest.mark.parametrize("view", ["pages", "scroll", "follow"])
def test_a_mark_shows_where_the_app_drew_it_and_where_it_was_moved(view):
    """The app changes the marks it shows by itself; the next engraving shows the same."""

    def shown(item):
        marks = json.dumps([item])
        made = json.loads(mobile.engrave(100, 60, 5, None, view, 0, False, True, marks))
        return made["annotations"][0]

    mobile.open_text(LONG)
    pages = len(json.loads(mobile.engrave(100, 60, 5, None, view))["pages"])
    for page in range(pages):
        for x, y in ((3, 1), (20, 12), (1, 30)):
            item = json.loads(mobile.annotation_create(1, "ink", page, f"[[{x}, {y}], [{x}, 9]]"))
            assert item["pane"] == page
            assert shown(item)["pane"] == page
            assert shown(item)["points"][0] == pytest.approx([x, y], abs=0.01)
            onto = (page + 1) % pages
            moved = json.loads(mobile.annotation_move(json.dumps(item), 2.5, -3, page, onto))
            assert shown(moved)["pane"] == onto
            assert shown(moved)["points"][0] == pytest.approx([x + 2.5, y - 3], abs=0.01)


def _view(**choices):
    mobile.open_text(LONG)
    return json.loads(mobile.engrave(100.0, 400.0, 5.0, **choices))


def test_the_scroll_view_is_one_sheet_of_lines_as_wide_as_asked():
    pages = _view()
    narrow, wide = _view(view="scroll", line=40.0), _view(view="scroll", line=200.0)
    assert pages["view"] == "pages" and narrow["view"] == "scroll"
    assert len(narrow["pages"]) == 1 and narrow["signs"] == []
    assert narrow["height"] > wide["height"], "narrower lines make a taller strip"
    assert wide["width"] > narrow["width"]
    assert any("Long" in item for item in narrow["pages"][0]["items"]), "the title is kept"
    assert {row[1] for row in narrow["cursor"]} == {0.0}
    assert len({row[2] for row in narrow["cursor"]}) > 1, "several lines"


def test_the_follow_view_is_one_endless_line_with_its_signs_to_hold():
    shown = _view(view="follow")
    assert len(shown["pages"]) == 1 and {row[2] for row in shown["cursor"]} == {0.0}
    assert shown["width"] > shown["height"] * 4
    assert not any("Long" in item for item in shown["pages"][0]["items"]), "no title"
    signs = shown["signs"]
    assert len(signs) == 3, "the first bar's, then the new key's and the new time's"
    assert signs[0]["from"] == 0.0
    assert [held["from"] for held in signs] == sorted(held["from"] for held in signs)
    assert all(held["items"] and held["right"] > 0 for held in signs)


def test_constant_speed_gives_equal_times_equal_room():
    rows = _view(view="follow", constant=True)["cursor"]
    speeds = {
        round((after[3] - before[3]) / (after[0] - before[0]), 0)
        for before, after in pairwise(rows)
        if after[0] - before[0] > 0.1 and after[6] == before[6]
    }
    assert len(speeds) == 1, speeds


def test_engraving_for_a_file_leaves_the_sheets_shown_alone():
    mobile.open_text(LONG)
    mobile.engrave(100.0, 400.0, 5.0, view="follow")
    shown = mobile._state.laid
    mobile.engrave(210.0, 297.0, 20.0, keep=False)
    assert mobile._state.laid is shown
    with pytest.raises(ValueError, match="no such view"):
        mobile.engrave(view="spiral")


def test_a_rendering_is_encoded_as_an_mp3(tmp_path):
    pytest.importorskip("lameenc")
    sound = tmp_path / "sound.pcm"
    sound.write_bytes(b"\x00\x10\x00\xf0" * 22050)
    target = tmp_path / "sound.mp3"
    assert mobile.encode_mp3(str(sound), str(target), 44100) == ""
    written = target.read_bytes()
    assert written[0] == 0xFF and written[1] & 0xE0 == 0xE0, "an MPEG audio frame"
    assert 0 < len(written) < 100_000


def test_a_piece_the_user_deleted_stays_deleted_and_a_new_one_is_added(home):
    mobile.library_tree()
    shelf = mobile.library()
    folder = shelf.find("seikilos-epitaph")
    import shutil

    shutil.rmtree(folder)
    assert mobile.seed_library(shelf) == 0 and shelf.find("seikilos-epitaph") is None

    record = shelf.root.parent / mobile.OFFERED_FILE
    offered = json.loads(record.read_text(encoding="utf-8"))
    record.write_text(json.dumps([s for s in offered if s != "petzold-minuet-in-g"]))
    shutil.rmtree(shelf.find("petzold-minuet-in-g"))
    assert mobile.seed_library(shelf) == 1
    assert shelf.find("petzold-minuet-in-g") is not None
    assert shelf.find("seikilos-epitaph") is None


def test_a_recording_decoded_to_wav_is_listened_to_as_the_desktop_listens(
    home, tmp_path, monkeypatch
):
    import wave

    import numpy as np

    from euterpes.adapters import sound_files

    monkeypatch.setattr(sound_files, "_miniaudio", lambda: None)  # none on the phone
    rate = 44100  # the app writes the WAV at the recording's own rate
    notes = [261.63, 293.66, 329.63, 349.23] * 2  # C D E F, twice, half a second each
    times = np.arange(int(rate * 0.5)) / rate
    fade = np.minimum(1, np.minimum(times, times[::-1]) * 40)
    samples = np.concatenate([0.4 * np.sin(2 * np.pi * pitch * times) * fade for pitch in notes])
    source = tmp_path / "decoded" / "hum.wav"
    source.parent.mkdir()
    with wave.open(str(source), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(rate)
        out.writeframes((samples * 32767).astype(np.int16).tobytes())
    read = json.loads(mobile.read_import(str(source)))
    assert read["error"] == ""
    assert read["title"] == "hum"
    assert re.search(r"\\fixed c' \{.*c4 d e f \|\s*c d e f \|", read["text"], re.DOTALL)
    refused = json.loads(mobile.read_import(str(tmp_path / "hum.mp3")))["error"]
    assert refused  # the app decodes it to WAV first


def test_mei_and_abc_are_read_on_the_phone_too(home, tmp_path):
    tune = tmp_path / "jig.abc"
    tune.write_text("X:1\nT:Jig\nM:6/8\nK:G\nGAB cde|\n", encoding="utf-8")
    read = json.loads(mobile.read_import(str(tune)))
    assert (read["error"], read["title"]) == ("", "Jig")


def test_a_page_measured_for_paper_is_set_afresh_on_a_phone(home):
    r"""A scan says where its bars stand on its sheet: a phone's strip is far narrower."""
    bar = "c''4 d'' e'' f'' | "
    music = (r'\autoBreaksOff \euterpes-bars "30 60 90 110" ' + bar * 4 + r"\break ") * 2
    text = '\\version "2.26.0"\n' + block_text([BARS]) + "\n{ " + music + "}\n"
    mobile.open_text(text)

    def lines(phone):
        mobile.engrave(100.0, 170.0, 6.0, phone=phone)
        layout, _sheets = state().laid
        return [len(system.bars) for system in layout.systems]

    assert lines(phone=False) == [4, 4]
    assert sum(lines(phone=True)) == 8
    assert max(lines(phone=True)) < 4
