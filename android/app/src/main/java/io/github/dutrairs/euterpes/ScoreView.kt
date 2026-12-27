package io.github.dutrairs.euterpes

import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.Paint
import android.graphics.Path
import android.graphics.RectF
import android.graphics.Typeface
import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.VectorConverter
import androidx.compose.animation.core.exponentialDecay
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.gestures.calculatePan
import androidx.compose.foundation.gestures.detectDragGesturesAfterLongPress
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Rect
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.geometry.toRect
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.unit.dp
import kotlin.math.abs
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.isSpecified
import androidx.compose.ui.input.pointer.positionChanged
import androidx.compose.ui.input.pointer.util.VelocityTracker
import kotlinx.coroutines.Job
import kotlinx.coroutines.coroutineScope
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import androidx.compose.foundation.gestures.Orientation
import androidx.compose.foundation.gestures.awaitEachGesture
import androidx.compose.foundation.gestures.awaitFirstDown
import androidx.compose.foundation.gestures.calculateCentroid
import androidx.compose.foundation.gestures.calculateZoom
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.gestures.rememberScrollableState
import androidx.compose.foundation.gestures.scrollable
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.derivedStateOf
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clipToBounds
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.drawIntoCanvas
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.graphics.nativeCanvas
import androidx.compose.ui.graphics.toArgb
import androidx.compose.ui.input.pointer.PointerEventPass
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.layout.onSizeChanged
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.platform.LocalGraphicsContext
import androidx.compose.ui.res.stringResource
import androidx.core.content.res.ResourcesCompat
import kotlin.math.max
import kotlin.math.min

/** A SMuFL font's em is four staff spaces. */
private const val EM = 4f

/** The combining low line \underline puts after each letter it underlines. */
private const val UNDERLINE = '̲'

/** The raised letters \super sets words in: a rule under them goes up with them. */
private const val RAISED = "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ᵃᵇᶜᵈᵉᶠᵍʰⁱʲᵏˡᵐⁿᵒᵖʳˢᵗᵘᵛʷˣʸᶻᴬᴮᴰᴱᴳᴴᴵᴶᴷᴸᴹᴺᴼᴾᴿᵀᵁⱽᵂ"

/** How long a scroll waits for the zoom or the width to settle before laying its lines out again. */
private const val REFLOW_PAUSE = 250L

/** The room round the music in scroll and follow, in staff spaces (euterpes/mobile.py). */
private const val RIM = 2f

/**
 * Where the score view stands: its zoom (pixels per staff space) and how far it is scrolled.
 * Sheets of paper are stacked down the view with a gap of desk around them, as the desktop's page
 * mode shows them; until the zoom is chosen by hand, a sheet's width fits the view.
 */
class ScoreViewState {
    var zoom by mutableFloatStateOf(8f)
    var scrollX by mutableFloatStateOf(0f)
    var scrollY by mutableFloatStateOf(0f)
    var width by mutableIntStateOf(0)
    var height by mutableIntStateOf(0)
    var fitting by mutableStateOf(true)
    var gap = 18f

    /** In pages: how many sheets stand side by side, 1 or 2 (a book's spread). */
    var together by mutableIntStateOf(1)

    /** The desk round the sheets of pages; scroll and follow have none. */
    private fun rim(sheets: Sheets) = if (sheets.view == PAGES) gap else 0f

    /** How many sheets stand side by side: pages alone show two. */
    private fun spread(sheets: Sheets) = if (sheets.view == PAGES) together else 1

    fun sheetWidth(sheets: Sheets) = sheets.width * zoom
    fun sheetHeight(sheets: Sheets) = sheets.height * zoom

    /** A set of sheets side by side, as wide as the view needs for them. */
    private fun setWidth(sheets: Sheets, at: Float = zoom) =
        spread(sheets) * sheets.width * at + (spread(sheets) - 1) * rim(sheets)

    /** How many rows of sheets there are, stacked. */
    private fun rows(sheets: Sheets) = (sheets.pages.size + spread(sheets) - 1) / spread(sheets)

    fun contentWidth(sheets: Sheets) =
        setWidth(sheets) + 2 * rim(sheets) + if (sheets.view == FOLLOW) width else 0 // room to hold the end

    fun contentHeight(sheets: Sheets) = rim(sheets) + rows(sheets) * (sheetHeight(sheets) + rim(sheets))

    /** Where the first sheet starts across the content at a zoom, before scrolling. */
    private fun originX(sheets: Sheets, at: Float = zoom) =
        if (sheets.view == FOLLOW) 0f else max((width - setWidth(sheets, at)) / 2, rim(sheets))

    /** The left edge of a sheet, in pixels of the view. */
    fun sheetLeft(sheets: Sheets, page: Int): Float =
        originX(sheets) + page % spread(sheets) * (sheetWidth(sheets) + rim(sheets)) - scrollX

    /** The top edge of a sheet, in pixels of the view; follow rides the middle of the view. */
    fun sheetTop(sheets: Sheets, page: Int): Float {
        val top = if (sheets.view == FOLLOW) {
            max((height - sheetHeight(sheets)) / 2, 0f)
        } else {
            rim(sheets) + page / spread(sheets) * (sheetHeight(sheets) + rim(sheets))
        }
        return top - scrollY
    }

    /**
     * The zoom at which the paper chosen fills the view's width (a spread's two sheets together).
     * Follow's one line is smaller where the view is too low for it, as far as it can still be read.
     */
    private fun fitted(sheets: Sheets): Float {
        val across = (width - (spread(sheets) + 1) * rim(sheets)) / (spread(sheets) * sheets.paper)
        val whole = if (sheets.view == FOLLOW) height / sheets.height else across
        return min(across, max(whole, across * LEAST_FOLLOW)).coerceIn(MIN_ZOOM, MAX_ZOOM)
    }

    /**
     * Take the zoom at which the paper chosen is as wide as the view, where the music starts out,
     * with the same music in view: the text or the tools opened beside it do not lose the place.
     */
    fun fit(sheets: Sheets) {
        if (width <= 0) return
        val scale = fitted(sheets) / zoom
        zoom *= scale
        scrollX *= scale
        scrollY *= scale
        clamp(sheets)
    }

    fun clamp(sheets: Sheets) {
        scrollX = scrollX.coerceIn(0f, max(contentWidth(sheets) - width, 0f))
        scrollY = scrollY.coerceIn(0f, max(contentHeight(sheets) - height, 0f))
    }

    /** Zoom by a factor about a point of the view, keeping that point of the music under it. */
    fun zoomBy(sheets: Sheets, factor: Float, focusX: Float, focusY: Float) {
        val old = zoom
        zoom = (zoom * factor).coerceIn(MIN_ZOOM, MAX_ZOOM)
        val scale = zoom / old
        if (sheets.view == FOLLOW) {
            scrollX = (scrollX + focusX) * scale - focusX
        } else {
            val left = originX(sheets, old)
            val newLeft = originX(sheets, zoom)
            scrollX = (scrollX + focusX - left) * scale - focusX + newLeft
        }
        scrollY = (scrollY + focusY) * scale - focusY
        fitting = false
        clamp(sheets)
    }

    /** Move the music by a distance in pixels, as a finger drags it. */
    fun panBy(sheets: Sheets, dx: Float, dy: Float) {
        scrollX -= dx
        scrollY -= dy
        clamp(sheets)
    }

    /** A double tap: twice as close about the point, or back to the paper's width when close. */
    fun zoomAt(sheets: Sheets, x: Float, y: Float) {
        if (zoom > fitted(sheets) * 1.5f) {
            fitting = true
            fit(sheets)
        } else {
            zoomBy(sheets, 2f, x, y)
        }
    }

    /** The sheet under a point of the view, or null off every sheet. */
    fun pageAt(sheets: Sheets, at: Offset): Int? {
        val across = at.x - sheetLeft(sheets, 0)
        val column = (across / (sheetWidth(sheets) + rim(sheets))).toInt()
        val by = at.y - sheetTop(sheets, 0)
        if (by < 0) return null
        val row = (by / (sheetHeight(sheets) + rim(sheets))).toInt()
        val index = row * spread(sheets) + (if (across < 0) 0 else column).coerceAtMost(spread(sheets) - 1)
        return index.takeIf { it in sheets.pages.indices }
    }

    /** Whether a point of the view is on a note, within a finger's reach. */
    fun onNote(sheets: Sheets, at: Offset): Boolean = grabbed(sheets, at) != null

    /** A finger's width on the glass, in pixels: a note this near is taken, whatever the zoom. */
    var fingerPx = 0f

    /** The same in staff spaces: how far from a note a touch still takes it. */
    val reach get() = max(Sheets.REACH, fingerPx / zoom)

    /** The middle of the note head under a finger's reach, in staff spaces of its sheet. */
    fun grabbed(sheets: Sheets, at: Offset): Offset? {
        val page = pageAt(sheets, at) ?: return null
        val point = onSheet(sheets, page, at)
        return sheets.headNear(page, point.x, point.y, reach)?.second
    }

    /** The moment of the first music in view, or null while the score stands at its very top. */
    fun momentShown(sheets: Sheets): Float? {
        if (scrollX <= 0f && scrollY <= 0f) return null
        return sheets.cursor.firstOrNull { row ->
            if (sheets.view == FOLLOW) {
                sheetLeft(sheets, row.page) + row.x * zoom >= 0
            } else {
                sheetTop(sheets, row.page) + row.bottom * zoom > 0
            }
        }?.seconds
    }

    /** Scroll so that the music of a moment comes first in view. */
    fun showFrom(sheets: Sheets, moment: Float) {
        val row = sheets.cursorAt(moment) ?: return
        if (sheets.view == FOLLOW) {
            scrollX = row.x * zoom - anchor(sheets, row.x)
        } else {
            scrollY += sheetTop(sheets, row.page) + (row.top - REVEAL) * zoom
        }
        clamp(sheets)
    }

    /** The address of words linked under a point of the view, or null. */
    fun linkAt(sheets: Sheets, at: Offset): String? {
        if (at.x < heldEdge(sheets)) return null
        val page = pageAt(sheets, at) ?: return null
        val point = onSheet(sheets, page, at)
        return sheets.linkAt(page, point.x, point.y)
    }

    /** A point of the view on a sheet, in its staff spaces. */
    fun onSheet(sheets: Sheets, page: Int, at: Offset) =
        Offset((at.x - sheetLeft(sheets, page)) / zoom, (at.y - sheetTop(sheets, page)) / zoom)

    /** The sheet in the middle of the view, from 0; of a spread, its left sheet. */
    fun currentPage(sheets: Sheets): Int {
        val last = sheets.pages.size - 1
        val middle = scrollY + height / 2f - rim(sheets)
        val row = (middle / (sheetHeight(sheets) + rim(sheets))).toInt()
        return (row * spread(sheets)).coerceIn(0, last)
    }

    /** Turn [by] sheets, or by a spread's two at a time. */
    fun turnPage(sheets: Sheets, by: Int) {
        val last = sheets.pages.size - 1
        val together = spread(sheets)
        val target = ((currentPage(sheets) / together + by) * together).coerceIn(0, last)
        scrollY = target / together * (sheetHeight(sheets) + rim(sheets))
        clamp(sheets)
    }

    /** Where follow holds the cursor, from the view's left edge: past the signs, a fifth in. */
    fun anchor(sheets: Sheets, atX: Float): Float =
        (sheets.signsAt(atX)?.right ?: 0f) * zoom + max(FOLLOW_LEAD * zoom, FOLLOW_SHARE * width)

    /** How far the signs held at the left reach, in pixels; 0 while nothing slides under them. */
    fun heldEdge(sheets: Sheets): Float {
        if (sheets.view != FOLLOW || scrollX <= 0f) return 0f
        val at = (scrollX + FOLLOW_SHARE * width + FOLLOW_LEAD * zoom) / zoom
        return (sheets.signsAt(at)?.right ?: 0f) * zoom
    }

    /** Scroll just enough that the cursor shows, with some room above it; follow holds it still. */
    fun reveal(sheets: Sheets, row: CursorRow) {
        if (sheets.view == FOLLOW) {
            scrollX = max(row.x * zoom - anchor(sheets, row.x), 0f)
            clamp(sheets)
            return
        }
        val top = sheetTop(sheets, row.page) + row.top * zoom
        val bottom = sheetTop(sheets, row.page) + row.bottom * zoom
        if (top < 0 || bottom > height) scrollY += top - REVEAL * zoom
        val x = sheetLeft(sheets, row.page) + row.x * zoom
        if (x < 0 || x > width) scrollX += x - width / 4f
        clamp(sheets)
    }

    /** Scroll a point of a sheet (in its staff spaces) into the middle of the view, if it is out of sight. */
    fun revealPoint(sheets: Sheets, page: Int, x: Float, y: Float) {
        val across = sheetLeft(sheets, page) + x * zoom
        val down = sheetTop(sheets, page) + y * zoom
        val margin = 4 * zoom
        if (across !in margin..(width - margin)) scrollX += across - width / 2f
        if (sheets.view != FOLLOW && down !in margin..(height - margin)) scrollY += down - height / 2f
        clamp(sheets)
    }

    companion object {
        const val MIN_ZOOM = 2f
        const val MAX_ZOOM = 40f

        /** The room left over a line of music scrolled to, for what stands over its staff, in staff spaces. */
        const val REVEAL = 5f

        /** The smallest follow makes a line to fit it in a low view, of its size in a high one. */
        const val LEAST_FOLLOW = 0.6f

        /** The least room between the held signs and the cursor in follow, in staff spaces. */
        const val FOLLOW_LEAD = 5f

        /** Where follow holds the cursor: this share of the view's width past the signs. */
        const val FOLLOW_SHARE = 0.2f
    }
}

/**
 * What a page puts on the score instead of Write's selection and cursor: notes in colours of
 * their own, where the cursor stands (in seconds at the written tempo, or none), and whether the
 * view follows it.
 */
class ScoreOverlay(
    val colours: () -> Map<Int, Color>,
    val cursor: () -> Float?,
    val following: () -> Boolean,
    val moved: () -> Map<Int, Moved> = { emptyMap() },
    val over: DrawScope.(ScoreViewState, Sheets) -> Unit = { _, _ -> },
)

/**
 * A note drawn larger or pushed aside: how much larger, how far sideways in staff spaces, and
 * whether only its head is (a pulse), or the whole note (a shake).
 */
class Moved(val scale: Float, val push: Float = 0f, val headOnly: Boolean = true)

/** The colours a score is painted with: the paper, the ink, the desk around the sheets. */
private data class Inks(
    val paper: Int,
    val ink: Int,
    val desk: Int,
    val shadow: Int,
    val cursor: Int,
    val chosen: Int,
    /** The reading aids' colour of each key, as Options chose them. */
    val aids: Map<String, Int> = emptyMap(),
)

/** How thick a tie or a slur is at its ends, in staff spaces: primitives.py's CURVE_ENDS. */
private const val CURVE_ENDS = 0.1f

/** Draws engraved primitives on an Android canvas, with the Bravura font and a serif for words. */
internal class Painter(music: Typeface) {
    val glyph = Paint(Paint.ANTI_ALIAS_FLAG).apply { typeface = music }
    val stroke = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        style = Paint.Style.STROKE
        strokeCap = Paint.Cap.BUTT
    }
    val fill = Paint(Paint.ANTI_ALIAS_FLAG).apply { style = Paint.Style.FILL }
    private val serif = Typeface.SERIF
    private val bold = Typeface.create(Typeface.SERIF, Typeface.BOLD)
    private val italic = Typeface.create(Typeface.SERIF, Typeface.ITALIC)
    private val boldItalic = Typeface.create(Typeface.SERIF, Typeface.BOLD_ITALIC)
    val words = Paint(Paint.ANTI_ALIAS_FLAG).apply { typeface = serif }
    private val path = Path()
    private val pictures = PictureCache()

    fun ink(colour: Int) {
        glyph.color = colour
        stroke.color = colour
        fill.color = colour
        words.color = colour
    }

    fun draw(canvas: android.graphics.Canvas, item: Primitive, left: Float, top: Float, z: Float) {
        when (item) {
            is GlyphItem -> {
                glyph.textSize = z * EM * item.scale
                canvas.drawText(item.text, left + item.x * z, top + item.y * z, glyph)
            }
            is LineItem -> {
                stroke.strokeWidth = max(item.width * z, 0.75f)
                canvas.drawLine(
                    left + item.x1 * z, top + item.y1 * z, left + item.x2 * z, top + item.y2 * z,
                    stroke,
                )
            }
            is PolygonItem -> polygon(canvas, item.points, left, top, z)
            is BeamItem -> polygon(canvas, item.points, left, top, z)
            is CurveItem -> curve(canvas, item, left, top, z)
            is TextItem -> text(canvas, item, left, top, z)
            is PictureItem -> picture(canvas, item, left, top, z)
        }
    }

    private fun polygon(canvas: android.graphics.Canvas, p: FloatArray, left: Float, top: Float, z: Float) {
        path.reset()
        path.moveTo(left + p[0] * z, top + p[1] * z)
        var i = 2
        while (i + 1 < p.size) {
            path.lineTo(left + p[i] * z, top + p[i + 1] * z)
            i += 2
        }
        path.close()
        canvas.drawPath(path, fill)
    }

    /** A tie or a slur: out along one edge and back along the other, filled. */
    private fun curve(canvas: android.graphics.Canvas, c: CurveItem, left: Float, top: Float, z: Float) {
        val p = c.points
        val end = CURVE_ENDS / 2f
        val swell = maxOf(c.thickness - CURVE_ENDS, 0f) / 0.75f / 2f + end
        fun x(i: Int) = left + p[i * 2] * z
        fun y(i: Int, lift: Float = 0f) = top + (p[i * 2 + 1] + lift) * z
        path.reset()
        path.moveTo(x(0), y(0, end))
        path.cubicTo(x(1), y(1, swell), x(2), y(2, swell), x(3), y(3, end))
        path.lineTo(x(3), y(3, -end))
        path.cubicTo(x(2), y(2, -swell), x(1), y(1, -swell), x(0), y(0, -end))
        path.close()
        canvas.drawPath(path, fill)
    }

    private fun text(canvas: android.graphics.Canvas, t: TextItem, left: Float, top: Float, z: Float) {
        words.typeface = when (t.style) {
            'b' -> bold
            'i' -> italic
            'x' -> boldItalic
            else -> serif
        }
        words.textSize = max(t.size * z, 6f)
        words.isUnderlineText = t.url.isNotEmpty() // a link reads as one, as on the desktop
        val ink = words.color
        words.color = scoreColour(t.colour) ?: ink // the score's \with-color; black stays the ink
        try {
            spreadOrSet(canvas, t, left, top, z)
        } finally {
            words.color = ink
        }
    }

    private fun spreadOrSet(canvas: android.graphics.Canvas, t: TextItem, left: Float, top: Float, z: Float) {
        val baseline = top + t.y * z
        val spread = t.text.trim().split(' ').filter { it.isNotEmpty() }
        if (t.justify > 0 && spread.size > 1) {
            val plains = spread.map { it.replace(UNDERLINE.toString(), "") }
            val widths = plains.map { words.measureText(it) }
            val gap = max((t.justify * z - widths.sum()) / (spread.size - 1), words.measureText(" "))
            var x = left + t.x * z
            spread.forEachIndexed { i, word ->
                canvas.drawText(plains[i], x, baseline, words)
                underline(canvas, word, plains[i], x, baseline)
                x += widths[i] + gap
            }
            return
        }
        val plain = t.text.replace(UNDERLINE.toString(), "")
        val width = words.measureText(plain)
        val x = left + t.x * z - when (t.anchor) {
            'c' -> width / 2
            'r' -> width
            else -> 0f
        }
        canvas.save()
        if (t.angle != 0f) { // turned about the middle of its letters; the screen's y goes down
            canvas.rotate(-t.angle, x + width / 2, baseline - words.textSize * 0.35f)
        }
        canvas.drawText(plain, x, baseline, words)
        underline(canvas, t.text, plain, x, baseline)
        canvas.restore()
    }

    /**
     * A rule under the letters \underline marked with a combining low line, drawn: the mark
     * itself, after a raised letter, stands apart from it as a glyph of its own.
     */
    private fun underline(canvas: android.graphics.Canvas, marked: String, plain: String, x: Float, baseline: Float) {
        if (UNDERLINE !in marked) return
        val under = BooleanArray(plain.length)
        var at = -1
        for (char in marked) {
            if (char == UNDERLINE) {
                if (at >= 0) under[at] = true
            } else {
                at++
            }
        }
        val rule = android.graphics.Paint(words).apply { strokeWidth = max(words.textSize / 18f, 1f) }
        var start = 0
        while (start < plain.length) {
            if (!under[start]) { start++; continue }
            var end = start
            while (end < plain.length && under[end]) end++
            val run = plain.substring(start, end)
            val lift = if (run.all { isRaised(it) }) words.textSize * 0.24f else 0f
            val y = baseline + words.textSize * 0.1f - lift
            val from = x + words.measureText(plain, 0, start)
            canvas.drawLine(from, y, from + words.measureText(run), y, rule)
            start = end
        }
    }

    private fun isRaised(letter: Char): Boolean = letter in RAISED

    /** A colour the score asks for words in, or null for none, black or a name Android lacks. */
    private fun scoreColour(written: String): Int? {
        if (written.isEmpty()) return null
        val colour = try {
            android.graphics.Color.parseColor(written)
        } catch (_: IllegalArgumentException) {
            return null
        }
        return if (colour == android.graphics.Color.BLACK) null else colour
    }

    private fun picture(canvas: android.graphics.Canvas, p: PictureItem, left: Float, top: Float, z: Float) {
        val bitmap = pictures.get(p.path) { BitmapFactory.decodeFile(p.path) } ?: return
        val height = p.height * z
        val width = height * bitmap.width / bitmap.height
        val x = left + p.x * z - when (p.anchor) {
            'r' -> width
            'l' -> 0f
            else -> width / 2
        }
        val y = top + p.y * z
        canvas.drawBitmap(bitmap, null, RectF(x, y, x + width, y + height), fill)
    }
}

/**
 * Pictures decoded once and kept while they fit in [bytes], the least recently drawn let go
 * first, so that opening score after score does not pile up the pictures of each. A picture
 * that cannot be read is remembered too, so that it is not read again at every frame.
 */
internal class PictureCache(bytes: Int = 32 * 1024 * 1024) {
    private val kept = object : android.util.LruCache<String, Bitmap>(bytes) {
        override fun sizeOf(key: String, value: Bitmap) = value.byteCount
    }
    private val unreadable = android.util.LruCache<String, Boolean>(64)

    fun get(key: String, decode: () -> Bitmap?): Bitmap? {
        kept.get(key)?.let { return it }
        if (unreadable.get(key) != null) return null
        val decoded = decode()
        if (decoded == null) unreadable.put(key, true) else kept.put(key, decoded)
        return decoded
    }
}

/** The colour the desk around sheets takes: the paper made darker, as Qt's darker(112). */
private fun darker(colour: Color): Color =
    Color(colour.red / 1.12f, colour.green / 1.12f, colour.blue / 1.12f, colour.alpha)

/**
 * The score, as Euterpes' own engraver lays it out, on A4 sheets: pinch to zoom, drag to scroll,
 * and a cursor that follows playback.
 */
@Composable
fun ScoreView(
    state: AppState,
    modifier: Modifier = Modifier,
    overlay: ScoreOverlay? = null,
    shown: Sheets? = state.sheets,
    view: ScoreViewState = state.view,
    // The writing tools of music shown apart from the piece: dictation's answer. Without them,
    // reading's taps are as they always were.
    tools: StaffTools? = null,
) {
    val context = LocalContext.current
    val palette = colours
    // While a piece is read, nothing: not the last one's music under the new one's title.
    val sheets = shown.takeIf { overlay != null || state.opening == null }
    val editing = state.editing && overlay == null
    val inHand = if (editing) state.staffTools else tools
    val painter = remember {
        Painter(ResourcesCompat.getFont(context, R.font.bravura) ?: Typeface.DEFAULT)
    }
    val annotationPainter = remember { AnnotationPainter() }
    val dressPainter = remember { PageDressPainter() }
    val graphics = LocalGraphicsContext.current
    val drawn = remember(graphics) { DrawnSheets(graphics) }
    DisposableEffect(drawn) { onDispose(drawn::clear) }
    var annotationPreview by remember { mutableStateOf<AnnotationMark?>(null) }
    val density = LocalDensity.current
    var box by remember { mutableStateOf<Pair<Offset, Offset>?>(null) }
    // Read through this, the time going by does not compose all of the score's view again.
    val started by remember(state) { derivedStateOf { state.seconds > 0f } }
    view.gap = with(density) { (if (LocalCompact.current) 6f else 18f) * this.density }
    // The lines of a scroll are as wide as the view at this zoom: another zoom, another width.
    LaunchedEffect(sheets?.view, view.width, view.zoom, state.sheets) {
        if (shown === state.sheets && sheets?.view == SCROLL && view.width > 0) {
            delay(REFLOW_PAUSE)
            state.reflow(view.width / view.zoom - 2 * RIM)
        }
    }
    // The score has its own theme, light by default whatever the program's, as on the desktop.
    val options = state.options
    val dress = sheets?.let(options::pageDress)
    view.together = if (options.twoPages) 2 else 1
    val score = if (options.scoreTheme == "match") colours else paletteOf(options.scoreTheme, false)
    val inks = Inks(
        score.paper.toArgb(), score.ink.toArgb(), darker(score.paper).toArgb(),
        score.textMuted.copy(alpha = 70 / 255f).toArgb(), score.cursor.copy(alpha = 210 / 255f).toArgb(),
        if (options.highlight != 0) options.highlight else score.accent.toArgb(),
        NoteColourDefaults.associate { (key, _) -> key to options.noteColour(key) },
    )
    LaunchedEffect(sheets, state.armed, state.chosen) {
        if (editing) state.loadBarMarks()
    }
    // The bars repeated, shaded on the score itself, not on practice's or another's.
    val loop = state.loop.takeIf { overlay == null && sheets === state.sheets }
    val loopSpans = remember(sheets, loop) { if (sheets == null || loop == null) emptyList() else sheets.spans(loop.start, loop.end) }
    LaunchedEffect(sheets, view.width, view.height, view.fitting, view.together) {
        if (sheets != null && view.fitting) view.fit(sheets)
        if (sheets != null) view.clamp(sheets)
    }
    val vertical = rememberScrollableState { delta ->
        val shown = sheets ?: return@rememberScrollableState 0f
        val before = view.scrollY
        view.scrollY = (view.scrollY - delta).coerceIn(0f, max(view.contentHeight(shown) - view.height, 0f))
        before - view.scrollY
    }
    val horizontal = rememberScrollableState { delta ->
        val shown = sheets ?: return@rememberScrollableState 0f
        val before = view.scrollX
        view.scrollX = (view.scrollX - delta).coerceIn(0f, max(view.contentWidth(shown) - view.width, 0f))
        before - view.scrollX
    }
    Box(
        modifier
            .clipToBounds()
            .onSizeChanged {
                view.fingerPx = 28 * density.density
                view.width = it.width
                view.height = it.height
                sheets?.let(view::clamp)
            }
            // The mode is a key: the same kind of handler under the same key would keep running.
            .then(
                if (editing && state.annotationMode != null) {
                    Modifier.pointerInput(sheets, state.annotationMode) {
                        annotationGestures(state, view, sheets, annotationPainter) { annotationPreview = it }
                    }
                } else if (editing) {
                    // Editing: a tap goes to the tools; a press held and let go adds to the
                    // selection, held and dragged draws a box; two fingers zoom, one scrolls.
                    Modifier
                        .pointerInput(sheets, editing) { pinch(view, sheets) }
                        .pointerInput(sheets, editing) {
                            detectTapGestures(onLongPress = {}) { at ->
                                val shown = sheets ?: return@detectTapGestures
                                if (at.x < view.heldEdge(shown)) return@detectTapGestures // the held signs
                                view.linkAt(shown, at)?.let { return@detectTapGestures openLink(context, it) }
                                val page = view.pageAt(shown, at) ?: return@detectTapGestures
                                val on = view.onSheet(shown, page, at)
                                state.staffTools.tap(page, on.x, on.y, hold = false, view.reach)
                            }
                        }
                        .scrollable(vertical, Orientation.Vertical)
                        .scrollable(horizontal, Orientation.Horizontal)
                        // With the Move tool, a drag that begins on a note moves it, not the page.
                        .pointerInput(sheets, editing) { moveNotes(state, view, sheets) }
                        // With a Bar tool, a drag sideways on the music moves the bar.
                        .pointerInput(sheets, editing) { moveBars(state, view, sheets) }
                        // Last, so that once a press is held the drag is this one's, not a scroll.
                        .pointerInput(sheets, editing) {
                            pressHeld(
                                view, sheets, state.staffTools,
                                free = { at -> state.armed != MOVE || sheets == null || !view.onNote(sheets, at) },
                                boxed = { box = it },
                                choose = { page, first, last -> state.staffBox(page, first.x, first.y, last.x, last.y) },
                            )
                        }
                } else if (tools != null) {
                    // Music with its own tools: it moves freely under the fingers, and a tap
                    // goes to them at once; no double tap holds a quick second tap back.
                    Modifier
                        .pointerInput(sheets, editing) { roam(view, sheets) }
                        .pointerInput(sheets, tools) {
                            detectTapGestures(onLongPress = {}) { at ->
                                val shown = sheets ?: return@detectTapGestures
                                if (at.x < view.heldEdge(shown)) return@detectTapGestures
                                val page = view.pageAt(shown, at) ?: return@detectTapGestures
                                val on = view.onSheet(shown, page, at)
                                tools.tap(page, on.x, on.y, hold = false, view.reach)
                            }
                        }
                        .pointerInput(sheets, tools) { pressHeld(view, sheets, tools) }
                } else {
                    // Reading: the music moves freely under the fingers and nothing is chosen.
                    Modifier
                        .pointerInput(sheets, editing) { roam(view, sheets) }
                        .pointerInput(sheets, editing) {
                            detectTapGestures(
                                onDoubleTap = { at -> sheets?.let { view.zoomAt(it, at.x, at.y) } },
                                onTap = onTap@{ at ->
                                    val shown = sheets ?: return@onTap
                                    view.linkAt(shown, at)?.let { return@onTap openLink(context, it) }
                                    // Elsewhere on the music, Play starts from the note there.
                                    if (overlay != null || shown !== state.sheets) return@onTap
                                    if (at.x < view.heldEdge(shown)) return@onTap
                                    val page = view.pageAt(shown, at) ?: return@onTap
                                    val on = view.onSheet(shown, page, at)
                                    state.startFrom(page, on.x, on.y)
                                },
                            )
                        }
                },
            ),
    ) {
        Canvas(Modifier.fillMaxSize()) {
            drawRect(Color(inks.desk))
            if (sheets != null) drawPaper(painter, view, sheets, inks)
        }
        MetronomeGhost(state, score, Modifier.fillMaxSize())
        // A layer of its own: a step of the metronome behind it does not draw the notes again.
        Canvas(Modifier.fillMaxSize().graphicsLayer()) {
            if (sheets != null) {
                val marked = overlay?.colours?.invoke()?.mapValues { it.value.toArgb() }
                    ?: state.chosen.associateWith { inks.chosen }
                val paint = SheetPaint(painter, dressPainter, dress!!, sheets, inks, view.zoom, marked)
                drawSheets(drawn, paint, view, sheets, overlay?.moved?.invoke().orEmpty())
                drawIntoCanvas { canvas ->
                    val native = canvas.nativeCanvas
                    for (mark in sheets.annotations) {
                        val preview = annotationPreview
                        val shownMark = if (preview?.number == mark.number) preview else mark
                        if (shownMark.page !in sheets.pages.indices) continue
                        val selected = state.selectedAnnotation == mark.number && editing
                        val left = view.sheetLeft(sheets, shownMark.page)
                        val top = view.sheetTop(sheets, shownMark.page)
                        native.save()
                        native.clipRect(left, top, left + view.sheetWidth(sheets), top + view.sheetHeight(sheets))
                        annotationPainter.draw(
                            native, shownMark, left, top, view.zoom,
                            if (selected) inks.chosen else inks.ink, selected,
                        )
                        native.restore()
                    }
                    annotationPreview?.takeIf { it.number < 0 }?.let { preview ->
                        if (preview.page in sheets.pages.indices) {
                            annotationPainter.draw(
                                native, preview, view.sheetLeft(sheets, preview.page), view.sheetTop(sheets, preview.page),
                                view.zoom, inks.ink,
                            )
                        }
                    }
                }
                overlay?.over?.invoke(this, view, sheets)
                if (loopSpans.isNotEmpty()) {
                    val shade = Color(inks.chosen).copy(alpha = 0.12f)
                    val z = view.zoom
                    for (span in loopSpans) {
                        val left = view.sheetLeft(sheets, span.page)
                        val top = view.sheetTop(sheets, span.page)
                        drawRect(
                            shade,
                            Offset(left + span.left * z, top + span.top * z),
                            Size((span.right - span.left) * z, (span.bottom - span.top) * z),
                        )
                    }
                }
                drawHeld(painter, view, sheets, inks)
                if (editing) drawBarMarks(state.barMarks, view, sheets, Color(inks.chosen), Color(inks.paper))
                inHand?.ghost?.let { drawGhost(it, view, sheets, Color(inks.chosen), palette) }
                box?.let { (from, to) ->
                    val corner = Offset(min(from.x, to.x), min(from.y, to.y))
                    val area = Size(abs(to.x - from.x), abs(to.y - from.y))
                    drawRect(Color(inks.chosen).copy(alpha = 0.15f), corner, area)
                    drawRect(Color(inks.chosen), corner, area, style = Stroke(1.dp.toPx()))
                }
            }
        }
        if (sheets != null && (overlay != null || state.playing || started)) {
            // A layer of its own: a step of the cursor does not draw the whole score again.
            Canvas(Modifier.fillMaxSize().graphicsLayer()) {
                val shown = sheets
                val seconds = if (overlay == null) state.writtenSeconds else overlay.cursor() ?: return@Canvas
                val row = shown.cursorAt(seconds) ?: return@Canvas
                if (overlay?.following?.invoke() ?: state.playing) view.reveal(shown, row)
                drawCursor(state.practice.look, view, shown, row, shown.riseAt(seconds), Color(inks.cursor))
            }
        }
        if (editing && sheets != null) WordBox(state, view, sheets)
        if ((state.engraving || state.opening != null) && overlay == null) {
            Waiting(Modifier.align(Alignment.Center))
        } else if (sheets == null && state.ready) {
            Text(stringResource(R.string.engraving), Modifier.align(Alignment.Center), color = palette.textMuted)
        }
    }
}

/** The circle that turns while the score is drawn, and what is done once that takes a while. */
@Composable
private fun Waiting(modifier: Modifier) {
    val palette = colours
    var long by remember { mutableStateOf(false) }
    LaunchedEffect(Unit) {
        delay(LONG_WAIT)
        long = true
    }
    val ground = if (long) Modifier.background(palette.surface, RoundedCornerShape(12.dp)) else Modifier
    Column(modifier.then(ground).padding(16.dp), horizontalAlignment = Alignment.CenterHorizontally) {
        CircularProgressIndicator(color = palette.accent)
        if (long) Text(stringResource(R.string.engraving), Modifier.padding(top = 12.dp), color = palette.text)
    }
}

/** How long a score may take to be drawn before the wait is put into words, in milliseconds. */
private const val LONG_WAIT = 1000L

/** How far a note being aimed goes up or down as the finger does: half, for one step at a time. */
private const val AIMED = 0.5f

/**
 * A press held on the music, once it is let go: with a note value in hand it writes the note,
 * which shows under the finger until then and is aimed by moving; without one it adds the note
 * there to those chosen, or, dragged where there is a [choose], takes what is in the box drawn.
 * A press where [free] says no is another gesture's.
 */
private suspend fun androidx.compose.ui.input.pointer.PointerInputScope.pressHeld(
    view: ScoreViewState,
    sheets: Sheets?,
    tools: StaffTools,
    free: (Offset) -> Boolean = { true },
    boxed: (Pair<Offset, Offset>?) -> Unit = {},
    choose: ((page: Int, first: Offset, last: Offset) -> Unit)? = null,
) {
    if (sheets == null) return
    var from: Offset? = null
    var at = Offset.Zero
    var page = 0
    var aims = false
    fun over() {
        from = null
        boxed(null)
        tools.ghost.letGo()
    }
    fun aim() = view.onSheet(sheets, page, at).let { tools.aim(page, it.x, it.y) }
    detectDragGesturesAfterLongPress(
        onDragStart = { down ->
            val on = view.pageAt(sheets, down)
            from = down.takeIf { on != null && it.x >= view.heldEdge(sheets) && free(it) }
            at = down
            page = on ?: 0
            aims = tools.writes
            if (from != null && aims) aim()
        },
        onDrag = { change, by ->
            change.consume()
            val start = from ?: return@detectDragGesturesAfterLongPress
            at = if (aims) at + Offset(by.x, by.y * AIMED) else change.position
            if (aims) aim() else if (choose != null) boxed(start to at)
        },
        onDragCancel = ::over,
        onDragEnd = {
            val start = from
            over()
            if (start == null) return@detectDragGesturesAfterLongPress
            val first = view.onSheet(sheets, page, start)
            val last = view.onSheet(sheets, page, at)
            when {
                aims -> tools.tap(page, last.x, last.y, hold = false, view.reach)
                choose == null || (at - start).getDistance() < viewConfiguration.touchSlop ->
                    tools.tap(page, first.x, first.y, hold = true, view.reach)
                else -> choose(page, first, last)
            }
        },
    )
}

/** How far over the note under a finger its name stands, to be seen past the finger. */
private val NAME_ABOVE = 64.dp

/** The note held under a finger, and its name above the finger. */
private fun DrawScope.drawGhost(ghost: GhostNote, view: ScoreViewState, sheets: Sheets, colour: Color, palette: Palette) {
    val (page, at) = ghost.place ?: return
    if (page !in sheets.pages.indices) return
    val z = view.zoom
    val centre = Offset(view.sheetLeft(sheets, page) + at.x * z, view.sheetTop(sheets, page) + at.y * z)
    drawOval(colour.copy(alpha = 0.6f), Offset(centre.x - 0.65f * z, centre.y - 0.5f * z), Size(1.3f * z, z))
    if (ghost.name.isEmpty()) return
    val paint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        textAlign = Paint.Align.CENTER
        textSize = 20.dp.toPx()
        color = palette.text.toArgb()
    }
    val room = Size(paint.measureText(ghost.name) + 24.dp.toPx(), 36.dp.toPx())
    // Above the finger, or under it at the top of the view, and never past the sides.
    val above = centre.y - NAME_ABOVE.toPx() - room.height
    val top = if (above >= 0f) above else centre.y + NAME_ABOVE.toPx()
    val left = (centre.x - room.width / 2).coerceIn(0f, max(size.width - room.width, 0f))
    val round = CornerRadius(8.dp.toPx())
    drawRoundRect(palette.surface, Offset(left, top), room, round)
    drawRoundRect(colour, Offset(left, top), room, round, style = Stroke(1.5.dp.toPx()))
    val baseline = top + room.height / 2 - (paint.ascent() + paint.descent()) / 2
    drawIntoCanvas { it.nativeCanvas.drawText(ghost.name, left + room.width / 2, baseline, paint) }
}

private suspend fun androidx.compose.ui.input.pointer.PointerInputScope.annotationGestures(
    state: AppState,
    view: ScoreViewState,
    sheets: Sheets?,
    painter: AnnotationPainter,
    preview: (AnnotationMark?) -> Unit,
) {
    if (sheets == null) return
    try {
        awaitEachGesture {
            val down = awaitFirstDown(requireUnconsumed = false)
            val page = view.pageAt(sheets, down.position) ?: return@awaitEachGesture
            val start = view.onSheet(sheets, page, down.position)
            if (start.x !in 0f..sheets.width || start.y !in 0f..sheets.height) return@awaitEachGesture
            val mode = state.annotationMode
            val hit = if (mode == "select") {
                sheets.annotations.lastOrNull {
                    it.page == page && painter.contains(it, start, max(view.fingerPx / 2 / view.zoom, 0.8f))
                }
            } else null
            if (mode == "select") state.chooseAnnotation(hit?.number)
            down.consume()
            val points = mutableListOf(start)
            var last = start
            var lastPage = page
            var lastPosition = down.position
            if (mode == "ink") {
                preview(AnnotationMark(-1, "ink", page, points.toList(), "", "", state.penColour, state.penWidth, state.penOpacity))
            }
            while (true) {
                val event = awaitPointerEvent()
                val change = event.changes.firstOrNull { it.id == down.id } ?: break
                val nextPage = view.pageAt(sheets, change.position)
                if (nextPage != null) {
                    lastPage = nextPage
                    last = view.onSheet(sheets, lastPage, change.position)
                    lastPosition = change.position
                    if (mode == "ink" && lastPage == page) {
                        if (last != points.last()) points += last
                        preview(AnnotationMark(-1, "ink", page, points.toList(), "", "", state.penColour, state.penWidth, state.penOpacity))
                    } else if (hit != null) {
                        preview(hit.moved(lastPage, last - start))
                    }
                }
                change.consume()
                if (!change.pressed) break
            }
            preview(null)
            when (mode) {
                "ink" -> state.createAnnotation("ink", page, points)
                "text", "latex" -> if ((lastPosition - down.position).getDistance() < viewConfiguration.touchSlop) {
                    state.askAnnotationText(page, start)
                }
                "select" -> if (hit != null && (lastPosition - down.position).getDistance() >= viewConfiguration.touchSlop) {
                    state.moveAnnotation(hit.number, page, lastPage, last - start)
                }
            }
        }
    } finally {
        preview(null)
    }
}

/**
 * Out of editing: one finger moves the music any way and flings it on; two zoom about their
 * middle and move it too.
 */
private suspend fun androidx.compose.ui.input.pointer.PointerInputScope.roam(
    view: ScoreViewState,
    sheets: Sheets?,
) {
    if (sheets == null) return
    coroutineScope {
        var flinging: Job? = null
        awaitEachGesture {
            awaitFirstDown(requireUnconsumed = false)
            flinging?.cancel() // a touch stops a fling
            val tracker = VelocityTracker()
            var single = true
            while (true) {
                val event = awaitPointerEvent()
                val pressed = event.changes.filter { it.pressed }
                if (pressed.isEmpty()) break
                if (pressed.all { it.isConsumed }) { // a note being aimed: the page stays
                    single = false
                    continue
                }
                if (pressed.size > 1) single = false
                val zoom = event.calculateZoom()
                val centre = event.calculateCentroid(useCurrent = true)
                if (zoom != 1f && centre.isSpecified) view.zoomBy(sheets, zoom, centre.x, centre.y)
                val pan = event.calculatePan()
                view.panBy(sheets, pan.x, pan.y)
                pressed.firstOrNull()?.let { tracker.addPosition(it.uptimeMillis, it.position) }
                event.changes.forEach { if (it.positionChanged()) it.consume() }
            }
            if (!single) return@awaitEachGesture
            val velocity = tracker.calculateVelocity()
            flinging = launch {
                var last = Offset.Zero
                Animatable(Offset.Zero, Offset.VectorConverter).animateDecay(
                    Offset(velocity.x, velocity.y),
                    exponentialDecay(),
                ) {
                    view.panBy(sheets, value.x - last.x, value.y - last.y)
                    last = value
                }
            }
        }
    }
}

/** The Move tool's command, as the core arms it, and the Bar tools'. */
const val MOVE = "move"
const val LYRICS = "lyrics"
const val CHORD = "chord"
val BAR_TOOLS = setOf("bar one", "bar all")

/** The radius of a ⊕, in staff spaces, as the desktop draws it. */
private const val SIGN = 0.8f

/** The chosen bars tinted, and the ⊕ signs on the bar lines while a Bar tool is armed. */
private fun DrawScope.drawBarMarks(
    marks: BarMarks,
    view: ScoreViewState,
    sheets: Sheets,
    accent: Color,
    paper: Color,
) {
    val z = view.zoom
    for ((page, band) in marks.tint) {
        if (page !in sheets.pages.indices) continue
        val left = view.sheetLeft(sheets, page)
        val top = view.sheetTop(sheets, page)
        drawRect(
            accent.copy(alpha = 0.16f),
            Offset(left + band.left * z, top + band.top * z),
            Size(band.width * z, band.height * z),
        )
    }
    val line = max(z * 0.18f, 1f)
    for ((page, at) in marks.handles) {
        if (page !in sheets.pages.indices) continue
        val middle = Offset(view.sheetLeft(sheets, page) + at.x * z, view.sheetTop(sheets, page) + at.y * z)
        val arm = SIGN * z * 0.55f
        drawCircle(paper, SIGN * z, middle)
        drawCircle(accent, SIGN * z, middle, style = Stroke(line))
        drawLine(accent, middle - Offset(arm, 0f), middle + Offset(arm, 0f), line)
        drawLine(accent, middle - Offset(0f, arm), middle + Offset(0f, arm), line)
    }
}

/**
 * With a Bar tool armed, a finger dragged sideways along the music takes the bar it began on to
 * the bar it is let go on; a drag up or down, and a tap, behave as without the tool.
 */
private suspend fun androidx.compose.ui.input.pointer.PointerInputScope.moveBars(
    state: AppState,
    view: ScoreViewState,
    sheets: Sheets?,
) {
    if (sheets == null) return
    awaitEachGesture {
        val down = awaitFirstDown(requireUnconsumed = false)
        if (state.armed !in BAR_TOOLS) return@awaitEachGesture
        val page = view.pageAt(sheets, down.position) ?: return@awaitEachGesture
        var taken = false
        while (true) {
            val event = awaitPointerEvent()
            if (event.changes.count { it.pressed } > 1) return@awaitEachGesture
            val change = event.changes.firstOrNull { it.id == down.id } ?: return@awaitEachGesture
            val by = change.position - down.position
            if (!taken && by.getDistance() > viewConfiguration.touchSlop) {
                if (abs(by.x) < abs(by.y)) return@awaitEachGesture // a scroll, not a bar
                taken = true
            }
            if (taken) change.consume()
            if (!change.pressed) {
                if (taken) {
                    val from = view.onSheet(sheets, page, down.position)
                    val to = view.onSheet(sheets, page, change.position)
                    state.staffBarDropped(page, from.x, from.y, to.x, to.y)
                }
                return@awaitEachGesture
            }
        }
    }
}

/**
 * With the Move tool armed, a finger put on a note and dragged takes the note along; anywhere
 * else, and for a tap, the page behaves as it does without it. A second finger calls it off.
 */
private suspend fun androidx.compose.ui.input.pointer.PointerInputScope.moveNotes(
    state: AppState,
    view: ScoreViewState,
    sheets: Sheets?,
) {
    if (sheets == null) return
    awaitEachGesture {
        val down = awaitFirstDown(requireUnconsumed = false)
        if (state.armed != MOVE || !view.onNote(sheets, down.position)) return@awaitEachGesture
        val page = view.pageAt(sheets, down.position) ?: return@awaitEachGesture
        val touched = view.onSheet(sheets, page, down.position)
        // Taken by the head's middle, so that a grab from a finger's width away still moves it.
        val from = view.grabbed(sheets, down.position) ?: touched
        val shift = from - touched
        var moved = false
        while (true) {
            val event = awaitPointerEvent()
            if (event.changes.count { it.pressed } > 1) {
                state.staffTools.ghost.letGo()
                return@awaitEachGesture
            }
            val change = event.changes.firstOrNull { it.id == down.id } ?: break
            moved = moved || (change.position - down.position).getDistance() > viewConfiguration.touchSlop
            val to = view.onSheet(sheets, page, change.position) + shift
            if (!change.pressed) {
                if (moved) {
                    change.consume()
                    state.staffDropped(page, from.x, from.y, to.x, to.y)
                }
                return@awaitEachGesture
            }
            if (moved) {
                change.consume()
                state.staffDragged(page, from.x, from.y, to.x, to.y)
            }
        }
        state.staffTools.ghost.letGo()
    }
}

/** Two fingers zoom about their middle; one finger is left to the scrolling. */
private suspend fun androidx.compose.ui.input.pointer.PointerInputScope.pinch(
    view: ScoreViewState,
    sheets: Sheets?,
) {
    if (sheets == null) return
    awaitEachGesture {
        awaitFirstDown(requireUnconsumed = false, pass = PointerEventPass.Initial)
        while (true) {
            val event = awaitPointerEvent(PointerEventPass.Initial)
            val down = event.changes.count { it.pressed }
            if (down == 0) break
            if (down >= 2) {
                val zoom = event.calculateZoom()
                val centre = event.calculateCentroid(useCurrent = true)
                if (zoom != 1f) view.zoomBy(sheets, zoom, centre.x, centre.y)
                event.changes.forEach { it.consume() }
            }
        }
    }
}

/** The paper under the music: the sheets with their shadows, or the whole view. */
private fun DrawScope.drawPaper(painter: Painter, view: ScoreViewState, sheets: Sheets, inks: Inks) {
    val width = view.sheetWidth(sheets)
    val height = view.sheetHeight(sheets)
    drawIntoCanvas { canvas ->
        val native = canvas.nativeCanvas
        if (sheets.view != PAGES) { // the music is the page: no sheet, no desk
            painter.fill.color = inks.paper
            native.drawRect(0f, 0f, size.width, size.height, painter.fill)
            return@drawIntoCanvas
        }
        for (index in sheets.pages.indices) {
            val top = view.sheetTop(sheets, index)
            val left = view.sheetLeft(sheets, index)
            if (top > size.height || top + height < 0 || left > size.width || left + width < 0) continue
            painter.fill.color = inks.shadow
            native.drawRect(left + 3, top + 3, left + width + 3, top + height + 3, painter.fill)
            painter.fill.color = inks.paper
            native.drawRect(left, top, left + width, top + height, painter.fill)
        }
    }
}

/** The sheets in sight: what stands still kept as it was drawn, the notes [moved] over it. */
private fun DrawScope.drawSheets(
    drawn: DrawnSheets,
    paint: SheetPaint,
    view: ScoreViewState,
    sheets: Sheets,
    moved: Map<Int, Moved>,
) {
    val sheet = Size(view.sheetWidth(sheets), view.sheetHeight(sheets))
    val apart = moved.keys.toSet()
    val key = paint.key(apart)
    val shown = mutableListOf<Int>()
    for (index in sheets.pages.indices) {
        val corner = Offset(view.sheetLeft(sheets, index), view.sheetTop(sheets, index))
        val seen = Rect(corner, sheet).intersect(size.toRect()).translate(-corner)
        if (seen.isEmpty) continue
        shown += index
        drawn.show(this, index, key, view.zoom, corner, seen, sheet) { canvas, area -> paint.still(canvas, index, area, apart) }
        if (moved.isNotEmpty()) drawIntoCanvas { paint.moving(it.nativeCanvas, index, corner, seen, moved) }
    }
    drawn.keepNear(shown)
}

/** Paints the signs of an engraving at a [zoom], the notes [marked] in colours of their own. */
private class SheetPaint(
    private val painter: Painter,
    private val dressPainter: PageDressPainter,
    private val dress: PageDress,
    private val sheets: Sheets,
    private val inks: Inks,
    private val zoom: Float,
    private val marked: Map<Int, Int>,
) {
    /** All that a sheet looks like depends on, but the zoom: other than this, it is drawn anew. */
    fun key(apart: Set<Int>): Any = listOf(sheets, inks, dress, marked, apart)

    /** Paint an [area] of a sheet, in pixels from its corner, without the notes [apart]. */
    fun still(canvas: android.graphics.Canvas, index: Int, area: Rect, apart: Set<Int>) {
        painter.ink(inks.ink)
        canvas.clipRect(0f, 0f, area.width, area.height)
        for (item in within(index, area)) {
            if (eventOf(item) in apart) continue
            paint(canvas, item, -area.left, -area.top)
            if (item is BeamItem) {
                for (stretch in item.stretches) if (own(stretch) != null) paint(canvas, stretch, -area.left, -area.top)
            }
        }
        if (sheets.view == PAGES) {
            dressPainter.draw(canvas, sheets, dress, index, -area.left, -area.top, zoom, inks.ink)
        }
    }

    /** Paint the notes practice makes larger or pushes aside, on a sheet with its [corner] there. */
    fun moving(canvas: android.graphics.Canvas, index: Int, corner: Offset, seen: Rect, moved: Map<Int, Moved>) {
        painter.ink(inks.ink)
        for (item in within(index, seen)) {
            val change = moved[eventOf(item)] ?: continue
            val note = (item as? GlyphItem)?.takeIf { it.note >= 0 }
            val head = sheets.heads[eventOf(item)]
            if (head == null || (change.headOnly && note == null)) {
                paint(canvas, item, corner.x, corner.y)
                continue
            }
            // About the head itself; a pulsing chord's heads each about their own.
            val about = if (change.headOnly && note != null) note.y else head.y
            canvas.save()
            canvas.translate(change.push * zoom, 0f)
            canvas.scale(change.scale, change.scale, corner.x + head.x * zoom, corner.y + about * zoom)
            paint(canvas, item, corner.x, corner.y)
            canvas.restore()
        }
    }

    /** What is drawn in an area of a sheet: a strip or a line is long, and only a part is. */
    private fun within(index: Int, area: Rect) = if (sheets.view == PAGES) sheets.pages[index] else sheets.visible(
        index, area.left / zoom - SEEN, area.right / zoom + SEEN, area.top / zoom - SEEN, area.bottom / zoom + SEEN,
        sheets.view == FOLLOW,
    )

    /** The colour of a chosen or judged note, or the one the reading aids give; null for the ink. */
    private fun own(item: Primitive) =
        (if (marked.isEmpty()) null else marked[eventOf(item)]) ?: aidOf(sheets, inks, item)

    private fun paint(canvas: android.graphics.Canvas, item: Primitive, left: Float, top: Float) {
        val own = own(item)
        if (own != null) painter.ink(own)
        painter.draw(canvas, item, left, top, zoom)
        if (own != null) painter.ink(inks.ink)
    }
}

/** How far past the view's edge, in staff spaces, an item may begin and still be drawn. */
private const val SEEN = 6f

/**
 * Follow: the clefs, keys and time held still at the left over the bars that slide under them,
 * with a fade at their edge, as the desktop's.
 */
private fun DrawScope.drawHeld(painter: Painter, view: ScoreViewState, sheets: Sheets, inks: Inks) {
    val edge = view.heldEdge(sheets)
    if (edge <= 0f) return
    val z = view.zoom
    val at = (view.scrollX + ScoreViewState.FOLLOW_SHARE * view.width + ScoreViewState.FOLLOW_LEAD * z) / z
    val held = sheets.signsAt(at) ?: return
    val paper = Color(inks.paper)
    drawRect(paper, Offset.Zero, Size(edge, size.height))
    drawRect(
        androidx.compose.ui.graphics.Brush.horizontalGradient(
            listOf(paper, paper.copy(alpha = 0f)), startX = edge, endX = edge + 1.5f * z,
        ),
        Offset(edge, 0f),
        Size(1.5f * z, size.height),
    )
    painter.ink(inks.ink)
    val top = view.sheetTop(sheets, 0)
    drawIntoCanvas { canvas ->
        for (item in held.items) painter.draw(canvas.nativeCanvas, item, 0f, top, z)
    }
}

/** The colour the reading aids give a primitive: a note head its own, a stem its event's. */
private fun aidOf(sheets: Sheets, inks: Inks, item: Primitive): Int? {
    if (sheets.tints.isEmpty()) return null
    val event = eventOf(item)
    if (event < 0) return null
    val note = (item as? GlyphItem)?.note ?: -1
    return inks.aids[sheets.tints[Sheets.tintKey(event, note)]]
}

/** How high the bouncing cursor rises between two notes, in staff spaces. */
private const val BOUNCE = 2.2f

/** The cursor in the look Options chose; [rise] is how high a bouncing one is, 0 to 1. */
private fun DrawScope.drawCursor(
    look: PracticeLook,
    view: ScoreViewState,
    sheets: Sheets,
    row: CursorRow,
    rise: Float,
    colour: Color,
) {
    val z = view.zoom
    val x = view.sheetLeft(sheets, row.page) + row.x * z
    val top = view.sheetTop(sheets, row.page) + row.top * z
    val bottom = view.sheetTop(sheets, row.page) + row.bottom * z
    val size = look.cursorSize / 100f
    val style = look.cursorStyle
    val lift = if (style.startsWith("bounce")) rise * BOUNCE * z else 0f
    when (style) {
        "dot", "bounce" -> {
            val radius = (if (style == "dot") 0.45f else 0.5f) * z * size
            drawCircle(colour, radius, Offset(x, top + 0.6f * z - lift))
        }
        "emoji", "bounce_emoji" -> {
            val paint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
                textAlign = Paint.Align.CENTER
                textSize = max(2.2f * z * size, 12f)
                color = colour.toArgb()
            }
            drawContext.canvas.nativeCanvas.drawText(look.cursorEmoji, x, top - 0.4f * z * size - lift, paint)
        }
        else -> drawLine(colour, Offset(x, top), Offset(x, bottom), strokeWidth = 2.5f * density)
    }
}

/** The event a drawn item belongs to, or -1. */
private fun eventOf(item: Primitive): Int = when (item) {
    is GlyphItem -> item.event
    is LineItem -> item.event
    is PolygonItem -> item.event
    else -> -1
}
