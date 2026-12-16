package io.github.dutrairs.euterpes

import android.graphics.Canvas
import android.graphics.Paint
import android.graphics.Typeface
import kotlin.math.max

internal val PageNumberPositions = listOf("off", "top-right", "top-center", "bottom-center", "bottom-right")

internal data class DressText(val edge: String, val side: String, val words: String)

/** The blank rims of a sheet: above, below, left and right of the music. */
data class Rims(val top: Float, val bottom: Float, val left: Float, val right: Float)

/** Where a word of the dress stands: its anchor, and its band's top and depth. */
internal data class DressBand(val x: Float, val top: Float, val depth: Float)

internal fun dressBand(
    item: DressText, width: Float, height: Float, rims: Rims, zoom: Float,
): DressBand {
    val x = when (item.side) {
        "right" -> width - rims.right
        "center" -> (rims.left + width - rims.right) / 2f
        else -> rims.left
    }
    val depth = if (item.edge == "top") rims.top else rims.bottom
    val top = if (item.edge == "top") 0f else height - rims.bottom
    return DressBand(x * zoom, top * zoom, depth * zoom)
}

internal fun dressLines(words: String, baseline: Float, lineHeight: Float): List<Pair<String, Float>> {
    val lines = words.split('\n')
    val first = baseline - (lines.size - 1) * lineHeight / 2f
    return lines.mapIndexed { index, line -> line to (first + index * lineHeight) }
}

internal data class PageDress(
    val where: String = "bottom-center",
    val start: Int = 1,
    val onFirst: Boolean = false,
    val header: String = "",
    val footer: String = "",
    val title: String = "",
    val composer: String = "",
) {
    fun texts(index: Int, count: Int): List<DressText> {
        fun words(template: String) = template.replace("{title}", title)
            .replace("{composer}", composer)
            .replace("{pages}", count.toString())
            .replace("{page}", (start + index).toString())
        val result = mutableListOf<DressText>()
        if (header.isNotEmpty() && index > 0) result.add(DressText("top", "left", words(header)))
        if (footer.isNotEmpty()) result.add(DressText("bottom", "left", words(footer)))
        if (where in PageNumberPositions && where != "off" && (index > 0 || onFirst)) {
            val (edge, side) = where.split("-")
            result.add(DressText(edge, side, (start + index).toString()))
        }
        return result
    }
}

/** Sheet dimensions are in staff spaces; [zoom] converts them to canvas pixels. */
internal class PageDressPainter {
    private val paint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        typeface = Typeface.create("georgia", Typeface.NORMAL)
    }

    fun draw(
        canvas: Canvas, sheets: Sheets, dress: PageDress, index: Int,
        left: Float, top: Float, zoom: Float, ink: Int,
        pageHeight: Float = sheets.height * zoom,
    ) {
        val mm = sheets.rimsMm.getOrNull(index) ?: Rims(20f, 20f, 20f, 20f)
        val rims = Rims(
            mm.top / sheets.spaceMm, mm.bottom / sheets.spaceMm,
            mm.left / sheets.spaceMm, mm.right / sheets.spaceMm,
        )
        val width = sheets.width * zoom
        paint.color = ink
        paint.textSize = max(9f * zoom / (sheets.spaceMm * 72f / 25.4f), 6f)
        val metrics = paint.fontMetrics
        for (item in dress.texts(index, sheets.pages.size)) {
            val band = dressBand(item, sheets.width, pageHeight / zoom, rims, zoom)
            if (band.depth <= 0f) continue
            val bandTop = top + band.top
            paint.textAlign = when (item.side) {
                "right" -> Paint.Align.RIGHT
                "center" -> Paint.Align.CENTER
                else -> Paint.Align.LEFT
            }
            canvas.save()
            canvas.clipRect(
                left + rims.left * zoom, bandTop, left + width - rims.right * zoom, bandTop + band.depth,
            )
            val baseline = bandTop + band.depth / 2f - (metrics.ascent + metrics.descent) / 2f
            for ((line, y) in dressLines(item.words, baseline, metrics.descent - metrics.ascent + metrics.leading)) {
                canvas.drawText(line, left + band.x, y, paint)
            }
            canvas.restore()
        }
    }
}
