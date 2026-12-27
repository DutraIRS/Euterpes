package io.github.dutrairs.euterpes

import androidx.activity.compose.BackHandler
import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.combinedClickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Checkbox
import androidx.compose.material3.CheckboxDefaults
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.toggleableState
import androidx.compose.ui.state.ToggleableState
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

/**
 * Dictation, as on the desktop: Play the melody as often as wanted, write it on the empty staff
 * here with the writing tools, and Check: the melody shows under the answer, its notes heard
 * right in green and the others in red, with the points of each part. Nothing goes to the Write
 * page or the open piece. A phone keeps the tools in sections under the answer and the choices
 * under Options; a tablet has them all in bars over it.
 */
@Composable
fun DictationPage(state: AppState, practice: PracticeRun) {
    if (LocalCompact.current) PhoneDictation(state, practice) else TabletDictation(state, practice)
}

@Composable
private fun PhoneDictation(state: AppState, practice: PracticeRun) {
    val d = practice.dictation
    val beside = LocalLow.current
    var options by remember { mutableStateOf(false) }
    BackHandler(enabled = options && !beside) { options = false } // Back closes the panel, not the app
    ScoreAndTools(
        heading = {
            PracticeTabs(practice)
            StepLines(state, d)
        },
        score = {
            Staves(state, d)
            DictationOutcome(state, d)
        },
        tools = {
            if (beside) {
                PhoneButtons(d)
                AnswerTools(state, d)
                PhoneChoices(state, d)
            } else {
                if (options) PhoneChoices(state, d) else AnswerTools(state, d)
                PhoneButtons(d) {
                    PushButton(stringResource(R.string.options), { options = !options }, checked = options)
                }
            }
        },
    )
}

/** What melody is made, folded under Options on a phone held upright. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun PhoneChoices(state: AppState, d: Dictation) {
    Column(
        Modifier.fillMaxWidth().panel(280.dp).padding(horizontal = 12.dp, vertical = 6.dp),
        verticalArrangement = Arrangement.spacedBy(8.dp),
    ) {
        LevelChoice(d, Modifier.fillMaxWidth())
        FlowRow(horizontalArrangement = Arrangement.spacedBy(12.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            BarsChoice(d)
            ClefChoice(d)
            FirstNoteRow(state, d)
        }
    }
}

/** The writing tools, a section at a time, and what the one in hand does. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun AnswerTools(state: AppState, d: Dictation) {
    val beside = LocalLow.current
    val sections = @Composable {
        if (d.tools.isNotEmpty()) {
            // A second tap on the section lit folds the tools away, as on the Write page.
            SectionRow(d.tools.map { it.caption }, d.section ?: "") {
                d.section = if (d.section == it) null else it
            }
        }
    }
    if (beside) sections() // read from the top down there; near the thumb under a score
    AnswerHint(state, d)
    val group = d.tools.firstOrNull { it.caption == d.section }
    if (group != null) {
        FlowRow(
            Modifier.fillMaxWidth().panel(160.dp).padding(vertical = 4.dp),
            horizontalArrangement = Arrangement.Center,
            verticalArrangement = Arrangement.spacedBy(4.dp),
        ) {
            for (symbol in group.symbols) ToolKey(state, d, symbol, large = true)
        }
    }
    if (!beside) sections()
}

/** Dictation's buttons in a line that scrolls, [more] at its end. */
@Composable
private fun PhoneButtons(d: Dictation, more: @Composable () -> Unit = {}) {
    Row(
        Modifier
            .fillMaxWidth()
            .horizontalScroll(rememberScrollState())
            .padding(horizontal = 8.dp, vertical = 4.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(8.dp),
    ) {
        PlayButton(d)
        CheckButton(d)
        PlayYoursButton(d)
        UndoButton(d)
        RedoButton(d)
        ClearButton(d)
        NewMelodyButton(d)
        more()
    }
}

@Composable
private fun TabletDictation(state: AppState, practice: PracticeRun) {
    val d = practice.dictation
    Column(Modifier.fillMaxSize()) {
        PracticeTabs(practice)
        Row(
            Modifier
                .fillMaxWidth()
                .heightIn(max = 180.dp)
                .horizontalScroll(rememberScrollState())
                .padding(horizontal = 8.dp, vertical = 6.dp),
            horizontalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            Bar(d.word("level")) {
                // The bars scroll sideways, so give the boxes a width to fit their words in:
                // with none, their words would have no room at all.
                LevelChoice(d, Modifier.widthIn(max = 360.dp))
                BarsChoice(d)
                ClefChoice(d, Modifier.widthIn(max = 240.dp))
            }
            Bar(d.word("melody")) {
                PlayButton(d)
                NewMelodyButton(d)
                FirstNoteRow(state, d)
            }
            Bar(d.word("answer")) {
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    CheckButton(d)
                    PlayYoursButton(d)
                }
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    UndoButton(d)
                    RedoButton(d)
                    ClearButton(d)
                }
            }
        }
        Row(
            Modifier
                .fillMaxWidth()
                .horizontalScroll(rememberScrollState())
                .padding(horizontal = 4.dp),
        ) {
            for (group in d.tools) ToolGroup(state, d, group)
        }
        AnswerHint(state, d)
        StepLines(state, d)
        Staves(state, d)
        DictationOutcome(state, d)
    }
}

/** One of the tablet's bars of choices and buttons, under its name. */
@Composable
private fun Bar(title: String, content: @Composable ColumnScope.() -> Unit) {
    NamedSection(title) {
        Column(verticalArrangement = Arrangement.spacedBy(6.dp), content = content)
    }
}

/** A group of writing tools, in two rows over its name, as the desktop's ribbon sets them. */
@Composable
private fun ToolGroup(state: AppState, d: Dictation, group: SymbolGroup) {
    val palette = colours
    val perRow = ((group.symbols.size + 1) / 2).coerceAtLeast(1)
    Row(Modifier.height(TOOLS_HEIGHT)) {
        Column(
            Modifier.fillMaxHeight().padding(horizontal = 6.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            Column(Modifier.weight(1f), verticalArrangement = Arrangement.Center) {
                for (row in group.symbols.chunked(perRow)) {
                    Row { for (symbol in row) ToolKey(state, d, symbol) }
                }
            }
            Text(group.caption, color = palette.textMuted, fontSize = 12.sp)
        }
        Box(Modifier.padding(vertical = 6.dp).width(1.dp).fillMaxHeight().background(palette.border))
    }
}

/** A writing tool's key; [large] on a phone's panel, for a finger rather than a pen. */
@Composable
private fun ToolKey(state: AppState, d: Dictation, symbol: Symbol, large: Boolean = false) {
    val pressed = d.armed == symbol.command
    val click = { d.tool(symbol.command) }
    val hold = { state.flash(symbol.tip) }
    if (large) SymbolKey(symbol, pressed, click, hold, width = 48.dp, height = 44.dp) else SymbolKey(symbol, pressed, click, hold)
}

/**
 * What to do now, and the melody's key and time. A phone gives the sentence two lines, to leave
 * the staves room; a tap on it says the whole.
 */
@Composable
private fun StepLines(state: AppState, d: Dictation) {
    val palette = colours
    val compact = LocalCompact.current
    val say = d.result?.say ?: d.word("ready")
    Column(Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 4.dp)) {
        Text(
            say,
            if (compact) Modifier.clickable { state.flash(say) } else Modifier,
            color = palette.textSecondary,
            fontSize = 13.sp,
            maxLines = if (compact) 2 else Int.MAX_VALUE,
            overflow = TextOverflow.Ellipsis,
        )
        if (d.about.isNotEmpty()) Text(d.about, color = palette.text, fontSize = 14.sp)
    }
}

/**
 * Give the first note, as the desktop's check box; a long press says its tip, as the desktop's
 * pointer resting on it would.
 */
@OptIn(ExperimentalFoundationApi::class)
@Composable
private fun FirstNoteRow(state: AppState, d: Dictation) {
    val palette = colours
    val words = d.word("first_note")
    val tip = d.word("first_note_tip")
    Row(
        Modifier
            .clip(RoundedCornerShape(4.dp))
            .combinedClickable(
                role = Role.Checkbox,
                onClick = { d.chooseFirstNote(!d.firstNote) },
                onLongClick = { state.flash(tip) },
            )
            .semantics {
                contentDescription = "$words, $tip"
                toggleableState = ToggleableState(d.firstNote)
            }
            .padding(end = 8.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Checkbox(
            checked = d.firstNote,
            onCheckedChange = null, // the row takes the tap, and the long press
            Modifier.padding(12.dp),
            colors = CheckboxDefaults.colors(
                checkedColor = palette.accent,
                checkmarkColor = palette.onAccent,
                uncheckedColor = palette.borderStrong,
            ),
        )
        Text(words, color = palette.text, fontSize = 14.sp)
    }
}

/** A button's words for a screen reader, with its tip, as the desktop's tool tip gives it. */
private fun Modifier.tipped(words: String, tip: String) = semantics { contentDescription = "$words, $tip" }

/** The answer staff, and once checked the melody under it, marked. */
@Composable
private fun ColumnScope.Staves(state: AppState, d: Dictation) {
    val result = d.result
    val score = Light // the score is light whatever the theme
    val answerOverlay = ScoreOverlay(
        colours = { d.chosen.associateWith { score.accent } },
        cursor = { if (d.listening && d.hearingAnswer) d.position.coerceAtLeast(0f) else null },
        following = { d.listening && d.hearingAnswer },
    )
    ScoreView(
        state,
        Modifier.weight(1f).fillMaxWidth(),
        overlay = answerOverlay,
        shown = d.answerSheets,
        view = d.answerView,
        tools = d,
    )
    if (result == null) return
    val melodyOverlay = ScoreOverlay(
        colours = {
            val marked = d.result
            if (marked == null) {
                emptyMap()
            } else {
                marked.right.associateWith { score.success } + marked.wrong.associateWith { score.danger }
            }
        },
        cursor = { if (d.listening && !d.hearingAnswer) d.position.coerceAtLeast(0f) else null },
        following = { d.listening && !d.hearingAnswer },
    )
    Text(
        d.word("the_melody"),
        Modifier.padding(horizontal = 12.dp, vertical = 2.dp),
        color = colours.textSecondary,
        fontSize = 13.sp,
        fontWeight = FontWeight.SemiBold,
    )
    ScoreView(state, Modifier.weight(1f).fillMaxWidth(), melodyOverlay, d.melodySheets, d.melodyView)
}

/**
 * The armed tool and how to put it down, and for the notes chosen, whatever is armed, what the
 * desktop's keys do to them: a step up or down (the arrows), an octave (Ctrl and the arrows), and
 * Delete, which turns them into rests.
 */
@Composable
private fun AnswerHint(state: AppState, d: Dictation) {
    val palette = colours
    val armed = d.armed
    val some = d.chosen.isNotEmpty()
    if (armed == null && !some) return
    Row(
        Modifier
            .fillMaxWidth()
            .background(if (armed != null) palette.accentSubtle else Color.Transparent)
            .padding(start = 12.dp, end = 4.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        if (armed != null) {
            val name = d.tools.flatMap { it.symbols }.firstOrNull { it.command == armed }?.name ?: armed
            val hint = when {
                d.waiting -> stringResource(R.string.span_last)
                armed.startsWith("value ") -> stringResource(R.string.armed_value, name)
                armed == "legato" -> stringResource(R.string.armed_span, name)
                else -> stringResource(R.string.armed_tool, name)
            }
            Text(
                hint,
                Modifier
                    .weight(1f)
                    .clickable { state.flash(hint) } // cut short beside the buttons: a tap says it all
                    .padding(vertical = 6.dp),
                color = palette.text,
                fontSize = 13.sp,
                maxLines = if (some) 2 else 3,
                overflow = TextOverflow.Ellipsis,
            )
        } else {
            Spacer(Modifier.weight(1f))
        }
        if (some) {
            for ((icon, words, command) in MOVES) {
                ToolButton(icon, stringResource(words), { d.move(command) })
            }
            ToolButton("clear", stringResource(R.string.delete), d::delete)
        }
        if (armed != null) {
            SmallTool(stringResource(R.string.stop_tool), stringResource(R.string.stop_tool), d::stopTool)
        }
    }
}

/** The moves of the notes chosen, as the Write page's Selection group has them. */
private val MOVES = listOf(
    Triple("step_up", R.string.step_up, "up"),
    Triple("step_down", R.string.step_down, "down"),
    Triple("octave_up", R.string.octave_up_step, "octave up"),
    Triple("octave_down", R.string.octave_down_step, "octave down"),
)

/** The answer's points of the most, and each part's, as the desktop's figure and detail line. */
@OptIn(ExperimentalLayoutApi::class, ExperimentalFoundationApi::class)
@Composable
private fun DictationOutcome(state: AppState, d: Dictation) {
    val result = d.result ?: return
    val palette = colours
    val total = "${result.total} / ${result.maximum}"
    val parts: @Composable () -> Unit = {
        for (part in result.points) {
            val figure = "${part.points} / ${part.most}"
            Text(
                buildAnnotatedString {
                    append(part.name)
                    append(' ')
                    withStyle(SpanStyle(fontWeight = FontWeight.Bold)) { append(figure) }
                },
                Modifier
                    .combinedClickable(onClick = { state.flash(part.tip) }, onLongClick = { state.flash(part.tip) })
                    .semantics { contentDescription = "${part.name} $figure: ${part.tip}" },
                color = palette.text,
                fontSize = 13.sp,
                maxLines = 1,
            )
        }
    }
    if (LocalCompact.current) {
        // A phone keeps the figure and the parts on one line that scrolls, to leave the staves room.
        Row(
            Modifier
                .fillMaxWidth()
                .horizontalScroll(rememberScrollState())
                .padding(horizontal = 12.dp, vertical = 2.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            Text(total, color = palette.text, fontSize = 20.sp, fontWeight = FontWeight.Bold)
            parts()
        }
        return
    }
    Column(
        Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 2.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.spacedBy(2.dp),
    ) {
        Text(total, color = palette.text, fontSize = 24.sp, fontWeight = FontWeight.Bold)
        FlowRow(
            horizontalArrangement = Arrangement.spacedBy(10.dp, Alignment.CenterHorizontally),
            verticalArrangement = Arrangement.spacedBy(2.dp),
        ) {
            parts()
        }
    }
}

@Composable
private fun LevelChoice(d: Dictation, modifier: Modifier = Modifier) {
    if (d.levels.isEmpty()) return
    Choice(
        d.levels.map { it.second },
        d.levels.indexOfFirst { it.first == d.level }.coerceAtLeast(0),
        { d.chooseLevel(d.levels[it].first) },
        modifier,
        enabled = d.choosable,
    )
}

@Composable
private fun BarsChoice(d: Dictation) {
    Named(d.word("bars")) {
        Stepper(
            "${d.bars}",
            { d.chooseBars(d.bars - 1) },
            { d.chooseBars(d.bars + 1) },
            stringResource(R.string.less),
            stringResource(R.string.more_of),
            width = 40.dp,
            enabled = d.choosable,
        )
    }
}

@Composable
private fun ClefChoice(d: Dictation, modifier: Modifier = Modifier) {
    if (d.clefs.isEmpty()) return
    Choice(
        d.clefs.map { it.second },
        d.clefs.indexOfFirst { it.first == d.clef }.coerceAtLeast(0),
        { d.chooseClef(d.clefs[it].first) },
        modifier,
        enabled = d.choosable,
    )
}

@Composable
private fun PlayButton(d: Dictation) {
    val melody = d.listening && !d.hearingAnswer
    // Plain, as the desktop's: only Check is green.
    PushButton(
        d.word(if (melody) "stop" else "play"),
        d::play,
        if (melody) Modifier else Modifier.tipped(d.word("play"), d.word("play_tip")),
        enabled = d.ready,
        checked = melody,
    )
}

@Composable
private fun CheckButton(d: Dictation) {
    PushButton(
        d.word("check"),
        d::check,
        Modifier.tipped(d.word("check"), d.word("check_tip")),
        tone = Tone.GO,
        enabled = d.ready,
    )
}

@Composable
private fun PlayYoursButton(d: Dictation) {
    val answer = d.listening && d.hearingAnswer
    PushButton(
        d.word(if (answer) "stop" else "play_yours"),
        d::playAnswer,
        if (answer) Modifier else Modifier.tipped(d.word("play_yours"), d.word("play_yours_tip")),
        enabled = d.ready && (d.result != null || answer),
        checked = answer,
    )
}

@Composable
private fun UndoButton(d: Dictation) {
    PushButton(
        d.word("undo"),
        d::undo,
        Modifier.tipped(d.word("undo"), d.word("undo_tip")),
        enabled = d.canUndo,
    )
}

@Composable
private fun RedoButton(d: Dictation) {
    PushButton(stringResource(R.string.redo), d::redo, enabled = d.canRedo)
}

@Composable
private fun ClearButton(d: Dictation) {
    PushButton(
        d.word("clear"),
        d::clear,
        Modifier.tipped(d.word("clear"), d.word("clear_tip")),
        enabled = d.ready,
    )
}

@Composable
private fun NewMelodyButton(d: Dictation) {
    PushButton(d.word("new_melody"), d::newMelody, enabled = d.choosable)
}

/** The height of the tablet's bar of writing tools: two rows of keys over their names. */
private val TOOLS_HEIGHT = 96.dp
