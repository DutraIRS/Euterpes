package io.github.dutrairs.euterpes

import android.content.Intent
import android.net.Uri
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.RadioButton
import androidx.compose.material3.RadioButtonDefaults
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

/** The pages in the rail's order, with their icon and label, as the desktop's nav_rail.py. */
private val RailPages = listOf(
    Triple(Page.WRITE, "write", R.string.page_write),
    Triple(Page.PRACTICE, "piano", R.string.page_practice),
    Triple(Page.TUNER, "fork", R.string.page_tuner),
    Triple(Page.METRONOME, "metronome", R.string.page_metronome),
    Triple(Page.COMPOSITION, "composition", R.string.page_composition),
    Triple(Page.LIBRARY, "library", R.string.page_library),
)

/** Everything on screen: the rail, the page, and the bar of playback controls under it. */
@Composable
fun App(state: AppState) {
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
            Box(Modifier.weight(1f).fillMaxWidth()) {
                when {
                    state.failure != null -> Message(stringResource(R.string.something_wrong, state.failure ?: ""))
                    !state.ready -> Message(stringResource(R.string.starting))
                    else -> when (state.page) {
                        Page.WRITE -> WritePage(state)
                        Page.PRACTICE -> LaterPage(R.string.page_practice, R.string.practice_later)
                        Page.TUNER -> TunerPage(state)
                        Page.METRONOME -> MetronomePage(state)
                        Page.COMPOSITION -> LaterPage(R.string.page_composition, R.string.composition_later)
                        Page.LIBRARY -> LibraryPage(state)
                    }
                }
            }
            TransportBar(state)
        }
    }
    if (state.optionsOpen) OptionsDialog(state)
    AskDialog(state)
}

@Composable
private fun Message(text: String) {
    Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
        Text(text, color = colours.textSecondary, fontSize = 16.sp, textAlign = TextAlign.Center)
    }
}

/** A page whose features come to Android later: its title and what it will do. */
@Composable
fun LaterPage(title: Int, text: Int) {
    Column(Modifier.fillMaxSize().padding(horizontal = 30.dp, vertical = 22.dp)) {
        PageTitle(stringResource(title))
        Spacer(Modifier.height(16.dp))
        Text(stringResource(text), color = colours.textSecondary, fontSize = 15.sp)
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
            RailButton(icon, stringResource(label), state.page == page) { state.page = page }
        }
        Spacer(Modifier.weight(1f))
        RailButton("heart", stringResource(R.string.donate), false, tint = palette.heart) {
            if (state.sponsorUrl.isNotEmpty()) {
                context.startActivity(
                    Intent(Intent.ACTION_VIEW, Uri.parse(state.sponsorUrl))
                        .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK),
                )
            }
        }
        RailButton("settings", stringResource(R.string.options), false) { state.optionsOpen = true }
    }
}

@Composable
private fun RailButton(
    icon: String,
    label: String,
    selected: Boolean,
    tint: androidx.compose.ui.graphics.Color? = null,
    onClick: () -> Unit,
) {
    val palette = colours
    Column(
        Modifier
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
@Composable
private fun TransportBar(state: AppState) {
    val palette = colours
    val border = palette.border
    Row(
        Modifier
            .fillMaxWidth()
            .height(56.dp)
            .background(palette.window)
            .drawBehind { drawLine(border, Offset(0f, 0f), Offset(size.width, 0f), 1.dp.toPx()) }
            .padding(horizontal = 12.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(6.dp),
    ) {
        ToolButton(
            if (state.playing) "pause" else "play",
            stringResource(R.string.play_pause),
            state::playPause,
            enabled = state.ready && state.sheets != null,
            tint = palette.success,
        )
        ToolButton("stop", stringResource(R.string.stop), state::stop, enabled = state.ready)
        ToolButton("loop", stringResource(R.string.loop), {}, enabled = false)
        Text(stringResource(R.string.tempo), color = palette.text, fontSize = 14.sp)
        Stepper(
            "${state.tempoPercent} %",
            { state.changeTempo(state.tempoPercent - 10) },
            { state.changeTempo(state.tempoPercent + 10) },
            stringResource(R.string.slower),
            stringResource(R.string.faster),
        )
        Spacer(Modifier.width(6.dp))
        ToolButton(
            "metronome",
            stringResource(R.string.metronome),
            { state.setMetronome(!state.metronomeOn) },
            label = stringResource(R.string.metronome),
            checked = state.metronomeOn,
        )
        CheckRow(stringResource(R.string.constant_speed), false, {}, enabled = false)
        Box(Modifier.weight(1f), contentAlignment = Alignment.Center) {
            if (state.message.isNotEmpty()) {
                Text(
                    state.message,
                    color = palette.textSecondary,
                    fontSize = 13.sp,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                )
            }
        }
        Text(where(state), color = palette.text, fontSize = 14.sp)
        ToolButton("mic_off", stringResource(R.string.mic_off), {}, enabled = false)
        ToolButton(
            if (state.muted) "speaker_off" else "speaker",
            stringResource(if (state.muted) R.string.sound_muted else R.string.sound_on),
            state::toggleMute,
        )
    }
}

/** "Bar 3 · 0:07.5": the bar the cursor is in and the time played. */
@Composable
private fun where(state: AppState): String {
    val bar = state.sheets?.cursorAt(state.writtenSeconds)?.bar ?: 1
    val total = state.seconds
    val minutes = (total / 60).toInt()
    return stringResource(R.string.where, bar.toString(), minutes, total - minutes * 60)
}

/** Options: the theme, and what the program is. */
@Composable
private fun OptionsDialog(state: AppState) {
    val palette = colours
    val names = mapOf(
        "system" to R.string.theme_system, "light" to R.string.theme_light,
        "dark" to R.string.theme_dark, "sepia" to R.string.theme_sepia,
        "midnight" to R.string.theme_midnight, "contrast" to R.string.theme_contrast,
    )
    AlertDialog(
        onDismissRequest = { state.optionsOpen = false },
        containerColor = palette.surface,
        title = { Text(stringResource(R.string.options), color = palette.text) },
        text = {
            Column(Modifier.verticalScroll(rememberScrollState())) {
                Text(stringResource(R.string.theme), color = palette.textSecondary, fontSize = 13.sp)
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
                        Text(stringResource(names.getValue(name)), color = palette.text, fontSize = 15.sp)
                    }
                }
                Spacer(Modifier.height(14.dp))
                Text(
                    stringResource(R.string.about, stringResource(R.string.app_name), state.version),
                    color = palette.textMuted,
                    fontSize = 13.sp,
                )
            }
        },
        confirmButton = {
            TextButton(onClick = { state.optionsOpen = false }) {
                Text(stringResource(R.string.close), color = palette.accent)
            }
        },
    )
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
