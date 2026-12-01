package io.github.dutrairs.euterpes

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.gestures.awaitEachGesture
import androidx.compose.foundation.gestures.awaitFirstDown
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Rect
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.nativeCanvas
import androidx.compose.ui.graphics.toArgb
import androidx.compose.ui.input.pointer.PointerId
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import kotlin.math.min

/** The keys of the desktop's keyboard: C2 to C7. */
private const val LOWEST = 36
private const val HIGHEST = 96

private val Black = setOf(1, 3, 6, 8, 10)

private fun isBlack(pitch: Int) = pitch % 12 in Black

/** Where each key of a stretch of the keyboard is drawn, black keys last, as they lie on top. */
private fun keys(from: Int, to: Int, width: Float, height: Float): List<Pair<Int, Rect>> {
    val whites = (from..to).filterNot(::isBlack)
    val wide = width / whites.size
    val white = whites.mapIndexed { i, pitch -> pitch to Rect(i * wide, 0f, (i + 1) * wide, height) }
    val black = (from..to).filter(::isBlack).map { pitch ->
        val left = whites.indexOf(pitch - 1) * wide + wide * 0.68f
        pitch to Rect(left, 0f, left + wide * 0.64f, height * 0.62f)
    }
    return white + black
}

/**
 * The on-screen piano of the Practice page, as the desktop's: it shows what is held and what to
 * play, and is played with the fingers, several at once, sliding from key to key. A tablet shows
 * five octaves; a phone two, with buttons to move along.
 */
@Composable
fun Piano(practice: PracticeRun, modifier: Modifier) {
    if (!LocalCompact.current) {
        Keys(practice, LOWEST, HIGHEST, modifier)
        return
    }
    var first by remember { mutableIntStateOf(60) }
    Row(modifier, verticalAlignment = Alignment.CenterVertically) {
        ToolButton("back", stringResource(R.string.octave_lower), { first = (first - 12).coerceAtLeast(LOWEST) })
        Keys(practice, first, first + 24, Modifier.weight(1f).fillMaxHeight())
        ToolButton("forward", stringResource(R.string.octave_higher), { first = (first + 12).coerceAtMost(HIGHEST - 24) })
    }
}

@Composable
private fun Keys(practice: PracticeRun, from: Int, to: Int, modifier: Modifier) {
    val palette = colours
    Canvas(
        modifier.pointerInput(from, to) {
            val down = HashMap<PointerId, Int>()
            fun at(point: Offset): Int? =
                keys(from, to, size.width.toFloat(), size.height.toFloat())
                    .lastOrNull { it.second.contains(point) }?.first
            try {
                awaitEachGesture {
                    awaitFirstDown(requireUnconsumed = false).let { first ->
                        at(first.position)?.let {
                            down[first.id] = it
                            practice.press(it)
                        }
                        first.consume()
                    }
                    while (true) {
                        val event = awaitPointerEvent()
                        for (change in event.changes) {
                            val before = down[change.id]
                            val now = if (change.pressed) at(change.position) else null
                            if (now != before) {
                                if (before != null) {
                                    down.remove(change.id)
                                    if (before !in down.values) practice.release(before)
                                }
                                if (now != null) {
                                    down[change.id] = now
                                    practice.press(now)
                                }
                            }
                            change.consume()
                        }
                        if (event.changes.none { it.pressed }) break
                    }
                }
            } finally { // the keyboard goes: let every key up
                down.values.toList().forEach(practice::release)
                down.clear()
            }
        },
    ) {
        val held = practice.held
        val hints = practice.hints
        val label = android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG).apply {
            textAlign = android.graphics.Paint.Align.CENTER
            color = 0xFF77777C.toInt()
        }
        val corner = CornerRadius(3.dp.toPx())
        for ((pitch, box) in keys(from, to, size.width, size.height)) {
            val fill = when {
                pitch in held -> palette.accent
                pitch in hints -> palette.success.copy(alpha = 0.67f)
                isBlack(pitch) -> Color(0xFF1D1D22)
                else -> Color(0xFFFBFBF8)
            }
            val corner0 = Offset(box.left + 0.5f, box.top)
            val extent = Size(box.width - 1f, box.height)
            // A black key lit as a hint is painted over its own black, so the white one under
            // it does not show through.
            if (isBlack(pitch)) drawRoundRect(Color(0xFF1D1D22), corner0, extent, corner)
            drawRoundRect(fill, corner0, extent, corner)
            drawRoundRect(Color(0xFF6B6B70), corner0, extent, corner, Stroke(1f))
            if (pitch % 12 == 0) {
                label.textSize = min(box.width * 0.42f, 14.dp.toPx())
                drawContext.canvas.nativeCanvas.drawText("${if (Solfege) Syllables.getValue('C') else "C"}${pitch / 12 - 1}", box.center.x, box.bottom - 6.dp.toPx(), label)
            }
        }
        drawLine(palette.border.copy(alpha = 1f), Offset(0f, 0f), Offset(size.width, 0f), 1f)
        label.color = palette.textMuted.toArgb()
    }
}
