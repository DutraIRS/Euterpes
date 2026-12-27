package io.github.dutrairs.euterpes

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.Canvas
import androidx.compose.ui.graphics.nativeCanvas
import androidx.compose.ui.graphics.toArgb
import androidx.compose.ui.platform.LocalContext
import androidx.core.content.res.ResourcesCompat
import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.relocation.BringIntoViewRequester
import androidx.compose.foundation.relocation.bringIntoViewRequester
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.foundation.combinedClickable
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.TextButton
import androidx.compose.runtime.getValue
import androidx.compose.runtime.key
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.focus.onFocusChanged
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.runtime.snapshotFlow
import androidx.compose.ui.text.TextLayoutResult
import androidx.compose.ui.text.TextRange
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.style.TextDecoration
import kotlinx.coroutines.flow.filterNotNull
import kotlinx.coroutines.flow.first
import kotlin.math.ceil
import androidx.compose.ui.text.input.OffsetMapping
import androidx.compose.ui.text.input.TextFieldValue
import androidx.compose.ui.text.input.TransformedText
import androidx.compose.ui.text.input.VisualTransformation
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextDirection
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.gestures.detectHorizontalDragGestures
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.layout.Layout
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.LocalTextStyle
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.semantics.Role
import androidx.compose.runtime.compositionLocalOf
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.foundation.selection.selectable
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

/** The Write page, as on the desktop: the ribbon, the LilyPond text at the left, the score. */
@Composable
fun WritePage(state: AppState) {
    if (LocalCompact.current) {
        PhoneWritePage(state)
        return
    }
    Column(Modifier.fillMaxSize()) {
        Ribbon(state)
        HintLine(state)
        // The box's own maxWidth keeps the old density for a change of display size alone.
        val density = LocalDensity.current
        BoxWithConstraints(Modifier.weight(1f).fillMaxWidth()) {
            // The score keeps at least a third of the width, however wide the text is dragged.
            val widest = with(density) { constraints.maxWidth.toDp() * 2 / 3 }.value
            Row(Modifier.fillMaxSize()) {
                if (state.showText) {
                    val wide = state.textWidth.coerceAtMost(widest).dp
                    TextPanel(state, Modifier.fillMaxHeight().width(wide).questTarget(state, "text"))
                }
                SlideTab(state, widest)
                ScoreView(state, Modifier.weight(1f).fillMaxHeight().questTarget(state, "score"))
            }
        }
    }
}

/**
 * The Write page on a phone: the score, or the text in its place, and in Edit the ribbon under it,
 * or beside it on a phone on its side.
 */
@Composable
private fun PhoneWritePage(state: AppState) {
    // Out of Edit the score is only read: the tabs go, and the music has the room.
    // While words are typed, the score has it too.
    val tools = state.editing && state.entry == null
    ScoreAndTools(
        score = {
            Box(Modifier.weight(1f).fillMaxWidth()) {
                if (state.textView) {
                    TextPanel(state, Modifier.fillMaxSize().questTarget(state, "text"))
                } else {
                    ScoreView(state, Modifier.fillMaxSize().questTarget(state, "score"))
                }
            }
        },
        tools = if (tools) ({ PhoneRibbon(state) }) else null,
    )
}

/**
 * A phone's ribbon. Under the score its tabs run along the foot: a tab opens a second row, the
 * names of its sections, and above it the symbols of the one chosen, the score still in sight, so
 * a symbol can be tapped and then a note, as on the tablet; a second tap on the tab closes both.
 * Beside the score there is room for all of it, and it is read from the top down.
 */
@Composable
private fun PhoneRibbon(state: AppState) {
    val beside = LocalLow.current
    val open = if (beside) state.paletteTab.coerceAtLeast(0) else state.paletteTab
    val sections = if (open >= 0) sectionsOf(state, open) else emptyList()
    // At first the Write tab shows its note values, past Mouse and Bars in the row.
    val first = state.palette?.tab("write")?.firstOrNull()?.caption.takeIf { open == 0 }
    val section = state.paletteSections[open]?.takeIf { it in sections } ?: first ?: sections.firstOrNull()
    val names = @Composable { if (section != null) SectionRow(sections, section) { state.paletteSections[open] = it } }
    val tabs = @Composable { TabRow(open) { state.paletteTab = if (open == it && !beside) -1 else it } }
    Column(Modifier.questTarget(state, "ribbon")) {
        if (beside) {
            tabs()
            names()
            HintLine(state)
            OpenSection(state, open, section)
            return@Column
        }
        HintLine(state)
        if (open >= 0) {
            OpenSection(state, open, section)
            names()
        }
        tabs()
    }
}

/** The symbols of a tab's [section], or all of a tab without sections. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun OpenSection(state: AppState, tab: Int, section: String?) {
    FlowRow(
        Modifier.fillMaxWidth().ruledAbove().panel(200.dp).padding(4.dp),
        horizontalArrangement = if (section == null) Arrangement.Start else Arrangement.Center,
    ) {
        CompositionLocalProvider(LocalSection provides section) { RibbonTabContent(state, tab) }
    }
}

/** The phone's ribbon tabs in one row, the [open] one lit: the view is in the page's menu instead. */
@Composable
private fun TabRow(open: Int, choose: (Int) -> Unit) {
    Row(Modifier.fillMaxWidth().ruledAbove().horizontalScroll(rememberScrollState()).padding(horizontal = 6.dp)) {
        (Tabs - R.string.tab_view).forEachIndexed { index, label ->
            RibbonTab(stringResource(label), open == index) { choose(index) }
        }
    }
}

/** A line along the top, between a row of the phone's ribbon and what stands over it. */
@Composable
private fun Modifier.ruledAbove(): Modifier {
    val border = colours.border
    return drawBehind { drawLine(border, Offset(0f, 0f), Offset(size.width, 0f), 1.dp.toPx()) }
}

/** The one section of a tab to show, by its caption, or null for every group of it. */
private val LocalSection = compositionLocalOf<String?> { null }

/**
 * The names of a phone's sections of a ribbon tab, in the order offered; none for a tab small
 * enough to show whole (Instruments).
 */
@Composable
private fun sectionsOf(state: AppState, tab: Int): List<String> {
    fun captions(name: String) = state.palette?.tab(name)?.map { it.caption }.orEmpty()
    return when (tab) {
        0 -> listOf(stringResource(R.string.group_mouse), stringResource(R.string.group_bars)) +
            captions("write") + stringResource(R.string.group_annotations) +
            stringResource(R.string.group_clipboard) +
            stringResource(R.string.group_selection) +
            stringResource(R.string.group_words)
        1 -> captions("marks")
        2 -> captions("score") + stringResource(R.string.page_typesetting)
        3 -> emptyList()
        else -> listOf(R.string.group_zoom, R.string.group_show, R.string.group_text)
            .map { stringResource(it) }
    }
}

/** The second level of a phone's ribbon: a tab's sections, the one shown lit. */
@Composable
@OptIn(ExperimentalFoundationApi::class)
fun SectionRow(sections: List<String>, chosen: String, choose: (String) -> Unit) {
    val palette = colours
    Row(
        Modifier.fillMaxWidth().ruledAbove().horizontalScroll(rememberScrollState()).padding(6.dp),
        horizontalArrangement = Arrangement.spacedBy(6.dp),
    ) {
        for (name in sections) {
            val shown = name == chosen
            val sight = remember { BringIntoViewRequester() }
            // Again when the row is laid out afresh: a tab opened on a section far along.
            LaunchedEffect(shown) { if (shown) sight.bringIntoView() }
            Text(
                name,
                Modifier
                    .bringIntoViewRequester(sight)
                    .clip(RoundedCornerShape(16.dp))
                    .background(if (shown) palette.accentSubtle else Color.Transparent)
                    .border(1.dp, if (shown) palette.accent else palette.border, RoundedCornerShape(16.dp))
                    .selectable(selected = shown, role = Role.Tab) { choose(name) }
                    .padding(horizontal = 12.dp, vertical = 7.dp),
                color = if (shown) palette.text else palette.textSecondary,
                fontSize = 14.sp,
            )
        }
    }
}

/** A ribbon tab's groups: the Write, Marks, Score or View tab's. */
@Composable
private fun RibbonTabContent(state: AppState, tab: Int) {
    when (tab) {
        0 -> WriteTab(state)
        1 -> state.palette?.tab("marks")?.forEach { SymbolGroupView(state, it) }
        2 -> {
            state.palette?.tab("score")?.forEach { SymbolGroupView(state, it) }
            PageDressGroup(state)
        }
        3 -> InstrumentsTab(state)
        else -> ViewTab(state)
    }
}

@Composable
private fun PageDressGroup(state: AppState) {
    var open by remember { mutableStateOf(false) }
    val caption = stringResource(R.string.page_typesetting)
    Group(caption) {
        PushButton(caption, { open = true })
    }
    if (open) {
        AlertDialog(
            onDismissRequest = { open = false },
            title = { Text(caption) },
            text = {
                Column(Modifier.fillMaxWidth().verticalScroll(rememberScrollState())) {
                    PageDressOptions(state.options)
                }
            },
            confirmButton = {
                TextButton(onClick = { open = false }) { Text(stringResource(R.string.ok)) }
            },
        )
    }
}

private val Tabs = listOf(
    R.string.tab_write,
    R.string.tab_marks,
    R.string.tab_score,
    R.string.tab_instruments,
    R.string.tab_view,
)

/**
 * The ribbon's top line, of two things: the tabs at the left and the tools at the right. Where the
 * window is too narrow for both, as a tablet's held upright, the tools go above, and the tabs stay
 * beside what they open.
 */
@Composable
private fun TabsAndTools(modifier: Modifier, content: @Composable () -> Unit) {
    Layout(content, modifier) { measurables, constraints ->
        val (tabs, tools) = measurables.map { it.measure(constraints.copy(minWidth = 0, minHeight = 0)) }
        val width = constraints.maxWidth
        val beside = tabs.width + tools.width <= width
        val height = if (beside) maxOf(tabs.height, tools.height) else tools.height + tabs.height
        layout(width, height) {
            tabs.placeRelative(0, if (beside) (height - tabs.height) / 2 else tools.height)
            tools.placeRelative(width - tools.width, if (beside) (height - tools.height) / 2 else 0)
        }
    }
}

/** The ribbon: its tabs, the file buttons at the right, and the chosen tab's groups. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun Ribbon(state: AppState) {
    val palette = colours
    val border = palette.border
    Column(
        Modifier
            .fillMaxWidth()
            .background(palette.window)
            .drawBehind {
                drawLine(border, Offset(0f, size.height), Offset(size.width, size.height), 1.dp.toPx())
            },
    ) {
        // No more than 4 dp at the sides: a tablet held upright, 800 dp wide, fits the tools in a line.
        TabsAndTools(Modifier.fillMaxWidth().background(palette.sidebar).padding(horizontal = 4.dp)) {
            Row {
                Tabs.forEachIndexed { index, label -> RibbonTab(stringResource(label), state.ribbonTab == index) { state.ribbonTab = index } }
            }
            // In three sets, so that a window too narrow for them all breaks between sets.
            FlowRow(horizontalArrangement = Arrangement.End) {
                // Edit, Undo and Redo stay in sight on every tab (as the desktop will
                // have Undo and Redo). Out of Edit, the score is only read: it pans and zooms freely.
                Row(verticalAlignment = Alignment.CenterVertically) {
                    ToolButton(
                        "write",
                        stringResource(R.string.edit),
                        state::toggleEditing,
                        Modifier.questTarget(state, "edit"),
                        label = stringResource(R.string.edit),
                        checked = state.editing,
                    )
                    ToolButton("undo", stringResource(R.string.undo), state::undo, label = stringResource(R.string.undo), enabled = state.canUndo)
                    ToolButton("redo", stringResource(R.string.redo), state::redo, label = stringResource(R.string.redo), enabled = state.canRedo)
                    Divider(Modifier.padding(horizontal = 4.dp).height(24.dp))
                }
                Row(verticalAlignment = Alignment.CenterVertically) {
                    ToolButton("new", stringResource(R.string.new_score), state::newScore)
                    ToolButton("open", stringResource(R.string.open_score), { state.page = Page.LIBRARY })
                    ToolButton(
                        "save", stringResource(R.string.save_score), { state.saveScore() },
                        Modifier.questTarget(state, "save"), checked = state.dirty,
                    )
                    Divider(Modifier.padding(horizontal = 4.dp).height(24.dp))
                }
                Row(verticalAlignment = Alignment.CenterVertically) {
                    ToolButton("import", stringResource(R.string.import_score), state::importScore, label = stringResource(R.string.import_score))
                    // Shown without the models too, so the way in is found: a tap says why it cannot read.
                    ToolButton("scan", stringResource(R.string.scan_score), state::scanScore, label = stringResource(R.string.scan))
                    ToolButton("record", stringResource(R.string.record), state::recordScore, label = stringResource(R.string.record))
                    var exports by remember { mutableStateOf(false) }
                    Box {
                        ToolButton(
                            "export",
                            stringResource(R.string.export),
                            { exports = true },
                            label = stringResource(R.string.export),
                            checked = state.exporting != null,
                        )
                        DropdownMenu(exports, onDismissRequest = { exports = false }, containerColor = colours.surface) {
                            ExportLines(state) { exports = false }
                        }
                    }
                }
            }
        }
        Row(
            Modifier
                .fillMaxWidth()
                .height(104.dp)
                .horizontalScroll(rememberScrollState())
                .padding(horizontal = 8.dp, vertical = 4.dp),
            verticalAlignment = Alignment.Top,
        ) {
            RibbonTabContent(state, state.ribbonTab)
        }
    }
}

@Composable
private fun RibbonTab(label: String, chosen: Boolean, onClick: () -> Unit) {
    val palette = colours
    val accent = palette.accent
    Box(
        Modifier
            .clickable(onClick = onClick)
            .drawBehind {
                if (chosen) {
                    val y = size.height - 1.5.dp.toPx()
                    drawLine(accent, Offset(6.dp.toPx(), y), Offset(size.width - 6.dp.toPx(), y), 3.dp.toPx())
                }
            }
            .padding(horizontal = 14.dp, vertical = 10.dp),
    ) {
        Text(
            label,
            color = if (chosen) palette.text else palette.textSecondary,
            fontSize = 15.sp,
            fontWeight = if (chosen) FontWeight.SemiBold else FontWeight.Normal,
        )
    }
}

/** The most symbols a phone sets in one row. */
private const val ACROSS = 9

/** How tall a ribbon group is: two rows of symbols and the caption. */
private val GROUP_HEIGHT = 96.dp

/** A captioned group of the ribbon, as the desktop's: its tools, then its name under them. */
@Composable
@OptIn(ExperimentalLayoutApi::class)
private fun Group(caption: String, content: @Composable () -> Unit) {
    val palette = colours
    val section = LocalSection.current
    if (section != null) { // its name is lit in the row below: only what it holds is shown
        if (section == caption) {
            // What does not fit across the phone goes on a second row, never squeezed narrow.
            FlowRow(
                Modifier.fillMaxWidth().padding(vertical = 4.dp),
                horizontalArrangement = Arrangement.Center,
                verticalArrangement = Arrangement.spacedBy(4.dp),
            ) { content() }
        }
        return
    }
    Row(Modifier.height(GROUP_HEIGHT)) {
        Column(
            Modifier.fillMaxHeight().padding(horizontal = 6.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            Row(Modifier.weight(1f), verticalAlignment = Alignment.CenterVertically) { content() }
            Text(caption, color = palette.textMuted, fontSize = 12.sp)
        }
        Box(Modifier.padding(vertical = 6.dp).width(1.dp).fillMaxHeight().background(palette.border))
    }
}

/** A large ribbon button: a big icon over its label; without one, [name] is what is read aloud. */
@Composable
private fun BigButton(
    icon: String,
    label: String,
    onClick: () -> Unit,
    enabled: Boolean = true,
    checked: Boolean = false,
    width: Dp = 64.dp,
    name: String = label,
) {
    val palette = colours
    Column(
        Modifier
            .widthIn(min = width)
            .clip(RoundedCornerShape(4.dp))
            .background(if (checked) palette.accentSubtle else Color.Transparent)
            .clickable(enabled = enabled, onClick = onClick)
            .semantics { contentDescription = name }
            .padding(horizontal = 8.dp, vertical = 6.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        ToolIcon(icon, 28.dp, if (enabled) palette.text else palette.textMuted)
        if (label.isNotEmpty()) {
            Text(
                label,
                color = if (enabled) palette.text else palette.textMuted,
                fontSize = 13.sp,
                lineHeight = 15.sp,
                textAlign = TextAlign.Center,
            )
        }
    }
}

/** The Write tab, as the desktop's: Mouse, Bars, the shared palette's groups and Clipboard. */
@Composable
private fun WriteTab(state: AppState) {
    Group(stringResource(R.string.group_mouse)) {
        BigButton("hand", stringResource(R.string.move_tool), { state.command(MOVE) }, checked = state.armed == MOVE)
    }
    Group(stringResource(R.string.group_bars)) {
        for ((tool, words) in listOf("bar one" to R.string.bar_one, "bar all" to R.string.bar_all)) {
            BigButton(
                tool.replace(' ', '_'), stringResource(words), { state.command(tool) },
                checked = state.armed == tool,
            )
        }
        BarMenu(state)
    }
    state.palette?.tab("write")?.forEach { SymbolGroupView(state, it) }
    AnnotationGroup(state)
    ClipboardGroup(state)
    SelectionGroup(state)
    Group(stringResource(R.string.group_words)) {
        for ((tool, words) in listOf(LYRICS to R.string.lyrics_tool, CHORD to R.string.chord_tool)) {
            BigButton(tool, stringResource(words), { state.command(tool) }, checked = state.armed == tool)
        }
    }
}

@Composable
private fun AnnotationGroup(state: AppState) {
    var settings by remember { mutableStateOf(false) }
    val scroll = rememberScrollState()
    val section = LocalSection.current
    Group(stringResource(R.string.group_annotations)) {
        Row(if (section == null) Modifier else Modifier.horizontalScroll(scroll)) {
            BigButton("write", stringResource(R.string.annotation_freehand), { state.armAnnotation("ink") }, checked = state.annotationMode == "ink")
            BigButton("write", stringResource(R.string.annotation_text), { state.armAnnotation("text") }, checked = state.annotationMode == "text")
            BigButton("latex", stringResource(R.string.annotation_latex), { state.armAnnotation("latex") }, checked = state.annotationMode == "latex")
            BigButton("hand", stringResource(R.string.annotation_select), { state.armAnnotation("select") }, checked = state.annotationMode == "select")
            BigButton("settings", stringResource(R.string.annotation_pen), { settings = true })
            if (state.selectedAnnotation != null) {
                BigButton("write", stringResource(R.string.edit), { state.editSelectedAnnotation() }, enabled = state.selectedAnnotationIsText)
                BigButton("clear", stringResource(R.string.delete), { state.deleteSelectedAnnotation() })
            }
        }
    }
    if (settings) AnnotationPenDialog(state) { settings = false }
}

/** What can be done to the bars chosen with a Bar tool, as the desktop's Bar menu. */
@Composable
private fun BarMenu(state: AppState) {
    var open by remember { mutableStateOf(false) }
    val chosen = state.armed in BAR_TOOLS && state.chosen.isNotEmpty()
    Box {
        BigButton("composition", twoLines(R.string.bar_menu), { open = true }, enabled = chosen)
        DropdownMenu(open, onDismissRequest = { open = false }, containerColor = colours.surface) {
            val actions = listOf(
                "insert" to R.string.bar_insert,
                "append" to R.string.bar_append,
                "duplicate" to R.string.bar_duplicate,
                "delete" to R.string.bar_delete,
                "clear" to R.string.bar_clear,
                "left" to R.string.bar_left,
                "right" to R.string.bar_right,
            )
            for ((action, words) in actions) {
                MenuChoice(stringResource(words)) {
                    open = false
                    state.command("bar $action")
                }
            }
        }
    }
}

/**
 * The desktop's Clipboard group, and Delete, which has only a key there. These are the selection
 * commands (ADR 9 §3): they act at once on the notes chosen, never arm, and are greyed while
 * nothing is chosen.
 */
@Composable
private fun ClipboardGroup(state: AppState) {
    val some = state.chosen.isNotEmpty()
    Group(stringResource(R.string.group_clipboard)) {
        for ((icon, words, command) in listOf(
            Triple("paste", R.string.paste, "paste"),
            Triple("cut", R.string.cut, "cut"),
            Triple("copy", R.string.copy, "copy"),
            Triple("copy", R.string.duplicate, "duplicate"),
            Triple("clear", R.string.delete, "delete"),
        )) {
            BigButton(icon, stringResource(words), { state.command(command) }, enabled = some, width = 56.dp)
        }
    }
}

/**
 * What the desktop does with keys to the notes chosen: choose them all (Ctrl+A), move them a
 * step (the arrows) or an octave (Ctrl and the arrows). They act at once, whatever is armed.
 */
@Composable
private fun SelectionGroup(state: AppState) {
    val some = state.chosen.isNotEmpty()
    Group(stringResource(R.string.group_selection)) {
        BigButton("select_all", stringResource(R.string.select_all), { state.selectionCommand("select all") }, width = 56.dp)
        for ((icon, words, command) in listOf(
            Triple("step_up", R.string.step_up, "up"),
            Triple("step_down", R.string.step_down, "down"),
            Triple("octave_up", R.string.octave_up_step, "octave up"),
            Triple("octave_down", R.string.octave_down_step, "octave down"),
        )) {
            BigButton(icon, stringResource(words), { state.selectionCommand(command) }, enabled = some, width = 56.dp)
        }
    }
}

/** The line that says what is in force: the armed tool and how to put it down (ADR 9 §3). */
@Composable
private fun HintLine(state: AppState) {
    val armed = state.armed
    if (!state.editing || armed == null) return
    val palette = colours
    val symbols = state.palette?.groups.orEmpty().flatMap { it.symbols }
    // Words, a tempo or a key asked for are armed as "text dolce": named by what was written.
    val name = symbols.firstOrNull { it.command == armed }?.name ?: armed
    val hint = when {
        armed == MOVE -> stringResource(R.string.armed_move)
        armed == LYRICS -> stringResource(R.string.armed_lyrics)
        armed == CHORD -> stringResource(R.string.armed_chord)
        armed == "bar one" -> stringResource(R.string.armed_bar_one)
        armed == "bar all" -> stringResource(R.string.armed_bar_all)
        state.waiting -> stringResource(R.string.span_last)
        armed.startsWith("value ") -> stringResource(R.string.armed_value, name)
        armed.substringBefore(' ') in SPAN_WORDS -> stringResource(R.string.armed_span, name)
        else -> stringResource(R.string.armed_tool, name)
    }
    Row(
        Modifier.fillMaxWidth().background(palette.accentSubtle).padding(start = 12.dp, end = 4.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Text(hint, Modifier.weight(1f).padding(vertical = 6.dp), color = palette.text, fontSize = 13.sp)
        SmallTool(stringResource(R.string.stop_tool), stringResource(R.string.stop_tool)) { state.stopTool() }
    }
}

/** The commands whose tools mark a run of notes (euterpes/core/lilypond/commands.py). */
private val SPAN_WORDS = setOf("hairpin", "legato", "ottava", "repeat", "endings")

/** A small text button, as the hint line's Stop. */
@Composable
internal fun SmallTool(
    label: String,
    description: String,
    onClick: () -> Unit,
) {
    val palette = colours
    Box(
        Modifier
            .padding(1.dp)
            .clip(RoundedCornerShape(4.dp))
            .clickable(onClick = onClick)
            .semantics { contentDescription = description }
            .widthIn(min = 34.dp)
            .padding(horizontal = 8.dp, vertical = 5.dp),
        contentAlignment = Alignment.Center,
    ) {
        Text(label, color = palette.text, fontSize = 14.sp)
    }
}

/** A captioned group of palette symbols, in two rows as the desktop's ribbon sets them. */
@Composable
private fun SymbolGroupView(state: AppState, group: SymbolGroup) {
    val perRow = (group.symbols.size + 1) / 2
    val alone = LocalSection.current != null
    Group(group.caption) {
        // A section by itself wraps to the screen; in the ribbon the symbols make two rows.
        if (alone) {
            // One row if the screen holds it, else two of even length.
            val across = if (group.symbols.size > ACROSS) perRow else group.symbols.size
            Column(horizontalAlignment = Alignment.CenterHorizontally) {
                for (row in group.symbols.chunked(across.coerceAtLeast(1))) {
                    Row { for (symbol in row) SymbolButton(state, symbol) }
                }
            }
        } else Column {
            for (row in group.symbols.chunked(perRow.coerceAtLeast(1))) {
                Row { for (symbol in row) SymbolButton(state, symbol) }
            }
        }
    }
}

/** True for the music font's own characters (SMuFL's private-use area). */
private fun isMusic(glyph: String) = glyph.isNotEmpty() && glyph.all { it.code in 0xE000..0xF8FF }

/** One palette symbol: its glyph in Bravura, or its words; a long press names it. */
@Composable
private fun SymbolButton(state: AppState, symbol: Symbol) {
    val armed = state.armed
    // A symbol that asks first arms what was written: it is pressed while that is.
    val pressed = armed == symbol.command ||
        (symbol.command in AppState.ASKED && armed != null &&
            armed.substringBefore(' ') == symbol.command.substringBefore(' '))
    SymbolKey(symbol, pressed, { state.command(symbol.command) }, { state.flash(symbol.tip) })
}

/**
 * A palette symbol's key, lit while [pressed]: its glyph in Bravura, or its words. The Write
 * page's palette and dictation's answer tools are both made of these.
 */
@OptIn(ExperimentalFoundationApi::class)
@Composable
internal fun SymbolKey(
    symbol: Symbol,
    pressed: Boolean,
    onClick: () -> Unit,
    onLongClick: () -> Unit,
    width: Dp = 40.dp,
    height: Dp = 36.dp,
) {
    val palette = colours
    Box(
        Modifier
            .padding(1.dp)
            .size(width = width, height = height)
            .clip(RoundedCornerShape(4.dp))
            .background(if (pressed) palette.accentSubtle else Color.Transparent)
            .then(if (pressed) Modifier.border(1.dp, palette.accent, RoundedCornerShape(4.dp)) else Modifier)
            .combinedClickable(onClick = onClick, onLongClick = onLongClick)
            .semantics { contentDescription = symbol.tip },
        contentAlignment = Alignment.Center,
    ) {
        if (isMusic(symbol.glyph)) {
            MusicGlyph(symbol.glyph, palette.text)
        } else {
            Text(
                symbol.glyph.ifEmpty { symbol.command.substringAfter(' ') },
                color = palette.text,
                fontSize = 12.sp,
                fontStyle = if (symbol.command.startsWith("text")) FontStyle.Italic else FontStyle.Normal,
                maxLines = 1,
            )
        }
    }
}

/**
 * A music-font glyph centred by its own ink, as the desktop's palette draws it: SMuFL glyphs sit
 * far from an ordinary text line, so a text box would cut them off.
 */
@Composable
private fun MusicGlyph(glyph: String, colour: Color) {
    val context = LocalContext.current
    val paint = remember {
        android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG).apply {
            typeface = ResourcesCompat.getFont(context, R.font.bravura)
        }
    }
    Canvas(Modifier.size(30.dp)) {
        paint.color = colour.toArgb()
        paint.textSize = size.height * 0.9f
        val ink = android.graphics.Rect()
        paint.getTextBounds(glyph, 0, glyph.length, ink)
        val shrink = minOf(size.width * 0.9f / ink.width(), size.height * 0.9f / ink.height())
        if (shrink < 1f) paint.textSize *= shrink
        paint.getTextBounds(glyph, 0, glyph.length, ink)
        val x = (size.width - ink.width()) / 2f - ink.left
        val y = (size.height - ink.height()) / 2f - ink.top
        drawContext.canvas.nativeCanvas.drawText(glyph, x, y, paint)
    }
}

/**
 * The Instruments tab, as the desktop's: the Instruments window (staves added, given an
 * instrument, named, ordered, taken out, checked and extracted), the Titles and Transpose.
 */
@Composable
private fun InstrumentsTab(state: AppState) {
    Group(stringResource(R.string.group_instruments)) {
        BigButton("composition", twoLines(R.string.instruments_window), state::openInstruments)
    }
    Group(stringResource(R.string.group_titles)) {
        BigButton("write", stringResource(R.string.titles), state::askTitles)
    }
    Group(stringResource(R.string.group_transpose)) {
        BigButton("transpose", stringResource(R.string.transpose), state::askTranspose)
    }
}

/** A button's name on a phone with its first word over the rest, so the tab fits one row. */
@Composable
private fun twoLines(name: Int): String {
    val words = stringResource(name)
    return if (LocalCompact.current) words.replaceFirst(' ', '\n') else words
}

@Composable
internal fun MenuChoice(text: String, enabled: Boolean = true, chosen: Boolean = false, onClick: () -> Unit) {
    val palette = colours
    DropdownMenuItem(
        text = {
            Text(
                text,
                color = when {
                    !enabled -> palette.textMuted
                    chosen -> palette.accent
                    else -> palette.text
                },
                fontWeight = if (chosen) FontWeight.SemiBold else FontWeight.Normal,
            )
        },
        enabled = enabled,
        onClick = onClick,
    )
}

/** The zoom's three buttons. */
@Composable
fun ZoomButtons(state: AppState) {
    val sheets = state.sheets
    val view = state.view
    BigButton("zoom_out", stringResource(R.string.smaller), {
        sheets?.let { view.zoomBy(it, 1 / 1.25f, view.width / 2f, view.height / 2f) }
    }, enabled = sheets != null)
    BigButton("zoom_in", stringResource(R.string.larger), {
        sheets?.let { view.zoomBy(it, 1.25f, view.width / 2f, view.height / 2f) }
    }, enabled = sheets != null)
    BigButton("pages", stringResource(R.string.fit), {
        view.fitting = true
        sheets?.let(view::fit)
    }, enabled = sheets != null, checked = view.fitting)
}

/** The page in view, of how many, between a button back and one on: greyed where there are no pages. */
@Composable
fun PageTurner(state: AppState, modifier: Modifier = Modifier) {
    val sheets = state.sheets
    val view = state.view
    val turning = sheets != null && state.options.view == PAGES
    MusicRow(modifier) {
        BigButton(
            "back", "", { sheets?.let { view.turnPage(it, -1) } },
            enabled = turning, width = 44.dp, name = stringResource(R.string.previous_page),
        )
        Text(
            if (sheets == null || !turning) "" else stringResource(R.string.page_of, view.currentPage(sheets) + 1, sheets.pages.size),
            Modifier.padding(horizontal = 6.dp),
            color = colours.text,
            fontSize = 14.sp,
            style = LocalTextStyle.current.copy(textDirection = TextDirection.Content), // the words' own
        )
        BigButton(
            "forward", "", { sheets?.let { view.turnPage(it, 1) } },
            enabled = turning, width = 44.dp, name = stringResource(R.string.next_page),
        )
    }
}

/** The tablet's View tab: zoom, how the score is shown, turning pages, and the text panel. */
@Composable
private fun ViewTab(state: AppState) {
    Group(stringResource(R.string.group_zoom)) { ZoomButtons(state) }
    Group(stringResource(R.string.group_show)) {
        val shown = state.options.view
        BigButton("pages", stringResource(R.string.show_pages), { state.showAs(PAGES) }, checked = shown == PAGES)
        BigButton("scroll", stringResource(R.string.show_scroll), { state.showAs(SCROLL) }, checked = shown == SCROLL)
        BigButton("follow", stringResource(R.string.show_follow), { state.showAs(FOLLOW) }, checked = shown == FOLLOW)
        PageTurner(state)
        BigButton(
            "two_pages", stringResource(R.string.two_pages), state::togglePairs,
            enabled = shown == PAGES, checked = state.options.twoPages,
        )
        BigButton(
            "landscape", stringResource(R.string.pages_across), state::togglePaperSide,
            enabled = shown == PAGES, checked = state.options.landscape,
        )
    }
    Group(stringResource(R.string.group_text)) {
        Box(Modifier.questTarget(state, "text_button")) {
            BigButton("panel", stringResource(R.string.text), state::toggleText, checked = state.textShown)
        }
    }
}

/**
 * The divide between the text and the score, as the desktop's: dragged sideways it makes the
 * text wider or narrower (up to [widest] dp), and its tab slides the text away and back.
 */
@Composable
private fun SlideTab(state: AppState, widest: Float) {
    val palette = colours
    val density = LocalDensity.current
    val resize = stringResource(R.string.resize_text)
    Box(
        Modifier
            .fillMaxHeight()
            .width(14.dp)
            .background(palette.window)
            .pointerInput(state.showText, widest) {
                if (!state.showText) return@pointerInput
                detectHorizontalDragGestures(onDragEnd = state::keepTextWidth) { change, by ->
                    change.consume()
                    state.resizeText(with(density) { by.toDp().value }, widest)
                }
            }
            .semantics { contentDescription = resize },
        contentAlignment = Alignment.Center,
    ) {
        Box(
            Modifier
                .width(14.dp)
                .height(56.dp)
                .clip(RoundedCornerShape(topEnd = 7.dp, bottomEnd = 7.dp))
                .background(palette.accent)
                .clickable(onClick = state::toggleText)
                .semantics { contentDescription = "Text" },
            contentAlignment = Alignment.Center,
        ) {
            Text(if (state.showText) "‹" else "›", color = palette.onAccent, fontSize = 16.sp, fontWeight = FontWeight.Bold)
        }
    }
}

/**
 * The score's LilyPond text, coloured as the desktop's editor colours it, and editable: the
 * score follows once typing pauses, as on the desktop.
 */
@Composable
private fun TextPanel(state: AppState, modifier: Modifier) {
    val palette = colours
    val size = state.options.editorSize
    // Broken at the panel's edge, long lines need no scrolling sideways.
    val sideways = rememberScrollState()
    val along = if (state.options.editorWrap) Modifier else Modifier.horizontalScroll(sideways)
    // An edit, Undo or a new score makes a fresh field: the old one would report its stale
    // text back as if it had been typed.
    var field by remember(state.textVersion) { mutableStateOf(TextFieldValue(state.scoreText)) }
    val highlighter = remember(palette) { Highlighter(palette.syntax, palette.text) }
    val colouring = remember(highlighter, state.textProblems, state.textMark) {
        Colouring(highlighter, state.textProblems, state.textMark, palette.danger, palette.warning)
    }
    val down = rememberScrollState()
    var laid by remember { mutableStateOf<TextLayoutResult?>(null) }
    val margin = with(LocalDensity.current) { (size * 1.43f * 2).sp.toPx() }
    // A problem shown: selected, and scrolled to with two lines above it.
    LaunchedEffect(state.markVersion) {
        val mark = state.textMark ?: return@LaunchedEffect
        val length = field.text.length
        field = field.copy(selection = TextRange(mark.start.coerceIn(0, length), mark.end.coerceIn(0, length)))
        val layout = snapshotFlow { laid }.filterNotNull().first()
        val at = mark.start.coerceIn(0, layout.layoutInput.text.length)
        down.animateScrollTo((layout.getLineTop(layout.getLineForOffset(at)) - margin).toInt().coerceAtLeast(0))
        if (!state.options.editorWrap) {
            sideways.animateScrollTo((layout.getHorizontalPosition(at, true) - margin).toInt().coerceAtLeast(0))
        }
    }
    // The place written at stays in sight: as the cursor moves, and as the keyboard takes its room.
    var focused by remember { mutableStateOf(false) }
    val padding = with(LocalDensity.current) { TEXT_PADDING.toPx() }
    LaunchedEffect(focused, field.selection, down.viewportSize) {
        if (!focused) return@LaunchedEffect
        val length = field.text.length
        val layout = snapshotFlow { laid }.filterNotNull().first { it.layoutInput.text.length == length }
        val place = layout.getCursorRect(field.selection.end.coerceIn(0, length)).translate(padding, padding)
        down.scrollTo(scrolledToSee(place.top - margin / 2, place.bottom + margin / 2, down.value, down.viewportSize))
        if (!state.options.editorWrap) {
            sideways.scrollTo(scrolledToSee(place.left - margin, place.right + margin, sideways.value, sideways.viewportSize))
        }
    }
    Box(
        modifier
            .background(palette.surface)
            .verticalScroll(down)
            .then(along)
            .padding(TEXT_PADDING),
    ) {
        key(state.textVersion) { BasicTextField(
            modifier = Modifier.onFocusChanged { focused = it.isFocused },
            value = field,
            onValueChange = {
                val moved = it.text == field.text && it.selection != field.selection
                field = it
                state.caret = it.selection.max
                // The cursor moved without typing: the score chooses the note written there.
                if (moved) state.followCaret(it.selection.end) else state.type(it.text)
            },
            textStyle = TextStyle(fontFamily = FontFamily.Monospace, fontSize = size.sp, lineHeight = (size * 1.43f).sp, color = palette.text),
            cursorBrush = SolidColor(palette.accent),
            visualTransformation = colouring,
            onTextLayout = { laid = it },
        ) }
    }
}

/** The room round the text in its panel. */
private val TEXT_PADDING = 12.dp

/**
 * Where to scroll, from [now], for what lies between [start] and [end] to be in a view of a
 * [size], moving as little as can be. Of what is longer than the view, its start is shown.
 */
fun scrolledToSee(start: Float, end: Float, now: Int, size: Int): Int =
    now.coerceAtLeast(ceil(end - size).toInt()).coerceAtMost(start.toInt()).coerceAtLeast(0)

/** The text coloured as the desktop's editor colours it; a large score's text is coloured again only when it changed. */
private class Highlighter(private val syntax: Syntax, private val plain: Color) {
    private var colouredText: String? = null
    private var coloured: AnnotatedString? = null

    fun of(shown: String): AnnotatedString =
        coloured?.takeIf { shown == colouredText }
            ?: highlight(shown, syntax, plain).also {
                colouredText = shown
                coloured = it
            }
}

/**
 * The text panel's colouring, with the problems marked as the desktop's editor marks them: an
 * error on red, a warning on amber, the one shown deeper. The field asks for it at every change
 * of the cursor or the selection too, so the colours themselves come from [highlighter].
 */
private class Colouring(
    private val highlighter: Highlighter,
    private val problems: List<TextProblem>,
    private val shown: TextRange?,
    private val error: Color,
    private val warning: Color,
) : VisualTransformation {
    override fun filter(text: AnnotatedString): TransformedText {
        val done = highlighter.of(text.text)
        if (problems.isEmpty()) return TransformedText(done, OffsetMapping.Identity)
        val marked = buildAnnotatedString {
            append(done)
            for (problem in problems) {
                if (problem.start >= problem.end || problem.end > length) continue // typed over since
                val chosen = shown != null && shown.start == problem.start && shown.end == problem.end
                val tint = (if (problem.error) error else warning).copy(alpha = if (chosen) 0.45f else 0.2f)
                addStyle(SpanStyle(background = tint, textDecoration = TextDecoration.Underline), problem.start, problem.end)
            }
        }
        return TransformedText(marked, OffsetMapping.Identity)
    }
}

private val Token = Regex("""%\{[\s\S]*?%\}|%[^\n]*|"(?:\\.|[^"\\])*"|\\[A-Za-z][A-Za-z-]*|#'?[^\s{}()]+|\d+|[{}<>]""")

/** LilyPond text with comments, strings, commands, Scheme, numbers and braces coloured. */
fun highlight(text: String, syntax: Syntax, plain: Color): AnnotatedString = buildAnnotatedString {
    var at = 0
    for (match in Token.findAll(text)) {
        withStyle(SpanStyle(color = plain)) { append(text, at, match.range.first) }
        val word = match.value
        val style = when {
            word.startsWith("%") -> SpanStyle(color = syntax.comment, fontStyle = FontStyle.Italic)
            word.startsWith("\"") -> SpanStyle(color = syntax.string)
            word.startsWith("\\") -> SpanStyle(color = syntax.command, fontWeight = FontWeight.SemiBold)
            word.startsWith("#") -> SpanStyle(color = syntax.scheme)
            word[0].isDigit() -> SpanStyle(color = syntax.number)
            else -> SpanStyle(color = syntax.brace)
        }
        withStyle(style) { append(word) }
        at = match.range.last + 1
    }
    withStyle(SpanStyle(color = plain)) { append(text, at, text.length) }
}
