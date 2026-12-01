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
import androidx.compose.foundation.gestures.calculatePan
import androidx.compose.foundation.gestures.detectDragGesturesAfterLongPress
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.unit.dp
import kotlin.math.abs
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.isSpecified
import androidx.compose.ui.input.pointer.positionChanged
import androidx.compose.ui.input.pointer.util.VelocityTracker
import kotlinx.coroutines.Job
import kotlinx.coroutines.coroutineScope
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
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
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
import androidx.compose.ui.graphics.nativeCanvas
import androidx.compose.ui.graphics.toArgb
import androidx.compose.ui.input.pointer.PointerEventPass
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.layout.onSizeChanged
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.res.stringResource
import androidx.core.content.res.ResourcesCompat
import kotlin.math.max
import kotlin.math.min

/** A SMuFL font's em is four staff spaces. */
private const val EM = 4f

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

    fun sheetWidth(sheets: Sheets) = sheets.width * zoom
    fun sheetHeight(sheets: Sheets) = sheets.height * zoom
    fun contentWidth(sheets: Sheets) = sheetWidth(sheets) + 2 * gap
    fun contentHeight(sheets: Sheets) = gap + sheets.pages.size * (sheetHeight(sheets) + gap)

    /** The left edge of every sheet, in pixels of the view. */
    fun sheetLeft(sheets: Sheets) = max((width - sheetWidth(sheets)) / 2, gap) - scrollX

    /** The top edge of a sheet, in pixels of the view. */
    fun sheetTop(sheets: Sheets, page: Int) = gap + page * (sheetHeight(sheets) + gap) - scrollY

    fun fit(sheets: Sheets) {
        if (width <= 0) return
        zoom = ((width - 2 * gap) / sheets.width).coerceIn(MIN_ZOOM, MAX_ZOOM)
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
        val left = max((width - sheets.width * old) / 2, gap)
        val newLeft = max((width - sheets.width * zoom) / 2, gap)
        scrollX = (scrollX + focusX - left) * scale - focusX + newLeft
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

    /** A double tap: twice as close about the point, or back to a sheet's width when close. */
    fun zoomAt(sheets: Sheets, x: Float, y: Float) {
        val fitted = ((width - 2 * gap) / sheets.width).coerceIn(MIN_ZOOM, MAX_ZOOM)
        if (zoom > fitted * 1.5f) {
            fitting = true
            fit(sheets)
        } else {
            zoomBy(sheets, 2f, x, y)
        }
    }

    /** The sheet under a height of the view, or null off every sheet. */
    fun pageAt(sheets: Sheets, y: Float): Int? =
        ((y + scrollY - gap) / (sheetHeight(sheets) + gap)).toInt().takeIf { it in sheets.pages.indices }

    /** Whether a point of the view is on a note, within a finger's reach. */
    fun onNote(sheets: Sheets, at: Offset): Boolean {
        val page = pageAt(sheets, at.y) ?: return false
        val point = onSheet(sheets, page, at)
        return sheets.noteAt(page, point.x, point.y) != null
    }

    /** A point of the view on a sheet, in its staff spaces. */
    fun onSheet(sheets: Sheets, page: Int, at: Offset) =
        Offset((at.x - sheetLeft(sheets)) / zoom, (at.y - sheetTop(sheets, page)) / zoom)

    /** The sheet in the middle of the view, from 0. */
    fun currentPage(sheets: Sheets): Int {
        val middle = scrollY + height / 2f - gap
        return (middle / (sheetHeight(sheets) + gap)).toInt().coerceIn(0, sheets.pages.size - 1)
    }

    fun turnPage(sheets: Sheets, by: Int) {
        val target = (currentPage(sheets) + by).coerceIn(0, sheets.pages.size - 1)
        scrollY = target * (sheetHeight(sheets) + gap)
        clamp(sheets)
    }

    /** Scroll just enough that the cursor shows, with some room above it. */
    fun reveal(sheets: Sheets, row: CursorRow) {
        val top = sheetTop(sheets, row.page) + row.top * zoom
        val bottom = sheetTop(sheets, row.page) + row.bottom * zoom
        if (top < 0 || bottom > height) scrollY += top - REVEAL
        val x = sheetLeft(sheets) + row.x * zoom
        if (x < 0 || x > width) scrollX += x - width / 4f
        clamp(sheets)
    }

    companion object {
        const val MIN_ZOOM = 2f
        const val MAX_ZOOM = 40f
        const val REVEAL = 24f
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
private class Inks(
    val paper: Int,
    val ink: Int,
    val desk: Int,
    val shadow: Int,
    val cursor: Int,
    val chosen: Int,
    /** The reading aids' colour of each key, as Options chose them. */
    val aids: Map<String, Int> = emptyMap(),
)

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
    val words = Paint(Paint.ANTI_ALIAS_FLAG).apply { typeface = serif }
    private val path = Path()
    private val pictures = HashMap<String, Bitmap?>()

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

    /** A tie: out along the curve and back along it lifted by its thickness, filled. */
    private fun curve(canvas: android.graphics.Canvas, c: CurveItem, left: Float, top: Float, z: Float) {
        val p = c.points
        val bend = if (p[3] > p[1]) 1f else -1f
        val inner = -bend * c.thickness
        fun x(i: Int) = left + p[i * 2] * z
        fun y(i: Int, lift: Float = 0f) = top + (p[i * 2 + 1] + lift) * z
        path.reset()
        path.moveTo(x(0), y(0))
        path.cubicTo(x(1), y(1), x(2), y(2), x(3), y(3))
        path.cubicTo(x(2), y(2, inner), x(1), y(1, inner), x(0), y(0))
        path.close()
        canvas.drawPath(path, fill)
    }

    private fun text(canvas: android.graphics.Canvas, t: TextItem, left: Float, top: Float, z: Float) {
        words.typeface = when (t.style) {
            'b' -> bold
            'i' -> italic
            else -> serif
        }
        words.textSize = max(t.size * z, 6f)
        val baseline = top + t.y * z
        val spread = t.text.trim().split(' ').filter { it.isNotEmpty() }
        if (t.justify > 0 && spread.size > 1) {
            val widths = spread.map { words.measureText(it) }
            val gap = max((t.justify * z - widths.sum()) / (spread.size - 1), words.measureText(" "))
            var x = left + t.x * z
            spread.forEachIndexed { i, word ->
                canvas.drawText(word, x, baseline, words)
                x += widths[i] + gap
            }
            return
        }
        val width = words.measureText(t.text)
        val x = left + t.x * z - when (t.anchor) {
            'c' -> width / 2
            'r' -> width
            else -> 0f
        }
        canvas.drawText(t.text, x, baseline, words)
    }

    private fun picture(canvas: android.graphics.Canvas, p: PictureItem, left: Float, top: Float, z: Float) {
        val bitmap = pictures.getOrPut(p.path) { BitmapFactory.decodeFile(p.path) } ?: return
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
) {
    val context = LocalContext.current
    val palette = colours
    val sheets = shown
    val editing = state.editing && overlay == null
    val painter = remember {
        Painter(ResourcesCompat.getFont(context, R.font.bravura) ?: Typeface.DEFAULT)
    }
    val density = LocalDensity.current
    var box by remember { mutableStateOf<Pair<Offset, Offset>?>(null) }
    view.gap = with(density) { (if (LocalCompact.current) 6f else 18f) * this.density }
    // The score has its own theme, light by default whatever the program's, as on the desktop.
    val options = state.options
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
    LaunchedEffect(sheets, view.width, view.fitting) {
        if (sheets != null && view.fitting) view.fit(sheets)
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
                view.width = it.width
                view.height = it.height
                sheets?.let(view::clamp)
            }
            // The mode is a key: the same kind of handler under the same key would keep running.
            .then(
                if (editing) {
                    // Editing: a tap goes to the tools; a press held and let go adds to the
                    // selection, held and dragged draws a box; two fingers zoom, one scrolls.
                    Modifier
                        .pointerInput(sheets, editing) { pinch(view, sheets) }
                        .pointerInput(sheets, editing) {
                            detectTapGestures(onLongPress = {}) { at ->
                                val shown = sheets ?: return@detectTapGestures
                                val page = view.pageAt(shown, at.y) ?: return@detectTapGestures
                                val on = view.onSheet(shown, page, at)
                                state.staffTap(page, on.x, on.y)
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
                            detectDragGesturesAfterLongPress(
                                onDragStart = {
                                    val moves = state.armed == MOVE && sheets != null && view.onNote(sheets, it)
                                    box = if (moves) null else it to it
                                },
                                onDrag = { change, _ ->
                                    change.consume()
                                    box = box?.let { it.first to change.position }
                                },
                                onDragCancel = { box = null },
                                onDragEnd = {
                                    val (from, to) = box ?: return@detectDragGesturesAfterLongPress
                                    box = null
                                    val shown = sheets ?: return@detectDragGesturesAfterLongPress
                                    val page = view.pageAt(shown, from.y) ?: return@detectDragGesturesAfterLongPress
                                    val first = view.onSheet(shown, page, from)
                                    if ((to - from).getDistance() < viewConfiguration.touchSlop) {
                                        state.staffTap(page, first.x, first.y, hold = true)
                                    } else {
                                        val last = view.onSheet(shown, page, to)
                                        state.staffBox(page, first.x, first.y, last.x, last.y)
                                    }
                                },
                            )
                        }
                } else {
                    // Reading: the music moves freely under the fingers and nothing is chosen.
                    Modifier
                        .pointerInput(sheets, editing) { roam(view, sheets) }
                        .pointerInput(sheets, editing) {
                            detectTapGestures(onDoubleTap = { at ->
                                sheets?.let { view.zoomAt(it, at.x, at.y) }
                            })
                        }
                },
            ),
    ) {
        Canvas(Modifier.fillMaxSize()) {
            drawRect(Color(inks.desk))
            if (sheets != null) {
                val marked = overlay?.colours?.invoke()?.mapValues { it.value.toArgb() }
                    ?: state.chosen.associateWith { inks.chosen }
                drawSheets(painter, view, sheets, inks, marked, overlay?.moved?.invoke().orEmpty())
                overlay?.over?.invoke(this, view, sheets)
                if (editing) drawBarMarks(state.barMarks, view, sheets, Color(inks.chosen), Color(inks.paper))
                state.ghost?.let { (page, at) ->
                    if (page in sheets.pages.indices) {
                        val z = view.zoom
                        val centre = Offset(view.sheetLeft(sheets) + at.x * z, view.sheetTop(sheets, page) + at.y * z)
                        drawOval(
                            Color(inks.chosen).copy(alpha = 0.6f),
                            Offset(centre.x - 0.65f * z, centre.y - 0.5f * z),
                            Size(1.3f * z, z),
                        )
                    }
                }
                box?.let { (from, to) ->
                    val corner = Offset(min(from.x, to.x), min(from.y, to.y))
                    val area = Size(abs(to.x - from.x), abs(to.y - from.y))
                    drawRect(Color(inks.chosen).copy(alpha = 0.15f), corner, area)
                    drawRect(Color(inks.chosen), corner, area, style = Stroke(1.dp.toPx()))
                }
            }
        }
        if (sheets != null && (overlay != null || state.playing || state.seconds > 0f)) {
            Canvas(Modifier.fillMaxSize()) {
                val shown = sheets
                val seconds = if (overlay == null) state.writtenSeconds else overlay.cursor() ?: return@Canvas
                val row = shown.cursorAt(seconds) ?: return@Canvas
                if (overlay?.following?.invoke() ?: state.playing) view.reveal(shown, row)
                drawCursor(state.practice.look, view, shown, row, shown.riseAt(seconds), Color(inks.cursor))
            }
        }
        if (editing && sheets != null) WordBox(state, view, sheets)
        if (state.engraving && overlay == null) {
            Box(Modifier.align(Alignment.Center)) {
                CircularProgressIndicator(color = palette.accent)
            }
        } else if (sheets == null && state.ready) {
            Text(stringResource(R.string.engraving), Modifier.align(Alignment.Center), color = palette.textMuted)
        }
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
    val left = view.sheetLeft(sheets)
    for ((page, band) in marks.tint) {
        if (page !in sheets.pages.indices) continue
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
        val middle = Offset(left + at.x * z, view.sheetTop(sheets, page) + at.y * z)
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
        val page = view.pageAt(sheets, down.position.y) ?: return@awaitEachGesture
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
        val page = view.pageAt(sheets, down.position.y) ?: return@awaitEachGesture
        val from = view.onSheet(sheets, page, down.position)
        var moved = false
        while (true) {
            val event = awaitPointerEvent()
            if (event.changes.count { it.pressed } > 1) {
                state.dragCancelled()
                return@awaitEachGesture
            }
            val change = event.changes.firstOrNull { it.id == down.id } ?: break
            moved = moved || (change.position - down.position).getDistance() > viewConfiguration.touchSlop
            val to = view.onSheet(sheets, page, change.position)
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
        state.dragCancelled()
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

private fun DrawScope.drawSheets(
    painter: Painter,
    view: ScoreViewState,
    sheets: Sheets,
    inks: Inks,
    marked: Map<Int, Int>,
    moved: Map<Int, Moved>,
) {
    val z = view.zoom
    val left = view.sheetLeft(sheets)
    val width = view.sheetWidth(sheets)
    val height = view.sheetHeight(sheets)
    painter.ink(inks.ink)
    drawIntoCanvas { canvas ->
        val native = canvas.nativeCanvas
        sheets.pages.forEachIndexed { index, items ->
            val top = view.sheetTop(sheets, index)
            if (top > size.height || top + height < 0) return@forEachIndexed
            painter.fill.color = inks.shadow
            native.drawRect(left + 3, top + 3, left + width + 3, top + height + 3, painter.fill)
            painter.fill.color = inks.paper
            native.drawRect(left, top, left + width, top + height, painter.fill)
            painter.ink(inks.ink)
            native.save()
            native.clipRect(left, max(top, 0f), left + width, min(top + height, size.height))
            for (item in items) {
                // The chosen notes, or the judged ones, in their colours.
                val mine = (if (marked.isEmpty()) null else marked[eventOf(item)])
                    ?: aidOf(sheets, inks, item)
                if (mine != null) painter.ink(mine)
                val change = if (moved.isEmpty()) null else moved[eventOf(item)]
                val head = if (change == null) null else sheets.heads[eventOf(item)]
                val grows = change != null && (!change.headOnly || (item is GlyphItem && item.note >= 0))
                if (change != null && head != null && grows) {
                    // About the head itself; a pulsing chord's heads each about their own.
                    val own = item as? GlyphItem
                    val about = if (change.headOnly && own != null) own.y else head.y
                    native.save()
                    native.translate(change.push * z, 0f)
                    native.scale(change.scale, change.scale, left + head.x * z, top + about * z)
                    painter.draw(native, item, left, top, z)
                    native.restore()
                } else {
                    painter.draw(native, item, left, top, z)
                }
                if (mine != null) painter.ink(inks.ink)
            }
            native.restore()
        }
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
    val x = view.sheetLeft(sheets) + row.x * z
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
    else -> -1
}
