package io.github.dutrairs.euterpes

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.Canvas
import androidx.compose.ui.graphics.nativeCanvas
import androidx.compose.ui.graphics.toArgb
import androidx.compose.ui.platform.LocalContext
import androidx.core.content.res.ResourcesCompat
import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.combinedClickable
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.runtime.getValue
import androidx.compose.runtime.key
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.input.OffsetMapping
import androidx.compose.ui.text.input.TextFieldValue
import androidx.compose.ui.text.input.TransformedText
import androidx.compose.ui.text.input.VisualTransformation
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.heightIn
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
        Row(Modifier.weight(1f).fillMaxWidth()) {
            if (state.showText) {
                TextPanel(state, Modifier.fillMaxHeight().width(380.dp))
            }
            SlideTab(state)
            ScoreView(state, Modifier.weight(1f).fillMaxHeight())
        }
    }
}

/**
 * The Write page on a phone: the score, or the text in its place, and the ribbon's tabs along the
 * foot. A tab opens a second row, the names of its sections, and above it the symbols of the one
 * chosen, the score still in sight, so a symbol can be tapped and then a note, as on the tablet;
 * a second tap on the tab closes both.
 */
@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun PhoneWritePage(state: AppState) {
    val palette = colours
    val border = palette.border
    Column(Modifier.fillMaxSize()) {
        Box(Modifier.weight(1f).fillMaxWidth()) {
            if (state.textView) {
                TextPanel(state, Modifier.fillMaxSize())
            } else {
                ScoreView(state, Modifier.fillMaxSize())
            }
        }
        // Out of Edit the score is only read: the tabs go, and the music has the room.
        if (!state.editing) return@Column
        HintLine(state)
        val open = state.paletteTab
        if (open >= 0) {
            val sections = sectionsOf(state, open)
            val section = state.paletteSections[open]?.takeIf { it in sections } ?: sections.firstOrNull()
            FlowRow(
                Modifier
                    .fillMaxWidth()
                    .heightIn(max = 200.dp)
                    .drawBehind { drawLine(border, Offset(0f, 0f), Offset(size.width, 0f), 1.dp.toPx()) }
                    .verticalScroll(rememberScrollState())
                    .padding(horizontal = 4.dp, vertical = 4.dp),
                horizontalArrangement = if (section == null) Arrangement.Start else Arrangement.Center,
            ) {
                CompositionLocalProvider(LocalSection provides section) { RibbonTabContent(state, open) }
            }
            if (section != null) SectionRow(sections, section) { state.paletteSections[open] = it }
        }
        Row(
            Modifier
                .fillMaxWidth()
                .drawBehind { drawLine(border, Offset(0f, 0f), Offset(size.width, 0f), 1.dp.toPx()) }
                .horizontalScroll(rememberScrollState())
                .padding(horizontal = 6.dp),
        ) {
            Tabs.forEachIndexed { index, label ->
                RibbonTab(stringResource(label), open == index) {
                    state.paletteTab = if (open == index) -1 else index
                }
            }
        }
    }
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
        0 -> captions("write") + listOf(
            stringResource(R.string.group_mouse),
            stringResource(R.string.group_bars),
            stringResource(R.string.group_pitch),
            stringResource(R.string.group_add),
            stringResource(R.string.group_selection),
        )
        1 -> captions("marks")
        2 -> captions("score")
        3 -> emptyList()
        else -> listOf(R.string.group_zoom, R.string.group_show, R.string.group_pages, R.string.group_text)
            .map { stringResource(it) }
    }
}

/** The second level of a phone's ribbon: a tab's sections, the one shown lit. */
@Composable
private fun SectionRow(sections: List<String>, chosen: String, choose: (String) -> Unit) {
    val palette = colours
    val border = palette.border
    Row(
        Modifier
            .fillMaxWidth()
            .drawBehind { drawLine(border, Offset(0f, 0f), Offset(size.width, 0f), 1.dp.toPx()) }
            .horizontalScroll(rememberScrollState())
            .padding(horizontal = 6.dp, vertical = 6.dp),
        horizontalArrangement = Arrangement.spacedBy(6.dp),
    ) {
        for (name in sections) {
            val shown = name == chosen
            Text(
                name,
                Modifier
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
        2 -> state.palette?.tab("score")?.forEach { SymbolGroupView(state, it) }
        3 -> InstrumentsTab(state)
        else -> ViewTab(state)
    }
}

private val Tabs = listOf(
    R.string.tab_write,
    R.string.tab_marks,
    R.string.tab_score,
    R.string.tab_instruments,
    R.string.tab_view,
)

/** The ribbon: its tabs, the file buttons at the right, and the chosen tab's groups. */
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
        Row(
            Modifier.fillMaxWidth().background(palette.sidebar).padding(horizontal = 10.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Tabs.forEachIndexed { index, label -> RibbonTab(stringResource(label), state.ribbonTab == index) { state.ribbonTab = index } }
            Box(Modifier.weight(1f))
            // Edit, Undo and Redo stay in sight on every tab (as the desktop will
            // have Undo and Redo). Out of Edit, the score is only read: it pans and zooms freely.
            ToolButton(
                "write",
                stringResource(R.string.edit),
                state::toggleEditing,
                label = stringResource(R.string.edit),
                checked = state.editing,
            )
            ToolButton("undo", stringResource(R.string.undo), state::undo, label = stringResource(R.string.undo), enabled = state.canUndo)
            ToolButton("redo", stringResource(R.string.redo), state::redo, label = stringResource(R.string.redo), enabled = state.canRedo)
            Divider(Modifier.padding(horizontal = 4.dp).height(24.dp))
            ToolButton("new", stringResource(R.string.new_score), state::newScore)
            ToolButton("open", stringResource(R.string.open_score), { state.page = Page.LIBRARY })
            ToolButton("save", stringResource(R.string.save_score), { state.saveScore() }, checked = state.dirty)
            Divider(Modifier.padding(horizontal = 4.dp).height(24.dp))
            ToolButton("import", stringResource(R.string.import_score), {}, label = stringResource(R.string.import_score), enabled = false)
            ToolButton("record", stringResource(R.string.record), {}, label = stringResource(R.string.record), enabled = false)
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
            Row(
                Modifier.fillMaxWidth().padding(vertical = 4.dp),
                horizontalArrangement = Arrangement.Center,
                verticalAlignment = Alignment.CenterVertically,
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

/** A large ribbon button: a big icon over its label. */
@Composable
private fun BigButton(
    icon: String,
    label: String,
    onClick: () -> Unit,
    enabled: Boolean = true,
    checked: Boolean = false,
    width: Dp = 64.dp,
) {
    val palette = colours
    Column(
        Modifier
            .widthIn(min = width)
            .clip(RoundedCornerShape(4.dp))
            .background(if (checked) palette.accentSubtle else Color.Transparent)
            .clickable(enabled = enabled, onClick = onClick)
            .semantics { contentDescription = label }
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

/**
 * The Write tab, as the desktop's: note values, rests and accidentals from the shared palette;
 * moving the chosen note and writing new ones by letter (a tablet may have no keyboard for the
 * desktop's arrow and letter keys); and the clipboard.
 */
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
    Group(stringResource(R.string.group_pitch)) {
        Column {
            Row {
                ArmingTool(state, "▲", stringResource(R.string.up), "up")
                ArmingTool(state, "8va ▲", stringResource(R.string.octave_up), "octave up")
            }
            Row {
                ArmingTool(state, "▼", stringResource(R.string.down), "down")
                ArmingTool(state, "8va ▼", stringResource(R.string.octave_down), "octave down")
            }
        }
    }
    Group(stringResource(R.string.group_add)) {
        Column {
            for (row in listOf("cdef", "gab")) {
                Row {
                    for (letter in row) {
                        val name = letter.uppercase()
                        ArmingTool(state, name, stringResource(R.string.add_note, name), "add $letter")
                    }
                }
            }
        }
    }
    SelectionGroup(state)
}

/** What can be done to the bars chosen with a Bar tool, as the desktop's Bar menu. */
@Composable
private fun BarMenu(state: AppState) {
    var open by remember { mutableStateOf(false) }
    val chosen = state.armed in BAR_TOOLS && state.chosen.isNotEmpty()
    Box {
        BigButton("more", stringResource(R.string.bar_menu), { open = true }, enabled = chosen)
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
 * The selection commands (ADR 9 §3): they act at once on the notes chosen, never arm, and stand
 * apart from the tools, greyed while nothing is chosen.
 */
@Composable
private fun SelectionGroup(state: AppState) {
    val some = state.chosen.isNotEmpty()
    Group(stringResource(R.string.group_selection)) {
        Column {
            Row {
                for ((command, label) in listOf("cut" to R.string.cut, "copy" to R.string.copy)) {
                    SmallTool(stringResource(label), stringResource(label), some) { state.command(command) }
                }
                SmallTool(stringResource(R.string.paste), stringResource(R.string.paste), some) { state.command("paste") }
            }
            Row {
                SmallTool(stringResource(R.string.delete), stringResource(R.string.delete), some) { state.command("delete") }
                SmallTool(stringResource(R.string.duplicate), stringResource(R.string.duplicate), some) {
                    state.command("duplicate")
                }
            }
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
    val name = when {
        armed.startsWith("add ") -> stringResource(R.string.add_note, armed.removePrefix("add ").uppercase())
        armed == "up" -> stringResource(R.string.up)
        armed == "down" -> stringResource(R.string.down)
        armed == "octave up" -> stringResource(R.string.octave_up)
        armed == "octave down" -> stringResource(R.string.octave_down)
        else -> symbols.firstOrNull { it.command == armed }?.tip?.substringBefore(" (")?.substringBefore(": ") ?: armed
    }
    val hint = when {
        armed == MOVE -> stringResource(R.string.armed_move)
        armed == "bar one" -> stringResource(R.string.armed_bar_one)
        armed == "bar all" -> stringResource(R.string.armed_bar_all)
        state.waiting -> stringResource(R.string.span_last)
        armed.startsWith("value ") -> stringResource(R.string.armed_value, name)
        armed.substringBefore(' ') in SPAN_WORDS -> stringResource(R.string.armed_span, name)
        armed.startsWith("add ") -> stringResource(R.string.armed_add, name)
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

/** A ribbon button with words that arms a tool, pressed while it is armed. */
@Composable
private fun ArmingTool(state: AppState, label: String, description: String, command: String) {
    SmallTool(label, description, pressed = state.armed == command) { state.command(command) }
}

/** A small text button of the ribbon, for the tools a palette glyph cannot show. */
@Composable
private fun SmallTool(
    label: String,
    description: String,
    enabled: Boolean = true,
    pressed: Boolean = false,
    onClick: () -> Unit,
) {
    val palette = colours
    Box(
        Modifier
            .padding(1.dp)
            .clip(RoundedCornerShape(4.dp))
            .background(if (pressed) palette.accentSubtle else Color.Transparent)
            .then(if (pressed) Modifier.border(1.dp, palette.accent, RoundedCornerShape(4.dp)) else Modifier)
            .clickable(enabled = enabled, onClick = onClick)
            .semantics { contentDescription = description }
            .widthIn(min = 34.dp)
            .padding(horizontal = 8.dp, vertical = 5.dp),
        contentAlignment = Alignment.Center,
    ) {
        Text(label, color = if (enabled) palette.text else palette.textMuted, fontSize = 14.sp)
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
@OptIn(ExperimentalFoundationApi::class)
@Composable
private fun SymbolButton(state: AppState, symbol: Symbol) {
    val palette = colours
    val armed = state.armed
    // A symbol that asks first arms what was written: it is pressed while that is.
    val pressed = armed == symbol.command ||
        (symbol.command in AppState.ASKED && armed != null &&
            armed.substringBefore(' ') == symbol.command.substringBefore(' '))
    Box(
        Modifier
            .padding(1.dp)
            .size(width = 40.dp, height = 36.dp)
            .clip(RoundedCornerShape(4.dp))
            .background(if (pressed) palette.accentSubtle else Color.Transparent)
            .then(if (pressed) Modifier.border(1.dp, palette.accent, RoundedCornerShape(4.dp)) else Modifier)
            .combinedClickable(
                onClick = { state.command(symbol.command) },
                onLongClick = { state.flash(symbol.tip) },
            )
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
        if (ink.height() > size.height * 0.9f) paint.textSize *= size.height * 0.9f / ink.height()
        paint.getTextBounds(glyph, 0, glyph.length, ink)
        val x = (size.width - ink.width()) / 2f - ink.left
        val y = (size.height - ink.height()) / 2f - ink.top
        drawContext.canvas.nativeCanvas.drawText(glyph, x, y, paint)
    }
}

/**
 * The Instruments tab, as the desktop's, which took over the Composition page: add a staff for an
 * instrument or give a staff another. Extracting a part and transposing are still to come.
 */
@Composable
private fun InstrumentsTab(state: AppState) {
    Group(stringResource(R.string.group_instruments)) {
        AddInstrument(state)
        ChangeInstrument(state)
        BigButton("export", twoLines(R.string.extract_part), {}, enabled = false)
    }
    Group(stringResource(R.string.group_transpose)) {
        BigButton("transpose", stringResource(R.string.transpose), {}, enabled = false)
    }
}

/** A button's name on a phone with its first word over the rest, so the tab fits one row. */
@Composable
private fun twoLines(name: Int): String {
    val words = stringResource(name)
    return if (LocalCompact.current) words.replaceFirst(' ', '\n') else words
}

@Composable
private fun AddInstrument(state: AppState) {
    var open by remember { mutableStateOf(false) }
    Box {
        BigButton("composition", twoLines(R.string.add_instrument), {
            state.loadInstruments()
            open = true
        })
        DropdownMenu(open, onDismissRequest = { open = false }, containerColor = colours.surface) {
            for (name in state.instruments?.names.orEmpty()) {
                MenuChoice(name) {
                    open = false
                    state.addInstrument(name)
                }
            }
        }
    }
}

/** The staves, then the instruments to give the one chosen; a single staff needs no choosing. */
@Composable
private fun ChangeInstrument(state: AppState) {
    var open by remember { mutableStateOf(false) }
    var picked by remember { mutableStateOf<StaffInfo?>(null) }
    Box {
        BigButton("composition", twoLines(R.string.change_instrument), {
            state.loadInstruments()
            picked = null
            open = true
        })
        DropdownMenu(open, onDismissRequest = { open = false }, containerColor = colours.surface) {
            val choices = state.instruments ?: return@DropdownMenu
            val staff = picked ?: choices.staves.singleOrNull()
            if (choices.staves.isEmpty()) {
                MenuChoice(stringResource(R.string.no_staff), enabled = false) {}
            } else if (staff == null) {
                for (each in choices.staves) MenuChoice("${each.label} ›") { picked = each }
            } else {
                for (name in choices.names) {
                    MenuChoice(name, chosen = name == staff.instrument) {
                        open = false
                        state.changeInstrument(staff.number, name)
                    }
                }
            }
        }
    }
}

@Composable
private fun MenuChoice(text: String, enabled: Boolean = true, chosen: Boolean = false, onClick: () -> Unit) {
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

/** The View tab: zoom, how the score is shown, turning pages, and the text panel. */
@Composable
private fun ViewTab(state: AppState) {
    val sheets = state.sheets
    val view = state.view
    Group(stringResource(R.string.group_zoom)) {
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
    Group(stringResource(R.string.group_show)) {
        BigButton("pages", stringResource(R.string.show_pages), {}, checked = true)
        BigButton("scroll", stringResource(R.string.show_scroll), {}, enabled = false)
        BigButton("follow", stringResource(R.string.show_follow), {}, enabled = false)
    }
    Group(stringResource(R.string.group_pages)) {
        BigButton(
            "back", "", { sheets?.let { view.turnPage(it, -1) } }, enabled = sheets != null, width = 44.dp,
        )
        Text(
            if (sheets == null) "" else stringResource(R.string.page_of, view.currentPage(sheets) + 1, sheets.pages.size),
            Modifier.padding(horizontal = 6.dp),
            color = colours.text,
            fontSize = 14.sp,
        )
        BigButton("forward", "", { sheets?.let { view.turnPage(it, 1) } }, enabled = sheets != null, width = 44.dp)
    }
    Group(stringResource(R.string.group_text)) {
        BigButton("panel", stringResource(R.string.text), state::toggleText, checked = state.textShown)
    }
}

/** The tab on the divide that slides the text away and back, as the desktop's. */
@Composable
private fun SlideTab(state: AppState) {
    val palette = colours
    Box(Modifier.fillMaxHeight().width(14.dp).background(palette.window), contentAlignment = Alignment.Center) {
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
    // An edit, Undo or a new score makes a fresh field: the old one would report its stale
    // text back as if it had been typed.
    var field by remember(state.textVersion) { mutableStateOf(TextFieldValue(state.scoreText)) }
    val colouring = remember(palette) {
        VisualTransformation { shown ->
            TransformedText(highlight(shown.text, palette.syntax, palette.text), OffsetMapping.Identity)
        }
    }
    Box(
        modifier
            .background(palette.surface)
            .verticalScroll(rememberScrollState())
            .horizontalScroll(rememberScrollState())
            .padding(12.dp),
    ) {
        key(state.textVersion) { BasicTextField(
            value = field,
            onValueChange = {
                field = it
                state.type(it.text)
            },
            textStyle = TextStyle(fontFamily = FontFamily.Monospace, fontSize = 14.sp, lineHeight = 20.sp, color = palette.text),
            cursorBrush = SolidColor(palette.accent),
            visualTransformation = colouring,
        ) }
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
