package io.github.dutrairs.euterpes

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.geometry.Offset
import org.json.JSONArray
import org.json.JSONObject
import kotlin.math.floor
import kotlin.math.max
import kotlin.math.min

/**
 * The score as Euterpes' own engraver laid it out, read from `euterpes.mobile.engrave`: sheets
 * of paper with every glyph, line, beam, tie and word on them, in staff spaces from each sheet's
 * top left corner, and the table that moves the playback cursor.
 */
sealed interface Primitive

/** A glyph of the music font (Bravura), its origin on the baseline; the event and note it draws. */
class GlyphItem(
    val x: Float,
    val y: Float,
    val text: String,
    val scale: Float,
    val event: Int = -1,
    val note: Int = -1,
) : Primitive

/** A straight line with flat ends: a staff line, a stem, a bar line. */
class LineItem(
    val x1: Float,
    val y1: Float,
    val x2: Float,
    val y2: Float,
    val width: Float,
    val event: Int = -1,
) : Primitive

/** A filled polygon: the stretch of a beam that is one note's. Points as x, y, x, y... */
class PolygonItem(val points: FloatArray, val event: Int = -1) : Primitive

/** A whole beam as one shape, and the stretches it is made of, each to take its note's colour. */
class BeamItem(val points: FloatArray, val stretches: List<PolygonItem>) : Primitive

/**
 * The items with the stretches of each beam joined into one. A beam comes in a stretch for each
 * of its notes; painted each for itself they show their seams.
 */
internal fun wholeBeams(items: List<Primitive>): List<Primitive> {
    val found = ArrayList<Primitive>(items.size)
    val run = ArrayList<PolygonItem>()
    fun close() {
        if (run.size < 2) {
            found += run
        } else {
            val (first, last) = run.first().points to run.last().points
            val corners = first.copyOfRange(0, 2) + last.copyOfRange(2, 6) + first.copyOfRange(6, 8)
            found += BeamItem(corners, run.toList())
        }
        run.clear()
    }
    for (item in items) {
        if (item is PolygonItem && item.points.size == 8) {
            if (run.isNotEmpty() && !meets(run.last().points, item.points)) close()
            run += item
        } else {
            close()
            found += item
        }
    }
    close()
    return found
}

/** Whether a stretch of a beam begins where the one before it ends. */
private fun meets(before: FloatArray, after: FloatArray) =
    before[2] == after[0] && before[3] == after[1] && before[4] == after[6] && before[5] == after[7]

/** A tie or a slur: a curve from 0 to 3 through 1 and 2, thicker in the middle. */
class CurveItem(val points: FloatArray, val thickness: Float) : Primitive

/** Words on a baseline: a title, a bar number, a dynamic in words, lyrics. */
class TextItem(
    val x: Float,
    val y: Float,
    val text: String,
    val size: Float,
    val anchor: Char,
    val style: Char,
    val justify: Float,
    val url: String = "",
    /** The colour the score asks for, as #rrggbb or a CSS name; empty for the ink. */
    val colour: String = "",
    /** How far the words are turned about their middle, in degrees anticlockwise (\rotate). */
    val angle: Float = 0f,
) : Primitive

/** A picture a score names, top at y, set on x by its anchor. */
class PictureItem(
    val x: Float,
    val y: Float,
    val height: Float,
    val path: String,
    val anchor: Char,
) : Primitive

/** Where the cursor is at a moment of the performance, on a sheet. */
class CursorRow(
    val seconds: Float,
    val page: Int,
    val line: Int,
    val x: Float,
    val top: Float,
    val bottom: Float,
    val bar: Int,
)

/** The middle of a note head on a sheet. */
class Head(val page: Int, val x: Float, val y: Float)

/** The stretch of a line of music a loop covers, in staff spaces of its sheet. */
class LoopSpan(val page: Int, val line: Int, val left: Float, val right: Float, val top: Float, val bottom: Float)

/**
 * What follow holds still at the left while the music slides under it: the clefs, keys and time
 * in force from [from] on (a place of the sheet, in staff spaces), ending at [right].
 */
class HeldSigns(val from: Float, val right: Float, val items: List<Primitive>)

/**
 * An index of primitives along one axis.  A follow view can contain tens of thousands of
 * primitives, while only a short window is on screen.  Ordinary items live in the tile(s) they
 * touch; very long staff lines are retained separately so they cannot create thousands of
 * duplicate entries.
 */
internal class PrimitiveIndex(private val items: List<Primitive>, private val byX: Boolean) {
    private val buckets = HashMap<Int, MutableList<Int>>()
    private val spanning = ArrayList<Int>()

    init {
        items.forEachIndexed { index, item ->
            val bounds = item.bounds()
            val first = floor((if (byX) bounds.left else bounds.top) / TILE).toInt()
            val last = floor((if (byX) bounds.right else bounds.bottom) / TILE).toInt()
            if (last - first > MAX_TILES) {
                spanning += index
            } else {
                for (tile in first..last) buckets.getOrPut(tile) { ArrayList() }.add(index)
            }
        }
    }

    /** The items intersecting [from] to [to], in their original drawing order. */
    fun visible(from: Float, to: Float): List<Primitive> {
        val first = floor(from / TILE).toInt()
        val last = floor(to / TILE).toInt()
        val found = HashSet<Int>(spanning.size + 32)
        found.addAll(spanning)
        for (tile in first..last) buckets[tile]?.let(found::addAll)
        return found.sorted().map { items[it] }.filter { item ->
            val bounds = item.bounds()
            if (byX) bounds.right >= from && bounds.left <= to
            else bounds.bottom >= from && bounds.top <= to
        }
    }

    private companion object {
        const val TILE = 32f
        const val MAX_TILES = 8
    }
}

private data class PrimitiveBounds(
    val left: Float,
    val top: Float,
    val right: Float,
    val bottom: Float,
)

private fun Primitive.bounds(): PrimitiveBounds = when (this) {
    is GlyphItem -> PrimitiveBounds(x - 1f, y - 8f, x + 8f, y + 8f)
    is LineItem -> PrimitiveBounds(min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2))
    is PolygonItem -> points.bounds()
    is BeamItem -> points.bounds()
    is CurveItem -> points.bounds()
    is TextItem -> {
        val reach = text.length * size
        PrimitiveBounds(x - reach, y - size, x + reach, y + size)
    }
    is PictureItem -> PrimitiveBounds(
        x - 2f * height, y, x + 2f * height, y + height,
    )
}

private fun FloatArray.bounds(): PrimitiveBounds {
    var left = Float.POSITIVE_INFINITY
    var right = Float.NEGATIVE_INFINITY
    var top = Float.POSITIVE_INFINITY
    var bottom = Float.NEGATIVE_INFINITY
    var index = 0
    while (index + 1 < size) {
        left = min(left, this[index]); right = max(right, this[index])
        top = min(top, this[index + 1]); bottom = max(bottom, this[index + 1])
        index += 2
    }
    return PrimitiveBounds(left, top, right, bottom)
}

/** The three ways to show a score, as the desktop's. */
const val PAGES = "pages"
const val SCROLL = "scroll"
const val FOLLOW = "follow"

/**
 * The engraved score: sheet size in staff spaces, each sheet's items, the cursor's table. In
 * pages there is a sheet for each page of the paper; in scroll and follow one sheet holds all the
 * music, as one long strip or one endless line.
 */
class Sheets(
    val width: Float,
    val height: Float,
    val pages: List<List<Primitive>>,
    val cursor: List<CursorRow>,
    /** The colour key of each note the reading aids colour, by [tintKey]. */
    val tints: Map<Long, String> = emptyMap(),
    /** Which of the three views this is. */
    val view: String = PAGES,
    /** The width of the paper chosen, which the zoom fits, in staff spaces. */
    val paper: Float = width,
    /** In scroll, how wide each line of music is, in staff spaces. */
    val line: Float = 0f,
    val signs: List<HeldSigns> = emptyList(),
    annotations: List<AnnotationMark> = emptyList(),
    /** Millimetres per staff space, retained for physical PDF dimensions. */
    val spaceMm: Float = 1.75f,
    /** The blank rims of each sheet, in millimetres. */
    val rimsMm: List<Rims> = emptyList(),
    val title: String = "",
    val composer: String = "",
) {
    /** The marks on the sheets. No part of the engraving, they change with the sheets in place. */
    var annotations by mutableStateOf(annotations)

    private val horizontal by lazy { pages.map { PrimitiveIndex(it, byX = true) } }
    private val vertical by lazy { pages.map { PrimitiveIndex(it, byX = false) } }

    /** Primitives in a visible strip of a page, in drawing order. */
    fun visible(page: Int, left: Float, right: Float, top: Float, bottom: Float, follow: Boolean) =
        (if (follow) horizontal else vertical)[page].let { index ->
            if (follow) index.visible(left, right) else index.visible(top, bottom)
        }

    /** The signs held where the music is at [x] staff spaces along the sheet, or null. */
    fun signsAt(x: Float): HeldSigns? = signs.lastOrNull { it.from <= x } ?: signs.firstOrNull()

    /** Where the cursor is after [seconds] of the performance at the written tempo. */
    fun cursorAt(seconds: Float): CursorRow? {
        if (cursor.isEmpty()) return null
        var low = 0
        var high = cursor.size - 1
        while (low < high) { // the last row at or before the moment
            val middle = (low + high + 1) / 2
            if (cursor[middle].seconds <= seconds) low = middle else high = middle - 1
        }
        val before = cursor[low]
        val after = cursor.getOrNull(low + 1) ?: return before
        if (after.line != before.line || after.seconds <= before.seconds) return before
        val share = ((seconds - before.seconds) / (after.seconds - before.seconds)).coerceIn(0f, 1f)
        return CursorRow(
            seconds, before.page, before.line, before.x + (after.x - before.x) * share,
            before.top, before.bottom, before.bar,
        )
    }

    /**
     * The moment the music reaches a point of a sheet, in seconds at the written tempo: on the
     * line of music nearest the point, the last note struck at or before it, the first time
     * through. Null when the point is far from any line, in a title or a margin below.
     */
    fun secondsAt(page: Int, x: Float, y: Float): Float? {
        var line = -1
        var nearest = LINE_REACH
        for (row in cursor) {
            if (row.page != page) continue
            val gap = if (y < row.top) row.top - y else if (y > row.bottom) y - row.bottom else 0f
            if (gap < nearest || (gap == 0f && line < 0)) {
                nearest = gap
                line = row.line
            }
        }
        if (line < 0) return null
        var found: CursorRow? = null
        for (row in cursor) {
            if (row.page != page || row.line != line) {
                if (found != null) break // the line's first pass is over; a repeat comes back later
                continue
            }
            if (row.x > x) break
            found = row
        }
        return (found ?: cursor.first { it.page == page && it.line == line }).seconds
    }

    /**
     * The stretches of the lines a loop covers, from [start] to [end] seconds at the written
     * tempo: each line's from its first note in the loop to the first after it, or a little past
     * the last when the loop ends with the line.
     */
    fun spans(start: Float, end: Float): List<LoopSpan> {
        val found = ArrayList<LoopSpan>()
        var open: LoopSpan? = null
        for ((index, row) in cursor.withIndex()) {
            if (row.seconds < start || row.seconds >= end) continue
            val next = cursor.getOrNull(index + 1)
            // A line's end is the moment the next line begins: a loop from there starts on that line.
            if (next != null && next.line != row.line && next.seconds <= row.seconds) continue
            val right = if (next != null && next.page == row.page && next.line == row.line) next.x else row.x + LINE_END
            val same = open?.takeIf { it.page == row.page && it.line == row.line && it.right <= row.x + 0.01f }
            open = if (same != null) {
                found[found.lastIndex] = LoopSpan(row.page, row.line, same.left, right, same.top, same.bottom)
                found.last()
            } else {
                LoopSpan(row.page, row.line, row.x - HEAD_HALF, right, row.top, row.bottom).also(found::add)
            }
        }
        return found
    }

    /** Where each event's first note head is: its sheet, and its middle in staff spaces. */
    val heads: Map<Int, Head> by lazy {
        val found = HashMap<Int, Head>()
        pages.forEachIndexed { page, items ->
            for (item in items) {
                if (item is GlyphItem && item.event >= 0 && item.note >= 0) {
                    found.getOrPut(item.event) { Head(page, item.x + HEAD_HALF * item.scale, item.y) }
                }
            }
        }
        found
    }

    /** How high a bouncing cursor is at [seconds]: 0 on a note's onset, 1 between two notes. */
    fun riseAt(seconds: Float): Float {
        var low = 0
        var high = cursor.size - 1
        while (low < high) {
            val middle = (low + high + 1) / 2
            if (cursor[middle].seconds <= seconds) low = middle else high = middle - 1
        }
        val index = if (cursor.isEmpty()) -1 else low
        val before = cursor.getOrNull(index) ?: return 0f
        val after = cursor.getOrNull(index + 1) ?: return 0f
        if (after.line != before.line || after.seconds <= before.seconds) return 0f
        val share = (seconds - before.seconds) / (after.seconds - before.seconds)
        return kotlin.math.sin(Math.PI * share.coerceIn(0f, 1f)).toFloat()
    }

    /**
     * The note nearest a point of a sheet (in staff spaces), within reach of a finger: its event
     * and note, or null over bare paper.
     */
    fun noteAt(page: Int, x: Float, y: Float): Pair<Int, Int>? = headNear(page, x, y, REACH)?.first

    /**
     * The note nearest a point within [reach] staff spaces: its event and note, and the middle of
     * its head, for a drag that takes hold from further than the core's own reach.
     */
    fun headNear(page: Int, x: Float, y: Float, reach: Float): Pair<Pair<Int, Int>, Offset>? {
        var best: Pair<Pair<Int, Int>, Offset>? = null
        var nearest = reach * reach
        for (item in pages.getOrNull(page) ?: return null) {
            if (item !is GlyphItem || item.event < 0) continue
            val cx = item.x + HEAD_HALF * item.scale
            val dx = cx - x
            val dy = item.y - y
            val distance = dx * dx + dy * dy
            if (distance < nearest) {
                nearest = distance
                best = (item.event to item.note) to Offset(cx, item.y)
            }
        }
        return best
    }

    /** The address of linked words under a point of a sheet (in staff spaces), or null. */
    fun linkAt(page: Int, x: Float, y: Float): String? {
        val paint = android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG)
        for (item in pages.getOrNull(page).orEmpty()) {
            if (item !is TextItem || item.url.isEmpty()) continue
            paint.typeface = when (item.style) {
                'b' -> android.graphics.Typeface.create(android.graphics.Typeface.SERIF, android.graphics.Typeface.BOLD)
                'i' -> android.graphics.Typeface.create(android.graphics.Typeface.SERIF, android.graphics.Typeface.ITALIC)
                'x' -> android.graphics.Typeface.create(android.graphics.Typeface.SERIF, android.graphics.Typeface.BOLD_ITALIC)
                else -> android.graphics.Typeface.SERIF
            }
            paint.textSize = item.size * LINK_SCALE
            val width = if (item.justify > 0) item.justify else paint.measureText(item.text) / LINK_SCALE
            val left = item.x - if (item.justify > 0) 0f else when (item.anchor) {
                'c' -> width / 2
                'r' -> width
                else -> 0f
            }
            // A little room round the words, for a finger.
            if (x in (left - 0.5f)..(left + width + 0.5f) && y in (item.y - item.size - 0.5f)..(item.y + 0.5f * item.size + 0.5f)) {
                return item.url
            }
        }
        return null
    }

    companion object {
        /** A note of an event, or with note -1 the event's own parts, as one number. */
        fun tintKey(event: Int, note: Int): Long = event.toLong() * 1000 + note + 1

        /** Words are measured at this many pixels to the staff space, then scaled back. */
        private const val LINK_SCALE = 10f

        /** How far from a note a tap still chooses it, in staff spaces. */
        const val REACH = 1.8f

        /** Half a note head's width: a glyph's origin is its left edge. */
        const val HEAD_HALF = 0.6f

        /** How far above or below a line of music a tap still lands on it, in staff spaces. */
        private const val LINE_REACH = 4f

        /** How far a loop's shading runs past its last note when the loop ends with the line. */
        private const val LINE_END = 3f

        /** Read the facade's JSON. */
        fun parse(json: String): Sheets {
            val root = JSONObject(json)
            val pages = root.getJSONArray("pages")
            val read = (0 until pages.length()).map { index ->
                val items = pages.getJSONObject(index).getJSONArray("items")
                wholeBeams((0 until items.length()).mapNotNull { primitive(items.getJSONArray(it)) })
            }
            val rows = root.getJSONArray("cursor")
            val cursor = (0 until rows.length()).map { index ->
                val row = rows.getJSONArray(index)
                CursorRow(
                    row.f(0), row.getInt(1), row.getInt(2), row.f(3), row.f(4), row.f(5),
                    row.getInt(6),
                )
            }
            val tints = HashMap<Long, String>()
            root.optJSONArray("tints")?.let { found ->
                for (index in 0 until found.length()) {
                    val row = found.getJSONArray(index)
                    tints[tintKey(row.getInt(0), row.getInt(1))] = row.getString(2)
                }
            }
            val held = root.optJSONArray("signs")?.let { found ->
                (0 until found.length()).map { index ->
                    val signs = found.getJSONObject(index)
                    val items = signs.getJSONArray("items")
                    HeldSigns(
                        signs.getDouble("from").toFloat(), signs.getDouble("right").toFloat(),
                        (0 until items.length()).mapNotNull { primitive(items.getJSONArray(it)) },
                    )
                }
            }.orEmpty()
            val width = root.getDouble("width").toFloat()
            return Sheets(
                width, root.getDouble("height").toFloat(), read, cursor, tints,
                root.optString("view", PAGES), root.optDouble("paper", width.toDouble()).toFloat(),
                root.optDouble("line", 0.0).toFloat(), held,
                AnnotationMark.readAll(root.optJSONArray("annotations")),
                root.optDouble("space_mm", 1.75).toFloat(),
                root.optJSONArray("rims_mm")?.let { found ->
                    (0 until found.length()).map { index ->
                        val rim = found.getJSONArray(index)
                        Rims(rim.f(0), rim.f(1), rim.f(2), rim.f(3))
                    }
                }.orEmpty(),
                root.optString("title", ""), root.optString("composer", ""),
            )
        }

        private fun JSONArray.f(index: Int) = getDouble(index).toFloat()

        private fun JSONArray.floats(from: Int, count: Int = length() - from) =
            FloatArray(count) { f(from + it) }

        private fun primitive(item: JSONArray): Primitive? = when (item.getString(0)) {
            "g" -> GlyphItem(
                item.f(1), item.f(2), String(Character.toChars(item.getInt(3))), item.f(4),
                item.optInt(5, -1), item.optInt(6, -1),
            )
            "l" -> LineItem(item.f(1), item.f(2), item.f(3), item.f(4), item.f(5), item.optInt(6, -1))
            "p" -> PolygonItem(item.floats(2), item.getInt(1))
            "c" -> CurveItem(item.floats(1, 8), item.f(9))
            "t" -> TextItem(
                item.f(1), item.f(2), item.getString(3), item.f(4),
                item.getString(5)[0], item.getString(6)[0], item.f(7), item.optString(8, ""),
                item.optString(9, ""), item.optDouble(10, 0.0).toFloat(),
            )
            "i" -> PictureItem(
                item.f(1), item.f(2), item.f(3), item.getString(4), item.getString(5)[0],
            )
            else -> null
        }
    }
}
