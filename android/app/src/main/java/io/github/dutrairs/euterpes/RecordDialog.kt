package io.github.dutrairs.euterpes

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Slider
import androidx.compose.material3.SliderDefaults
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.window.Dialog
import androidx.compose.ui.window.DialogProperties
import kotlin.math.roundToInt

/**
 * The Record window, as the desktop's: how to play, the tempo, the time signature, what the
 * rhythm is rounded to and the metronome; then Start, play after the count-in, and Stop and make
 * the score, which opens as a new score. Its piano plays whatever the input, as the desktop's.
 */
@OptIn(ExperimentalLayoutApi::class)
@Composable
fun RecordDialog(state: AppState) {
    val recorder = state.recorder
    if (!recorder.open) return
    val palette = colours
    val compact = LocalCompact.current
    Dialog(
        onDismissRequest = recorder::close,
        // A tap beside the window would throw a take away: Close and Back close it.
        properties = DialogProperties(usePlatformDefaultWidth = false, dismissOnClickOutside = false),
    ) {
        Box(Modifier.fillMaxWidth().padding(if (compact) 8.dp else 32.dp), contentAlignment = Alignment.Center) {
            Column(
                Modifier
                    .widthIn(max = 760.dp)
                    .fillMaxWidth()
                    .clip(RoundedCornerShape(12.dp))
                    .background(palette.surface)
                    .padding(16.dp),
                verticalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text(
                        stringResource(R.string.record_title),
                        Modifier.weight(1f),
                        color = palette.text,
                        fontSize = 20.sp,
                        fontWeight = FontWeight.SemiBold,
                    )
                    PushButton(stringResource(R.string.close), recorder::close)
                }
                // The choices scroll on a screen too low for the whole window.
                Column(Modifier.weight(1f, fill = false).verticalScroll(rememberScrollState())) {
                    RecordChoices(recorder, compact)
                }
                Text(recorder.status, color = palette.text, fontSize = 14.sp)
                Piano(recorder, Modifier.fillMaxWidth().height(if (compact) 110.dp else 130.dp))
                Text(stringResource(R.string.record_privacy), color = palette.textMuted, fontSize = 12.sp)
                FlowRow(
                    Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(8.dp, Alignment.End),
                    verticalArrangement = Arrangement.spacedBy(8.dp),
                ) {
                    PushButton(stringResource(R.string.start), recorder::start, tone = Tone.GO, enabled = !recorder.running)
                    PushButton(stringResource(R.string.record_stop), recorder::finish, tone = Tone.ACCENT, enabled = recorder.running)
                }
            }
        }
    }
}

/** The window's choices, as the desktop's form: none changes while recording. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun RecordChoices(recorder: Recorder, compact: Boolean) {
    val palette = colours
    val idle = !recorder.running
    val inputs = listOf(PracticeRun.KEYS_INPUT to stringResource(R.string.input_keys)) +
        recorder.keyboards.map { PracticeRun.MIDI_INPUT + it to stringResource(R.string.input_midi, it) } +
        (PracticeRun.MIC_INPUT to stringResource(R.string.input_microphone))
    Field(R.string.play_with, compact) {
        FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            Choice(
                inputs.map { it.second },
                inputs.indexOfFirst { it.first == recorder.input }.coerceAtLeast(0),
                { recorder.chooseInput(inputs[it].first) },
                enabled = idle,
            )
            PushButton(stringResource(R.string.find_keyboards), recorder::findKeyboards, enabled = idle)
        }
    }
    Field(R.string.record_tempo, compact) {
        Stepper(
            recorder.tempo.toString(),
            { recorder.change(tempo = recorder.tempo - 1) },
            { recorder.change(tempo = recorder.tempo + 1) },
            stringResource(R.string.slower),
            stringResource(R.string.faster),
            width = 48.dp,
            enabled = idle,
        )
    }
    Slider(
        value = recorder.tempo.toFloat(),
        onValueChange = { recorder.change(tempo = it.roundToInt()) },
        modifier = Modifier.spoken(stringResource(R.string.record_tempo)),
        valueRange = Recorder.SLOWEST.toFloat()..Recorder.FASTEST.toFloat(),
        enabled = idle,
        colors = SliderDefaults.colors(
            thumbColor = palette.accent,
            activeTrackColor = palette.accent,
            inactiveTrackColor = palette.borderStrong,
        ),
    )
    Field(R.string.time_signature, compact) {
        Choice(
            RECORD_METRES.map { (upper, lower) -> "$upper/$lower" },
            recorder.metre,
            { recorder.change(metre = it) },
            enabled = idle,
        )
    }
    Field(R.string.round_rhythm, compact) {
        Choice(Recorder.GRID_NAMES.map { stringResource(it) }, recorder.grid, { recorder.change(grid = it) }, enabled = idle)
    }
    FlowRow(
        Modifier.padding(vertical = 4.dp),
        horizontalArrangement = Arrangement.spacedBy(12.dp),
        verticalArrangement = Arrangement.spacedBy(6.dp),
    ) {
        CheckRow(stringResource(R.string.metronome), recorder.metronome, { recorder.change(metronome = it) }, enabled = idle)
        // Without the metronome there is no count-in: the first note starts the first bar.
        val counting = idle && recorder.metronome
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text(
                stringResource(R.string.count_in_bars),
                Modifier.padding(end = 10.dp),
                color = if (counting) palette.text else palette.textMuted,
                fontSize = 14.sp,
            )
            Stepper(
                recorder.countIn.toString(),
                { recorder.change(countIn = recorder.countIn - 1) },
                { recorder.change(countIn = recorder.countIn + 1) },
                stringResource(R.string.fewer_bars),
                stringResource(R.string.more_bars),
                width = 40.dp,
                enabled = counting,
            )
        }
    }
}

/** A choice's name with what chooses it: at its right on a tablet, as the desktop's form; under it on a phone. */
@Composable
private fun Field(label: Int, compact: Boolean, content: @Composable () -> Unit) {
    val name = @Composable { modifier: Modifier ->
        Text(stringResource(label), modifier, color = colours.text, fontSize = 14.sp)
    }
    if (compact) {
        Column(Modifier.fillMaxWidth().padding(vertical = 4.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
            name(Modifier)
            content()
        }
    } else {
        Row(Modifier.fillMaxWidth().padding(vertical = 4.dp), verticalAlignment = Alignment.CenterVertically) {
            name(Modifier.weight(1f).padding(end = 12.dp))
            content()
        }
    }
}
