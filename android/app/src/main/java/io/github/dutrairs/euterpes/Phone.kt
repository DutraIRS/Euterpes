package io.github.dutrairs.euterpes

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.RowScope
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.defaultMinSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.selected
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

/** True where the phone's layout is shown: pages read it to narrow their margins and rows. */
val LocalCompact = staticCompositionLocalOf { false }

/** True where that phone lies on its side: its bars and tools stand beside the score, not under it. */
val LocalLow = staticCompositionLocalOf { false }

/** Narrower than this, the phone's layout (Material's compact width). */
val COMPACT_WIDTH = 600.dp

/** Lower than this (a phone on its side), the phone's layout too: a ribbon would fill it. */
val COMPACT_HEIGHT = 480.dp

/** Narrower than this, the one bar of a phone on its side leaves out what Tools has too. */
private val WHOLE_BAR = 760.dp

/** How wide a phone on its side has the pages' rail. */
val RAIL_WIDTH = 64.dp

/** The share of the page's width the tools have beside the score. */
private const val TOOLS_SHARE = 0.36f

/** A panel of tools: under a score it is [most] high and scrolls, beside it all of it shows. */
@Composable
fun Modifier.panel(most: Dp): Modifier =
    if (LocalLow.current) this else heightIn(max = most).verticalScroll(rememberScrollState())

/**
 * A phone's window: a slim top bar (the page, its few tools, and a menu for the rest), the page,
 * a bar of playback controls, and the pages along the bottom. On its side, where those bars would
 * leave the page no height, the pages stand along the left and the other two bars are one. The
 * bars take the sidebar's colour, as the desktop's title row and rail frame its page.
 */
@Composable
fun PhoneApp(state: AppState) {
    val palette = colours
    // While words are typed on the score, or its text, the bars make room for it above the keyboard.
    val typing = state.page == Page.WRITE && (state.entry != null || (state.textShown && keyboardShown()))
    val frame = Modifier.fillMaxSize().background(palette.sidebar).safeDrawingPadding()
    if (LocalLow.current) {
        Row(frame) {
            if (!typing) SideRail(state)
            Column(Modifier.weight(1f).fillMaxHeight()) {
                if (!typing) OneBar(state)
                PhonePage(state, Modifier.weight(1f))
            }
        }
    } else {
        Column(frame) {
            TopBar(state)
            PhonePage(state, Modifier.weight(1f))
            if (!typing) {
                PhoneTransport(state)
                BottomBar(state)
            }
        }
    }
}

/** The page, and over it, so that nothing under it moves, what the app has to say. */
@Composable
private fun PhonePage(state: AppState, modifier: Modifier) {
    Box(modifier.fillMaxWidth().background(colours.window)) {
        CurrentPage(state)
        // Over the score, not over the tools at its right on a phone on its side.
        val place = Modifier.align(if (LocalLow.current) Alignment.TopStart else Alignment.TopCenter)
        val share = state.soundShare
        if (state.message.isNotEmpty()) {
            Note(state.message, place)
        } else if (share != null) { // the soundfont's sound, while it is rendered
            Note(stringResource(R.string.soundfont_preparing, (share * 100).toInt()), place)
        }
    }
}

/**
 * A score and what goes with it: under it, or beside it on a phone on its side. [heading] stands
 * over the score, or first among the [tools] beside it; [foot] is as wide as the page in both.
 */
@Composable
fun ScoreAndTools(
    score: @Composable ColumnScope.() -> Unit,
    heading: @Composable ColumnScope.() -> Unit = {},
    foot: @Composable ColumnScope.() -> Unit = {},
    tools: (@Composable ColumnScope.() -> Unit)?,
) {
    val beside = LocalLow.current
    Column(Modifier.fillMaxSize()) {
        if (beside) {
            Row(Modifier.weight(1f).fillMaxWidth()) {
                Column(Modifier.weight(1f).fillMaxHeight(), content = score)
                if (tools != null) {
                    Column(Modifier.fillMaxWidth(TOOLS_SHARE).fillMaxHeight().verticalScroll(rememberScrollState())) {
                        heading()
                        tools()
                    }
                }
            }
        } else {
            heading()
            score()
            tools?.invoke(this)
        }
        foot()
    }
}

/** The top bar: the page's name (the score's title on Write), its tools, and the menu. */
@Composable
private fun TopBar(state: AppState) {
    Row(
        Modifier.fillMaxWidth().height(52.dp).padding(start = 16.dp, end = 4.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        PageName(state)
        if (state.page == Page.WRITE && state.ready) WriteButtons(state)
    }
}

/** The top bar and the playback controls in one, for a phone on its side. */
@Composable
private fun OneBar(state: AppState) {
    BoxWithConstraints {
        val whole = maxWidth >= WHOLE_BAR
        Row(
            Modifier.fillMaxWidth().height(44.dp).padding(start = 12.dp, end = 4.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            PageName(state)
            Playback(state, whole) { Where(state, 13.sp, Modifier.padding(horizontal = 4.dp).widthIn(min = 108.dp)) }
            if (state.page == Page.WRITE && state.ready) WriteButtons(state)
        }
    }
}

@Composable
private fun RowScope.PageName(state: AppState) {
    val writing = state.page == Page.WRITE && state.ready
    if (state.page == Page.TOOLS && state.ready) {
        ToolsTitle(state, Modifier.weight(1f).padding(end = 12.dp))
        return
    }
    val name = RailPages.firstOrNull { it.first == state.page }?.third ?: R.string.options
    Text(
        // As the desktop's window title: a star while the score has unsaved changes.
        if (writing) {
            state.opening ?: ((if (state.dirty) "*" else "") + state.title.ifEmpty { stringResource(R.string.untitled) })
        } else {
            stringResource(name)
        },
        Modifier.weight(1f),
        color = colours.text,
        fontSize = 18.sp,
        fontWeight = FontWeight.SemiBold,
        maxLines = 1,
        overflow = TextOverflow.Ellipsis,
    )
}

/** The Write page's few tools, and the menu for the rest. */
@Composable
private fun WriteButtons(state: AppState) {
    ToolButton(
        "write", stringResource(R.string.edit), state::toggleEditing,
        Modifier.questTarget(state, "edit"), checked = state.editing,
    )
    ToolButton("undo", stringResource(R.string.undo), state::undo, enabled = state.canUndo)
    ToolButton("redo", stringResource(R.string.redo), state::redo, enabled = state.canRedo)
    ToolButton(
        "panel", stringResource(R.string.text), state::toggleText,
        Modifier.questTarget(state, "text_button"), checked = state.textView,
    )
    MoreMenu(state)
}

/** One line of a menu: an icon and its words, lit when it is the one [checked]. */
@Composable
private fun MenuLine(icon: String, label: Int, checked: Boolean = false, action: () -> Unit) {
    val palette = colours
    val colour = if (checked) palette.accent else palette.text
    DropdownMenuItem(
        text = { Text(stringResource(label), color = colour) },
        onClick = action,
        modifier = Modifier.semantics { selected = checked },
        leadingIcon = { ToolIcon(icon, 20.dp, colour) },
    )
}

/** What the menu of the Write page shows: its own lines, or in their place those one of them opens. */
private enum class Menu { FILE, VIEW, EXPORT }

/** The view and the file commands, which the tablet has on its ribbon. */
@Composable
private fun MoreMenu(state: AppState) {
    var shown by remember { mutableStateOf<Menu?>(null) }
    val close = { shown = null }
    Box {
        ToolButton("more", stringResource(R.string.more), { shown = Menu.FILE }, Modifier.questTarget(state, "more"))
        DropdownMenu(shown != null, onDismissRequest = close, containerColor = colours.surface) {
            when (shown) {
                Menu.VIEW -> ViewLines(state, close)
                Menu.EXPORT -> ExportLines(state, close)
                else -> FileLines(state, close) { shown = it }
            }
        }
    }
}

/** The menu's own lines; [close] shuts the menu and [open] shows another's lines in it. */
@Composable
private fun FileLines(state: AppState, close: () -> Unit, open: (Menu) -> Unit) {
    val line = @Composable { icon: String, label: Int, action: () -> Unit ->
        MenuLine(icon, label) {
            close()
            action()
        }
    }
    MenuLine("pages", R.string.tab_view) { open(Menu.VIEW) }
    line("new", R.string.new_score, state::newScore)
    line("open", R.string.open_score) { state.page = Page.LIBRARY }
    line("save", R.string.save_score) { state.saveScore() }
    line("import", R.string.import_score, state::importScore)
    line("scan", R.string.scan, state::scanScore) // shown without the models too: it says why
    line("record", R.string.record, state::recordScore)
    MenuLine("export", R.string.export) { open(Menu.EXPORT) }
}

/** How the score is shown, the page in view and the zoom: these two rows leave the menu open. */
@Composable
private fun ColumnScope.ViewLines(state: AppState, close: () -> Unit) {
    val options = state.options
    for ((view, icon, label) in Views) {
        MenuLine(icon, label, checked = options.view == view) {
            close()
            state.showAs(view)
        }
    }
    if (options.view == PAGES) {
        MenuLine("two_pages", R.string.two_pages, checked = options.twoPages) {
            close()
            state.togglePairs()
        }
        PageTurner(state, Modifier.align(Alignment.CenterHorizontally))
    }
    Row(Modifier.align(Alignment.CenterHorizontally)) { ZoomButtons(state) }
}

/** The ways to show the score: each its name in the options, its icon and its words. */
private val Views = listOf(
    Triple(PAGES, "pages", R.string.show_pages),
    Triple(SCROLL, "scroll", R.string.show_scroll),
    Triple(FOLLOW, "follow", R.string.show_follow),
)

/** The kinds of export, as the desktop's Export menu lists them; [close] shuts the menu. */
@Composable
fun ExportLines(state: AppState, close: () -> Unit) {
    val palette = colours
    for (kind in ExportKind.entries) {
        val busy = state.exporting == kind
        DropdownMenuItem(
            text = { Text(stringResource(kind.label), color = if (busy) palette.accent else palette.text) },
            onClick = {
                close()
                state.export(kind)
            },
        )
    }
}

/**
 * A short message floating at the top of the page, where the tablet shows it inside its bar: it
 * takes no room, so the tabs and buttons under it stay where a finger expects them.
 */
@Composable
private fun Note(text: String, modifier: Modifier) {
    val palette = colours
    Text(
        text,
        modifier
            .padding(horizontal = 16.dp, vertical = 8.dp)
            .clip(RoundedCornerShape(8.dp))
            .background(palette.surfaceAlt)
            .border(1.dp, palette.border, RoundedCornerShape(8.dp))
            .padding(horizontal = 14.dp, vertical = 8.dp),
        color = palette.textSecondary,
        fontSize = 13.sp,
        maxLines = 2,
        overflow = TextOverflow.Ellipsis,
    )
}

/** The bar of playback controls under the page. */
@Composable
private fun PhoneTransport(state: AppState) {
    val border = colours.border
    Row(
        Modifier
            .fillMaxWidth()
            .background(colours.window)
            .height(52.dp)
            .drawBehind { drawLine(border, Offset(0f, 0f), Offset(size.width, 0f), 1.dp.toPx()) }
            .padding(horizontal = 6.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Playback(state, whole = true) { WhereInTwo(state, Modifier.weight(1f).padding(start = 4.dp)) }
    }
}

/**
 * The playback controls a phone has room for: play, stop, where the music is, the Tuner and the
 * Metronome pages (in a [whole] bar), the tempo (lit while the metronome ticks) with a small menu
 * for it and the metronome, and the microphone and sound.
 */
@Composable
private fun Playback(state: AppState, whole: Boolean, where: @Composable () -> Unit) {
    ToolButton(
        if (state.showsPause) "pause" else "play",
        stringResource(R.string.play_pause),
        state::playPause,
        Modifier.questTarget(state, "play"),
        enabled = state.ready && state.playable,
        tint = colours.success,
    )
    ToolButton("stop", stringResource(R.string.stop), { state.practice.stop(); state.stop() }, enabled = state.ready)
    where()
    // The metronome's page and its tempo sit side by side; both lit, they join as one piece.
    val metronomeShown = whole && state.page == Page.TOOLS && state.tool == Tool.METRONOME
    val both = metronomeShown && state.metronomeOn
    if (whole) {
        ToolButton(
            "fork",
            stringResource(R.string.page_tuner),
            { state.openTool(Tool.TUNER) },
            Modifier.questTarget(state, "fork"),
            checked = state.page == Page.TOOLS && state.tool == Tool.TUNER,
        )
        ToolButton(
            "metronome",
            stringResource(R.string.page_metronome),
            { state.openTool(Tool.METRONOME) },
            checked = metronomeShown,
            drawn = { tint -> MetronomeIcon(state, tint) }, // its rod swings while it ticks
            shape = if (both) RoundedCornerShape(topStart = 4.dp, bottomStart = 4.dp) else RoundedCornerShape(4.dp),
        )
    }
    TempoButton(state, if (both) RoundedCornerShape(topEnd = 4.dp, bottomEnd = 4.dp) else RoundedCornerShape(4.dp))
    ProblemsButton(state)
    MicButton(state)
    ToolButton(
        if (state.muted) "speaker_off" else "speaker",
        stringResource(if (state.muted) R.string.sound_muted else R.string.sound_on),
        state::toggleMute,
    )
}

/** The tempo, which opens how the music is played: how fast, with what, which bars and parts. */
@Composable
private fun TempoButton(state: AppState, shape: RoundedCornerShape) {
    val palette = colours
    val tempo = stringResource(R.string.tempo)
    var open by remember { mutableStateOf(false) }
    Box {
        // The same box as the bar's buttons, so their highlights match.
        Box(
            Modifier
                .questTarget(state, "tempo")
                .clip(shape)
                .background(if (state.metronomeOn) palette.accentSubtle else Color.Transparent)
                .clickable {
                    state.loadInstruments() // the staves Solo offers, as they are now
                    open = true
                }
                .semantics { contentDescription = tempo }
                .defaultMinSize(minWidth = 40.dp, minHeight = 40.dp)
                .padding(horizontal = 8.dp),
            contentAlignment = Alignment.Center,
        ) {
            Text("${state.tempoPercent} %", color = palette.text, fontSize = 14.sp)
        }
        DropdownMenu(open, onDismissRequest = { open = false }, containerColor = palette.surface) {
            Column(Modifier.padding(horizontal = 16.dp, vertical = 8.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    Text(tempo, color = palette.text, fontSize = 14.sp)
                    Stepper(
                        "${state.tempoPercent} %",
                        { state.changeTempo(state.tempoPercent - TEMPO_STEP) },
                        { state.changeTempo(state.tempoPercent + TEMPO_STEP) },
                        stringResource(R.string.slower),
                        stringResource(R.string.faster),
                    )
                }
                CheckRow(stringResource(R.string.metronome), state.metronomeOn, state::setMetronome)
                CheckRow(stringResource(R.string.constant_speed), state.options.constantSpeed, state::setConstantSpeed)
                CheckRow(stringResource(R.string.loop), state.loop != null, { state.toggleLoop() }, enabled = state.sheets != null)
                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    Text(stringResource(R.string.solo_menu), color = palette.text, fontSize = 14.sp)
                    val staves = state.instruments?.staves.orEmpty()
                    Choice(
                        listOf(stringResource(R.string.all_parts)) + staves.map { it.label },
                        staves.indexOfFirst { it.number == state.solo } + 1,
                        { state.hearAlone(staves.getOrNull(it - 1)?.number) },
                    )
                }
            }
        }
    }
}

/**
 * The pages along the bottom, each an icon over its name, the open one on a lighter pill; the
 * last, ≡, is Options, where Donate is too.
 */
@Composable
private fun BottomBar(state: AppState) {
    Row(Modifier.fillMaxWidth().height(64.dp).padding(horizontal = 4.dp), verticalAlignment = Alignment.CenterVertically) {
        PageItems(state, Modifier.weight(1f))
    }
}

/** The same pages along the left of a phone on its side. */
@Composable
private fun SideRail(state: AppState) {
    Column(Modifier.width(RAIL_WIDTH).fillMaxHeight(), verticalArrangement = Arrangement.SpaceEvenly) {
        PageItems(state, Modifier.fillMaxWidth())
    }
}

@Composable
private fun PageItems(state: AppState, place: Modifier) {
    for ((page, icon, label) in RailPages) {
        PageItem(
            icon, stringResource(label), state.page == page,
            place.questTarget(state, "nav_" + page.name.lowercase()),
        ) { state.page = page }
    }
    PageItem("menu", stringResource(R.string.options), state.page == Page.OPTIONS, place) { state.page = Page.OPTIONS }
}

@Composable
private fun PageItem(icon: String, name: String, chosen: Boolean, modifier: Modifier, onClick: () -> Unit) {
    val palette = colours
    Column(
        modifier
            .clip(RoundedCornerShape(8.dp))
            .clickable(onClick = onClick)
            .semantics { contentDescription = name }
            .padding(vertical = 6.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Box(
            Modifier
                .width(52.dp)
                .height(28.dp)
                .clip(RoundedCornerShape(14.dp))
                .background(if (chosen) palette.surface else Color.Transparent),
            contentAlignment = Alignment.Center,
        ) {
            ToolIcon(icon, 22.dp, if (chosen) palette.accent else palette.text)
        }
        Spacer(Modifier.height(3.dp))
        Text(
            name,
            color = if (chosen) palette.text else palette.textSecondary,
            fontSize = 11.sp,
            fontWeight = if (chosen) FontWeight.SemiBold else FontWeight.Normal,
            maxLines = 1,
        )
    }
}
