package io.github.dutrairs.euterpes

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Rect
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.translate
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.unit.dp
import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.floor
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sin

/**
 * The ways the Metronome page shows the beat, as the desktop's (euterpes/ui/beat_views.py): the
 * pendulum, a bar of marks, a ball swinging between two posts, a circle filling over the bar, and
 * a ball going round a figure with a side for each beat. The key is the desktop's settings value.
 */
enum class BeatView(val key: String, val label: Int) {
    PENDULUM("pendulum", R.string.view_pendulum),
    BAR("bar", R.string.view_bar),
    BALL("ball", R.string.view_ball),
    CIRCLE("circle", R.string.view_circle),
    POLYGON("polygon", R.string.view_polygon),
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
            BeatView.POLYGON -> polygon(palette, box, swing, perBar, ::beatColour)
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

/** How big the ball of the figure is: its radius, for the room the figure has. */
private const val POLYGON_BALL = 0.07f

/**
 * The corners of a regular figure of [count] sides, on a circle of radius 1 round (0, 0), with y
 * down: it stands on a flat side, and its corners come as the hands of a clock go round, from the
 * top one, the left one of two. Two sides give the two ends of a line, one side the top of the
 * circle.
 */
fun polygonCorners(count: Int): List<Offset> {
    val turn = 2 * PI / count
    val first = PI / 2 + if (count % 2 == 0) turn / 2 else 0.0
    return List(count) { Offset(cos(first - turn * it).toFloat(), -sin(first - turn * it).toFloat()) }
}

/** A figure in a box: its middle, how far its corners are from it, the ball's radius, the corners. */
class PolygonFigure(val middle: Offset, val reach: Float, val radius: Float, val corners: List<Offset>)

/** The figure with a side for each of [count] beats, as large as fits in the middle of [box]. */
fun polygonFigure(count: Int, box: Size): PolygonFigure {
    val unit = polygonCorners(count)
    val left = unit.minOf { it.x }
    val right = unit.maxOf { it.x }
    val top = unit.minOf { it.y }
    val bottom = unit.maxOf { it.y }
    val room = min(box.width, box.height)
    val span = max(right - left, bottom - top)
    val reach = room / (if (span > 0f) span else 2f)
    var middle = Offset(box.width / 2, box.height / 2)
    if (count > 1) middle -= Offset(right + left, bottom + top) * (reach / 2) // the figure, not its circle
    return PolygonFigure(middle, reach, room * POLYGON_BALL, unit.map { middle + it * reach })
}

/** Where the middle of the ball is, [through] its bar from 0 to 1: in a corner on each click. */
fun polygonBall(figure: PolygonFigure, through: Float, wall: Float): Offset {
    val count = figure.corners.size
    val toWall = if (count > 2) figure.reach * cos(PI / count).toFloat() else figure.reach
    val shrunk = 1f - (figure.radius + wall / 2) / toWall
    if (count == 1) {
        val angle = PI / 2 - 2 * PI * through
        return figure.middle + Offset(cos(angle).toFloat(), -sin(angle).toFloat()) * (figure.reach * shrunk)
    }
    val place = through * count
    val side = min(place.toInt(), count - 1)
    val here = figure.middle + (figure.corners[side] - figure.middle) * shrunk
    val there = figure.middle + (figure.corners[(side + 1) % count] - figure.middle) * shrunk
    return here + (there - here) * (place - side)
}

/**
 * A ball going round the inside of a figure that has a side for each beat of the bar: it rolls
 * along one side a beat and runs into the next on the click, which lights up and fades as the
 * walls of the swinging ball do. When the bar ends it is back in the corner it began in. Two
 * beats have a box with two walls to go between, and one beat has a circle to go round.
 */
private fun DrawScope.polygon(palette: Palette, box: Size, swing: Swing?, perBar: Int, colour: (Int) -> Color) {
    val wall = 2.dp.toPx()
    val figure = polygonFigure(perBar, box)
    val count = figure.corners.size
    val half = figure.radius + wall / 2
    val ends = Rect(
        figure.middle.x - figure.reach, figure.middle.y - half,
        figure.middle.x + figure.reach, figure.middle.y + half,
    )
    when (count) {
        1 -> {
            drawCircle(palette.surfaceAlt, figure.reach, figure.middle)
            drawCircle(palette.borderStrong, figure.reach, figure.middle, style = Stroke(wall))
        }
        2 -> {
            val corner = CornerRadius(3.dp.toPx())
            drawRoundRect(palette.surfaceAlt, ends.topLeft, ends.size, corner)
            drawRoundRect(palette.borderStrong, ends.topLeft, ends.size, corner, Stroke(wall))
        }
        else -> {
            val outline = Path().apply {
                moveTo(figure.corners[0].x, figure.corners[0].y)
                figure.corners.drop(1).forEach { lineTo(it.x, it.y) }
                close()
            }
            drawPath(outline, palette.surfaceAlt)
            drawPath(outline, palette.borderStrong, style = Stroke(wall))
        }
    }
    val strength = if (swing == null) 0f else (1.0 - (swing.beats - floor(swing.beats)) / WALL_FLASH).toFloat()
    if (swing != null && strength > 0f) {
        val lit = (if (swing.beat == 1) palette.accent else palette.text).copy(alpha = strength.coerceAtMost(1f))
        val hit = (swing.beat - 1).mod(count)
        when (count) {
            1 -> drawCircle(lit, figure.reach, figure.middle, style = Stroke(wall * 3))
            2 -> {
                val edge = if (hit == 0) ends.left else ends.right
                val inset = 2.dp.toPx()
                drawLine(lit, Offset(edge, ends.top + inset), Offset(edge, ends.bottom - inset), wall * 3, StrokeCap.Round)
            }
            else -> {
                val from = figure.corners[hit]
                val along = figure.corners[(hit + 1) % count] - from
                val tuck = wall * 2 / along.getDistance() // its round ends stay within the corners
                drawLine(lit, from + along * tuck, from + along * (1f - tuck), wall * 3, StrokeCap.Round)
            }
        }
    }
    val fill = if (swing != null && swing.fresh()) colour(swing.beat) else palette.textSecondary
    drawCircle(fill, figure.radius, polygonBall(figure, swing?.throughBar(count) ?: 0f, wall))
}
