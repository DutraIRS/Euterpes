package io.github.dutrairs.euterpes

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawing
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Slider
import androidx.compose.material3.SliderDefaults
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.platform.LocalView
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.window.Dialog
import androidx.compose.ui.window.DialogProperties

/** How long before a mistake the replay jumps to, in seconds, as on the desktop. */
private const val LEAD = 1f

private fun clock(seconds: Float): String {
    val whole = seconds.toInt().coerceAtLeast(0)
    return "${whole / 60}:${(whole % 60).toString().padStart(2, '0')}"
}

/** The recorded runs over the whole screen: the list, the score as it ran, and its mistakes. */
@Composable
fun RecordingsDialog(state: AppState) {
    val recordings = state.recordings
    if (!recordings.open) return
    val palette = colours
    // A dialog's window starts under the status bar but is as tall as the screen: measured here,
    // where the system's bars are known, its foot would otherwise lie under the navigation bar.
    val density = LocalDensity.current
    val bars = WindowInsets.safeDrawing
    val room = LocalView.current.rootView.height - bars.getTop(density) - bars.getBottom(density)
    Dialog(
        onDismissRequest = recordings::close,
        properties = DialogProperties(usePlatformDefaultWidth = false),
    ) {
        Column(
            Modifier.fillMaxWidth().height(with(density) { room.toDp() }).background(palette.window).padding(10.dp),
        ) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text(
                    stringResource(R.string.recordings_title),
                    Modifier.weight(1f),
                    color = palette.text,
                    fontSize = 20.sp,
                    fontWeight = FontWeight.SemiBold,
                )
                PushButton(stringResource(R.string.close), recordings::close)
            }
            if (recordings.found.isEmpty()) {
                Text(stringResource(R.string.no_recordings), Modifier.padding(top = 20.dp), color = palette.textSecondary)
                return@Column
            }
            if (state.compact) {
                Takes(recordings, Modifier.fillMaxWidth().heightIn(max = 140.dp))
                Replay(state, recordings, Modifier.weight(1f).fillMaxWidth())
            } else {
                Row(Modifier.weight(1f).fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                    Takes(recordings, Modifier.width(280.dp).fillMaxHeight())
                    Replay(state, recordings, Modifier.weight(1f).fillMaxHeight())
                }
            }
        }
    }
}

@Composable
private fun Takes(recordings: Recordings, modifier: Modifier) {
    val palette = colours
    LazyColumn(modifier.padding(vertical = 8.dp)) {
        items(recordings.found) { take ->
            val chosen = recordings.chosen?.folder == take.folder
            Column(
                Modifier
                    .fillMaxWidth()
                    .clip(RoundedCornerShape(4.dp))
                    .background(if (chosen) palette.accentSubtle else Color.Transparent)
                    .clickable { recordings.choose(take) }
                    .padding(10.dp),
            ) {
                Text(take.name, color = palette.text, fontSize = 15.sp, maxLines = 1)
                Text("${take.created} · ${clock(take.duration)}", color = palette.textSecondary, fontSize = 12.sp)
            }
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun Replay(state: AppState, recordings: Recordings, modifier: Modifier) {
    val palette = colours
    val take = recordings.chosen ?: return
    var renaming by remember { mutableStateOf(false) }
    var deleting by remember { mutableStateOf(false) }
    val look = state.practice.look
    Column(modifier, verticalArrangement = Arrangement.spacedBy(6.dp)) {
        ScoreView(
            state,
            Modifier.weight(1f).fillMaxWidth(),
            overlay = pictureOverlay(
                recordings.picture,
                look,
                shown = { true },
                frame = { recordings.frame },
                cursor = { recordings.position.coerceAtLeast(0f) },
                following = { recordings.playing },
            ),
            shown = recordings.sheets,
            view = recordings.view,
        )
        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            PushButton(
                stringResource(
                    when {
                        recordings.preparing -> R.string.preparing_sound
                        recordings.playing -> R.string.pause
                        else -> R.string.play
                    },
                ),
                recordings::toggle,
                tone = Tone.ACCENT,
                enabled = !recordings.preparing,
            )
            Slider(
                value = recordings.time,
                onValueChange = recordings::seek,
                valueRange = 0f..take.duration.coerceAtLeast(0.1f),
                modifier = Modifier.weight(1f),
                colors = SliderDefaults.colors(
                    thumbColor = palette.accent,
                    activeTrackColor = palette.accent,
                    inactiveTrackColor = palette.borderStrong,
                ),
            )
            Text("${clock(recordings.time)} / ${clock(take.duration)}", color = palette.text, fontSize = 13.sp)
        }
        Text(stringResource(R.string.mistakes), color = palette.textSecondary, fontSize = 13.sp)
        LazyColumn(Modifier.fillMaxWidth().height(if (state.compact) 80.dp else 120.dp)) {
            if (recordings.mistakes.isEmpty()) {
                item { Text(stringResource(R.string.all_right), color = palette.text, fontSize = 14.sp) }
            }
            items(recordings.mistakes) { mistake ->
                val verdict = stringResource(
                    when (mistake.verdict) {
                        "early" -> R.string.early
                        "late" -> R.string.late
                        "wrong" -> R.string.wrong
                        else -> R.string.missed
                    },
                )
                Text(
                    stringResource(
                        R.string.mistake_line, clock(mistake.time), mistake.note, verdict,
                        mistake.bar?.toString() ?: "–",
                    ),
                    Modifier
                        .fillMaxWidth()
                        .clickable { recordings.seek(mistake.time - LEAD) }
                        .padding(vertical = 8.dp),
                    color = palette.text,
                    fontSize = 14.sp,
                )
            }
        }
        FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            PushButton(stringResource(R.string.rename), { renaming = true })
            PushButton(stringResource(R.string.remove), { deleting = true })
            PushButton(stringResource(R.string.export_wav), { recordings.export(ExportKind.WAV) })
            PushButton(stringResource(R.string.export_mp3), { recordings.export(ExportKind.MP3) })
        }
    }
    if (renaming) {
        var written by remember { mutableStateOf(take.name) }
        AlertDialog(
            onDismissRequest = { renaming = false },
            containerColor = palette.surface,
            title = { Text(stringResource(R.string.rename_recording), color = palette.text) },
            text = {
                OutlinedTextField(written, { written = it }, label = { Text(stringResource(R.string.name)) }, singleLine = true)
            },
            confirmButton = {
                TextButton(onClick = {
                    renaming = false
                    recordings.rename(written)
                }) { Text(stringResource(R.string.ok), color = palette.accent) }
            },
        )
    }
    if (deleting) {
        AlertDialog(
            onDismissRequest = { deleting = false },
            containerColor = palette.surface,
            title = { Text(stringResource(R.string.delete_recording), color = palette.text) },
            text = { Text(stringResource(R.string.delete_recording_sure), color = palette.textSecondary) },
            confirmButton = {
                TextButton(onClick = {
                    deleting = false
                    recordings.delete()
                }) { Text(stringResource(R.string.remove), color = palette.accent) }
            },
            dismissButton = {
                TextButton(onClick = { deleting = false }) {
                    Text(stringResource(R.string.cancel), color = palette.textSecondary)
                }
            },
        )
    }
}
