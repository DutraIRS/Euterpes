package io.github.dutrairs.euterpes

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.gestures.awaitEachGesture
import androidx.compose.foundation.gestures.awaitFirstDown
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Slider
import androidx.compose.material3.SliderDefaults
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Rect
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.rotate
import androidx.compose.ui.graphics.nativeCanvas
import androidx.compose.ui.graphics.toArgb
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.input.pointer.positionChange
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.atan2
import kotlin.math.cos
import kotlin.math.floor
import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToInt
import kotlin.math.sin

/** How far the stick swings each way, in degrees, as the desktop's pendulum.py. */
private const val SWING_DEGREES = 28f

/** The Metronome page, as on the desktop: the pendulum, the tempo, and the controls under it. */
@Composable
fun MetronomePage(state: AppState) {
    val palette = colours
    Column(
        Modifier.fillMaxSize().padding(horizontal = 30.dp, vertical = 22.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        PageTitle(stringResource(R.string.page_metronome), Modifier.fillMaxWidth())
        Pendulum(state, Modifier.weight(1f).fillMaxWidth())
        Text(
            stringResource(R.string.per_minute, state.perMinute),
            color = palette.text,
            fontSize = 56.sp,
            fontWeight = FontWeight.Bold,
        )
        Text(state.tempoWord, color = palette.textSecondary, fontSize = 15.sp)
        Spacer(Modifier.height(10.dp))
        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
            PushButton("−", { state.changePerMinute(state.perMinute - 1) })
            Slider(
                value = state.perMinute.toFloat(),
                onValueChange = { state.changePerMinute(it.roundToInt(), restart = false) },
                onValueChangeFinished = { state.changePerMinute(state.perMinute) },
                valueRange = AppState.SLOWEST.toFloat()..AppState.FASTEST.toFloat(),
                modifier = Modifier.weight(1f).padding(horizontal = 12.dp),
                colors = SliderDefaults.colors(
                    thumbColor = palette.accent,
                    activeTrackColor = palette.accent,
                    inactiveTrackColor = palette.borderStrong,
                ),
            )
            PushButton("+", { state.changePerMinute(state.perMinute + 1) })
        }
        Spacer(Modifier.height(10.dp))
        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            Text(stringResource(R.string.beats_per_bar), color = palette.text, fontSize = 14.sp)
            Stepper(
                state.beatsPerBar.toString(),
                { state.changeBeats(state.beatsPerBar - 1) },
                { state.changeBeats(state.beatsPerBar + 1) },
                stringResource(R.string.slower),
                stringResource(R.string.faster),
                width = 40.dp,
            )
            CheckRow(stringResource(R.string.accent_first), state.accentFirst, state::changeAccent)
            PushButton(stringResource(R.string.tap), { state.tapTempo() })
            PushButton(
                stringResource(if (state.metronomeOn) R.string.stop_short else R.string.start),
                { state.setMetronome(!state.metronomeOn) },
                tone = Tone.ACCENT,
            )
        }
        Spacer(Modifier.height(6.dp))
        Text(stringResource(R.string.metronome_hint), color = palette.textMuted, fontSize = 13.sp)
    }
}

/**
 * The pendulum: a body, a stick swinging about a pivot near its foot, and a weight that sits
 * higher for slower tempos. Drag the stick to set the tempo: it stays silent while held and
 * starts beating from where it is let go. A tap on a swinging stick stops it.
 */
@Composable
private fun Pendulum(state: AppState, modifier: Modifier) {
    val palette = colours
    var held by remember { mutableStateOf(false) }
    var heldAngle by remember { mutableFloatStateOf(0f) }
    var side by remember { mutableFloatStateOf(1f) }
    var box by remember { mutableStateOf(Rect.Zero) }
    val swing = state.swing

    fun pivot() = Offset(box.center.x, box.top + box.height * 0.8f)
    fun length() = box.height * 0.72f
    fun angleAt(point: Offset): Float {
        val p = pivot()
        val lean = Math.toDegrees(atan2((point.x - p.x).toDouble(), (p.y - point.y).toDouble())).toFloat()
        return lean.coerceIn(-SWING_DEGREES, SWING_DEGREES)
    }
    fun tempoAt(point: Offset): Int { // the inverse of where the weight is drawn
        val along = (pivot().y - point.y) / length()
        val share = ((0.85f - along) / 0.6f).coerceIn(0f, 1f)
        return (AppState.SLOWEST + share * (AppState.FASTEST - AppState.SLOWEST)).roundToInt()
    }

    Canvas(
        modifier
            .padding(vertical = 8.dp)
            .pointerInput(Unit) {
                awaitEachGesture {
                    val down = awaitFirstDown()
                    var moved = false
                    while (true) {
                        val event = awaitPointerEvent()
                        val change = event.changes.firstOrNull { it.id == down.id } ?: break
                        if (!change.pressed) break
                        if (!moved && (change.position - down.position).getDistance() > viewConfiguration.touchSlop) {
                            moved = true
                            held = true
                            if (state.metronomeOn) state.setMetronome(false) // silent while held
                        }
                        if (moved) {
                            heldAngle = angleAt(change.position)
                            state.changePerMinute(tempoAt(change.position), restart = false)
                            change.consume()
                        }
                        if (abs(change.positionChange().x) > 0) change.consume()
                    }
                    if (moved) {
                        side = if (heldAngle < 0f) -1f else 1f
                        held = false
                        heldAngle = 0f
                        state.setMetronome(true) // beats from the release, at the tempo dragged to
                    } else if (state.metronomeOn) {
                        state.setMetronome(false) // a tap on the swinging stick stops it
                    }
                }
            },
    ) {
        val side0 = min(size.width / 0.8f, size.height)
        val width = side0 * 0.8f
        val height = side0
        box = Rect(Offset((size.width - width) / 2, (size.height - height) / 2), Size(width, height))
        val top = box.top
        val left = box.left
        // The body: a tapering box, its ticks down the middle.
        val body = Path().apply {
            moveTo(left + width * 0.36f, top)
            lineTo(left + width * 0.64f, top)
            lineTo(left + width, top + height)
            lineTo(left, top + height)
            close()
        }
        drawPath(body, palette.surfaceAlt)
        drawPath(body, palette.borderStrong, style = Stroke(max(1f, width / 90f)))
        val centre = left + width / 2
        for (step in 0 until 9) {
            val y = top + height * (0.14f + step * 0.06f)
            drawLine(palette.textMuted, Offset(centre - 4.dp.toPx(), y), Offset(centre + 4.dp.toPx(), y), 1f)
        }
        // The stick, its weight and the pivot.
        val angle = when {
            held -> heldAngle
            swing != null -> side * SWING_DEGREES * cos(PI * swing.beats).toFloat()
            else -> 0f
        }
        val pivot = pivot()
        val length = length()
        val radians = Math.toRadians(angle.toDouble())
        val tip = Offset(pivot.x + length * sin(radians).toFloat(), pivot.y - length * cos(radians).toFloat())
        val thick = max(1.6f, length / 55f)
        drawLine(palette.text, pivot, tip, thick, StrokeCap.Round)
        val share = ((state.perMinute - AppState.SLOWEST).toFloat() / (AppState.FASTEST - AppState.SLOWEST)).coerceIn(0f, 1f)
        val along = length * (0.85f - 0.6f * share)
        val weight = Offset(pivot.x + along * sin(radians).toFloat(), pivot.y - along * cos(radians).toFloat())
        val fresh = swing != null && swing.beats - floor(swing.beats) < 0.25
        val weightColour = if (swing != null && swing.accent && fresh) palette.accent else palette.textSecondary
        val w = max(3f, length / 9f)
        rotate(angle, weight) {
            drawRoundRect(
                weightColour,
                Offset(weight.x - w * 0.7f, weight.y - w * 0.5f),
                Size(w * 1.4f, w),
                CornerRadius(2.dp.toPx()),
            )
        }
        drawCircle(palette.text, thick * 1.4f, pivot)
        // The beat in the bar, under the pivot, flashing as it clicks.
        if (swing != null) {
            val paint = android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG).apply {
                textAlign = android.graphics.Paint.Align.CENTER
                textSize = max(10f, height * 0.16f * 0.55f)
                isFakeBoldText = true
                color = (if (swing.accent && fresh) palette.accent else if (fresh) palette.text else palette.textSecondary)
                    .toArgb()
            }
            drawContext.canvas.nativeCanvas.drawText(swing.beat.toString(), centre, top + height * 0.95f, paint)
        }
    }
}
