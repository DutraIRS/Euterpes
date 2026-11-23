package io.github.dutrairs.euterpes

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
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
 * by (an instrument's strings or any note), held or struck. Listening comes later on Android.
 */
@Composable
fun TunerPage(state: AppState) {
    val palette = colours
    val chosen = state.strings[state.instrument]?.firstOrNull { it.midi == state.toneMidi }
    Column(Modifier.fillMaxSize().padding(horizontal = 30.dp, vertical = 22.dp), horizontalAlignment = Alignment.CenterHorizontally) {
        PageTitle(stringResource(R.string.tuner), Modifier.fillMaxWidth())
        Gauge(Modifier.weight(1f).fillMaxWidth())
        Text(
            chosen?.let { "${it.name}${it.octave}" } ?: noteName(state.toneMidi),
            color = palette.text,
            fontSize = 48.sp,
            fontWeight = FontWeight.Bold,
        )
        Text(stringResource(R.string.hz, state.frequency(state.toneMidi)), color = palette.textSecondary, fontSize = 15.sp)
        Spacer(Modifier.height(18.dp))
        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            PushButton(stringResource(R.string.listen), {}, tone = Tone.ACCENT, enabled = false)
            Text(stringResource(R.string.a4), color = palette.text, fontSize = 14.sp)
            Stepper(
                stringResource(R.string.hz, state.reference),
                { state.changeReference(state.reference - 1f) },
                { state.changeReference(state.reference + 1f) },
                stringResource(R.string.slower),
                stringResource(R.string.faster),
                width = 90.dp,
            )
        }
        Spacer(Modifier.height(10.dp))
        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Text(stringResource(R.string.tone), color = palette.text, fontSize = 14.sp)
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
        Text(stringResource(R.string.tuner_listening_later), color = palette.textMuted, fontSize = 13.sp)
    }
}

private val Names = listOf("C", "C♯", "D", "E♭", "E", "F", "F♯", "G", "A♭", "A", "B♭", "B")

/** A MIDI note's name with its octave, such as A4. */
private fun noteName(midi: Int) = "${Names[midi % 12]}${midi / 12 - 1}"

/** The gauge at rest: ticks from −50 to +50 cents, the in-tune mark, the needle upright. */
@Composable
private fun Gauge(modifier: Modifier) {
    val palette = colours
    Canvas(modifier.padding(vertical = 12.dp)) {
        val radius = min(size.width * 0.32f, size.height * 0.85f)
        val centre = Offset(size.width / 2, size.height * 0.5f + radius * 0.45f)
        for (step in -5..5) {
            val angle = Math.toRadians((step * 10.0) * 0.9)
            val outer = Offset(centre.x + radius * sin(angle).toFloat(), centre.y - radius * cos(angle).toFloat())
            val inner = Offset(centre.x + radius * 0.82f * sin(angle).toFloat(), centre.y - radius * 0.82f * cos(angle).toFloat())
            if (step != 0) drawLine(palette.textSecondary, inner, outer, 1.5.dp.toPx())
        }
        val band = radius * 0.1f
        drawRect(
            palette.success.copy(alpha = 0.85f),
            Offset(centre.x - band * 1.3f, centre.y - radius - band * 0.2f),
            Size(band * 2.6f, band * 0.9f),
        )
        drawLine(palette.textMuted, centre, Offset(centre.x, centre.y - radius * 0.95f), 4.dp.toPx(), StrokeCap.Round)
        drawCircle(palette.textMuted, 6.dp.toPx(), centre)
    }
}
