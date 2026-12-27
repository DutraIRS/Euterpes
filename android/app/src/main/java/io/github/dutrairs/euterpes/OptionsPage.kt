package io.github.dutrairs.euterpes

import androidx.compose.foundation.background
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.relocation.bringIntoViewRequester
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material3.OutlinedTextField
import androidx.compose.ui.graphics.Color
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.RadioButton
import androidx.compose.material3.RadioButtonDefaults
import androidx.compose.material3.Slider
import androidx.compose.material3.SliderDefaults
import kotlin.math.roundToInt
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.key
import androidx.compose.runtime.getValue
import androidx.compose.runtime.setValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.flow.drop

private val ThemeNames = mapOf(
    "system" to R.string.theme_system, "light" to R.string.theme_light,
    "dark" to R.string.theme_dark, "sepia" to R.string.theme_sepia,
    "midnight" to R.string.theme_midnight, "black" to R.string.theme_black,
    "contrast" to R.string.theme_contrast,
)

/** The picture delay's step, in milliseconds. */
private const val STEP = 10

/** The pages of Options, as the desktop's. */
private val Pages = listOf(
    R.string.options_general, R.string.options_appearance, R.string.options_view,
    R.string.page_practice, R.string.sound,
)

/**
 * The Options page, as the desktop's: its pages named in a row, and the one chosen under it.
 * General also holds supporting the project (Donate, which a phone keeps here and the tablet's
 * rail also has at its foot) and what the program is. Changes take effect at once and are kept.
 */
@OptIn(androidx.compose.foundation.ExperimentalFoundationApi::class)
@Composable
fun OptionsPage(state: AppState) {
    val names = Pages.map { stringResource(it) }
    val chosen = state.optionsPage.coerceIn(names.indices)
    // As Tools: the pages side by side, a swipe from one to the next, under a title that marks
    // the one shown and switches by a tap.
    val pager = androidx.compose.foundation.pager.rememberPagerState(initialPage = chosen) { names.size }
    androidx.compose.runtime.LaunchedEffect(chosen) {
        if (pager.targetPage != chosen) pager.animateScrollToPage(chosen)
    }
    androidx.compose.runtime.LaunchedEffect(pager) {
        // Where a swipe came to rest; the page it began with is already the chosen one.
        androidx.compose.runtime.snapshotFlow { pager.settledPage }.drop(1).collect { state.optionsPage = it }
    }
    Column(Modifier.fillMaxSize()) {
        if (!LocalCompact.current) { // a phone names the page in its top bar
            PageTitle(stringResource(R.string.options), Modifier.pagePadding())
        }
        OptionsTitle(names, chosen) { state.optionsPage = it }
        androidx.compose.foundation.pager.HorizontalPager(pager, Modifier.weight(1f).fillMaxWidth()) { index ->
            Column(
                Modifier
                    .fillMaxSize()
                    .verticalScroll(rememberScrollState()) // each page keeps its own place
                    .pagePadding(),
            ) {
                Column(Modifier.widthIn(max = 560.dp)) {
                    when (index) {
                        0 -> GeneralOptions(state)
                        1 -> AppearanceOptions(state)
                        2 -> ViewOptions(state)
                        3 -> PracticeOptions(state)
                        else -> SoundOptions(state)
                    }
                }
            }
        }
    }
    CalibrationDialog(state.practice)
}

@Composable
private fun GeneralOptions(state: AppState) {
    val palette = colours
    val context = LocalContext.current
    val options = state.options
    Section(stringResource(R.string.names_title)) {
        Labelled(R.string.note_names_choice) {
            Choice(
                listOf(
                    stringResource(R.string.names_letters),
                    stringResource(R.string.names_german),
                    stringResource(R.string.names_solfege),
                ),
                NamingSystems.indexOf(options.noteNames).coerceAtLeast(0),
                {
                    options.noteNames = NamingSystems[it]
                    state.lookChanged()
                },
            )
        }
        Hint(R.string.note_names_hint)
    }
    Section(stringResource(R.string.starting_up)) {
        CheckRow(stringResource(R.string.open_last), options.openLast, { options.openLast = it })
        Hint(R.string.open_last_hint)
    }
    Section(stringResource(R.string.quest_title)) {
        val quest = state.quest
        Hint(if (quest.underWay) R.string.quest_resume_hint else R.string.quest_hint_options)
        Spacer(Modifier.height(8.dp))
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            PushButton(
                stringResource(if (quest.underWay) R.string.quest_resume else R.string.quest_play),
                quest::open,
            )
            if (quest.underWay) PushButton(stringResource(R.string.quest_restart), quest::restart)
        }
    }
    Section(stringResource(R.string.exporting_title)) {
        CheckRow(stringResource(R.string.export_keep_copy), options.exportCopy, { options.exportCopy = it })
        Hint(R.string.export_keep_copy_hint)
        CheckRow(stringResource(R.string.export_say_losses), options.exportWarn, { options.exportWarn = it })
    }
    Section(stringResource(R.string.donate)) {
        Hint(R.string.donate_why)
        Spacer(Modifier.height(10.dp))
        ToolButton(
            "heart",
            stringResource(R.string.donate),
            { donate(context, state) },
            label = stringResource(R.string.donate_kofi),
            tint = palette.heart,
        )
    }
    // The desktop's Help menu: the documentation, and a report of a problem, in the browser.
    Section(stringResource(R.string.group_help)) {
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            PushButton(stringResource(R.string.help_docs), { openLink(context, state.docsUrl) }, enabled = state.docsUrl.isNotEmpty())
            PushButton(stringResource(R.string.help_report), { openLink(context, state.reportUrl) }, enabled = state.reportUrl.isNotEmpty())
        }
    }
    Section(stringResource(R.string.about_title)) {
        Text(
            stringResource(R.string.about, stringResource(R.string.app_name), state.version),
            color = palette.textSecondary,
            fontSize = 14.sp,
        )
        Spacer(Modifier.height(6.dp))
        Hint(R.string.keeps_on_device)
        Spacer(Modifier.height(6.dp))
        Hint(R.string.homr_notice)
    }
}

@Composable
private fun AppearanceOptions(state: AppState) {
    val palette = colours
    Section(stringResource(R.string.theme)) {
        for (name in Themes) {
            Row(
                Modifier
                    .fillMaxWidth()
                    .clip(RoundedCornerShape(4.dp))
                    .clickable { state.chooseTheme(name) },
                verticalAlignment = Alignment.CenterVertically,
            ) {
                RadioButton(
                    selected = state.themeName == name,
                    onClick = { state.chooseTheme(name) },
                    colors = RadioButtonDefaults.colors(selectedColor = palette.accent),
                )
                Text(stringResource(ThemeNames.getValue(name)), color = palette.text, fontSize = 15.sp)
            }
        }
        val options = state.options
        OwnColour(R.string.accent_colour, options.accent) { options.accent = it }
        OwnColour(R.string.text_colour, options.textColour) { options.textColour = it }
        OwnColour(R.string.selection_colour, options.highlight) { options.highlight = it }
    }
    Section(stringResource(R.string.the_score)) {
        val options = state.options
        val offered = listOf("match") + Themes.drop(1) // the program's own, in place of the system's
        Labelled(R.string.score_theme) {
            Choice(
                offered.map { stringResource(if (it == "match") R.string.theme_match else ThemeNames.getValue(it)) },
                offered.indexOf(options.scoreTheme).coerceAtLeast(0),
                { options.scoreTheme = offered[it] },
            )
        }
    }
    Section(stringResource(R.string.text_editor)) {
        val options = state.options
        Labelled(R.string.editor_size) {
            Number("${options.editorSize}") { options.editorSize = (options.editorSize + it).coerceIn(10, 32) }
        }
        CheckRow(stringResource(R.string.editor_wrap), options.editorWrap, { options.editorWrap = it })
    }
}

/** A colour chosen over the theme: a button showing it, which opens the colours offered. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun OwnColour(label: Int, chosen: Int, choose: (Int) -> Unit) {
    var open by remember { mutableStateOf(false) }
    Labelled(label) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            if (chosen != 0) {
                Dot(chosen, chosen = false) { open = !open }
                Spacer(Modifier.width(8.dp))
            }
            PushButton(
                stringResource(if (chosen == 0) R.string.theme_own_colour else R.string.change_colour),
                { open = !open },
                checked = open,
            )
        }
    }
    if (open) {
        Swatching(chosen) {
            open = false
            choose(it)
        }
        if (chosen != 0) {
            PushButton(stringResource(R.string.use_theme_colour), {
                open = false
                choose(0)
            })
        }
    }
}

/** The colours offered, as dots; the chosen one ringed. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
fun Swatching(chosen: Int, choose: (Int) -> Unit) {
    FlowRow(
        Modifier.padding(vertical = 8.dp),
        horizontalArrangement = Arrangement.spacedBy(8.dp),
        verticalArrangement = Arrangement.spacedBy(8.dp),
    ) {
        for (swatch in Swatches + OwnShades) Dot(swatch, swatch == chosen) { choose(swatch) }
    }
}

@Composable
private fun Dot(colour: Int, chosen: Boolean, onClick: () -> Unit) {
    val palette = colours
    Box(
        Modifier
            .size(32.dp)
            .clip(CircleShape)
            .background(Color(colour))
            .border(if (chosen) 3.dp else 1.dp, if (chosen) palette.text else palette.borderStrong, CircleShape)
            .clickable(onClick = onClick),
    )
}

/** Deeper shades besides the swatches, for text on a light theme. */
private val OwnShades = listOf(0xFF000000, 0xFF1B3A6B, 0xFF1F5C3A, 0xFF6B4FA0, 0xFF9C2F2F)
    .map { it.toInt() }

@Composable
private fun ViewOptions(state: AppState) {
    val options = state.options
    Section(stringResource(R.string.paper_title)) {
        val sheets = Papers.map { it.first } + stringResource(R.string.paper_custom)
        Labelled(R.string.paper_title) {
            Choice(
                sheets,
                Papers.indexOfFirst { it.first == options.paper }.takeIf { it >= 0 } ?: Papers.size,
                {
                    options.paper = Papers.getOrNull(it)?.first ?: "custom"
                    state.lookChanged(refit = true)
                },
            )
        }
        if (options.paper == "custom") {
            Labelled(R.string.custom_width) {
                Number("${options.customWidth} mm") {
                    options.customWidth = (options.customWidth + 10 * it).coerceIn(60, 2000)
                    state.lookChanged(refit = true)
                }
            }
            Labelled(R.string.custom_height) {
                Number("${options.customHeight} mm") {
                    options.customHeight = (options.customHeight + 10 * it).coerceIn(60, 2000)
                    state.lookChanged(refit = true)
                }
            }
        }
        CheckRow(stringResource(R.string.paper_sideways), options.landscape, {
            options.landscape = it
            state.lookChanged(refit = true)
        })
        Labelled(R.string.page_margins) {
            Number("${options.margin} mm") {
                options.margin = (options.margin + it).coerceIn(5, 50)
                state.lookChanged()
            }
        }
        Labelled(R.string.printed_score_size) {
            Number("${options.pageScale}%") {
                options.pageScale = (options.pageScale + 5 * it).coerceIn(50, 200)
                state.lookChanged(refit = true)
            }
        }
        Hint(R.string.printed_score_size_hint)
        Hint(R.string.paper_hint)
    }
    Section(stringResource(R.string.page_typesetting)) {
        CheckRow(stringResource(R.string.repeat_instrument_names), options.repeatInstrumentNames, {
            options.repeatInstrumentNames = it
            state.lookChanged()
        })
        PageDressOptions(options)
    }
    Section(stringResource(R.string.spacing_title)) {
        Space(R.string.line_space, options.lineSpace, 20..240, 5) { options.lineSpace = it; state.lookChanged() }
        Space(R.string.staff_space, options.staffSpace, 30..240, 5) { options.staffSpace = it; state.lookChanged() }
        Space(R.string.title_space, options.titleGap, 0..120, 2) { options.titleGap = it; state.lookChanged() }
        Space(R.string.composer_space, options.subtitleGap, 0..120, 2) { options.subtitleGap = it; state.lookChanged() }
        Hint(R.string.spacing_hint)
    }
    Section(stringResource(R.string.colour_notes)) {
        CheckRow(stringResource(R.string.colour_accidentals), options.colourAccidentals, {
            options.colourAccidentals = it
            state.lookChanged()
        })
        CheckRow(stringResource(R.string.colour_names), options.colourNames, {
            options.colourNames = it
            state.lookChanged()
        })
        NoteColours(state)
        Hint(R.string.colour_notes_hint)
    }
}

@Composable
internal fun PageDressOptions(options: ScoreOptions) {
    val positions = listOf(
        R.string.page_numbers_off, R.string.page_numbers_top_right, R.string.page_numbers_top_center,
        R.string.page_numbers_bottom_center, R.string.page_numbers_bottom_right,
    ).map { stringResource(it) }
    Labelled(R.string.page_number_position) {
        Choice(positions, PageNumberPositions.indexOf(options.pageNumbers).coerceAtLeast(0), {
            options.pageNumbers = PageNumberPositions[it]
        })
    }
    CheckRow(stringResource(R.string.page_number_first), options.pageNumberOnFirst, {
        options.pageNumberOnFirst = it
    })
    Labelled(R.string.page_number_start) {
        Number(options.pageNumberStart.toString()) {
            options.pageNumberStart = (options.pageNumberStart + it).coerceIn(-99, 9999)
        }
    }
    OutlinedTextField(
        options.pageHeader, { options.pageHeader = it }, Modifier.fillMaxWidth(),
        label = { Text(stringResource(R.string.page_running_header)) }, singleLine = true,
    )
    OutlinedTextField(
        options.pageFooter, { options.pageFooter = it }, Modifier.fillMaxWidth(),
        label = { Text(stringResource(R.string.page_running_footer)) }, singleLine = true,
    )
    Hint(R.string.page_templates_hint)
}

/** A space of the engraving, kept in tenths of a staff space. */
@Composable
private fun Space(label: Int, tenths: Int, within: IntRange, step: Int, set: (Int) -> Unit) {
    Labelled(label) {
        Number("${tenths / 10}.${tenths % 10}") { set((tenths + step * it).coerceIn(within)) }
    }
}

/** A swatch for each colour of the reading aids, under what it colours. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun NoteColours(state: AppState) {
    val options = state.options
    var open by remember { mutableStateOf("") }
    val sharps = stringResource(R.string.sharps)
    val flats = stringResource(R.string.flats)
    // The accidentals in a row, then the seven names in theirs.
    for (row in listOf(NoteColourDefaults.take(2), NoteColourDefaults.drop(2))) FlowRow(
        Modifier.padding(vertical = 6.dp),
        horizontalArrangement = Arrangement.spacedBy(8.dp),
        verticalArrangement = Arrangement.spacedBy(8.dp),
    ) {
        for ((key, _) in row) {
            Column(horizontalAlignment = Alignment.CenterHorizontally) {
                val name = when (key) {
                    "sharp" -> sharps
                    "flat" -> flats
                    else -> key.substringAfter(':').let { letter ->
                        named(letter, options.noteNames)
                    }
                }
                Text(name, color = colours.textSecondary, fontSize = 13.sp)
                Dot(options.noteColour(key), open == key) { open = if (open == key) "" else key }
            }
        }
    }
    if (open.isNotEmpty()) {
        Swatching(options.noteColour(open)) {
            options.chooseNoteColour(open, it)
            open = ""
        }
    }
}

@Composable
private fun PracticeOptions(state: AppState) {
    val practice = state.practice
    val look = practice.look
    Section(stringResource(R.string.a_practice_run)) {
        Labelled(R.string.practice_mode) {
            Choice(
                listOf(stringResource(R.string.wait_for_me), stringResource(R.string.keep_tempo)),
                if (practice.waitForMe) 0 else 1,
                { practice.waitForMe = it == 0 },
            )
        }
        val keys = stringResource(R.string.input_keys)
        val microphone = stringResource(R.string.input_microphone)
        val inputs = listOf(PracticeRun.KEYS_INPUT to keys) +
            practice.keyboards.map { PracticeRun.MIDI_INPUT + it to stringResource(R.string.input_midi, it) } +
            (PracticeRun.MIC_INPUT to microphone)
        Labelled(R.string.play_with) {
            Choice(
                inputs.map { it.second },
                inputs.indexOfFirst { it.first == practice.input }.coerceAtLeast(0),
                { practice.chooseInput(inputs[it].first) },
            )
        }
        PushButton(stringResource(R.string.find_keyboards), practice::findKeyboards)
        Spacer(Modifier.height(6.dp))
        CheckRow(stringResource(R.string.hear_my_part), practice.hearPart, { practice.hearPart = it })
        CheckRow(stringResource(R.string.sound_my_notes), practice.echo, { practice.echo = it })
        CheckRow(stringResource(R.string.any_octave), practice.anyOctave, { practice.anyOctave = it })
        CheckRow(stringResource(R.string.show_shadow), look.shadow, { look.shadow = it })
        CheckRow(stringResource(R.string.pulse_note), look.pulse, { look.pulse = it })
        CheckRow(stringResource(R.string.length_bars), look.bars, { look.bars = it })
        CheckRow(stringResource(R.string.record_run), practice.record, { practice.record = it })
    }
    Section(stringResource(R.string.a_slow_loop)) {
        CheckRow(stringResource(R.string.start_slower), practice.loopSlower, { practice.changeLoop(slower = it) })
        Labelled(R.string.begin_at) {
            Number("${practice.loopStart} %") { practice.changeLoop(start = practice.loopStart + 5 * it) }
        }
        Labelled(R.string.faster_by_each) {
            Number("${practice.loopStep} %") { practice.changeLoop(step = practice.loopStep + it) }
        }
    }
    Section(stringResource(R.string.timing)) {
        Labelled(R.string.input_delay) {
            Number("${practice.delayMs} ms") { practice.changeDelay(practice.delayMs + 10 * it) }
        }
        Hint(R.string.input_delay_hint)
        Spacer(Modifier.height(6.dp))
        PushButton(stringResource(R.string.calibrate), practice::calibrate)
    }
    Section(stringResource(R.string.effects_title)) { PracticeOptionsSection(look) }
}

@Composable
private fun SoundOptions(state: AppState) {
    val palette = colours
    Section(stringResource(R.string.sound)) {
        CheckRow(stringResource(R.string.silence_all), state.muted, { state.toggleMute() })
        CheckRow(stringResource(R.string.keep_mic_closed), state.micMuted, { state.toggleMic() })
        Labelled(R.string.count_in_bars) {
            Number("${state.countIn}") { state.changeCountIn(state.countIn + it) }
        }
        Labelled(stringResource(R.string.pitch_of_a4, named("A4", state.options.noteNames))) {
            Number("${state.reference.roundToInt()} Hz") { state.changeReference(state.reference + it) }
        }
    }
    SoundfontOptions(state)
    val (delay, less, more) = listOf(R.string.picture_delay, R.string.less, R.string.more_of)
        .map { stringResource(it) }
    Section(delay) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            PushButton("−", { state.changePictureDelay(state.pictureDelay - STEP) }, Modifier.spoken(less))
            Slider(
                value = state.pictureDelay.toFloat(),
                onValueChange = { state.changePictureDelay((it / STEP).roundToInt() * STEP) },
                valueRange = 0f..AppState.MAX_PICTURE_DELAY.toFloat(),
                modifier = Modifier.weight(1f).padding(horizontal = 12.dp).spoken(delay),
                colors = SliderDefaults.colors(
                    thumbColor = palette.accent,
                    activeTrackColor = palette.accent,
                    inactiveTrackColor = palette.borderStrong,
                ),
            )
            PushButton("+", { state.changePictureDelay(state.pictureDelay + STEP) }, Modifier.spoken(more))
        }
        Text(
            stringResource(R.string.picture_delay_ms, state.pictureDelay),
            color = palette.text,
            fontSize = 15.sp,
            fontWeight = FontWeight.SemiBold,
        )
        Spacer(Modifier.height(6.dp))
        Hint(R.string.picture_delay_hint)
        Spacer(Modifier.height(10.dp))
        PushButton(
            stringResource(if (state.metronomeOn) R.string.stop_trying else R.string.try_metronome),
            { state.setMetronome(!state.metronomeOn) },
            checked = state.metronomeOn,
        )
    }
}

/**
 * The desktop's soundfonts: the player's own, the sound the music plays in, and the free ones
 * to download. Choosing one renders the score's sound with it; see [SoundFonts].
 */
@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun SoundfontOptions(state: AppState) {
    val fonts = state.soundFonts
    val palette = colours
    Section(stringResource(R.string.soundfont_yours)) {
        Hint(R.string.soundfont_hint)
        Spacer(Modifier.height(8.dp))
        FontRow(stringResource(R.string.soundfont_builtin), fonts.chosenName.isEmpty(), { fonts.choose("") })
        for (name in fonts.installed) {
            key(name) {
                FontRow(
                    stringResource(R.string.soundfont_size, name, fonts.megabytes(name)),
                    name == fonts.chosenName,
                    { fonts.choose(name) },
                    { fonts.delete(name) },
                )
            }
        }
        Spacer(Modifier.height(8.dp))
        PushButton(stringResource(R.string.soundfont_add), { state.chooseFile?.invoke { uri -> uri?.let(fonts::add) } })
        if (fonts.chosen != null && fonts.presets.isNotEmpty()) {
            Spacer(Modifier.height(12.dp))
            Text(stringResource(R.string.soundfont_music), color = palette.text, fontSize = 15.sp)
            Spacer(Modifier.height(4.dp))
            val keys = fonts.presets.map { it.first }
            Choice(
                fonts.presets.map { it.second.ifBlank { it.first } },
                keys.indexOf(fonts.preset).coerceAtLeast(0),
                { fonts.choosePreset(keys[it]) },
            )
        }
    }
    Section(stringResource(R.string.soundfont_free)) {
        var playfulShown = false
        for (offer in fonts.offers) {
            if (offer.playful && !playfulShown) {
                playfulShown = true
                Spacer(Modifier.height(6.dp))
                Hint(R.string.soundfont_playful)
            }
            key(offer.key) { OfferRow(fonts, offer) }
        }
    }
}

/** A soundfont of the player's own, or the built-in sound: Use, or In use; and Delete. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun FontRow(label: String, inUse: Boolean, use: () -> Unit, delete: (() -> Unit)? = null) {
    FlowRow(
        Modifier.fillMaxWidth().padding(vertical = 4.dp),
        horizontalArrangement = Arrangement.spacedBy(8.dp),
        verticalArrangement = Arrangement.Center,
    ) {
        Text(
            label,
            Modifier.weight(1f).align(Alignment.CenterVertically).padding(end = 4.dp),
            color = colours.text,
            fontSize = 15.sp,
            fontWeight = if (inUse) FontWeight.SemiBold else FontWeight.Normal,
        )
        PushButton(stringResource(if (inUse) R.string.soundfont_in_use else R.string.soundfont_use), use, checked = inUse)
        if (delete != null) PushButton(stringResource(R.string.delete), delete)
    }
}

/** A soundfont to download: its name, size and licence; Download, Use or In use; Delete. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun OfferRow(fonts: SoundFonts, offer: SoundfontOffer) {
    val palette = colours
    val label = offerLabel(offer)
    val here = offer.file in fonts.installed
    val inUse = here && fonts.chosenName == offer.file
    val mine = fonts.downloading == offer.key
    Column(Modifier.fillMaxWidth().padding(vertical = 6.dp)) {
        FlowRow(
            Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
            verticalArrangement = Arrangement.Center,
        ) {
            Column(Modifier.weight(1f).align(Alignment.CenterVertically).padding(end = 4.dp)) {
                Text(label, color = palette.text, fontSize = 15.sp, fontWeight = FontWeight.SemiBold)
                Text(
                    stringResource(R.string.soundfont_about_size, offer.megabytes, offer.licence),
                    color = palette.textSecondary,
                    fontSize = 13.sp,
                )
            }
            when {
                mine -> PushButton(stringResource(R.string.cancel), fonts::cancelDownload)
                here -> PushButton(
                    stringResource(if (inUse) R.string.soundfont_in_use else R.string.soundfont_use),
                    { fonts.choose(offer.file) },
                    checked = inUse,
                )
                else -> PushButton(
                    stringResource(R.string.soundfont_download),
                    { fonts.download(offer) },
                    enabled = fonts.downloading == null,
                )
            }
            if (here && !mine) PushButton(stringResource(R.string.delete), { fonts.delete(offer.file) })
        }
        if (mine) {
            Text(
                stringResource(R.string.soundfont_downloading, label, (fonts.downloaded * 100).roundToInt()),
                color = palette.textSecondary,
                fontSize = 13.sp,
            )
        }
    }
}

/** An offer's name as shown: Light, Standard or Best translated, the soundfont's own name not. */
@Composable
private fun offerLabel(offer: SoundfontOffer): String {
    val own = offer.name.substringAfter(": ", offer.name)
    return when (offer.key) {
        "light" -> stringResource(R.string.soundfont_light, own)
        "standard" -> stringResource(R.string.soundfont_standard, own)
        "best" -> stringResource(R.string.soundfont_best, own)
        else -> offer.name
    }
}

/** An option's name, with what chooses it at its right; a long name breaks beside it. */
@Composable
private fun Labelled(label: Int, content: @Composable () -> Unit) = Labelled(stringResource(label), content)

@Composable
private fun Labelled(label: String, content: @Composable () -> Unit) {
    // On a phone a wide control (a list of naming systems) would squeeze the name to a letter a
    // line: there the name goes above what chooses it. The box's own maxWidth keeps the old
    // density for a change of display size alone.
    val density = LocalDensity.current
    androidx.compose.foundation.layout.BoxWithConstraints(Modifier.fillMaxWidth()) {
        if (with(density) { constraints.maxWidth.toDp() } < NARROW_OPTIONS) {
            Column(Modifier.fillMaxWidth().padding(vertical = 4.dp)) {
                Text(label, Modifier.padding(bottom = 4.dp), color = colours.text, fontSize = 15.sp)
                content()
            }
        } else {
            Row(
                Modifier.fillMaxWidth().padding(vertical = 4.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Text(label, Modifier.weight(1f).padding(end = 12.dp), color = colours.text, fontSize = 15.sp)
                content()
            }
        }
    }
}

/** Below this width an option's name goes above its control, not beside it. */
private val NARROW_OPTIONS = 480.dp

/** The naming systems in the order Options lists them. */
private val NamingSystems = listOf(LETTERS, GERMAN, SOLFEGE)

/** A number with − and +: [change] is told which way, −1 or 1. */
@Composable
private fun Number(value: String, change: (Int) -> Unit) {
    Stepper(value, { change(-1) }, { change(1) }, stringResource(R.string.less), stringResource(R.string.more_of))
}

/** A line of explanation under an option. */
@Composable
private fun Hint(text: Int) {
    Text(stringResource(text), color = colours.textSecondary, fontSize = 14.sp)
}

/** The effects of a note you hit, their colours, and the cursor, as the desktop's options. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun PracticeOptionsSection(look: PracticeLook) {
    val palette = colours

    @Composable
    fun Heading(text: Int) {
        Spacer(Modifier.height(10.dp))
        Text(stringResource(text), color = palette.textSecondary, fontSize = 14.sp, fontWeight = FontWeight.SemiBold)
    }

    Heading(R.string.note_you_hit)
    val effects = look.effects
    for ((effect, name) in Effects) {
        CheckRow(stringResource(name), effect in effects, { look.toggle(effect, it) })
    }
    Heading(R.string.effect_colours)
    Text(stringResource(R.string.effect_colours_hint), color = palette.textSecondary, fontSize = 13.sp)
    Spacer(Modifier.height(6.dp))
    Choice(
        EffectPalettes.map { stringResource(it.second) },
        EffectPalettes.indexOfFirst { it.first == look.palette }.coerceAtLeast(0),
        { look.palette = EffectPalettes[it].first },
    )
    if (look.palette == "custom") {
        for ((chosen, choose) in listOf<Pair<Int, (Int) -> Unit>>(
            look.first to { look.first = it },
            look.second to { look.second = it },
            look.third to { look.third = it },
        )) {
            FlowRow(Modifier.padding(top = 8.dp), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                for (swatch in Swatches) {
                    Box(
                        Modifier
                            .size(30.dp)
                            .clip(CircleShape)
                            .background(Color(swatch))
                            .border(if (swatch == chosen) 3.dp else 1.dp, if (swatch == chosen) palette.text else palette.border, CircleShape)
                            .clickable { choose(swatch) },
                    )
                }
            }
        }
    }
    Heading(R.string.the_cursor)
    Choice(
        CursorStyles.map { stringResource(it.second) },
        CursorStyles.indexOfFirst { it.first == look.cursorStyle }.coerceAtLeast(0),
        { look.cursorStyle = CursorStyles[it].first },
    )
    val emoji = look.cursorStyle.endsWith("emoji")
    if (emoji) {
        FlowRow(Modifier.padding(top = 8.dp), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
            for (offered in CursorEmoji) {
                PushButton(offered, { look.cursorEmoji = offered }, checked = look.cursorEmoji == offered)
            }
        }
        OutlinedTextField(
            value = look.cursorEmoji,
            onValueChange = { look.cursorEmoji = it },
            label = { Text(stringResource(R.string.cursor_emoji_own)) },
            singleLine = true,
            modifier = Modifier.padding(top = 8.dp).width(200.dp),
        )
    }
    if (look.cursorStyle != "bar") {
        Row(
            Modifier.padding(top = 8.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            Text(stringResource(R.string.cursor_size), color = palette.text, fontSize = 14.sp)
            Stepper(
                "${look.cursorSize} %",
                { look.cursorSize = (look.cursorSize - 10).coerceAtLeast(40) },
                { look.cursorSize = (look.cursorSize + 10).coerceAtMost(300) },
                stringResource(R.string.less),
                stringResource(R.string.more_of),
            )
        }
    }
}

/** A titled card of the Options page. */
@Composable
private fun Section(title: String, content: @Composable () -> Unit) {
    val palette = colours
    Spacer(Modifier.height(16.dp))
    Column(
        Modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(6.dp))
            .background(palette.surface)
            .border(1.dp, palette.border, RoundedCornerShape(6.dp))
            .padding(16.dp),
    ) {
        Text(title, color = palette.text, fontSize = 16.sp, fontWeight = FontWeight.SemiBold)
        Spacer(Modifier.height(8.dp))
        content()
    }
}

/** The title of Options, as Tools' is: the pages' names in a pill, the one shown lit. */
@OptIn(androidx.compose.foundation.ExperimentalFoundationApi::class)
@Composable
private fun OptionsTitle(names: List<String>, chosen: Int, choose: (Int) -> Unit) {
    val palette = colours
    val round = RoundedCornerShape(20.dp)
    val scroll = rememberScrollState()
    Row(
        Modifier
            .padding(horizontal = 12.dp, vertical = 8.dp)
            .fillMaxWidth()
            .clip(round)
            .background(palette.surfaceAlt)
            .border(1.dp, palette.border, round)
            .horizontalScroll(scroll)
            .padding(3.dp),
    ) {
        names.forEachIndexed { index, name ->
            val shown = index == chosen
            val sight = remember { androidx.compose.foundation.relocation.BringIntoViewRequester() }
            androidx.compose.runtime.LaunchedEffect(shown) { if (shown) sight.bringIntoView() }
            Box(
                Modifier
                    .bringIntoViewRequester(sight)
                    .clip(round)
                    .background(if (shown) palette.accent else Color.Transparent)
                    .selectable(selected = shown, role = androidx.compose.ui.semantics.Role.Tab) { choose(index) }
                    .heightIn(min = 34.dp)
                    .padding(horizontal = 14.dp, vertical = 6.dp),
                contentAlignment = Alignment.Center,
            ) {
                Text(
                    name,
                    color = if (shown) palette.onAccent else palette.textSecondary,
                    fontSize = 16.sp,
                    fontWeight = if (shown) FontWeight.SemiBold else FontWeight.Normal,
                    maxLines = 1,
                )
            }
        }
    }
}
