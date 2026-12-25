package io.github.dutrairs.euterpes

import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.graphics.Path
import android.graphics.PorterDuff
import android.graphics.PorterDuffColorFilter
import android.graphics.RectF
import android.graphics.Typeface
import android.util.Base64
import androidx.compose.ui.geometry.Offset
import org.json.JSONArray
import org.json.JSONObject
import kotlin.math.hypot
import kotlin.math.max

/** An annotation placed on a sheet, in staff spaces. */
data class AnnotationMark(
    val number: Int,
    val kind: String,
    val page: Int,
    val points: List<Offset>,
    val text: String,
    val image: String,
    val colour: String,
    val width: Float,
    val opacity: Float,
) {
    /** The mark taken by [delta] staff spaces, onto the sheet [page]. */
    fun moved(page: Int, delta: Offset) = copy(page = page, points = points.map { it + delta })

    companion object {
        fun read(value: JSONObject): AnnotationMark {
            val points = value.getJSONArray("points")
            return AnnotationMark(
                value.getInt("number"), value.getString("kind"), value.getInt("pane"),
                (0 until points.length()).map {
                    val point = points.getJSONArray(it)
                    Offset(point.getDouble(0).toFloat(), point.getDouble(1).toFloat())
                },
                value.optString("text"), value.optString("image"), value.optString("colour"),
                value.optDouble("width", 0.18).toFloat(), value.optDouble("opacity", 1.0).toFloat(),
            )
        }

        fun readAll(values: JSONArray?): List<AnnotationMark> =
            values?.let { (0 until it.length()).map { i -> read(it.getJSONObject(i)) } }.orEmpty()
    }
}

/** Distance to a line segment, including a one-point pen stroke. */
fun strokeDistance(point: Offset, points: List<Offset>): Float {
    if (points.isEmpty()) return Float.POSITIVE_INFINITY
    if (points.size == 1) return (point - points[0]).getDistance()
    return points.zipWithNext().minOf { (a, b) ->
        val dx = b.x - a.x
        val dy = b.y - a.y
        val length = dx * dx + dy * dy
        val t = if (length == 0f) 0f else (((point.x - a.x) * dx + (point.y - a.y) * dy) / length).coerceIn(0f, 1f)
        hypot(point.x - a.x - t * dx, point.y - a.y - t * dy)
    }
}

/** The same annotation painting for the score and raster/PDF exports. */
class AnnotationPainter {
    private val pen = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        style = Paint.Style.STROKE
        strokeCap = Paint.Cap.ROUND
        strokeJoin = Paint.Join.ROUND
    }
    private val words = Paint(Paint.ANTI_ALIAS_FLAG).apply { typeface = Typeface.SERIF }
    private val tint = Paint(Paint.FILTER_BITMAP_FLAG)
    private val images = PictureCache()

    private fun bitmap(encoded: String): Bitmap = requireNotNull(
        images.get(encoded) {
            val bytes = Base64.decode(encoded, Base64.DEFAULT)
            BitmapFactory.decodeByteArray(bytes, 0, bytes.size)
        },
    ) { "Invalid annotation image" }

    fun draw(
        canvas: Canvas, mark: AnnotationMark, left: Float, top: Float, zoom: Float, ink: Int,
        selected: Boolean = false,
    ) {
        if (mark.points.isEmpty()) return
        val first = mark.points.first()
        val x = left + first.x * zoom
        val y = top + first.y * zoom
        when (mark.kind) {
            "ink" -> {
                pen.color = if (selected || mark.colour.isEmpty()) ink else Color.parseColor(mark.colour)
                pen.alpha = (mark.opacity.coerceIn(0f, 1f) * 255).toInt()
                pen.strokeWidth = mark.width * zoom
                if (mark.points.size == 1) {
                    canvas.drawPoint(x, y, pen)
                } else {
                    val path = Path().apply {
                        moveTo(x, y)
                        mark.points.drop(1).forEach { lineTo(left + it.x * zoom, top + it.y * zoom) }
                    }
                    canvas.drawPath(path, pen)
                }
            }
            "text" -> {
                words.color = ink
                words.textSize = zoom * 1.5f
                val metrics = words.fontMetrics
                mark.text.split("\n").forEachIndexed { index, line ->
                    canvas.drawText(line, x, y - metrics.ascent + index * (metrics.descent - metrics.ascent + metrics.leading), words)
                }
            }
            "latex" -> {
                val image = bitmap(mark.image)
                val width = image.width * zoom * 1.5f / 20f
                val height = image.height * zoom * 1.5f / 20f
                // The picture keeps only how dark each point is; it is drawn in the text's colour.
                tint.colorFilter = PorterDuffColorFilter(ink, PorterDuff.Mode.SRC_IN)
                canvas.drawBitmap(image, null, RectF(x, y, x + width, y + height), tint)
            }
            else -> error("Unknown annotation kind: ${mark.kind}")
        }
    }

    fun contains(mark: AnnotationMark, point: Offset, reach: Float): Boolean {
        if (mark.points.isEmpty()) return false
        if (mark.kind == "ink") return strokeDistance(point, mark.points) <= max(reach, mark.width / 2)
        val first = mark.points.first()
        val width: Float
        val height: Float
        if (mark.kind == "latex") {
            val image = bitmap(mark.image)
            width = image.width * 1.5f / 20f
            height = image.height * 1.5f / 20f
        } else {
            words.textSize = 150f
            val lines = mark.text.split("\n")
            width = lines.maxOf { words.measureText(it) } / 100f
            val metrics = words.fontMetrics
            height = lines.size * (metrics.descent - metrics.ascent + metrics.leading) / 100f
        }
        return point.x in (first.x - reach)..(first.x + width + reach) &&
            point.y in (first.y - reach)..(first.y + height + reach)
    }
}
