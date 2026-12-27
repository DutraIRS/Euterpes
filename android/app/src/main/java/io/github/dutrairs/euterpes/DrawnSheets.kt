package io.github.dutrairs.euterpes

import android.graphics.Canvas
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Rect
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.GraphicsContext
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.drawIntoCanvas
import androidx.compose.ui.graphics.drawscope.withTransform
import androidx.compose.ui.graphics.layer.GraphicsLayer
import androidx.compose.ui.graphics.layer.drawLayer
import androidx.compose.ui.graphics.nativeCanvas
import androidx.compose.ui.unit.IntSize
import kotlin.math.ceil
import kotlin.math.max
import kotlin.math.min

/**
 * The sheets in sight, each drawn once and kept: scrolling and zooming move what is there, where
 * drawing every sign again at each frame cannot keep up with a finger on a page of orchestra.
 */
class DrawnSheets(private val graphics: GraphicsContext) {
    /** A drawn [area] of a sheet, in pixels from its corner at the [zoom] it was drawn at. */
    private class Drawn(val layer: GraphicsLayer, val key: Any, val zoom: Float, val area: Rect)

    private val kept = HashMap<Int, Drawn>()

    /**
     * Show a sheet as large as [sheet], with its [corner] there in the view, of which the part
     * [seen] shows. [draw] draws an area of it, and is asked again only when the [key] of all it
     * depends on changes, the view leaves the area drawn, or the zoom goes far from the one drawn.
     */
    fun show(
        scope: DrawScope, index: Int, key: Any, zoom: Float, corner: Offset, seen: Rect, sheet: Size,
        draw: (Canvas, Rect) -> Unit,
    ) {
        val drawn = kept[index]?.takeIf { it.key == key && serves(it.area, it.zoom, seen, zoom) } ?: run {
            val area = around(seen, scope.size, sheet)
            val layer = kept[index]?.layer ?: graphics.createGraphicsLayer()
            layer.record(scope, scope.layoutDirection, IntSize(ceil(area.width).toInt(), ceil(area.height).toInt())) {
                drawIntoCanvas { canvas -> draw(canvas.nativeCanvas, area) }
            }
            Drawn(layer, key, zoom, area).also { kept[index] = it }
        }
        val scale = zoom / drawn.zoom
        scope.withTransform({
            translate(corner.x, corner.y)
            scale(scale, scale, Offset.Zero)
            translate(drawn.area.left, drawn.area.top)
        }) { drawLayer(drawn.layer) }
    }

    /** Let go of every sheet but those [shown] and the ones beside them, soon shown too. */
    fun keepNear(shown: List<Int>) {
        val near = if (shown.isEmpty()) IntRange.EMPTY else shown.first() - 1..shown.last() + 1
        for (index in kept.keys.filter { it !in near }) release(index)
    }

    fun clear() = kept.keys.toList().forEach(::release)

    private fun release(index: Int) {
        kept.remove(index)?.let { graphics.releaseGraphicsLayer(it.layer) }
    }
}

/** How much larger or smaller a drawing still stands for the sheet: lines and words keep their looks. */
private val STRETCH = 0.67f..1.5f

/** Whether an [area] drawn at a zoom [drawnAt] still serves to show the part [seen] at [zoom]. */
internal fun serves(area: Rect, drawnAt: Float, seen: Rect, zoom: Float): Boolean {
    val scale = zoom / drawnAt
    // Half a pixel past an edge is no more than what rounding leaves there.
    return scale in STRETCH && area.left * scale <= seen.left + 0.5f && area.top * scale <= seen.top + 0.5f &&
        area.right * scale >= seen.right - 0.5f && area.bottom * scale >= seen.bottom - 0.5f
}

/** The area to draw for the part of a sheet in sight: it, and as much as the [view] holds on each side. */
internal fun around(seen: Rect, view: Size, sheet: Size) = Rect(
    max(seen.left - view.width, 0f), max(seen.top - view.height, 0f),
    min(seen.right + view.width, sheet.width), min(seen.bottom + view.height, sheet.height),
)
