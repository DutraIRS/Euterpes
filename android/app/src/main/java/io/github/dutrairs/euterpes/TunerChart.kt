package io.github.dutrairs.euterpes

import androidx.compose.foundation.Canvas
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.PathEffect
import androidx.compose.ui.graphics.nativeCanvas
import androidx.compose.ui.graphics.toArgb
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import org.json.JSONObject
import kotlin.math.max
import kotlin.math.min

/** The chart of a tuning session, as the core keeps it: (seconds, cents) for each slice of time. */
class TuningChartData(val readings: List<Pair<Float, Float>> = emptyList(), val slice: Float = 0.25f)

/** How a session went: its length, the share in tune, the drift a minute and which way. */
class SessionSummary(val minutes: Double, val share: Double, val drift: Double, val trend: Int) {
    companion object {
        fun of(json: JSONObject) = SessionSummary(
            json.getDouble("minutes"), json.getDouble("share"), json.getDouble("drift"),
            json.getInt("trend"),
        )
    }
}

/** The session the tuner sums up under its chart: this one while it listens, else the last. */
class Session(val last: Boolean, val summary: SessionSummary)

/** The width of the chart stands for at least a minute: the first seconds do not stretch. */
private const val MIN_SPAN = 60f

/**
 * Cents off over the whole session, as the desktop charts it (euterpes/ui/tuner_charts.py): a dot
 * for each reading over the band that marks the in-tune zone, the start under the left end and
 * the session's length under the right.
 */
@Composable
fun TuningChart(data: TuningChartData, modifier: Modifier) {
    val palette = colours
    val empty = stringResource(R.string.chart_empty)
    val zone = stringResource(R.string.in_tune_band, IN_TUNE_CENTS.toInt())
    Canvas(modifier) {
        val left = 46.dp.toPx()
        val top = 6.dp.toPx()
        val width = size.width - left - 8.dp.toPx()
        val height = size.height - top - 22.dp.toPx()
        val middle = top + height / 2
        fun y(cents: Float) = middle - cents.coerceIn(-50f, 50f) / 50f * height / 2
        val paint = android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG).apply {
            textSize = 11.sp.toPx()
            color = palette.textMuted.toArgb()
        }
        fun write(text: String, x: Float, baseline: Float, align: android.graphics.Paint.Align) {
            paint.textAlign = align
            drawContext.canvas.nativeCanvas.drawText(text, x, baseline, paint)
        }
        val inTuneTop = y(IN_TUNE_CENTS.toFloat())
        val inTuneBottom = y(-IN_TUNE_CENTS.toFloat())
        drawRect(palette.success.copy(alpha = 0.18f), Offset(left, inTuneTop), Size(width, inTuneBottom - inTuneTop))
        for (share in 1..7) {
            val x = left + share / 8f * width
            drawLine(palette.border, Offset(x, top), Offset(x, top + height), 1.dp.toPx())
        }
        for (line in listOf(inTuneTop, inTuneBottom)) {
            drawLine(palette.success, Offset(left, line), Offset(left + width, line), 1.dp.toPx())
        }
        val dashes = PathEffect.dashPathEffect(floatArrayOf(6.dp.toPx(), 4.dp.toPx()))
        drawLine(palette.success, Offset(left, middle), Offset(left + width, middle), 1.dp.toPx(), pathEffect = dashes)
        for ((cents, label) in listOf(50f to "+50 ¢", 0f to "0", -50f to "−50 ¢")) {
            val baseline = (y(cents) + 4.dp.toPx()).coerceIn(top + 8.dp.toPx(), top + height)
            write(label, left - 6.dp.toPx(), baseline, android.graphics.Paint.Align.RIGHT)
        }
        write(zone, left + 4.dp.toPx(), top + 11.dp.toPx(), android.graphics.Paint.Align.LEFT)
        val readings = data.readings
        if (readings.isEmpty()) {
            paint.color = palette.textSecondary.toArgb()
            paint.textSize = 13.sp.toPx()
            write(empty, left + width / 2, (top + inTuneTop) / 2 + 5.dp.toPx(), android.graphics.Paint.Align.CENTER)
            return@Canvas
        }
        val first = readings.first().first - data.slice / 2
        val latest = readings.last().first + data.slice / 2 - first
        val span = max(latest, MIN_SPAN)
        for ((seconds, cents) in readings) {
            val colour = if (inTune(cents.toDouble())) palette.success else palette.accent
            drawCircle(colour, 2.4.dp.toPx(), Offset(left + (seconds - first) / span * width, y(cents)))
        }
        val baseline = top + height + 15.dp.toPx()
        write("0:00", left, baseline, android.graphics.Paint.Align.LEFT)
        val whole = latest.toInt()
        val clock = "${whole / 60}:${(whole % 60).toString().padStart(2, '0')}"
        val end = max(left + width * min(latest / span, 1f), left + 70.dp.toPx())
        write(clock, end, baseline, android.graphics.Paint.Align.RIGHT)
    }
}
