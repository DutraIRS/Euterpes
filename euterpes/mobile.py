"""Qt-free JSON facade for Android (Chaquopy calls it from Kotlin).

Implementations live in focused internal modules. Keep this module as the stable import surface.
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
    _bar_under as _bar_under,
)
from euterpes.mobile_editing import (
    _chosen_bands as _chosen_bands,
)
from euterpes.mobile_editing import (
    _edited as _edited,
)
from euterpes.mobile_editing import (
    _ghost as _ghost,
)
from euterpes.mobile_editing import (
    _near as _near,
)
from euterpes.mobile_editing import (
    _on_layout as _on_layout,
)
from euterpes.mobile_editing import (
    _parse_interval as _parse_interval,
)
from euterpes.mobile_editing import (
    _place as _place,
)
from euterpes.mobile_editing import (
    _staff as _staff,
)
from euterpes.mobile_editing import (
    _tap_sign as _tap_sign,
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
from euterpes.mobile_editing import (
    staff_tap as staff_tap,
)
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
    transpose_score as transpose_score,
)
from euterpes.mobile_editing import (
    transpose_to as transpose_to,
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
    _folder_of as _folder_of,
)
from euterpes.mobile_library import (
    _followed as _followed,
)
from euterpes.mobile_library import (
    _node as _node,
)
from euterpes.mobile_library import (
    _piece as _piece,
)
from euterpes.mobile_library import (
    _score_of as _score_of,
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
    _moved as _moved,
)
from euterpes.mobile_practice import (
    _on_sheet as _on_sheet,
)
from euterpes.mobile_practice import (
    _session as _session,
)
from euterpes.mobile_practice import (
    _shadow as _shadow,
)
from euterpes.mobile_practice import (
    _take_folder as _take_folder,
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
    _quest_card as _quest_card,
)
from euterpes.mobile_quest import (
    _quest_face as _quest_face,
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
    _anchor_on_page as _anchor_on_page,
)
from euterpes.mobile_score import (
    _annotation_sheets as _annotation_sheets,
)
from euterpes.mobile_score import (
    _engraved as _engraved,
)
from euterpes.mobile_score import (
    _measure_with as _measure_with,
)
from euterpes.mobile_score import (
    _named as _named,
)
from euterpes.mobile_score import (
    _Open as _Open,
)
from euterpes.mobile_score import (
    _page as _page,
)
from euterpes.mobile_score import (
    _picture_layout as _picture_layout,
)
from euterpes.mobile_score import (
    _picture_ratio as _picture_ratio,
)
from euterpes.mobile_score import (
    _r as _r,
)
from euterpes.mobile_score import (
    _sections as _sections,
)
from euterpes.mobile_score import (
    _stops as _stops,
)
from euterpes.mobile_score import (
    _text_json as _text_json,
)
from euterpes.mobile_score import (
    _tints as _tints,
)
from euterpes.mobile_score import (
    annotation_create as annotation_create,
)
from euterpes.mobile_score import (
    annotation_move as annotation_move,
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
    _note as _note,
)
from euterpes.mobile_tools import (
    _summary as _summary,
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
