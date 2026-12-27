"""Qt-free JSON facade for Android (Chaquopy calls it from Kotlin).

Implementations live in focused internal modules. Keep this module as the stable import surface:
it re-exports what the app calls and nothing private, but ``_current``, the open piece the tests
look into.
"""

from __future__ import annotations

from euterpes.core import quest as quest
from euterpes.core.editing.armed import ArmedTools as ArmedTools
from euterpes.core.engraving import Layout as Layout
from euterpes.core.metronome import TapTempo as TapTempo
from euterpes.core.model import Score as Score
from euterpes.core.take import Take as Take
from euterpes.core.timing import Timeline as Timeline
from euterpes.core.tuning import TuningLog as TuningLog
from euterpes.mobile_editing import (
    FINGER_REACH as FINGER_REACH,
)
from euterpes.mobile_editing import (
    LEDGER_REACH as LEDGER_REACH,
)
from euterpes.mobile_editing import (
    SOON as SOON,
)
from euterpes.mobile_editing import (
    add_instrument as add_instrument,
)
from euterpes.mobile_editing import (
    change_instrument as change_instrument,
)
from euterpes.mobile_editing import (
    event_text as event_text,
)
from euterpes.mobile_editing import (
    extract_instrument_part as extract_instrument_part,
)
from euterpes.mobile_editing import (
    instruments as instruments,
)
from euterpes.mobile_editing import (
    move_instrument as move_instrument,
)
from euterpes.mobile_editing import (
    palette as palette,
)
from euterpes.mobile_editing import (
    range_check as range_check,
)
from euterpes.mobile_editing import (
    remove_instrument as remove_instrument,
)
from euterpes.mobile_editing import (
    rename_instrument as rename_instrument,
)
from euterpes.mobile_editing import (
    set_score_titles as set_score_titles,
)
from euterpes.mobile_editing import (
    set_text as set_text,
)
from euterpes.mobile_editing import staff_aim as staff_aim
from euterpes.mobile_editing import (
    staff_bar_drag as staff_bar_drag,
)
from euterpes.mobile_editing import (
    staff_box as staff_box,
)
from euterpes.mobile_editing import (
    staff_choose as staff_choose,
)
from euterpes.mobile_editing import (
    staff_command as staff_command,
)
from euterpes.mobile_editing import (
    staff_drag as staff_drag,
)
from euterpes.mobile_editing import (
    staff_entry_place as staff_entry_place,
)
from euterpes.mobile_editing import (
    staff_marks as staff_marks,
)
from euterpes.mobile_editing import (
    staff_stop as staff_stop,
)
from euterpes.mobile_editing import staff_tap as staff_tap
from euterpes.mobile_editing import (
    staff_tool as staff_tool,
)
from euterpes.mobile_editing import (
    staff_word as staff_word,
)
from euterpes.mobile_editing import (
    text_event as text_event,
)
from euterpes.mobile_editing import (
    titles as titles,
)
from euterpes.mobile_editing import (
    transpose_by as transpose_by,
)
from euterpes.mobile_editing import (
    transpose_choices as transpose_choices,
)
from euterpes.mobile_editing import (
    transpose_to as transpose_to,
)
from euterpes.mobile_games import dictation_aim as dictation_aim
from euterpes.mobile_games import (
    dictation_check as dictation_check,
)
from euterpes.mobile_games import (
    dictation_choices as dictation_choices,
)
from euterpes.mobile_games import (
    dictation_clear as dictation_clear,
)
from euterpes.mobile_games import (
    dictation_command as dictation_command,
)
from euterpes.mobile_games import (
    dictation_engrave as dictation_engrave,
)
from euterpes.mobile_games import (
    dictation_first_note as dictation_first_note,
)
from euterpes.mobile_games import (
    dictation_midi as dictation_midi,
)
from euterpes.mobile_games import (
    dictation_new as dictation_new,
)
from euterpes.mobile_games import (
    dictation_redo as dictation_redo,
)
from euterpes.mobile_games import (
    dictation_stop as dictation_stop,
)
from euterpes.mobile_games import dictation_tap as dictation_tap
from euterpes.mobile_games import (
    dictation_tool as dictation_tool,
)
from euterpes.mobile_games import (
    dictation_undo as dictation_undo,
)
from euterpes.mobile_games import (
    game_choices as game_choices,
)
from euterpes.mobile_games import (
    game_engrave as game_engrave,
)
from euterpes.mobile_games import (
    game_leave as game_leave,
)
from euterpes.mobile_games import (
    game_midi as game_midi,
)
from euterpes.mobile_games import (
    game_new as game_new,
)
from euterpes.mobile_games import (
    game_start as game_start,
)
from euterpes.mobile_games import (
    game_stop as game_stop,
)
from euterpes.mobile_games import (
    game_tempo as game_tempo,
)
from euterpes.mobile_games import (
    game_tick as game_tick,
)
from euterpes.mobile_library import (
    OFFERED_FILE as OFFERED_FILE,
)
from euterpes.mobile_library import (
    SEED_DIR as SEED_DIR,
)
from euterpes.mobile_library import (
    SEED_FORMATS as SEED_FORMATS,
)
from euterpes.mobile_library import (
    _current as _current,
)
from euterpes.mobile_library import (
    add_piece as add_piece,
)
from euterpes.mobile_library import (
    bootstrap as bootstrap,
)
from euterpes.mobile_library import (
    library as library,
)
from euterpes.mobile_library import (
    library_change as library_change,
)
from euterpes.mobile_library import (
    library_tree as library_tree,
)
from euterpes.mobile_library import (
    new_score as new_score,
)
from euterpes.mobile_library import (
    open_draft as open_draft,
)
from euterpes.mobile_library import (
    open_file as open_file,
)
from euterpes.mobile_library import (
    open_piece as open_piece,
)
from euterpes.mobile_library import (
    open_text as open_text,
)
from euterpes.mobile_library import (
    preview_piece as preview_piece,
)
from euterpes.mobile_library import (
    read_import as read_import,
)
from euterpes.mobile_library import (
    save_new as save_new,
)
from euterpes.mobile_library import (
    save_score as save_score,
)
from euterpes.mobile_library import (
    scan_picture as scan_picture,
)
from euterpes.mobile_library import (
    seed_library as seed_library,
)
from euterpes.mobile_practice import (
    play_loop as play_loop,
)
from euterpes.mobile_practice import (
    practice_about as practice_about,
)
from euterpes.mobile_practice import (
    practice_bars as practice_bars,
)
from euterpes.mobile_practice import (
    practice_calibration as practice_calibration,
)
from euterpes.mobile_practice import (
    practice_forget as practice_forget,
)
from euterpes.mobile_practice import (
    practice_keep as practice_keep,
)
from euterpes.mobile_practice import (
    practice_leave as practice_leave,
)
from euterpes.mobile_practice import (
    practice_start as practice_start,
)
from euterpes.mobile_practice import (
    practice_stop as practice_stop,
)
from euterpes.mobile_practice import (
    practice_tick as practice_tick,
)
from euterpes.mobile_practice import (
    recording_delete as recording_delete,
)
from euterpes.mobile_practice import (
    recording_open as recording_open,
)
from euterpes.mobile_practice import (
    recording_rename as recording_rename,
)
from euterpes.mobile_practice import (
    recording_show as recording_show,
)
from euterpes.mobile_practice import (
    recording_sound as recording_sound,
)
from euterpes.mobile_practice import (
    recordings as recordings,
)
from euterpes.mobile_practice import (
    write_midi_file as write_midi_file,
)
from euterpes.mobile_quest import (
    QUEST_WORDS as QUEST_WORDS,
)
from euterpes.mobile_quest import (
    quest_do as quest_do,
)
from euterpes.mobile_recording import (
    Recording as Recording,
)
from euterpes.mobile_recording import (
    record_cancel as record_cancel,
)
from euterpes.mobile_recording import (
    record_start as record_start,
)
from euterpes.mobile_recording import (
    record_stop as record_stop,
)
from euterpes.mobile_recording import (
    record_tick as record_tick,
)
from euterpes.mobile_runtime import MobileState as _MobileState
from euterpes.mobile_runtime import bind_state
from euterpes.mobile_score import (
    FOLLOW as FOLLOW,
)
from euterpes.mobile_score import (
    MP3_KBPS as MP3_KBPS,
)
from euterpes.mobile_score import (
    PAGES as PAGES,
)
from euterpes.mobile_score import (
    PICTURE_WIDTH as PICTURE_WIDTH,
)
from euterpes.mobile_score import (
    SCROLL as SCROLL,
)
from euterpes.mobile_score import (
    STAFF_SPACE_MM as STAFF_SPACE_MM,
)
from euterpes.mobile_score import (
    STRIP_RIM as STRIP_RIM,
)
from euterpes.mobile_score import (
    VIEWS as VIEWS,
)
from euterpes.mobile_score import (
    Measurer as Measurer,
)
from euterpes.mobile_score import (
    Outliner as Outliner,
)
from euterpes.mobile_score import (
    Paper as Paper,
)
from euterpes.mobile_score import (
    ScoreLook as ScoreLook,
)
from euterpes.mobile_score import (
    Sheets as Sheets,
)
from euterpes.mobile_score import (
    annotation_create as annotation_create,
)
from euterpes.mobile_score import (
    annotation_move as annotation_move,
)
from euterpes.mobile_score import (
    annotations_follow as annotations_follow,
)
from euterpes.mobile_score import (
    cursor_table as cursor_table,
)
from euterpes.mobile_score import (
    encode_mp3 as encode_mp3,
)
from euterpes.mobile_score import (
    engrave as engrave,
)
from euterpes.mobile_score import (
    engrave_picture as engrave_picture,
)
from euterpes.mobile_score import (
    export_carry as export_carry,
)
from euterpes.mobile_score import (
    export_losses as export_losses,
)
from euterpes.mobile_score import (
    export_musicxml as export_musicxml,
)
from euterpes.mobile_score import (
    export_svg as export_svg,
)
from euterpes.mobile_score import (
    find_picture as find_picture,
)
from euterpes.mobile_score import (
    held_signs as held_signs,
)
from euterpes.mobile_score import (
    latex_page as latex_page,
)
from euterpes.mobile_score import (
    performance_notes as performance_notes,
)
from euterpes.mobile_score import (
    primitive_json as primitive_json,
)
from euterpes.mobile_score import (
    score_look as score_look,
)
from euterpes.mobile_sound import (
    cancel_sound as cancel_sound,
)
from euterpes.mobile_sound import (
    key_sounds as key_sounds,
)
from euterpes.mobile_sound import (
    prepare_sound as prepare_sound,
)
from euterpes.mobile_sound import (
    render_sound as render_sound,
)
from euterpes.mobile_sound import (
    sound_progress as sound_progress,
)
from euterpes.mobile_sound import (
    soundfont_about as soundfont_about,
)
from euterpes.mobile_sound import (
    soundfont_offers as soundfont_offers,
)
from euterpes.mobile_tools import (
    note as note,
)
from euterpes.mobile_tools import (
    note_names as note_names,
)
from euterpes.mobile_tools import (
    tap as tap,
)
from euterpes.mobile_tools import (
    tempo_word as tempo_word,
)
from euterpes.mobile_tools import (
    tuner_strings as tuner_strings,
)
from euterpes.mobile_tools import (
    tuning_add as tuning_add,
)
from euterpes.mobile_tools import (
    tuning_end as tuning_end,
)
from euterpes.services.app_practice import Session as Session

_state = _MobileState()
bind_state(lambda: _state)


def stop_scan() -> str:
    """Stop the page being read (:func:`euterpes.mobile_scan.stop_scan`); returns "".

    Imported only when asked: a page is then being read, so homr's reader is loaded already, and
    the app's start does not pay for it. The answer is text, as the app reads every call's.
    """
    from euterpes.mobile_scan import stop_scan as stop

    stop()
    return ""
