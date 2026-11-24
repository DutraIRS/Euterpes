package io.github.dutrairs.euterpes

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.nativeCanvas
import androidx.compose.ui.graphics.toArgb
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlin.math.cos
import kotlin.math.min
import kotlin.math.sin

/** The instruments the tuner knows, as the desktop lists them: "Any note" first. */
private val Instruments = listOf(
    "chromatic" to R.string.any_note,
    "guitar" to R.string.guitar,
    "bass" to R.string.bass,
    "ukulele" to R.string.ukulele,
    "violin" to R.string.violin,
    "viola" to R.string.viola,
    "cello" to R.string.cello,
)

/**
 * The Tuner page, as on the desktop: the gauge, Listen and the tuning of A4, then the tone to tune
 * by (an instrument's strings or any note), held or struck. Listening, the note heard and its
 * cents show in large type under the gauge; otherwise the note the tone sounds.
 */
@OptIn(ExperimentalLayoutApi::class)
@Composable
fun TunerPage(state: AppState) {
    val palette = colours
    val chosen = state.strings[state.instrument]?.firstOrNull { it.midi == state.toneMidi }
    val rows = Arrangement.spacedBy(8.dp)
    Column(Modifier.fillMaxSize().pagePadding(), horizontalAlignment = Alignment.CenterHorizontally) {
        PageTitle(stringResource(R.string.tuner), Modifier.fillMaxWidth())
        Gauge(state, Modifier.weight(1f).fillMaxWidth())
        val heard = state.heard
        if (state.listening) {
            Text(
                heard?.let { "${it.name}${it.octave}" } ?: "–",
                color = if (heard == null) palette.textMuted else palette.text,
                fontSize = 48.sp,
                fontWeight = FontWeight.Bold,
            )
            Text(
                heard?.let { stringResource(R.string.cents_hz, state.needle, it.frequency) } ?: " ",
                color = if (inTune(state.needle.toDouble())) palette.success else palette.accent,
                fontSize = 15.sp,
            )
        } else {
            Text(
                chosen?.let { "${it.name}${it.octave}" } ?: noteName(state.toneMidi),
                color = palette.text,
                fontSize = 48.sp,
                fontWeight = FontWeight.Bold,
            )
            Text(stringResource(R.string.hz, state.frequency(state.toneMidi)), color = palette.textSecondary, fontSize = 15.sp)
        }
        Spacer(Modifier.height(18.dp))
        // Each row of controls wraps on a phone.
        FlowRow(
            horizontalArrangement = Arrangement.spacedBy(10.dp, Alignment.CenterHorizontally),
            verticalArrangement = rows,
        ) {
            PushButton(
                stringResource(if (state.listening) R.string.stop_listening else R.string.listen),
                state::toggleListening,
                tone = Tone.ACCENT,
            )
            Text(stringResource(R.string.a4), Modifier.align(Alignment.CenterVertically), color = palette.text, fontSize = 14.sp)
            Stepper(
                stringResource(R.string.hz, state.reference),
                { state.changeReference(state.reference - 1f) },
                { state.changeReference(state.reference + 1f) },
                stringResource(R.string.slower),
                stringResource(R.string.faster),
                width = 90.dp,
            )
        }
        CheckRow(stringResource(R.string.compare_chosen), state.compareChosen, state::changeCompareChosen)
        Spacer(Modifier.height(4.dp))
        FlowRow(
            horizontalArrangement = Arrangement.spacedBy(8.dp, Alignment.CenterHorizontally),
            verticalArrangement = rows,
        ) {
            Text(stringResource(R.string.tone), Modifier.align(Alignment.CenterVertically), color = palette.text, fontSize = 14.sp)
            Choice(
                Instruments.map { stringResource(it.second) },
                Instruments.indexOfFirst { it.first == state.instrument }.coerceAtLeast(0),
                { state.chooseInstrument(Instruments[it].first) },
            )
            val strings = state.strings[state.instrument]
            if (strings.isNullOrEmpty()) {
                Stepper(
                    noteName(state.toneMidi),
                    { state.chooseTone(state.toneMidi - 1) },
                    { state.chooseTone(state.toneMidi + 1) },
                    stringResource(R.string.slower),
                    stringResource(R.string.faster),
                )
            } else {
                for (string in strings) {
                    PushButton("${string.name}${string.octave}", { state.chooseTone(string.midi) }, checked = string.midi == state.toneMidi)
                }
            }
            PushButton(
                stringResource(if (state.toneOn) R.string.stop_tone else R.string.play_tone),
                state::toggleTone,
                tone = Tone.GO,
            )
            PushButton(stringResource(R.string.strike), state::strike)
        }
        Spacer(Modifier.height(14.dp))
        Text(stringResource(R.string.tuner_hint), color = palette.textMuted, fontSize = 13.sp)
    }
}

private val Names = listOf("C", "C♯", "D", "E♭", "E", "F", "F♯", "G", "A♭", "A", "B♭", "B")

/** A MIDI note's name with its octave, such as A4. */
private fun noteName(midi: Int) = "${Names[midi % 12]}${midi / 12 - 1}"

/**
 * The gauge, as the desktop's: ticks from −50 to +50 cents, the in-tune mark at the top, and the
 * needle leaning as far as the note heard is off, green when in tune; upright and grey at rest.
 */
@Composable
private fun Gauge(state: AppState, modifier: Modifier) {
    val palette = colours
    val labels = android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG).apply {
        textAlign = android.graphics.Paint.Align.CENTER
        color = palette.textSecondary.toArgb()
    }
    Canvas(modifier.padding(vertical = 12.dp)) {
        // As the desktop draws it: an arc of ticks above a pivot, the in-tune band at the top.
        val radius = min(size.width * 0.38f, size.height * 0.62f)
        val centre = Offset(size.width / 2, size.height * 0.12f + radius)
        fun at(degrees: Double, share: Float) = Offset(
            centre.x + radius * share * sin(Math.toRadians(degrees)).toFloat(),
            centre.y - radius * share * cos(Math.toRadians(degrees)).toFloat(),
        )
        for (step in -5..5) {
            if (step == 0) continue
            val degrees = step * 10.0
            drawLine(palette.textSecondary, at(degrees, 0.78f), at(degrees, 1f), 1.5.dp.toPx())
        }
        val top = at(0.0, 1f)
        drawRect(palette.success, Offset(top.x - radius * 0.11f, top.y - radius * 0.02f), Size(radius * 0.22f, radius * 0.08f))
        // Read while drawing: the needle repaints with each reading and nothing else does.
        val heard = state.heard
        val lean = if (heard == null) 0.0 else state.needle.toDouble().coerceIn(-50.0, 50.0)
        val needle = when {
            heard == null -> palette.textMuted
            inTune(state.needle.toDouble()) -> palette.success
            else -> palette.accent
        }
        drawLine(needle, centre, at(lean, 0.92f), 3.dp.toPx(), StrokeCap.Round)
        drawCircle(needle, 5.dp.toPx(), centre)
        labels.textSize = 15.sp.toPx()
        val left = at(-58.0, 1.08f)
        val right = at(58.0, 1.08f)
        drawContext.canvas.nativeCanvas.drawText("−50", left.x, left.y, labels)
        drawContext.canvas.nativeCanvas.drawText("+50", right.x, right.y, labels)
    }
}
