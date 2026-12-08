package io.github.dutrairs.euterpes

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.defaultMinSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.RoundedCornerShape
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
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

/** True where the phone's layout is shown: pages read it to narrow their margins and rows. */
val LocalCompact = staticCompositionLocalOf { false }

/** Narrower than this, the phone's layout (Material's compact width). */
val COMPACT_WIDTH = 600.dp

/** Lower than this (a phone on its side), the phone's layout too: a ribbon would fill it. */
val COMPACT_HEIGHT = 480.dp

/**
 * A phone's window, portrait first: a slim top bar (the page, its few tools, and a menu for the
 * rest), the page, a bar of playback controls, and the pages along the bottom. The top bar and the
 * bottom bar take the sidebar's colour, as the desktop's title row and rail frame its page.
 */
@Composable
fun PhoneApp(state: AppState) {
    val palette = colours
    // While words are typed on the score, the bars make room for it above the keyboard.
    val typing = state.page == Page.WRITE && state.entry != null
    Column(
        Modifier
            .fillMaxSize()
            .background(palette.sidebar)
            .safeDrawingPadding(),
    ) {
        TopBar(state)
        Column(Modifier.weight(1f).fillMaxWidth().background(palette.window)) {
            Box(Modifier.weight(1f).fillMaxWidth()) {
                CurrentPage(state)
                // Over the page, so nothing under it moves while it shows.
                val share = state.soundShare
                if (state.message.isNotEmpty()) {
                    Note(state.message, Modifier.align(Alignment.TopCenter))
                } else if (share != null) { // the soundfont's sound, while it is rendered
                    Note(stringResource(R.string.soundfont_preparing, (share * 100).toInt()), Modifier.align(Alignment.TopCenter))
                }
            }
            if (!typing) PhoneTransport(state)
        }
        if (!typing) BottomBar(state)
    }
}

/** The top bar: the page's name (the score's title on Write), its tools, and the menu. */
@Composable
private fun TopBar(state: AppState) {
    val palette = colours
    val writing = state.page == Page.WRITE && state.ready
    val name = RailPages.firstOrNull { it.first == state.page }?.third ?: R.string.options
    Row(
        Modifier.fillMaxWidth().height(52.dp).padding(start = 16.dp, end = 4.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        if (state.page == Page.TOOLS && state.ready) {
            ToolsTitle(state, Modifier.weight(1f).padding(end = 12.dp))
        } else Text(
            // As the desktop's window title: a star while the score has unsaved changes.
            if (writing) {
                (if (state.dirty) "*" else "") + state.title.ifEmpty { stringResource(R.string.untitled) }
            } else {
                stringResource(name)
            },
            Modifier.weight(1f),
            color = palette.text,
            fontSize = 18.sp,
            fontWeight = FontWeight.SemiBold,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
        )
        if (writing) {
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
            FileMenu(state)
        }
    }
}

/** One line of a menu: an icon and its words, greyed while it does not work yet. */
@Composable
private fun MenuLine(icon: String, label: Int, enabled: Boolean = true, action: () -> Unit) {
    val palette = colours
    val colour = if (enabled) palette.text else palette.textMuted
    DropdownMenuItem(
        text = { Text(stringResource(label), color = colour) },
        leadingIcon = { ToolIcon(icon, 20.dp, colour) },
        enabled = enabled,
        onClick = action,
    )
}

/** The Write page's file commands, which the tablet has at the ribbon's right. */
@Composable
private fun FileMenu(state: AppState) {
    var open by remember { mutableStateOf(false) }
    var exports by remember { mutableStateOf(false) }
    Box {
        ToolButton("more", stringResource(R.string.more), { open = true }, Modifier.questTarget(state, "more"))
        DropdownMenu(
            open,
            onDismissRequest = {
                open = false
                exports = false
            },
            containerColor = colours.surface,
        ) {
            if (exports) { // Export opens its kinds in the same menu
                ExportLines(state) {
                    open = false
                    exports = false
                }
                return@DropdownMenu
            }
            MenuLine("new", R.string.new_score) {
                open = false
                state.newScore()
            }
            MenuLine("open", R.string.open_score) {
                open = false
                state.page = Page.LIBRARY
            }
            MenuLine("save", R.string.save_score) {
                open = false
                state.saveScore()
            }
            MenuLine("import", R.string.import_score) {
                open = false
                state.importScore()
            }
            if (state.canScan) {
                MenuLine("scan", R.string.scan) {
                    open = false
                    state.scanScore()
                }
            }
            MenuLine("record", R.string.record) {
                open = false
                state.recordScore()
            }
            MenuLine("export", R.string.export) { exports = true }
        }
    }
}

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

/**
 * The playback controls a phone has room for: play, stop, where the music is, the Tuner and the
 * Metronome pages, the tempo (lit while the metronome ticks) with a small menu for it and the
 * metronome, and the microphone and sound.
 */
@Composable
private fun PhoneTransport(state: AppState) {
    val palette = colours
    val border = palette.border
    var open by remember { mutableStateOf(false) }
    Row(
        Modifier
            .fillMaxWidth()
            .height(52.dp)
            .drawBehind { drawLine(border, Offset(0f, 0f), Offset(size.width, 0f), 1.dp.toPx()) }
            .padding(horizontal = 6.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        ToolButton(
            if (state.playing || state.practice.running) "pause" else "play",
            stringResource(R.string.play_pause),
            state::playPause,
            Modifier.questTarget(state, "play"),
            enabled = state.ready && state.sheets != null,
            tint = palette.success,
        )
        ToolButton("stop", stringResource(R.string.stop), { state.practice.stop(); state.stop() }, enabled = state.ready)
        Text(
            where(state),
            Modifier.weight(1f).padding(start = 4.dp),
            color = palette.text,
            fontSize = 13.sp,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
        )
        ToolButton(
            "fork",
            stringResource(R.string.page_tuner),
            { state.openTool(Tool.TUNER) },
            Modifier.questTarget(state, "fork"),
            checked = state.page == Page.TOOLS && state.tool == Tool.TUNER,
        )
        // The metronome's page and its tempo sit side by side; both lit, they join as one piece.
        val metronomeShown = state.page == Page.TOOLS && state.tool == Tool.METRONOME
        val both = metronomeShown && state.metronomeOn
        ToolButton(
            "metronome",
            stringResource(R.string.page_metronome),
            { state.openTool(Tool.METRONOME) },
            checked = metronomeShown,
            drawn = { tint -> MetronomeIcon(state, tint) }, // its rod swings while it ticks
            shape = if (both) RoundedCornerShape(topStart = 4.dp, bottomStart = 4.dp) else RoundedCornerShape(4.dp),
        )
        Box {
            val tempo = stringResource(R.string.tempo)
            // The same box as the bar's buttons, so their highlights match.
            Box(
                Modifier
                    .questTarget(state, "tempo")
                    .clip(if (both) RoundedCornerShape(topEnd = 4.dp, bottomEnd = 4.dp) else RoundedCornerShape(4.dp))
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
                        Text(stringResource(R.string.tempo), color = palette.text, fontSize = 14.sp)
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
        ProblemsButton(state)
        MicButton(state)
        ToolButton(
            if (state.muted) "speaker_off" else "speaker",
            stringResource(if (state.muted) R.string.sound_muted else R.string.sound_on),
            state::toggleMute,
        )
    }
}

/**
 * The pages along the bottom, each an icon over its name, the open one on a lighter pill; the
 * last, ≡, is Options, where Donate is too.
 */
@Composable
private fun BottomBar(state: AppState) {
    val palette = colours
    val context = LocalContext.current
    var open by remember { mutableStateOf(false) }
    Row(Modifier.fillMaxWidth().height(64.dp).padding(horizontal = 4.dp), verticalAlignment = Alignment.CenterVertically) {
        for ((page, icon, label) in RailPages) {
            val place = Modifier.weight(1f).questTarget(state, "nav_" + page.name.lowercase())
            BottomItem(icon, stringResource(label), state.page == page, place) { state.page = page }
        }
        BottomItem("menu", stringResource(R.string.options), state.page == Page.OPTIONS, Modifier.weight(1f)) {
            state.page = Page.OPTIONS
        }
    }
}

@Composable
private fun BottomItem(icon: String, name: String, chosen: Boolean, modifier: Modifier, onClick: () -> Unit) {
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
