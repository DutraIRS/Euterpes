package io.github.dutrairs.euterpes

import android.content.Intent
import android.net.Uri
import androidx.activity.compose.BackHandler
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.awaitEachGesture
import androidx.compose.foundation.gestures.awaitFirstDown
import androidx.compose.ui.input.pointer.PointerEventPass
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.layout.Layout
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.RowScope
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.LocalTextStyle
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.SideEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.rememberTextMeasurer
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.TextUnit
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

/** The pages in the rail's order, with their icon and label, as the desktop's nav_rail.py. */
val RailPages = listOf(
    Triple(Page.WRITE, "write", R.string.page_write),
    Triple(Page.PRACTICE, "piano", R.string.page_practice),
    Triple(Page.TOOLS, "tools", R.string.page_tools),
    Triple(Page.LIBRARY, "library", R.string.page_library),
)

/**
 * Everything on screen, laid out for the screen's size: a tablet's as the desktop's, a phone's
 * (narrower than 600 dp, or lower than 480 dp) with the pages along the bottom, or along the
 * left while it lies on its side. Turning the screen, or unfolding a phone, switches at once.
 */
@Composable
fun App(state: AppState) {
    // The adventure learns of every touch, and takes none.
    val watched = Modifier.pointerInput(Unit) {
        awaitEachGesture {
            state.quest.touched(awaitFirstDown(requireUnconsumed = false, pass = PointerEventPass.Initial).position)
        }
    }
    // Measured in the density read here, not the box's own: when Android changes the density under
    // the running app (the display size setting), the box goes on measuring in the old one until
    // its size in pixels changes, and the phone's and the tablet's layouts came one change late.
    val density = LocalDensity.current
    BoxWithConstraints(Modifier.fillMaxSize().then(watched)) {
        val compact = with(density) {
            constraints.maxWidth.toDp() < COMPACT_WIDTH || constraints.maxHeight.toDp() < COMPACT_HEIGHT
        }
        // Wide enough for the tools beside the score, and too low for them under it.
        val low = with(density) {
            constraints.maxWidth.toDp() >= COMPACT_WIDTH && constraints.maxHeight.toDp() < COMPACT_HEIGHT
        }
        SideEffect { state.useLayout(compact, low) }
        BackHandler(enabled = state.stepsBack) { state.stepBack() } // a page's own comes before it
        CompositionLocalProvider(LocalCompact provides compact, LocalLow provides low) {
            if (compact) PhoneApp(state) else TabletApp(state)
            QuestLayer(state)
            // The windows are laid out for the same screen as the pages beneath them.
            AskDialog(state)
            ScoreDialogs(state)
            RecordDialog(state)
            AnnotationTextDialog(state)
            ProblemDialog(state)
            PieceDialog(state)
            LibraryDialogs(state)
            ScanningDialog(state)
        }
    }
}

/** The page chosen in the rail, or why there is none yet. */
@Composable
fun CurrentPage(state: AppState) {
    when {
        state.failure != null -> Message(stringResource(R.string.something_wrong, state.failure ?: ""))
        !state.ready -> Message(stringResource(R.string.starting))
        else -> when (state.page) {
            Page.WRITE -> WritePage(state)
            Page.PRACTICE -> PracticePage(state)
            Page.TOOLS -> ToolsPage(state)
            Page.LIBRARY -> LibraryPage(state)
            Page.OPTIONS -> OptionsPage(state)
        }
    }
}

/** Open a web address, as of words a score links, in the browser; nothing where there is none. */
fun openLink(context: android.content.Context, url: String) {
    if (!url.startsWith("https://") && !url.startsWith("http://")) return
    try {
        context.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
    } catch (_: android.content.ActivityNotFoundException) {
    }
}

/** Open the page where the project can be supported. */
fun donate(context: android.content.Context, state: AppState) = openLink(context, state.sponsorUrl)

/** A tablet's window, as the desktop's: the rail, the page, and the bar of controls under it. */
@Composable
private fun TabletApp(state: AppState) {
    val palette = colours
    // The status bar's strip, the rail and the ribbon's tab row share the sidebar's colour and
    // frame the page as one L, as the desktop's title row and rail do.
    Row(
        Modifier
            .fillMaxSize()
            .background(palette.sidebar)
            .safeDrawingPadding(),
    ) {
        NavRail(state)
        Column(Modifier.weight(1f).fillMaxHeight().background(palette.window)) {
            Box(Modifier.weight(1f).fillMaxWidth()) { CurrentPage(state) }
            TransportBar(state)
        }
    }
}

@Composable
private fun Message(text: String) {
    Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
        Text(text, color = colours.textSecondary, fontSize = 16.sp, textAlign = TextAlign.Center)
    }
}

/** The rail of pages at the left, Donate and Options at its foot. */
@Composable
private fun NavRail(state: AppState) {
    val palette = colours
    val context = LocalContext.current
    Column(
        Modifier
            .width(96.dp)
            .fillMaxHeight()
            .background(palette.sidebar)
            .padding(horizontal = 6.dp, vertical = 10.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.spacedBy(4.dp),
    ) {
        for ((page, icon, label) in RailPages) {
            RailButton(
                icon, stringResource(label), state.page == page,
                Modifier.questTarget(state, "nav_" + page.name.lowercase()),
            ) { state.page = page }
        }
        Spacer(Modifier.weight(1f))
        RailButton("heart", stringResource(R.string.donate), false, tint = palette.heart) {
            donate(context, state)
        }
        RailButton("settings", stringResource(R.string.options), state.page == Page.OPTIONS) {
            state.page = Page.OPTIONS
        }
    }
}

@Composable
private fun RailButton(
    icon: String,
    label: String,
    selected: Boolean,
    modifier: Modifier = Modifier,
    tint: androidx.compose.ui.graphics.Color? = null,
    onClick: () -> Unit,
) {
    val palette = colours
    Column(
        modifier
            .width(84.dp)
            .height(62.dp)
            .clip(RoundedCornerShape(6.dp))
            .background(if (selected) palette.surface else androidx.compose.ui.graphics.Color.Transparent)
            .clickable(onClick = onClick)
            .semantics { contentDescription = label }
            .padding(vertical = 6.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.Center,
    ) {
        ToolIcon(icon, 22.dp, tint ?: palette.text)
        Spacer(Modifier.height(4.dp))
        Text(
            label,
            color = if (selected) palette.text else palette.textSecondary,
            fontSize = 12.sp,
            maxLines = 1,
            overflow = TextOverflow.Visible,
        )
    }
}

/** The bar along the bottom: play, stop, loop, tempo, metronome; where the music is; sound. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun TransportBar(state: AppState) {
    val palette = colours
    val border = palette.border
    BarLines(
        Modifier
            .fillMaxWidth()
            .heightIn(min = 56.dp)
            .background(palette.window)
            .drawBehind { drawLine(border, Offset(0f, 0f), Offset(size.width, 0f), 1.dp.toPx()) }
            .padding(horizontal = 12.dp),
    ) {
        // In three sets, so that a window too narrow for them all breaks between sets.
        FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
            BarSet {
                ToolButton(
                    if (state.showsPause) "pause" else "play",
                    stringResource(R.string.play_pause),
                    state::playPause,
                    Modifier.questTarget(state, "play"),
                    enabled = state.ready && state.playable,
                    tint = palette.success,
                )
                ToolButton("stop", stringResource(R.string.stop), { state.practice.stop(); state.stop() }, enabled = state.ready)
                ToolButton(
                    "loop",
                    stringResource(R.string.loop),
                    state::toggleLoop,
                    enabled = state.ready && state.sheets != null,
                    checked = state.loop != null,
                )
                SoloButton(state)
            }
            BarSet {
                Text(stringResource(R.string.tempo), color = palette.text, fontSize = 14.sp)
                Box(Modifier.questTarget(state, "tempo")) {
                    Stepper(
                        "${state.tempoPercent} %",
                        { state.changeTempo(state.tempoPercent - TEMPO_STEP) },
                        { state.changeTempo(state.tempoPercent + TEMPO_STEP) },
                        stringResource(R.string.slower),
                        stringResource(R.string.faster),
                    )
                }
                Spacer(Modifier.width(6.dp))
            }
            BarSet {
                ToolButton(
                    "metronome",
                    stringResource(R.string.metronome),
                    { state.setMetronome(!state.metronomeOn) },
                    Modifier.questTarget(state, "metronome"),
                    label = stringResource(R.string.metronome),
                    checked = state.metronomeOn,
                    drawn = { tint -> MetronomeIcon(state, tint) }, // its stick swings while it ticks
                )
                CheckRow(stringResource(R.string.constant_speed), state.options.constantSpeed, state::setConstantSpeed)
            }
        }
        Box(contentAlignment = Alignment.Center) {
            val share = state.soundShare
            if (state.message.isNotEmpty() || share != null) {
                Text(
                    state.message.ifEmpty { stringResource(R.string.soundfont_preparing, ((share ?: 0f) * 100).toInt()) },
                    color = palette.textSecondary,
                    fontSize = 13.sp,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                )
            }
        }
        BarSet {
            Where(state, 14.sp)
            ProblemsButton(state)
            MicButton(state)
            ToolButton(
                if (state.muted) "speaker_off" else "speaker",
                stringResource(if (state.muted) R.string.sound_muted else R.string.sound_on),
                state::toggleMute,
            )
        }
    }
}

/** Controls of the bar that stay together. */
@Composable
private fun BarSet(content: @Composable RowScope.() -> Unit) = Row(
    Modifier.heightIn(min = 48.dp),
    horizontalArrangement = Arrangement.spacedBy(6.dp),
    verticalAlignment = Alignment.CenterVertically,
    content = content,
)

/**
 * The bar's three things: its controls, its message, and where the music is with the sound. In a
 * window too narrow for one line, as a tablet's held upright, the controls break between their
 * sets; where the rest no longer fits beside them, it goes underneath.
 */
@Composable
private fun BarLines(modifier: Modifier, content: @Composable () -> Unit) {
    Layout(content, modifier) { (first, middle, last), constraints ->
        val loose = constraints.copy(minWidth = 0, minHeight = 0)
        val controls = first.measure(loose)
        val sound = last.measure(loose)
        val width = constraints.maxWidth
        val gap = 6.dp.roundToPx()
        val beside = controls.width + gap + sound.width <= width
        val start = if (beside) controls.width + gap else 0
        val room = (width - start - gap - sound.width).coerceAtLeast(0)
        val message = middle.measure(loose.copy(minWidth = room, maxWidth = room))
        val tall = if (beside) maxOf(controls.height, sound.height) else controls.height + sound.height
        val height = maxOf(tall, constraints.minHeight)
        layout(width, height) {
            // Where the second thing's line begins, and that line's height.
            val top = if (beside) 0 else controls.height
            val line = height - top
            controls.placeRelative(0, if (beside) (height - controls.height) / 2 else 0)
            message.placeRelative(start, top + (line - message.height) / 2)
            sound.placeRelative(width - sound.width, top + (line - sound.height) / 2)
        }
    }
}

/** A tap on the tempo's − and +, in per cent: the desktop's step. */
const val TEMPO_STEP = 5

/** The desktop's problems button: how many the text has, a tap showing the next; none, no button. */
@Composable
fun ProblemsButton(state: AppState) {
    val count = state.textProblems.size
    if (count == 0) return
    ToolButton(
        "warning",
        stringResource(R.string.problems_show),
        state::nextProblem,
        label = count.toString(),
        tint = colours.warning,
    )
}

/** Solo, as the desktop's Playback menu: all parts, or one staff heard alone; lit while one is. */
@Composable
fun SoloButton(state: AppState) {
    var open by remember { mutableStateOf(false) }
    Box {
        PushButton(
            stringResource(R.string.solo_menu),
            {
                state.loadInstruments() // the staves as they are now, as the desktop lists them afresh
                open = true
            },
            enabled = state.ready && state.sheets != null,
            checked = state.solo != null,
        )
        SoloMenu(state, open) { open = false }
    }
}

/** The parts to hear alone, under whatever opened it. */
@Composable
private fun SoloMenu(state: AppState, open: Boolean, close: () -> Unit) {
    DropdownMenu(open, onDismissRequest = close, containerColor = colours.surface) {
        MenuChoice(stringResource(R.string.all_parts), chosen = state.solo == null) {
            close()
            state.hearAlone(null)
        }
        for (staff in state.instruments?.staves.orEmpty()) {
            MenuChoice(staff.label, chosen = state.solo == staff.number) {
                close()
                state.hearAlone(staff.number)
            }
        }
    }
}

/** The microphone's global mute, as the desktop's bar has it; lit while the tuner listens. */
@Composable
fun MicButton(state: AppState) {
    ToolButton(
        if (state.micMuted) "mic_off" else "mic",
        stringResource(if (state.micMuted) R.string.mic_muted else R.string.mic_on),
        state::toggleMic,
        checked = state.listening,
    )
}

/**
 * "Bar 3 · 0:07.5": where the music is ([where]), as a part of the screen on its own: while the
 * time goes by only this is composed again, not the bar around it.
 */
@Composable
fun Where(state: AppState, size: TextUnit, modifier: Modifier = Modifier) {
    val (bar, time) = where(state)
    WhereLine("${stringResource(R.string.where_bar, bar)} · $time", size, modifier)
}

/** The same for a bar short of room: the time under the bar, and its number alone where the word does not fit. */
@Composable
fun WhereInTwo(state: AppState, modifier: Modifier = Modifier) {
    val (bar, time) = where(state)
    val named = stringResource(R.string.where_bar, bar)
    val measurer = rememberTextMeasurer()
    BoxWithConstraints(modifier) {
        val style = whereStyle().copy(fontSize = 12.sp)
        val fits = measurer.measure(named, style, maxLines = 1).size.width <= constraints.maxWidth
        Column {
            WhereLine(if (fits) named else bar, 12.sp, Modifier.semantics { contentDescription = named })
            WhereLine(time, 12.sp)
        }
    }
}

@Composable
private fun WhereLine(text: String, size: TextUnit, modifier: Modifier = Modifier) {
    Text(
        text,
        modifier,
        color = colours.text,
        fontSize = size,
        lineHeight = size * 1.4f,
        maxLines = 1,
        overflow = TextOverflow.Ellipsis,
        style = whereStyle(),
    )
}

/**
 * Digits of one width ("tnum"): the time changes ten times a second, and a narrow 1 after a wide 0
 * made the text grow and shrink, so a line at the edge of its room flickered between whole and cut.
 */
@Composable
private fun whereStyle() = LocalTextStyle.current.copy(fontFeatureSettings = "tnum")

/** The bar the cursor is in, "3", and the time played, "0:07.5". */
@Composable
private fun where(state: AppState): Pair<String, String> {
    // While practicing, where the run is; while a game's bars are heard, where they are, in its bars.
    val games = state.practice.games
    val dictation = state.practice.dictation
    val run = when {
        dictation.listening -> dictation.position.coerceAtLeast(0f)
        games.listening -> games.position.coerceAtLeast(0f)
        state.practice.shown -> state.practice.position.coerceAtLeast(0f)
        else -> null
    }
    val sheets = when {
        dictation.listening -> dictation.heardSheets // the melody or the answer heard, in its bars
        run != null && games.kind != null -> games.sheets
        else -> state.sheets
    }
    val bar = sheets?.cursorAt(run ?: state.writtenSeconds)?.bar ?: 1
    val total = run ?: state.seconds
    val minutes = (total / 60).toInt()
    return bar.toString() to stringResource(R.string.where_time, minutes, total - minutes * 60)
}

/** A thin rule between groups, as the desktop's ribbon and bars have. */
@Composable
fun Divider(modifier: Modifier = Modifier) {
    val palette = colours
    Box(modifier.width(1.dp).height(36.dp).background(palette.border))
}

/** Space as wide as [dp]. */
@Composable
fun Gap(dp: Int) = Spacer(Modifier.size(dp.dp))
