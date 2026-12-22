package io.github.dutrairs.euterpes

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.translate
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.unit.dp
import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.floor
import kotlin.math.min
import kotlin.math.sin

/**
 * The ways the Metronome page shows the beat, as the desktop's (euterpes/ui/beat_views.py): the
 * pendulum, a bar of marks, a ball swinging between two posts, and a circle filling over the bar.
 * The key is the desktop's settings value.
 */
enum class BeatView(val key: String, val label: Int) {
    PENDULUM("pendulum", R.string.view_pendulum),
    BAR("bar", R.string.view_bar),
    BALL("ball", R.string.view_ball),
    CIRCLE("circle", R.string.view_circle),
    ;

    companion object {
        fun of(key: String?) = entries.firstOrNull { it.key == key } ?: PENDULUM
    }
}

/** How much of a beat a click stays lit after it sounds. */
private const val FRESH = 0.25

/** Whether a click sounded a moment ago, to light it. */
private fun Swing.fresh() = beats - floor(beats) < FRESH

/** How far through its bar the metronome is, from 0 to just under 1. */
private fun Swing.throughBar(perBar: Int): Float {
    val within = (beats - floor(beats)).toFloat()
    return (((beat - 1) % perBar) + within) / perBar
}

/**
 * One of the views other than the pendulum: they only show the beat, as on the desktop; a tap
 * starts or stops the metronome. The swing is read while drawing, so each frame repaints only
 * the view.
 */
@Composable
fun BeatShown(state: AppState, view: BeatView, modifier: Modifier) {
    val palette = colours
    Canvas(modifier.pointerInput(Unit) { detectTapGestures { state.setMetronome(!state.metronomeOn) } }) {
        drawBeat(view, palette, Offset.Zero, size, state.swing, state.beatsPerBar)
    }
}

/** One of the views other than the pendulum, drawn in a box; at rest in bars of [resting] beats. */
fun DrawScope.drawBeat(view: BeatView, palette: Palette, at: Offset, size: Size, swing: Swing?, resting: Int) {
    val perBar = (swing?.perBar ?: resting).coerceAtLeast(1) // a score's own bars while it plays
    fun beatColour(number: Int): Color {
        val sounding = swing != null && swing.beat == number && swing.fresh()
        return when {
            !sounding -> palette.textMuted
            number == 1 -> palette.accent
            else -> palette.text
        }
    }
    val inset = 12.dp.toPx()
    val box = Size(size.width - 2 * inset, size.height - 2 * inset)
    translate(at.x + inset, at.y + inset) {
        when (view) {
            BeatView.BAR -> bar(palette, box, swing, perBar, ::beatColour)
            BeatView.BALL -> ball(palette, box, swing, ::beatColour)
            BeatView.CIRCLE -> circle(palette, box, swing, perBar, ::beatColour)
            BeatView.PENDULUM -> Unit
        }
    }
}

/** A row of marks, one for each beat of the bar, filling up as the bar goes by. */
private fun DrawScope.bar(palette: Palette, box: Size, swing: Swing?, perBar: Int, colour: (Int) -> Color) {
    val gap = box.width / perBar
    val height = min(box.height * 0.6f, gap * 2.5f)
    val top = box.height / 2 - height / 2
    val gone = if (swing != null) floor(swing.throughBar(perBar) * perBar).toInt() else -1
    for (index in 0 until perBar) {
        val left = gap * (index + 0.3f)
        val corner = CornerRadius(4.dp.toPx())
        val fill = if (index <= gone) colour(index + 1) else palette.surfaceAlt
        drawRoundRect(fill, Offset(left, top), Size(gap * 0.4f, height), corner)
        drawRoundRect(palette.borderStrong, Offset(left, top), Size(gap * 0.4f, height), corner, Stroke(1.5.dp.toPx()))
    }
}

/** How much of a beat a wall stays lit after the ball touches it. */
private const val WALL_FLASH = 0.22

/**
 * A ball that swings from wall to wall of a box, touching one wall on each click; the wall it
 * touches lights up and fades. The left wall on even beats, the right one on odd ones.
 */
private fun DrawScope.ball(palette: Palette, box: Size, swing: Swing?, colour: (Int) -> Color) {
    val y = box.height / 2
    val radius = min(box.height * 0.12f, box.width * 0.06f)
    val wall = 2.dp.toPx()
    val left = radius + wall / 2
    val right = box.width - radius - wall / 2
    val top = y - radius - wall / 2
    val frame = Size(box.width, 2 * radius + wall)
    val corner = CornerRadius(3.dp.toPx())
    drawRoundRect(palette.surfaceAlt, Offset(0f, top), frame, corner)
    drawRoundRect(palette.borderStrong, Offset(0f, top), frame, corner, Stroke(wall))
    val middle = (left + right) / 2
    val x = if (swing == null) middle else middle - (right - left) / 2 * cos(PI * swing.beats).toFloat()
    if (swing != null) {
        val whole = floor(swing.beats)
        val strength = (1.0 - (swing.beats - whole) / WALL_FLASH).toFloat()
        if (strength > 0f) {
            val lit = if (swing.beat == 1) palette.accent else palette.text
            val edge = if (whole.toLong() % 2 == 0L) 0f else box.width
            val inset = 2.dp.toPx()
            drawLine(
                lit.copy(alpha = strength.coerceAtMost(1f)),
                Offset(edge, top + inset),
                Offset(edge, top + frame.height - inset),
                wall * 3,
                StrokeCap.Round,
            )
        }
    }
    val fill = if (swing != null && swing.fresh()) colour(swing.beat) else palette.textSecondary
    drawCircle(fill, radius, Offset(x, y))
}

/** A slice that grows from the top into a full circle over the bar, a tick for each beat. */
private fun DrawScope.circle(palette: Palette, box: Size, swing: Swing?, perBar: Int, colour: (Int) -> Color) {
    val side = min(box.width, box.height)
    val corner = Offset(box.width / 2 - side / 2, box.height / 2 - side / 2)
    val centre = Offset(box.width / 2, box.height / 2)
    drawCircle(palette.surfaceAlt, side / 2, centre)
    drawCircle(palette.borderStrong, side / 2, centre, style = Stroke(2.dp.toPx()))
    if (swing != null) {
        drawArc(
            palette.accent.copy(alpha = 0.55f), -90f, swing.throughBar(perBar) * 360f, true,
            corner, Size(side, side),
        )
    }
    for (index in 0 until perBar) {
        val angle = Math.toRadians(90.0 - index * 360.0 / perBar)
        fun at(share: Float) = Offset(
            centre.x + side * share * cos(angle).toFloat(),
            centre.y - side * share * sin(angle).toFloat(),
        )
        drawLine(colour(index + 1), at(0.4f), at(0.5f), 4.dp.toPx(), StrokeCap.Round)
    }
}
