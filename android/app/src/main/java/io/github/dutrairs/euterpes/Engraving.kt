package io.github.dutrairs.euterpes

import androidx.compose.ui.geometry.Offset
import org.json.JSONArray
import org.json.JSONObject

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

/** A filled polygon: a beam. Points as x, y, x, y... */
class PolygonItem(val points: FloatArray) : Primitive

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

/**
 * What follow holds still at the left while the music slides under it: the clefs, keys and time
 * in force from [from] on (a place of the sheet, in staff spaces), ending at [right].
 */
class HeldSigns(val from: Float, val right: Float, val items: List<Primitive>)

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
    val annotations: List<AnnotationMark> = emptyList(),
) {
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
        val index = cursor.indexOfLast { it.seconds <= seconds }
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

        /** Read the facade's JSON. */
        fun parse(json: String): Sheets {
            val root = JSONObject(json)
            val pages = root.getJSONArray("pages")
            val read = (0 until pages.length()).map { index ->
                val items = pages.getJSONObject(index).getJSONArray("items")
                (0 until items.length()).mapNotNull { primitive(items.getJSONArray(it)) }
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
            "p" -> PolygonItem(item.floats(1))
            "c" -> CurveItem(item.floats(1, 8), item.f(9))
            "t" -> TextItem(
                item.f(1), item.f(2), item.getString(3), item.f(4),
                item.getString(5)[0], item.getString(6)[0], item.f(7), item.optString(8, ""),
            )
            "i" -> PictureItem(
                item.f(1), item.f(2), item.f(3), item.getString(4), item.getString(5)[0],
            )
            else -> null
        }
    }
}
