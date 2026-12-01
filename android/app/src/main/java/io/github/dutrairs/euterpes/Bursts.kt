package io.github.dutrairs.euterpes

import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.max
import kotlin.math.sin

// The bursts of a note hit while practicing, as the desktop paints them
// (euterpes/ui/burst_effects.py). Progress is 0 when the note is hit and 1 when the ordinary
// effects are spent; fireworks fly on to FIREWORK_LIFE.

private const val SPARKS = 12
private const val FIREWORKS = 16
private const val TRAIL = 5
private const val GOLDEN = 0.618034f
const val FIREWORK_LIFE = 1.9f
private const val TAU = (2 * PI).toFloat()

/** One note being burst: where, how big, how far along, the verdict's colour and its hues. */
class Burst(
    val centre: Offset,
    val radius: Float,
    val progress: Float,
    val verdict: Color,
    val seed: Int,
    val palette: List<Int>,
) {
    /** A bright colour for particle [index] of [count]. */
    fun hue(index: Int, count: Int): Color {
        if (palette.isNotEmpty()) return Color(palette[(seed + index).mod(palette.size)])
        val turn = (seed * GOLDEN + index.toFloat() / max(count, 1)).mod(1f)
        return Color.hsv(turn * 360f, 0.85f, 1f)
    }
}

private fun Color.faded(alpha: Float) = copy(alpha = alpha.coerceIn(0f, 1f))

private fun Offset.towards(angle: Float, reach: Float) = Offset(x + cos(angle) * reach, y + sin(angle) * reach)

/** Paint every chosen effect of one burst. */
fun DrawScope.paintBurst(effects: Set<String>, burst: Burst) {
    val pen = max(1.5f, burst.radius * 0.2f)
    if (burst.progress < 1f) {
        if ("glow" in effects) glow(burst)
        if ("halo" in effects) halo(burst, pen)
        if ("sparks" in effects) sparks(burst, pen)
        if ("stars" in effects) stars(burst)
        if ("hearts" in effects) hearts(burst)
    }
    if ("fireworks" in effects) fireworks(burst, burst.progress / FIREWORK_LIFE, pen)
}

/** An expanding ring that fades as it grows, with a white inner edge. */
private fun DrawScope.halo(b: Burst, pen: Float) {
    val ring = b.radius * (1.2f + b.progress * 3f)
    drawCircle(b.verdict.faded(0.8f * (1 - b.progress)), ring, b.centre, style = Stroke(pen * (1.8f - b.progress)))
    drawCircle(Color.White.faded(0.6f * (1 - b.progress)), ring, b.centre, style = Stroke(pen * 0.45f))
}

/** A soft light around the note that swells and fades, white at its heart. */
private fun DrawScope.glow(b: Burst) {
    val size = b.radius * (2f + 1.2f * sin(PI.toFloat() * b.progress))
    val left = 1 - b.progress
    val brush = Brush.radialGradient(
        0f to Color.White.faded(0.55f * left),
        0.25f to b.verdict.faded(0.55f * left),
        1f to b.verdict.faded(0f),
        center = b.centre,
        radius = size,
    )
    drawCircle(brush, size, b.centre)
}

/** A line of light: a coloured stroke with a white-hot core. */
private fun DrawScope.streak(start: Offset, end: Offset, colour: Color, pen: Float) {
    drawLine(colour, start, end, pen * 1.6f, StrokeCap.Round)
    drawLine(Color.White.faded(colour.alpha), start, end, pen * 0.55f, StrokeCap.Round)
}

/** Sparks of every colour flying out from the note, slowing and fading as they go. */
private fun DrawScope.sparks(b: Burst, pen: Float) {
    val p = b.progress
    val flight = 1 - (1 - p) * (1 - p)
    for (i in 0 until SPARKS) {
        val angle = i * TAU / SPARKS + if (i % 2 == 1) 0.35f else 0f
        val reach = b.radius * (1 + flight * if (i % 2 == 1) 3.2f else 4.2f)
        val tail = max(reach - b.radius * (1.4f * (1 - p) + 0.3f), b.radius)
        val colour = b.hue(i, SPARKS).faded(0.95f * (1 - p))
        streak(b.centre.towards(angle, tail), b.centre.towards(angle, reach), colour, pen)
    }
}

/** A fill that is white where light strikes it, top left, and coloured elsewhere. */
private fun shiny(centre: Offset, size: Float, colour: Color) = Brush.radialGradient(
    0f to Color.White.faded(colour.alpha),
    0.45f to colour,
    1f to Color(colour.red / 1.3f, colour.green / 1.3f, colour.blue / 1.3f, colour.alpha),
    center = centre + Offset(-size * 0.3f, -size * 0.3f),
    radius = max(size * 1.2f, 1f),
)

/** A four-pointed sparkle of white light. */
private fun DrawScope.glint(at: Offset, size: Float, alpha: Float) {
    val colour = Color.White.faded(alpha)
    val width = max(size * 0.08f, 1f)
    drawLine(colour, at - Offset(size, 0f), at + Offset(size, 0f), width)
    drawLine(colour, at - Offset(0f, size), at + Offset(0f, size), width)
}

/** Shiny five-point stars of many colours that wheel out around the note and twinkle. */
private fun DrawScope.stars(b: Burst) {
    val p = b.progress
    val twinkle = 0.85f + 0.15f * sin(p * TAU * 3)
    for (i in 0 until 5) {
        val angle = i * TAU / 5 + p * PI.toFloat() * 0.6f - PI.toFloat() / 2
        val at = b.centre.towards(angle, b.radius * (1.6f + p * 2.6f))
        val size = b.radius * twinkle * (1 - p * 0.35f)
        val star = Path()
        for (point in 0 until 10) {
            val turn = point * PI.toFloat() / 5 - PI.toFloat() / 2
            val spot = at.towards(turn, if (point % 2 == 0) size else size * 0.4f)
            if (point == 0) star.moveTo(spot.x, spot.y) else star.lineTo(spot.x, spot.y)
        }
        star.close()
        drawPath(star, shiny(at, size, b.hue(i, 5).faded(0.95f * (1 - p))))
        glint(at, size * 0.9f, 1 - p)
    }
}

/** Shiny hearts of many colours that float up from the note, swaying, and fade. */
private fun DrawScope.hearts(b: Burst) {
    val p = b.progress
    for (i in 0 until 3) {
        val sway = sin(p * TAU + i) * b.radius * 0.35f
        val at = b.centre + Offset((i - 1) * b.radius * 1.5f + sway, -b.radius * (0.8f + p * (3.6f + 0.6f * (i % 2))))
        val s = b.radius * 1.15f * (1 - p * 0.3f)
        val brush = shiny(at, s, b.hue(i, 3).faded(0.9f * (1 - p)))
        drawCircle(brush, s * 0.35f, at + Offset(-s * 0.3f, -s * 0.2f))
        drawCircle(brush, s * 0.35f, at + Offset(s * 0.3f, -s * 0.2f))
        val point = Path().apply {
            moveTo(at.x - s * 0.65f, at.y - s * 0.1f)
            lineTo(at.x + s * 0.65f, at.y - s * 0.1f)
            lineTo(at.x, at.y + s * 0.6f)
            close()
        }
        drawPath(point, brush)
    }
}

/** Where a firework spark is at time [t] of its flight (0 to 1): up, over and down. */
private fun flight(centre: Offset, lean: Float, speed: Float, t: Float): Offset {
    val rise = speed * cos(lean)
    val gravity = rise / 0.42f + speed * 0.5f
    return centre + Offset(speed * 0.45f * sin(lean) * t, -rise * t + gravity * t * t / 2)
}

/** Sparks shot upwards that spread, arc over and fall along parabolas, trailing light. */
private fun DrawScope.fireworks(b: Burst, p: Float, pen: Float) {
    if (p <= 0f || p >= 1f) return
    if (p < 0.12f) { // the flash of the launch
        val reach = b.radius * 2.2f
        val flash = Brush.radialGradient(
            listOf(Color.White.faded(1 - p / 0.12f), Color.White.faded(0f)), center = b.centre, radius = reach,
        )
        drawCircle(flash, reach, b.centre)
    }
    for (i in 0 until FIREWORKS) {
        val lean = Math.toRadians(-70.0 + 140.0 * i / (FIREWORKS - 1)).toFloat()
        val speed = b.radius * (26f + 8f * ((i * 7 + b.seed).mod(5)) / 4f)
        val colour = b.hue(i, FIREWORKS)
        val trail = (0 until TRAIL).map { flight(b.centre, lean, speed, max(p - it * 0.025f, 0f)) }
        for (k in TRAIL - 1 downTo 1) {
            val alpha = (1 - p * p) * (1 - k.toFloat() / TRAIL)
            streak(trail[k], trail[k - 1], colour.faded(alpha), pen * (1 - k / 8f))
        }
        glint(trail[0], pen * 1.6f, 1 - p)
    }
}
