package io.github.dutrairs.euterpes

import androidx.activity.compose.BackHandler
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.awaitEachGesture
import androidx.compose.foundation.gestures.awaitFirstDown
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.RadioButton
import androidx.compose.material3.RadioButtonDefaults
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import kotlin.math.max
import kotlin.math.min
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

/** The colour of a missed note, as the desktop's light score has it. */
private val Missed = Color(0xFF8250DF)

/** The colour a verdict marks a note with. */
fun verdictColour(verdict: String, palette: Palette): Color = when (verdict) {
    "correct" -> palette.success
    "early", "late", "short", "long" -> palette.warning
    "wrong" -> palette.danger
    else -> Missed
}

/**
 * The Practice page, as on the desktop: play your part while Euterpes plays the rest. A tablet
 * has the run's choices in a bar over the score, the loop and the results beside it and the
 * piano under it; a phone the score, Start and the result, and the rest in a panel.
 */
@Composable
fun PracticePage(state: AppState) {
    val practice = state.practice
    val game = practice.games.kind
    LaunchedEffect(state.textVersion) { practice.refresh() }
    LaunchedEffect(Unit) {
        practice.findKeyboards()
        practice.games.loadWords()
    }
    // The bars are placed on the sheets, so a new engraving moves them; a game's bars have none.
    LaunchedEffect(state.sheets, practice.look.bars, game) {
        if (practice.look.bars && game == null) practice.picture.loadBars(state, this)
    }
    CalibrationDialog(practice)
    RecordingsDialog(state)
    when {
        game == Games.DICTATION -> DictationPage(state, practice)
        game != null -> GamePage(state, practice)
        LocalCompact.current -> PhonePractice(state, practice)
        else -> TabletPractice(state, practice)
    }
}

@Composable
private fun TabletPractice(state: AppState, practice: PracticeRun) {
    val palette = colours
    Column(Modifier.fillMaxSize()) {
        PracticeTabs(practice)
        Row(
            Modifier
                .fillMaxWidth()
                .heightIn(max = 180.dp)
                .scrollsSideways()
                .padding(horizontal = 8.dp, vertical = 6.dp),
            horizontalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            Section(R.string.practice_part) { PartChoices(practice) }
            Section(R.string.tempo) { TempoChoices(practice) }
            Section(R.string.practice_input) { InputChoices(practice, Modifier.widthIn(max = 430.dp)) }
            Section(R.string.on_the_score) { ScoreChoices(practice.look) }
        }
        Row(Modifier.weight(1f).fillMaxWidth()) {
            Column(
                Modifier
                    .width(300.dp)
                    .fillMaxHeight()
                    .background(palette.window)
                    .verticalScroll(rememberScrollState())
                    .padding(12.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp),
            ) {
                Text(stringResource(R.string.page_practice), color = palette.text, fontSize = 20.sp, fontWeight = FontWeight.SemiBold)
                Section(R.string.practice_loop) { LoopChoices(practice) }
                Section(R.string.practice_record) { RecordChoices(state, practice) }
                Buttons(state, practice)
                Results(practice)
                Suggestions(practice)
            }
            Column(Modifier.weight(1f).fillMaxHeight()) {
                ScoreView(state, Modifier.weight(1f).fillMaxWidth(), practiceOverlay(practice))
                Row(Modifier.fillMaxWidth().padding(horizontal = 8.dp)) {
                    CheckRow(stringResource(R.string.piano), practice.pianoShown, { practice.pianoShown = it })
                }
                if (practice.pianoShown) Piano(practice, Modifier.fillMaxWidth().height(130.dp))
            }
        }
    }
}

@Composable
private fun PhonePractice(state: AppState, practice: PracticeRun) {
    // Beside the score there is room for the choices all the time; under it they fold away.
    val beside = LocalLow.current
    var options by remember { mutableStateOf(false) }
    BackHandler(enabled = options && !beside) { options = false } // Back closes the panel, not the app
    ScoreAndTools(
        heading = { PracticeTabs(practice) },
        score = { ScoreView(state, Modifier.weight(1f).fillMaxWidth(), practiceOverlay(practice)) },
        tools = {
            if (!beside && options) PhoneChoices(state, practice)
            Row(
                Modifier.fillMaxWidth().padding(horizontal = 8.dp, vertical = 4.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                Buttons(state, practice)
                HowItWent(practice, Modifier.weight(1f))
                if (!beside) PushButton(stringResource(R.string.options), { options = !options }, checked = options)
            }
            if (beside) PhoneChoices(state, practice)
        },
        foot = {
            // Closed while the choices are open under the score: it keeps some room.
            if (practice.pianoShown && (beside || !options)) Piano(practice, Modifier.fillMaxWidth().height(110.dp))
        },
    )
}

/** The run so far in a few words: how much of it was right, and the last note. */
@Composable
private fun HowItWent(practice: PracticeRun, modifier: Modifier) {
    val palette = colours
    val summary = practice.summary
    Text(
        listOfNotNull(
            if (summary.expected > 0) "${summary.accuracy} %" else null,
            practice.last?.let { lastText(it) },
        ).joinToString(" · "),
        modifier,
        color = practice.last?.let { verdictColour(it.verdict, palette) } ?: palette.text,
        fontSize = 14.sp,
        maxLines = 1,
        textAlign = TextAlign.End,
    )
}

/** Everything a phone's run can be set to, and how the last one went. */
@Composable
private fun PhoneChoices(state: AppState, practice: PracticeRun) {
    Column(Modifier.fillMaxWidth().panel(300.dp).padding(12.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Section(R.string.practice_part) { PartChoices(practice) }
        Section(R.string.tempo) { TempoChoices(practice) }
        Section(R.string.practice_input) { InputChoices(practice) }
        Section(R.string.on_the_score) { ScoreChoices(practice.look) }
        Section(R.string.practice_loop) { LoopChoices(practice) }
        Section(R.string.practice_record) { RecordChoices(state, practice) }
        CheckRow(stringResource(R.string.piano), practice.pianoShown, { practice.pianoShown = it })
        Results(practice)
        Suggestions(practice)
    }
}

/** The marks, the waited-for notes, the effects and the cursor a run puts on the score. */
@Composable
private fun practiceOverlay(practice: PracticeRun): ScoreOverlay = pictureOverlay(
    practice.picture,
    practice.look,
    shown = { practice.shown },
    frame = { practice.frame },
    cursor = { if (practice.shown) practice.position.coerceAtLeast(0f) else null },
    following = { practice.running },
)

/** What a picture of practice puts on a score, in a run or a recording of one. */
fun pictureOverlay(
    picture: Picture,
    look: PracticeLook,
    shown: () -> Boolean,
    frame: () -> Long,
    cursor: () -> Float?,
    following: () -> Boolean,
    withBars: Boolean = true,
): ScoreOverlay {
    val score = Light // the score is light whatever the theme
    return ScoreOverlay(
        colours = {
            if (!shown()) {
                emptyMap()
            } else {
                picture.marks.mapValues { verdictColour(it.value, score) } +
                    picture.awaited.associateWith { score.accent }
            }
        },
        cursor = cursor,
        following = following,
        moved = { if (shown()) picture.moved(frame(), look) else emptyMap() },
        over = { view, sheets -> paintPractice(picture, look, frame(), view, sheets, score, withBars) },
    )
}

/** The shadow of what was played, the duration bars and the bursts, over the music. */
private fun DrawScope.paintPractice(
    picture: Picture,
    look: PracticeLook,
    now: Long,
    view: ScoreViewState,
    sheets: Sheets,
    score: Palette,
    withBars: Boolean,
) {
    val z = view.zoom
    fun across(page: Int, along: Float) = view.sheetLeft(sheets, page) + along * z
    fun y(page: Int, height: Float) = view.sheetTop(sheets, page) + height * z
    fun shows(at: Float) = at > -4 * z && at < size.height + 4 * z
    if (look.bars && withBars) {
        for (bar in picture.bars) {
            val top = y(bar.page, bar.place.top)
            if (!shows(top)) continue
            val colour = picture.marks[bar.event]?.let { verdictColour(it, score) } ?: score.accent
            paintLengthBar(Offset(across(bar.page, bar.place.left), top), bar.place.size * z, z, colour)
        }
    }
    if (look.shadow) {
        for (note in picture.shadows) {
            val middle = y(note.page, note.y)
            if (!shows(middle)) continue
            val x = across(note.page, note.x)
            val end = note.end
            if (end != null && end - note.x > RING) {
                drawRoundRect(
                    Shade.copy(alpha = 0.84f),
                    Offset(x + RING * z, middle - BAR_HEIGHT * z / 2),
                    Size((end - note.x - RING) * z, BAR_HEIGHT * z),
                    CornerRadius(BAR_HEIGHT * z / 2),
                )
            }
            val corner = Offset(x - RING * z, middle - 0.66f * z)
            val oval = Size(2 * RING * z, 1.32f * z)
            drawOval(Shade.copy(alpha = 0.27f), corner, oval)
            drawOval(Shade, corner, oval, style = Stroke(max(z * 0.14f, 1.5f)))
            if (note.ledger) {
                drawLine(Shade, Offset(x - 1.1f * z, middle), Offset(x + 1.1f * z, middle), max(z * 0.14f, 1.5f))
            }
        }
    }
    val effects = look.effects
    val colours = look.colours
    for ((event, progress, verdict) in picture.bursting(now, look)) {
        val head = sheets.heads[event] ?: continue
        val centre = Offset(across(head.page, head.x), y(head.page, head.y))
        paintBurst(effects, Burst(centre, BURST_HEAD * z, progress, verdictColour(verdict, score), event, colours))
    }
}

/** A duration bar: a box one note head thick, with an outline that shows where it ends. */
private fun DrawScope.paintLengthBar(corner: Offset, room: Size, z: Float, colour: Color) {
    val rounding = CornerRadius(min(room.height * CORNER, room.width / 2))
    drawRoundRect(colour.copy(alpha = 0.22f), corner, room, rounding)
    drawRoundRect(colour, corner, room, rounding, Stroke(max(z * 0.12f, 1.5f)))
}

/** The colour of the shadow of what was played, as the desktop's light score has it. */
private val Shade = Color(0xFF1F6FEB)

private const val RING = 0.85f
private const val BAR_HEIGHT = 0.5f
private const val CORNER = 0.22f
private const val BURST_HEAD = 0.9f

/** What the score shows of the playing. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun ScoreChoices(look: PracticeLook) {
    Column {
        CheckRow(stringResource(R.string.show_shadow), look.shadow, { look.shadow = it })
        CheckRow(stringResource(R.string.pulse_note), look.pulse, { look.pulse = it })
        CheckRow(stringResource(R.string.length_bars), look.bars, { look.bars = it })
    }
}

@Composable
internal fun Section(title: Int, content: @Composable ColumnScope.() -> Unit) {
    NamedSection(stringResource(title), content)
}

/** A [Section] whose title comes in words, as the core's translations give them. */
@Composable
internal fun NamedSection(title: String, content: @Composable ColumnScope.() -> Unit) {
    Column {
        Text(title, color = colours.textSecondary, fontSize = 13.sp, fontWeight = FontWeight.SemiBold)
        content()
    }
}

/** The delay calibration: tap along with the clicks, and the input delay is measured. */
@Composable
fun CalibrationDialog(practice: PracticeRun) {
    val now = practice.calibration ?: return
    val palette = colours
    AlertDialog(
        onDismissRequest = practice::closeCalibration,
        containerColor = palette.surface,
        title = { Text(stringResource(R.string.calibration_title), color = palette.text) },
        text = {
            Column(
                Modifier.fillMaxWidth(),
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.spacedBy(12.dp),
            ) {
                val said = when {
                    now.delayMs != null -> stringResource(R.string.calibration_found, now.delayMs)
                    now.tooFew -> stringResource(R.string.calibration_too_few)
                    else -> stringResource(R.string.calibration_tap, now.counted)
                }
                Text(said, color = palette.textSecondary, fontSize = 14.sp, textAlign = TextAlign.Center)
                when {
                    now.tooFew -> PushButton(stringResource(R.string.try_again), practice::calibrate)
                    now.delayMs == null -> TapPad(practice)
                }
            }
        },
        confirmButton = {
            TextButton(onClick = practice::closeCalibration) {
                Text(stringResource(R.string.close), color = palette.accent)
            }
        },
    )
}

/** A large pad that counts a tap the moment the finger lands, not when it lifts. */
@Composable
private fun TapPad(practice: PracticeRun) {
    val palette = colours
    Box(
        Modifier
            .size(150.dp)
            .clip(CircleShape)
            .background(palette.accent)
            .pointerInput(Unit) {
                awaitEachGesture {
                    awaitFirstDown()
                    practice.tapCalibration()
                }
            },
        contentAlignment = Alignment.Center,
    ) {
        Text(stringResource(R.string.tap), color = palette.onAccent, fontSize = 22.sp, fontWeight = FontWeight.Bold)
    }
}

/** Whether runs are recorded, and the way to the recordings. */
@Composable
private fun RecordChoices(state: AppState, practice: PracticeRun) {
    CheckRow(stringResource(R.string.record_run), practice.record, { practice.record = it })
    PushButton(stringResource(R.string.recordings), {
        practice.stop()
        state.recordings.show()
    })
}

/** The staves to play, in columns of three. */
@Composable
private fun PartChoices(practice: PracticeRun) {
    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        for ((column, names) in practice.parts.chunked(3).withIndex()) {
            Column {
                names.forEachIndexed { row, name ->
                    val staff = column * 3 + row
                    CheckRow(name, staff in practice.staves, { practice.choose(staff, it) })
                }
            }
        }
    }
}

@Composable
private fun TempoChoices(practice: PracticeRun) {
    Pick(R.string.wait_for_me, practice.waitForMe) { practice.waitForMe = true }
    Pick(R.string.keep_tempo, !practice.waitForMe) { practice.waitForMe = false }
}

@Composable
private fun Pick(text: Int, chosen: Boolean, onClick: () -> Unit) {
    val palette = colours
    Row(
        Modifier.clip(RoundedCornerShape(4.dp)).clickable(onClick = onClick).padding(end = 8.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        RadioButton(chosen, onClick, colors = RadioButtonDefaults.colors(selectedColor = palette.accent, unselectedColor = palette.borderStrong))
        Text(stringResource(text), color = palette.text, fontSize = 14.sp)
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
internal fun InputChoices(practice: PracticeRun, modifier: Modifier = Modifier) {
    val keysName = stringResource(R.string.input_keys)
    val microphone = stringResource(R.string.input_microphone)
    val inputs = listOf(PracticeRun.KEYS_INPUT to keysName) +
        practice.keyboards.map { PracticeRun.MIDI_INPUT + it to stringResource(R.string.input_midi, it) } +
        (PracticeRun.MIC_INPUT to microphone)
    Column(modifier) {
        FlowRow(
            horizontalArrangement = Arrangement.spacedBy(8.dp),
            verticalArrangement = Arrangement.spacedBy(6.dp),
        ) {
            Choice(
                inputs.map { it.second },
                inputs.indexOfFirst { it.first == practice.input }.coerceAtLeast(0),
                { practice.chooseInput(inputs[it].first) },
            )
            PushButton(stringResource(R.string.find_keyboards), practice::findKeyboards)
            PushButton(stringResource(R.string.calibrate), practice::calibrate)
            if (practice.delayMs != 0) {
                Text(
                    stringResource(R.string.delay_ms, practice.delayMs),
                    Modifier.align(Alignment.CenterVertically),
                    color = colours.textSecondary,
                    fontSize = 13.sp,
                )
            }
        }
        val game = practice.games.kind
        FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            // A game never plays its own bars in a run, and the rhythm takes any key at all.
            if (game == null) CheckRow(stringResource(R.string.hear_my_part), practice.hearPart, { practice.hearPart = it })
            CheckRow(stringResource(R.string.sound_my_notes), practice.echo, { practice.echo = it })
            if (game != Games.RHYTHM) CheckRow(stringResource(R.string.any_octave), practice.anyOctave, { practice.anyOctave = it })
        }
    }
}

@Composable
private fun Labelled(label: Int, content: @Composable () -> Unit) {
    Row(
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(8.dp),
        modifier = Modifier.padding(vertical = 2.dp),
    ) {
        Text(stringResource(label), Modifier.width(80.dp), color = colours.text, fontSize = 14.sp)
        content()
    }
}

@Composable
private fun LoopChoices(practice: PracticeRun) {
    val less = stringResource(R.string.less)
    val more = stringResource(R.string.more_of)
    CheckRow(stringResource(R.string.repeat_bars), practice.loopOn, { practice.changeLoop(on = it) })
    Labelled(R.string.from_bar) {
        Stepper(practice.loopFrom.toString(), { practice.changeLoop(from = practice.loopFrom - 1) }, { practice.changeLoop(from = practice.loopFrom + 1) }, less, more, width = 48.dp)
    }
    Labelled(R.string.to_bar) {
        Stepper(practice.loopTo.toString(), { practice.changeLoop(to = practice.loopTo - 1) }, { practice.changeLoop(to = practice.loopTo + 1) }, less, more, width = 48.dp)
    }
    CheckRow(stringResource(R.string.start_slower), practice.loopSlower, { practice.changeLoop(slower = it) })
    if (practice.loopSlower) {
        Labelled(R.string.begin_at) {
            Stepper("${practice.loopStart} %", { practice.changeLoop(start = practice.loopStart - 5) }, { practice.changeLoop(start = practice.loopStart + 5) }, less, more)
        }
        Labelled(R.string.faster_by) {
            Stepper("${practice.loopStep} %", { practice.changeLoop(step = practice.loopStep - 1) }, { practice.changeLoop(step = practice.loopStep + 1) }, less, more)
        }
        Text(stringResource(R.string.each_time), color = colours.textMuted, fontSize = 12.sp)
    }
}

@Composable
private fun Buttons(state: AppState, practice: PracticeRun) {
    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        PushButton(
            stringResource(if (practice.running) R.string.stop_short else R.string.start_practicing),
            { if (practice.running) practice.stop() else practice.start() },
            Modifier.questTarget(state, "practice_start"),
            tone = Tone.GO,
        )
        if (practice.running) PushButton(stringResource(R.string.restart), practice::start)
    }
}

@Composable
internal fun lastText(last: LastNote): String = when (last.verdict) {
    "correct" -> stringResource(R.string.last_right)
    "early" -> stringResource(R.string.last_early, last.milliseconds)
    "late" -> stringResource(R.string.last_late, last.milliseconds)
    "wrong" -> stringResource(R.string.last_wrong)
    else -> stringResource(R.string.last_missed)
}

@Composable
private fun Card(content: @Composable ColumnScope.() -> Unit) {
    val palette = colours
    val round = RoundedCornerShape(8.dp)
    Column(
        Modifier
            .fillMaxWidth()
            .clip(round)
            .background(palette.surface)
            .border(1.dp, palette.border, round)
            .padding(12.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.spacedBy(6.dp),
        content = content,
    )
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun Results(practice: PracticeRun) {
    val palette = colours
    val summary = practice.summary
    Card {
        Text(stringResource(R.string.how_it_went), color = palette.textSecondary, fontSize = 13.sp, fontWeight = FontWeight.SemiBold)
        Text(if (summary.expected > 0) "${summary.accuracy} %" else "–", color = palette.text, fontSize = 40.sp, fontWeight = FontWeight.Bold)
        if (summary.expected == 0) {
            Text(stringResource(R.string.choose_and_start), color = palette.textSecondary, fontSize = 13.sp, textAlign = TextAlign.Center)
            return@Card
        }
        Text(
            stringResource(R.string.found_notes, summary.found, summary.expected, summary.onTime),
            color = palette.text,
            fontSize = 13.sp,
            textAlign = TextAlign.Center,
        )
        Counts(summary)
        practice.last?.let { Text(lastText(it), color = verdictColour(it.verdict, palette), fontSize = 14.sp) }
    }
}

/** How many notes of a run took each verdict, each with its colour. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
internal fun Counts(summary: RunSummary) {
    FlowRow(horizontalArrangement = Arrangement.spacedBy(10.dp, Alignment.CenterHorizontally)) {
        Count("correct", summary.correct, R.string.right)
        Count("early", summary.early, R.string.early)
        Count("late", summary.late, R.string.late)
        Count("wrong", summary.wrong, R.string.wrong)
        Count("missed", summary.missed, R.string.missed)
        // How long notes were held, told only when a keyboard told it: as on the desktop.
        if (summary.short > 0) Count("short", summary.short, R.string.too_short)
        if (summary.long > 0) Count("long", summary.long, R.string.held_too_long)
    }
}

@Composable
private fun Count(verdict: String, count: Int, name: Int) {
    val palette = colours
    Row(verticalAlignment = Alignment.CenterVertically) {
        Column(Modifier.size(8.dp).clip(CircleShape).background(verdictColour(verdict, palette))) {}
        Text(" $count ${stringResource(name)}", color = palette.text, fontSize = 13.sp)
    }
}

@Composable
private fun Suggestions(practice: PracticeRun) {
    val palette = colours
    Card {
        Text(stringResource(R.string.practice_next), color = palette.textSecondary, fontSize = 13.sp, fontWeight = FontWeight.SemiBold)
        if (practice.advice.isEmpty()) {
            Text(stringResource(R.string.no_suggestions), color = palette.textMuted, fontSize = 13.sp, textAlign = TextAlign.Center)
        }
        for (item in practice.advice) {
            Text(item.text, Modifier.fillMaxWidth(), color = palette.text, fontSize = 13.sp)
            if (item.firstBar != null && item.staff != null) {
                PushButton(stringResource(R.string.loop_these), { practice.loop(item) })
            }
        }
        PushButton(stringResource(R.string.forget_history), practice::forget)
    }
}
