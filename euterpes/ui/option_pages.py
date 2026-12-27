"""What is on each page of Options: one record for each option.

:data:`PAGES` lists the pages in order. The records (:mod:`euterpes.ui.option_rows`) say which
setting each option keeps, what it is called and what follows from it; the dialog builds them
and does what follows.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any, override

from PySide6.QtWidgets import QCheckBox, QComboBox

from euterpes import APP_NAME, i18n, settings
from euterpes.core import naming
from euterpes.core.looping import MAX_PERCENT, MIN_PERCENT
from euterpes.core.metronome import LONGEST_COUNT_IN
from euterpes.i18n import N_, _
from euterpes.ui import papers
from euterpes.ui.loop_box import MAX_STEP
from euterpes.ui.metronome_ghost import LARGEST, SMALLEST
from euterpes.ui.option_rows import (
    Caption,
    Choice,
    Column,
    Custom,
    Group,
    Line,
    Measure,
    Option,
    Row,
    Switch,
    Whole,
)
from euterpes.ui.practice_display import chosen_effects
from euterpes.ui.theme import SCORE_THEMES, THEMES

VIEW_MODES = [
    ("scroll", N_("One long scroll")),
    ("pages", N_("Pages, one at a time")),
    ("follow", N_("One line, the music moving past the cursor")),
]
PRACTICE_SWITCHES = [
    (settings.PRACTICE_HEAR_PART, N_("Hear my part played too")),
    (settings.PRACTICE_ECHO, N_("Sound the notes I play")),
    (settings.PRACTICE_OCTAVE_FREE, N_("Accept a right note in any octave")),
    (settings.PRACTICE_SHADOW, N_("Show the notes I played, as shadows")),
    (settings.PRACTICE_PULSE, N_("Make the note at the cursor throb")),
    (settings.PRACTICE_BARS, N_("Show how long each note was held")),
    (settings.PRACTICE_RECORD, N_("Record each practice run, to watch it again")),
]
AUTOMATIC_DELAY = -1
"""The picture delay's value meaning "as long as the sound card reports"."""
MAX_PICTURE_DELAY_MS = 500

EFFECT_LABELS = {
    "head": N_("Throb the head of each note you hit"),
    "shake": N_("Grow and shake the whole note you hit"),
    "halo": N_("Expanding halo ring"),
    "glow": N_("Glowing aura"),
    "sparks": N_("Flying sparks"),
    "stars": N_("Twinkling stars"),
    "hearts": N_("Floating hearts"),
    "fireworks": N_("Fireworks: up, over and falling"),
}
EFFECT_PALETTE_NAMES = (
    ("rainbow", N_("Rainbow: every colour, turning from note to note")),
    ("warm", N_("Warm: reds, oranges and yellows")),
    ("cool", N_("Cool: blues, teals and violets")),
    ("pastel", N_("Pastel: soft colours")),
    ("gold", N_("Gold")),
    ("custom", N_("My own three colours")),
)
"""The palettes the particles of the practice effects can take, and what each is called."""
CURSOR_STYLES = [
    ("bar", N_("Vertical bar")),
    ("dot", N_("Dot above the staff")),
    ("bounce", N_("Bouncing dot")),
    ("emoji", N_("Emoji")),
    ("bounce_emoji", N_("Bouncing emoji")),
]
CURSOR_EMOJI = ("🎵", "🎶", "⭐", "💜", "🔥", "✨", "🎹", "🎤")
"""The emoji offered for the cursor; any other can be typed."""

COLOUR_CHOICES = (
    ("accent", N_("Accent colour"), N_("Buttons, tabs, check boxes and the other accents")),
    ("text", N_("Text colour"), N_("The text of the whole program")),
    ("link", N_("Link colour"), N_("Links, such as those on the tutorial's cards")),
    ("highlight", N_("Selection colour"), N_("Selected text, and selected notes on the score")),
)
"""The colours a person may choose over the theme: setting name, label, what it colours."""

NOTE_COLOUR_LABELS = (
    ("sharp", N_("Sharps")),
    ("flat", N_("Flats")),
    *((f"name:{name}", name) for name in "CDEFGAB"),
)
"""The colour keys of the reading aids and what each is called."""


def _fixed(*choices: tuple[str, str]) -> Callable[[], list[tuple[str, str]]]:
    """Choices in the order written, their words marked for translation."""
    return lambda: [(value, _(words)) for value, words in choices]


def _sorted(named: Mapping[str, str]) -> Callable[[], list[tuple[str, str]]]:
    """Choices in the order of their translated words."""
    return lambda: sorted(
        ((value, _(words)) for value, words in named.items()), key=lambda item: item[1].casefold()
    )


def _scales() -> list[tuple[str, str]]:
    """The sizes of the whole program, in steps of a tenth."""
    return [(str(percent), f"{percent} %") for percent in range(100, 201, 10)]


def _languages() -> list[tuple[str, str]]:
    own = sorted(i18n.LANGUAGES.items(), key=lambda item: item[1].casefold())
    return [(i18n.SYSTEM, _("The same as the system")), *own]


def _papers() -> list[tuple[str, str]]:
    sheets = [(paper.key, _(paper.name)) for paper in (*papers.PAPERS, papers.FIT)]
    return [*sheets, ("custom", _("Custom…"))]


def _inputs() -> list[tuple[str, str]]:
    """What practice can be played with; a MIDI keyboard chosen earlier is listed too."""
    found = [
        ("keyboard", _("On-screen and computer keys")),
        ("microphone", _("Microphone (one voice)")),
    ]
    stored = settings.get(settings.PRACTICE_INPUT)
    if stored not in dict(found):
        found.append((stored, stored.removeprefix("midi:")))
    return found


class _PaperSide(Whole):
    """A side of the custom sheet, in whole millimetres; kept while the paper is custom."""

    @override
    def keep(self, dialog: Any, value: Any) -> None:
        dialog.keep_custom_paper()


class _Effect(Option):
    """One practice effect: a box that puts it into the list of those switched on, or out.

    Its ``name`` is the effect's.
    """

    @override
    def make(self, dialog: Any) -> QCheckBox:
        box = QCheckBox(_(self.label))
        box.setChecked(self.name in chosen_effects())
        box.toggled.connect(lambda on: dialog.toggle_effect(self.name, on))
        return box

    @override
    def place(self, dialog: Any, column: Column) -> None:
        box = self.make(dialog)
        dialog._effect_boxes[self.name] = box
        column.add(box)


class _Emoji(Option):
    """The emoji of the cursor: one of those offered, or any typed."""

    @override
    def make(self, dialog: Any) -> QComboBox:
        box = QComboBox()
        box.setEditable(True)
        for emoji in CURSOR_EMOJI:
            box.addItem(emoji, emoji)
        box.setCurrentText(settings.get(self.key))
        box.currentTextChanged.connect(lambda text: self.keep(dialog, text))
        return box


def _effects(*names_of: str) -> tuple[Row, ...]:
    return tuple(
        _Effect(name=name, key=settings.PRACTICE_EFFECTS, label=EFFECT_LABELS[name])
        for name in names_of
    )


def _spaced(dialog: Any, _value: Any) -> None:
    dialog.spacing_changed.emit()


def _dressed(dialog: Any, _value: Any) -> None:
    dialog.page_dress_changed.emit()


def _cursor_changed(dialog: Any, _value: Any) -> None:
    dialog.cursor_changed.emit()


def _recoloured(dialog: Any, _value: Any) -> None:
    dialog.note_colours_changed.emit()


_GENERAL: tuple[Row, ...] = (
    Group(
        N_("Language and names"),
        (
            Choice(
                name="language",
                key=settings.UI_LANGUAGE,
                label=N_("Language"),
                tip=N_("Used from the next start."),
                choices=_languages,
            ),
            Choice(
                name="note_names",
                key=settings.NOTE_NAMES,
                label=N_("Note names"),
                tip=N_(
                    "How notes and keys are named on screen. The score's text keeps LilyPond's "
                    "names."
                ),
                choices=_fixed(
                    (naming.LETTERS, N_("Letters: C D E F G A B")),
                    (naming.GERMAN, N_("German letters: C D E F G A H, and B for B♭")),
                    (naming.SOLFEGE, N_("Solfège: Do Re Mi Fa Sol La Si")),
                ),
                then=lambda dialog, _value: dialog.show_note_names(),
            ),
            Custom(lambda dialog, column: dialog.library_row(column)),
        ),
    ),
    Group(
        N_("Starting up and updating"),
        (
            Switch(
                name="open_last",
                key=settings.OPEN_LAST_PIECE,
                label=N_("Start on the piece that was open last time"),
                tip=N_(
                    "Otherwise the program opens on the Epitaph of Seikilos, its opening score."
                ),
            ),
            Switch(
                name="updates", key=settings.UPDATE_CHECK, label=N_("Check for updates at startup")
            ),
        ),
    ),
    Group(
        N_("Exporting"),
        (
            Switch(
                name="export_copy",
                key=settings.EXPORT_COPY,
                label=N_("Keep a copy of the score inside exported files"),
                tip=N_(
                    "A PDF, picture, MIDI, MusicXML or audio file then opens here again with "
                    "nothing lost, as long as no other program has changed it."
                ),
            ),
            Switch(
                name="export_warn",
                key=settings.EXPORT_WARN,
                label=N_("Say what a format cannot hold before exporting to it"),
            ),
        ),
    ),
    Group(
        N_("LaTeX"),
        (
            Line(
                name="latex_program",
                key=settings.LATEX_PATH,
                label=N_("LaTeX program (optional)"),
                tip=N_(
                    "The program that sets LaTeX text blocks, when the program does not find "
                    "it by itself: pdflatex, xelatex or tectonic."
                ),
            ),
        ),
    ),
    Caption(
        lambda: (
            _("{name} keeps your scores and settings on this computer.").format(name=APP_NAME)
            + " "
            + _(
                "The microphone opens only while the tuner, practice or a recording listens; "
                "what it hears is kept only in a practice run you record."
            )
        )
    ),
)

_APPEARANCE: tuple[Row, ...] = (
    Group(
        N_("The program"),
        (
            Choice(
                name="theme",
                key=settings.THEME,
                label=N_("Theme"),
                choices=_sorted(THEMES),
                then=lambda dialog, value: dialog.theme_changed.emit(value),
            ),
            Custom(lambda dialog, column: dialog.colour_rows(column)),
        ),
    ),
    Group(
        N_("The score"),
        (
            Choice(
                name="score_theme",
                key=settings.SCORE_THEME,
                label=N_("Theme of the score"),
                choices=_sorted(SCORE_THEMES),
                then=lambda dialog, value: dialog.score_theme_changed.emit(value),
            ),
        ),
    ),
    Group(
        N_("The text editor"),
        (
            Whole(
                name="font_size",
                key=settings.EDITOR_FONT_SIZE,
                label=N_("Text size of the editor"),
                low=8,
                high=28,
                suffix=" pt",
                then=lambda dialog, size: dialog.font_size_changed.emit(size),
            ),
            Switch(
                name="wrap",
                key=settings.EDITOR_WRAP,
                label=N_("Break long lines in the editor at the window's edge"),
                then=lambda dialog, on: dialog.wrap_editor(on),
            ),
        ),
    ),
)

_ACCESSIBILITY: tuple[Row, ...] = (
    Group(
        N_("The size of the whole program"),
        (
            Choice(
                name="ui_scale",
                key=settings.UI_SCALE,
                label=N_("Size of the program"),
                tip=N_(
                    "The whole program, its windows and its words, larger or smaller. "
                    "Used from the next start, like the language. A size set with "
                    "QT_SCALE_FACTOR in the environment wins over this one."
                ),
                choices=_scales,
            ),
        ),
    ),
    Group(
        N_("Calm motion"),
        (
            Switch(
                name="calm_motion",
                key=settings.CALM_MOTION,
                label=N_("Calm motion"),
                tip=N_(
                    "Stops the throb, the awaited chord's breathing, the shake, the bursts, "
                    "the fireworks, the bouncing cursors and the tutorial spotlight's pulse. "
                    "A bouncing cursor stands as a dot or an emoji, and the spotlight's "
                    "outline holds still."
                ),
                then=lambda dialog, _value: dialog.motion_changed.emit(),
            ),
        ),
    ),
    Group(
        N_("Under the mouse"),
        (
            Switch(
                name="tell_note",
                key=settings.TELL_NOTE,
                label=N_("Name the note the mouse rests on"),
                tip=N_("In Edit, a small label gives the note's name, its bar and its beat."),
            ),
        ),
    ),
    Group(
        N_("How a note went"),
        (
            Choice(
                name="verdict_colours",
                key=settings.VERDICT_COLOURS,
                label=N_("Verdict colours"),
                tip=N_(
                    "How practice colours a note you hit, on the score and in the panel. "
                    "The theme's own set says green in time and red wrong, which eyes that "
                    "do not tell red from green cannot read; the other set never puts red "
                    "against green."
                ),
                choices=_fixed(
                    ("theme", N_("The theme's own: green in time, amber early or late, red wrong")),
                    (
                        "distinct",
                        N_(
                            "Never red against green: blue in time, yellow or ochre early "
                            "or late, orange wrong"
                        ),
                    ),
                ),
                then=lambda dialog, _value: dialog.verdicts_changed.emit(),
            ),
        ),
    ),
    Caption(
        lambda: _(
            "The themes are on the Appearance page; the colours of the notes, to read them, "
            "are on the Score view page."
        )
    ),
)

_VIEW: tuple[Row, ...] = (
    Group(
        N_("Paper"),
        (
            Choice(
                name="paper",
                key=settings.SCORE_PAPER,
                label=N_("Paper"),
                tip=N_(
                    "The paper the score's pages and a PDF export are laid out on. A file that "
                    "sets its own paper or margins keeps them."
                ),
                choices=_papers,
                then=lambda dialog, _value: dialog.show_custom_paper(),
            ),
            Switch(
                name="landscape",
                key=settings.SCORE_PAPER_LANDSCAPE,
                label=N_("Lay the page out sideways"),
                in_form=True,
            ),
            _PaperSide(
                name="paper_width",
                key=settings.SCORE_PAPER_WIDTH,
                label=N_("Custom width"),
                low=20,
                high=2000,
                suffix=" mm",
            ),
            _PaperSide(
                name="paper_height",
                key=settings.SCORE_PAPER_HEIGHT,
                label=N_("Custom height"),
                low=20,
                high=2000,
                suffix=" mm",
            ),
            Measure(
                name="margin",
                key=settings.SCORE_MARGIN,
                label=N_("Page margins"),
                tip=N_("The blank rim around the music on each page, and in a PDF."),
                low=5.0,
                high=50.0,
                suffix=" mm",
                then=_spaced,
            ),
            Whole(
                name="page_scale",
                key=settings.SCORE_PAGE_SCALE,
                label=N_("Printed score size"),
                tip=N_(
                    "Percentage of the automatic staff size on physical pages and PDF; "
                    "larger music can require more pages. Very tall systems are reduced to fit."
                ),
                low=50,
                high=200,
                step=5,
                suffix=" %",
                then=_spaced,
            ),
        ),
        form="paper_form",
        then=lambda dialog: dialog.show_custom_paper(),
    ),
    Group(
        N_("Page numbers, header and footer"),
        (
            Switch(
                name="repeat_instrument_names",
                key=settings.SCORE_REPEAT_INSTRUMENT_NAMES,
                label=N_("Repeat full instrument names when there is no short name"),
                tip=N_(
                    "The first line shows each staff's full name and later lines its short "
                    "name, as the file sets them. On, a staff with no short name shows its full "
                    "name on every line."
                ),
                in_form=True,
                then=_spaced,
            ),
            Choice(
                name="page_numbers",
                key=settings.PAGE_NUMBERS,
                label=N_("Page numbers"),
                choices=_fixed(
                    ("off", N_("Off")),
                    ("top-right", N_("Top right")),
                    ("top-center", N_("Top centre")),
                    ("bottom-center", N_("Bottom centre")),
                    ("bottom-right", N_("Bottom right")),
                ),
                then=_dressed,
            ),
            Whole(
                name="page_number_start",
                key=settings.PAGE_NUMBER_START,
                label=N_("Number of the first page"),
                low=-99,
                high=9999,
                then=_dressed,
            ),
            Switch(
                name="page_number_first",
                key=settings.PAGE_NUMBER_ON_FIRST,
                label=N_("Number the first page too"),
                in_form=True,
                then=_dressed,
            ),
            Line(
                name="page_header",
                key=settings.PAGE_HEADER,
                label=N_("Header, from the second page"),
                tip=N_(
                    "Words at the top of every page after the first. {title}, {composer} and "
                    "{page} stand for the score's own words and the page's number."
                ),
                then=_dressed,
            ),
            Line(
                name="page_footer",
                key=settings.PAGE_FOOTER,
                label=N_("Footer, on every page"),
                tip=N_(
                    "Words at the foot of every page. {title}, {composer} and {page} stand for "
                    "the score's own words and the page's number."
                ),
                then=_dressed,
            ),
        ),
    ),
    Group(
        N_("Spacing"),
        (
            Measure(
                name="line_space",
                key=settings.SCORE_LINE_SPACE,
                label=N_("Space between lines of music"),
                tip=N_(
                    "The free room between two lines of music, in staff spaces (the gap between "
                    "two lines of a staff)."
                ),
                low=2.0,
                high=24.0,
                step=0.5,
                then=_spaced,
            ),
            Measure(
                name="staff_space",
                key=settings.SCORE_STAFF_SPACE,
                label=N_("Space between staves"),
                tip=N_("The free room between the staves of one line of music, in staff spaces."),
                low=3.0,
                high=24.0,
                step=0.5,
                then=_spaced,
            ),
            Measure(
                name="title_gap",
                key=settings.SCORE_TITLE_GAP,
                label=N_("Space between title and subtitle"),
                tip=N_("The free room between the title and the subtitle, in staff spaces."),
                low=0.0,
                high=12.0,
                step=0.2,
                then=_spaced,
            ),
            Measure(
                name="subtitle_gap",
                key=settings.SCORE_SUBTITLE_GAP,
                label=N_("Space above the composer"),
                tip=N_(
                    "The free room between the subtitle (or the title) and the composer, in "
                    "staff spaces."
                ),
                low=0.0,
                high=12.0,
                step=0.2,
                then=_spaced,
            ),
        ),
    ),
    Group(
        N_("Show the score"),
        (
            Custom(lambda dialog, column: dialog.view_mode_buttons(column)),
            Switch(
                name="constant",
                key=settings.CONSTANT_SPEED,
                label=N_("Space the notes by time, so the cursor moves at one speed"),
            ),
        ),
    ),
    Group(
        N_("Colour the notes to read them"),
        (
            Switch(
                name="colour_accidentals",
                key=settings.NOTES_COLOUR_ACCIDENTALS,
                label=N_("Colour sharps and flats"),
                then=_recoloured,
            ),
            Switch(
                name="colour_names",
                key=settings.NOTES_COLOUR_NAMES,
                label=N_("Colour every note by its name (all the Cs alike…)"),
                then=_recoloured,
            ),
            Custom(lambda dialog, column: dialog.note_colour_swatches(column)),
            Caption(
                lambda: _(
                    "An altered note takes its accidental's colour; the others take their name's."
                )
            ),
        ),
    ),
)

_PRACTICE: tuple[Row, ...] = (
    Group(
        N_("A practice run"),
        (
            Choice(
                name="practice_mode",
                key=settings.PRACTICE_MODE,
                label=N_("Practice mode"),
                choices=_fixed(("wait", N_("Wait for me")), ("tempo", N_("Keep tempo"))),
            ),
            Choice(
                name="practice_input",
                key=settings.PRACTICE_INPUT,
                label=N_("Play with"),
                choices=_inputs,
            ),
            Custom(lambda dialog, column: dialog.practice_switch_boxes(column)),
        ),
    ),
    Group(
        N_("A slow loop"),
        (
            Switch(
                name="loop_slower",
                key=settings.LOOP_SLOWER,
                label=N_("A loop starts slower, then speeds up"),
            ),
            Whole(
                name="loop_start",
                key=settings.LOOP_START_PERCENT,
                label=N_("A slow loop begins at"),
                low=MIN_PERCENT,
                high=MAX_PERCENT,
                suffix=" %",
            ),
            Whole(
                name="loop_step",
                key=settings.LOOP_STEP_PERCENT,
                label=N_("Faster by, each pass"),
                low=0,
                high=MAX_STEP,
                suffix=" %",
            ),
        ),
    ),
    Group(
        N_("Timing"),
        (
            Whole(
                name="delay",
                key=settings.PRACTICE_DELAY_MS,
                label=N_("Input delay when practicing"),
                tip=N_("Raise it when notes played on time count as late."),
                low=0,
                high=400,
                suffix=" " + N_("ms"),
            ),
            Switch(
                name="pendulum",
                key=settings.SHOW_PENDULUM,
                label=N_("Swing a pendulum while the music clicks"),
            ),
            Switch(
                name="metronome_ghost",
                key=settings.METRONOME_GHOST,
                label=N_("Show the metronome behind the score while it ticks"),
            ),
            Whole(
                name="metronome_ghost_size",
                key=settings.METRONOME_GHOST_SIZE,
                label=N_("Size of the metronome behind the score"),
                tip=N_("100 % fills the window from top to bottom."),
                low=SMALLEST,
                high=LARGEST,
                step=5,
                suffix=" %",
            ),
        ),
    ),
    Group(N_("The note you hit"), _effects("head", "shake")),
    Group(
        N_("Bursts from each note you hit"),
        (
            Caption(lambda: _("As in a rhythm game, each hit throws these out around its note.")),
            *_effects("halo", "glow", "sparks", "stars", "hearts"),
        ),
    ),
    Group(N_("Fireworks"), _effects("fireworks")),
    Group(
        N_("Effect colours"),
        (
            Caption(
                lambda: _(
                    "The halo and the glow always take the colour of how the note went (green in "
                    "time, amber early or late). The sparks, stars, hearts and fireworks use "
                    "this palette."
                )
            ),
            Choice(
                name="effect_palette",
                key=settings.PRACTICE_EFFECT_PALETTE,
                label=N_("Palette"),
                choices=_sorted(dict(EFFECT_PALETTE_NAMES)),
                then=lambda dialog, _value: dialog.use_effect_palette(),
            ),
            Custom(lambda dialog, column: dialog.own_effect_colours(column)),
        ),
    ),
    Group(
        N_("The cursor"),
        (
            Choice(
                name="cursor_style",
                key=settings.PRACTICE_CURSOR_STYLE,
                label=N_("Cursor style"),
                choices=_sorted(dict(CURSOR_STYLES)),
                then=lambda dialog, _value: dialog.use_cursor_style(),
            ),
            _Emoji(
                name="cursor_emoji",
                key=settings.PRACTICE_CURSOR_EMOJI,
                label=N_("Cursor emoji"),
                then=_cursor_changed,
            ),
            Whole(
                name="cursor_size",
                key=settings.PRACTICE_CURSOR_SIZE,
                label=N_("Cursor size"),
                tip=N_("How big the dot or the emoji is; 100 % is the usual size."),
                low=40,
                high=300,
                suffix=" %",
                then=_cursor_changed,
            ),
        ),
        form="_cursor_form",
        then=lambda dialog: dialog.show_cursor_rows(),
    ),
)

_SOUND: tuple[Row, ...] = (
    Switch(name="muted", key=settings.SOUND_MUTED, label=N_("Silence the whole program")),
    Switch(
        name="mic_muted",
        key=settings.MIC_MUTED,
        label=N_("Keep the microphone closed, whatever asks for it"),
    ),
    Custom(lambda dialog, column: dialog.microphone_row(column)),
    Whole(
        name="count_in",
        key=settings.COUNT_IN_BARS,
        label=N_("Count-in before playing, in bars"),
        tip=N_("Bars of clicks before the music starts; 0 starts it at once."),
        low=0,
        high=LONGEST_COUNT_IN,
    ),
    Measure(
        name="reference",
        key=settings.TUNER_REFERENCE,
        label=N_("Pitch of {note} for the tuner"),
        low=400.0,
        high=480.0,
        suffix=" Hz",
    ),
    # How long the cursor, the pendulums and the beat views wait for the sound to be heard.
    # Its lowest value is Automatic: as long as the sound card reports. It applies at once, so
    # it can be set by ear while the music or the metronome plays.
    Whole(
        name="picture_delay",
        key=settings.PICTURE_DELAY_MS,
        label=N_("Delay the cursor to match the sound"),
        tip=N_("How long the cursor and the pendulum wait for the sound to be heard."),
        low=AUTOMATIC_DELAY,
        high=MAX_PICTURE_DELAY_MS,
        step=10,
        suffix=" " + N_("ms"),
        lowest=lambda dialog: dialog.automatic_delay(),
        then=lambda dialog, _value: dialog.picture_delay_changed.emit(),
    ),
    Caption(
        lambda: _(
            "If the notes or clicks are heard after the cursor or the pendulum passes them, "
            "raise it while the music plays until they meet. Automatic waits as long as "
            "the sound card says it takes."
        )
    ),
    Custom(lambda dialog, column: dialog.sound_sources(column)),
)

PAGES: tuple[tuple[str, tuple[Row, ...]], ...] = (
    (N_("General"), _GENERAL),
    (N_("Appearance"), _APPEARANCE),
    (N_("Accessibility"), _ACCESSIBILITY),
    (N_("Score view"), _VIEW),
    (N_("Practice"), _PRACTICE),
    (N_("Sound"), _SOUND),
)
"""The pages, in order: each its name and what is on it."""
