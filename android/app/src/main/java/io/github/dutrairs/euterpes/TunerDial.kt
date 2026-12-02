package io.github.dutrairs.euterpes

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.awaitEachGesture
import androidx.compose.foundation.gestures.awaitFirstDown
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Rect
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.clipPath
import androidx.compose.ui.graphics.nativeCanvas
import androidx.compose.ui.graphics.toArgb
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import java.util.Locale
import kotlin.math.abs
import kotlin.math.atan2
import kotlin.math.cos
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToInt
import kotlin.math.sin

// The measures of the desktop's dial (euterpes/ui/tuner_dial.py): angles in degrees clockwise
// from straight up, lengths as shares of the wheel's radius.
private const val SPOKE = 90f
private const val RING = 100f
private const val RING_INNER = 0.66f
private const val SWEEP = SPOKE / 2
private const val GAUGE = 0.60f
private const val HUB = 0.20f

/** How wide the wheel is, as a share of its radius, from one side to the other. */
private val ACROSS = 2f * sin(Math.toRadians(RING.toDouble())).toFloat()

/**
 * The tuner's dial, as the desktop's: the wheel of notes, turned by dragging it or tapping a note
 * beside the visor; inside it the needle showing the cents, with the in-tune zone in green; and
 * the Listen button in its hub. Set on a goal note, the wheel does not turn.
 */
@Composable
fun TunerDial(state: AppState, listen: String, modifier: Modifier, tallest: Dp) {
    val palette = colours
    BoxWithConstraints(modifier, contentAlignment = Alignment.TopCenter) {
        val radius = min((maxWidth.value - 8f) / ACROSS, (tallest.value - 12f) / (1f + HUB)).coerceAtLeast(60f)
        val high = radius * (1f + HUB) + 12f
        // How far a drag has turned the wheel from its note, in degrees.
        var turned by remember { mutableFloatStateOf(0f) }
        val locked by rememberUpdatedState(state.compareChosen)
        Canvas(
            Modifier
                .size(maxWidth, high.dp)
                .pointerInput(radius) {
                    val reach = radius.dp.toPx()
                    fun centre() = Offset(size.width / 2f, 6.dp.toPx() + reach)
                    fun angle(point: Offset): Float {
                        val from = point - centre()
                        return Math.toDegrees(atan2(from.x.toDouble(), -from.y.toDouble())).toFloat()
                    }
                    awaitEachGesture {
                        val down = awaitFirstDown()
                        val from = down.position - centre()
                        val away = hypot(from.x, from.y) / reach
                        if (locked || away < RING_INNER || away > 1.08f || abs(angle(down.position)) > RING) {
                            return@awaitEachGesture // off the wheel: the page may scroll or swipe
                        }
                        down.consume()
                        var last = angle(down.position)
                        var travelled = 0f
                        var moved = false
                        while (true) {
                            val change = awaitPointerEvent().changes.firstOrNull { it.id == down.id } ?: break
                            change.consume()
                            if (!change.pressed) break
                            val now = angle(change.position)
                            travelled += now - last
                            turned += now - last
                            last = now
                            moved = moved || abs(travelled) > 3f
                            val steps = (turned / SPOKE).roundToInt()
                            if (steps != 0) {
                                turned -= steps * SPOKE
                                // Turning clockwise brings the lower note to the top.
                                state.chooseTone(state.toneMidi - steps)
                            }
                        }
                        turned = 0f
                        if (!moved) state.chooseTone(state.toneMidi + (last / SPOKE).roundToInt())
                    }
                },
        ) {
            val dial = Dial(this, Offset(size.width / 2f, 6.dp.toPx() + radius.dp.toPx()), radius.dp.toPx())
            // Read while drawing: each reading repaints the dial and nothing else is composed.
            val heard = state.heard
            val needle = if (heard == null) 0f else state.needle
            val colour = when {
                heard == null -> palette.textMuted
                inTune(needle.toDouble()) -> palette.success
                else -> palette.accent
            }
            dial.wheel(palette, colour, turned, state.compareChosen)
            dial.notes(palette, colour, state.noteNames, state.toneMidi, turned)
            if (heard != null) {
                val detail = String.format(Locale.getDefault(), "%+.0f ¢  ·  %.1f Hz", needle, heard.frequency)
                dial.write(detail, dial.at(0.752f, 0f), 0.056f, colour)
            }
            dial.cents(palette)
            dial.needle(colour, needle)
        }
        val side = max(radius * HUB * 2, 72f)
        Column(
            Modifier
                .offset(y = (6f + radius - side / 2).dp)
                .size(side.dp)
                .clip(CircleShape)
                .background(if (state.listening) palette.accent else palette.surfaceAlt)
                .border(3.dp, palette.accent, CircleShape)
                .clickable(onClick = state::toggleListening)
                .semantics { contentDescription = listen }
                .padding(4.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.Center,
        ) {
            val ink = if (state.listening) palette.onAccent else palette.accent
            ToolIcon("mic", 20.dp, ink)
            Text(
                listen,
                Modifier.height(28.dp),
                color = ink,
                fontSize = 11.sp,
                lineHeight = 13.sp,
                fontWeight = FontWeight.Bold,
                textAlign = TextAlign.Center,
                maxLines = 2,
            )
        }
    }
}

/** Draws the dial's parts about its [centre], [reach] pixels to the wheel's outer edge. */
private class Dial(val scope: DrawScope, val centre: Offset, val reach: Float) {
    private val paint = android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG).apply {
        textAlign = android.graphics.Paint.Align.CENTER
    }

    fun at(share: Float, degrees: Float): Offset {
        val angle = Math.toRadians(degrees.toDouble())
        return Offset(
            centre.x + reach * share * sin(angle).toFloat(),
            centre.y - reach * share * cos(angle).toFloat(),
        )
    }

    private fun box(share: Float) = Rect(centre, reach * share)

    private fun sector(inner: Float, outer: Float, start: Float, end: Float) = Path().apply {
        // Compose measures angles clockwise from three o'clock.
        arcTo(box(outer), start - 90f, end - start, true)
        arcTo(box(inner), end - 90f, start - end, false)
        close()
    }

    /** Words centred on a point, [share] of the radius high. */
    fun write(text: String, spot: Offset, share: Float, colour: Color, bold: Boolean = false) {
        paint.textSize = max(reach * share, 9f * scope.density)
        paint.color = colour.toArgb()
        paint.isFakeBoldText = bold
        val middle = spot.y - (paint.ascent() + paint.descent()) / 2
        scope.drawContext.canvas.nativeCanvas.drawText(text, spot.x, middle, paint)
    }

    fun wheel(palette: Palette, colour: Color, turned: Float, locked: Boolean) = with(scope) {
        val ring = sector(RING_INNER, 1f, -RING, RING)
        drawPath(ring, palette.window)
        drawPath(ring, palette.borderStrong, style = Stroke(1.2.dp.toPx()))
        val visor = sector(RING_INNER, 1f, -SPOKE / 2, SPOKE / 2)
        drawPath(visor, colour.copy(alpha = 0.18f))
        val edge = if (locked) 2.2.dp else 1.2.dp
        drawPath(visor, colour, style = Stroke(edge.toPx(), join = StrokeJoin.Round))
        for (tick in -10..10) {
            val degrees = tick * SPOKE / 6 + turned
            if (abs(degrees) >= RING - 1) continue
            val major = tick % 6 == 0
            drawLine(
                palette.textMuted,
                at(if (major) 0.93f else 0.955f, degrees),
                at(0.985f, degrees),
                (if (major) 2.dp else 1.dp).toPx(),
            )
        }
        val tip = at(RING_INNER + 0.002f, 0f)
        val size = reach * 0.018f
        val mark = Path().apply {
            moveTo(tip.x, tip.y)
            lineTo(tip.x - size, tip.y - size * 1.4f)
            lineTo(tip.x + size, tip.y - size * 1.4f)
            close()
        }
        drawPath(mark, colour)
    }

    /** The note in the visor and its neighbours, each with its other spellings. */
    fun notes(palette: Palette, colour: Color, names: List<List<String>>, midi: Int, turned: Float) = with(scope) {
        clipPath(sector(RING_INNER, 1f, -RING, RING)) {
            for (offset in -2..2) {
                if (offset == 0) continue
                val degrees = offset * SPOKE + turned
                val parts = names.getOrNull(midi + offset) ?: continue
                if (abs(degrees) > RING) continue
                val high = reach * 0.092f
                val top = at(0.82f, degrees) - Offset(0f, high * (parts.size - 1) / 2)
                parts.forEachIndexed { line, text ->
                    write(text, top + Offset(0f, high * line), 0.07f, palette.textSecondary)
                }
            }
        }
        val chosen = names.getOrNull(midi)?.joinToString(" / ").orEmpty()
        write(chosen, at(0.85f, 0f), 0.09f, palette.text, bold = true)
    }

    fun cents(palette: Palette) = with(scope) {
        val zone = IN_TUNE_CENTS.toFloat() / 50f * SWEEP
        val low = GAUGE - 0.045f
        for ((start, end, colour) in listOf(
            Triple(-SWEEP, -zone, palette.warning.copy(alpha = 0.27f)),
            Triple(zone, SWEEP, palette.warning.copy(alpha = 0.27f)),
            Triple(-zone, zone, palette.success),
        )) {
            val arc = sector(low, low + 0.045f, start, end)
            drawPath(arc, colour)
            drawPath(arc, colour.copy(alpha = 1f), style = Stroke(1.dp.toPx()))
        }
        for (cents in listOf(-50, -30, -10, 10, 30, 50)) {
            val label = if (cents > 0) "+$cents" else "$cents"
            write(label, at(low - 0.06f, cents / 50f * SWEEP), 0.05f, palette.textSecondary)
        }
        // Between the arc and the visor's pointer.
        write("0", at(GAUGE + 0.03f, 0f), 0.042f, palette.textSecondary)
    }

    fun needle(colour: Color, cents: Float) = with(scope) {
        val degrees = cents.coerceIn(-50f, 50f) / 50f * SWEEP
        val root = HUB + 0.015f
        val shape = Path().apply {
            val left = at(root, degrees - 3f)
            val tip = at(GAUGE + 0.005f, degrees)
            val right = at(root, degrees + 3f)
            moveTo(left.x, left.y)
            lineTo(tip.x, tip.y)
            lineTo(right.x, right.y)
            close()
        }
        drawPath(shape, colour)
    }
}

/** A round button with one chevron for a semitone, or two for an octave, down or up. */
@Composable
fun StepButton(semitones: Int, description: String, onClick: () -> Unit) {
    val palette = colours
    val octave = abs(semitones) > 1
    Box(
        Modifier
            .size(if (octave) 52.dp else 44.dp)
            .clip(CircleShape)
            .background(palette.surfaceAlt)
            .border(1.5.dp, palette.borderStrong, CircleShape)
            .clickable(onClick = onClick)
            .semantics { contentDescription = description },
    ) {
        Canvas(Modifier.fillMaxSize()) {
            val way = if (semitones > 0) 1f else -1f
            val reach = size.width * 0.11f
            val offsets = if (octave) listOf(-reach * 0.8f, reach * 0.8f) else listOf(0f)
            for (offset in offsets) {
                val x = center.x + offset
                val tip = Offset(x + way * reach / 2, center.y)
                drawLine(palette.text, Offset(x - way * reach / 2, center.y - reach), tip, 2.4.dp.toPx(), StrokeCap.Round)
                drawLine(palette.text, tip, Offset(x - way * reach / 2, center.y + reach), 2.4.dp.toPx(), StrokeCap.Round)
            }
        }
    }
}
