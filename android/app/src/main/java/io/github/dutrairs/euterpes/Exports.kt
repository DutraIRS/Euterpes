package io.github.dutrairs.euterpes

import android.graphics.Bitmap
import android.graphics.Color
import android.graphics.Paint
import android.graphics.Path
import android.graphics.Typeface
import android.graphics.pdf.PdfDocument
import java.io.ByteArrayOutputStream
import kotlin.math.min
import kotlin.math.roundToInt
import kotlin.math.sqrt

/**
 * What the score can be exported as, in the desktop's order: its file's suffix, the type
 * Android's file picker is told, and the menu's words. The picker is told a general type
 * where Android knows no special one, so it keeps the name's suffix as it is.
 */
enum class ExportKind(val suffix: String, val mime: String, val label: Int) {
    PDF("pdf", "application/pdf", R.string.export_pdf),
    PNG("png", "image/png", R.string.export_png),
    JPEG("jpg", "image/jpeg", R.string.export_jpeg),
    SVG("svg", "image/svg+xml", R.string.export_svg),
    MIDI("mid", "audio/midi", R.string.export_midi),
    WAV("wav", "audio/x-wav", R.string.export_wav),
    MP3("mp3", "audio/mpeg", R.string.export_mp3),
    MUSICXML("musicxml", "application/octet-stream", R.string.export_musicxml),
    LILYPOND("ly", "application/octet-stream", R.string.export_lilypond),
}

/**
 * Writes engraved sheets as files with the painter the screen uses, black on white whatever
 * the theme, as the desktop's exports are.
 */
class SheetWriter(music: Typeface) {
    private val painter = Painter(music)
    private val annotations = AnnotationPainter()
    private val dressPainter = PageDressPainter()

    /**
     * A PDF of sheets, the music and page dress inside their margins.
     * Drawn four times finer than a point and scaled down, so thin lines keep their width.
     */
    internal fun pdf(sheets: Sheets, dress: PageDress = PageDress()): ByteArray {
        val document = PdfDocument()
        val points = pagePoints(sheets)
        val z = points.width / sheets.width * FINER
        sheets.pages.forEachIndexed { index, items ->
            val info = PdfDocument.PageInfo.Builder(points.width, points.height, index + 1).create()
            val page = document.startPage(info)
            val canvas = page.canvas
            canvas.scale(1f / FINER, 1f / FINER)
            painter.ink(Color.BLACK)
            for (item in items) painter.draw(canvas, item, 0f, 0f, z)
            for (mark in sheets.annotations.filter { it.page == index }) {
                annotations.draw(canvas, mark, 0f, 0f, z, Color.BLACK)
            }
            dressPainter.draw(canvas, sheets, dress, index, 0f, 0f, z, Color.BLACK, points.height * FINER)
            document.finishPage(page)
        }
        val bytes = ByteArrayOutputStream()
        document.writeTo(bytes)
        document.close()
        val links = sheets.pages.map { items ->
            items.filterIsInstance<TextItem>().filter { it.url.isNotEmpty() }
                .map { link(it, z, points.height) }
        }
        return PdfLinks.add(bytes.toByteArray(), links)
    }

    /** Where linked words stand on a page, in points from its bottom left, as drawn at [z]. */
    private fun link(t: TextItem, z: Float, pageHeight: Int): PdfLink {
        measure.typeface = when (t.style) {
            'b' -> Typeface.create(Typeface.SERIF, Typeface.BOLD)
            'i' -> Typeface.create(Typeface.SERIF, Typeface.ITALIC)
            'x' -> Typeface.create(Typeface.SERIF, Typeface.BOLD_ITALIC)
            else -> Typeface.SERIF
        }
        measure.textSize = maxOf(t.size * z, 6f)
        val width = if (t.justify > 0) t.justify * z else measure.measureText(t.text)
        val left = t.x * z - if (t.justify > 0) 0f else when (t.anchor) {
            'c' -> width / 2
            'r' -> width
            else -> 0f
        }
        val baseline = t.y * z
        val metrics = measure.fontMetrics
        return PdfLink(
            left / FINER, pageHeight - (baseline + metrics.descent) / FINER,
            (left + width) / FINER, pageHeight - (baseline + metrics.ascent) / FINER, t.url,
        )
    }

    private val measure = Paint(Paint.ANTI_ALIAS_FLAG)

    /** The first [most] sheets as pictures [width] pixels wide, black on white. */
    fun pictures(sheets: Sheets, width: Int, most: Int): List<Bitmap> {
        val z = width / sheets.width
        painter.ink(Color.BLACK)
        return sheets.pages.take(most).map { items ->
            val high = (sheets.height * z).toInt().coerceAtLeast(1)
            Bitmap.createBitmap(width, high, Bitmap.Config.ARGB_8888).also { bitmap ->
                val canvas = android.graphics.Canvas(bitmap)
                canvas.drawColor(Color.WHITE)
                for (item in items) painter.draw(canvas, item, 0f, 0f, z)
            }
        }
    }

    /** The whole score as one tall picture, 20 pixels per staff space unless it grows too big. */
    fun png(sheets: Sheets): ByteArray = picture(sheets, Bitmap.CompressFormat.PNG, 100)

    fun jpeg(sheets: Sheets): ByteArray = picture(sheets, Bitmap.CompressFormat.JPEG, 92)

    private fun picture(sheets: Sheets, format: Bitmap.CompressFormat, quality: Int): ByteArray {
        val longest = if (format == Bitmap.CompressFormat.JPEG) JPEG_SIDE else Float.MAX_VALUE
        val z = pictureZoom(sheets.width, sheets.height, longest)
        val bitmap = Bitmap.createBitmap(
            (sheets.width * z).toInt().coerceAtLeast(1), (sheets.height * z).toInt().coerceAtLeast(1),
            Bitmap.Config.ARGB_8888,
        )
        try {
            val canvas = android.graphics.Canvas(bitmap)
            canvas.drawColor(Color.WHITE)
            painter.ink(Color.BLACK)
            for (item in sheets.pages.firstOrNull().orEmpty()) painter.draw(canvas, item, 0f, 0f, z)
            for (mark in sheets.annotations.filter { it.page == 0 }) {
                annotations.draw(canvas, mark, 0f, 0f, z, Color.BLACK)
            }
            val bytes = ByteArrayOutputStream()
            check(bitmap.compress(format, quality, bytes)) { "Could not encode the score picture" }
            return bytes.toByteArray()
        } finally {
            bitmap.recycle()
        }
    }

    private companion object {
        const val FINER = 4f
    }
}

/** The longest side a JPEG can have, in pixels: libjpeg's limit. */
internal const val JPEG_SIDE = 65_500f

/**
 * Pixels per staff space for the whole score as one picture of [width] by [height] staff spaces:
 * 20, less where the picture would have too many pixels, or a side longer than [longest].
 */
internal fun pictureZoom(width: Float, height: Float, longest: Float = Float.MAX_VALUE): Float {
    val zoom = min(PICTURE_ZOOM, sqrt(PICTURE_PIXELS / (width * height)))
    return min(zoom, longest / maxOf(width, height))
}

/** Whether such a picture is less than half as fine as usual: the player is told of a PDF. */
internal fun pictureIsSmall(width: Float, height: Float, longest: Float = Float.MAX_VALUE): Boolean =
    pictureZoom(width, height, longest) < PICTURE_ZOOM / 2

private const val PICTURE_ZOOM = 20f
private const val PICTURE_PIXELS = 40_000_000f

internal data class PagePoints(val width: Int, val height: Int)

/** Physical PDF page size from the engraved staff-space dimensions. */
internal fun pagePoints(sheets: Sheets): PagePoints = PagePoints(
    (sheets.width * sheets.spaceMm * POINTS_PER_MM).roundToInt().coerceAtLeast(1),
    (sheets.height * sheets.spaceMm * POINTS_PER_MM).roundToInt().coerceAtLeast(1),
)

private const val POINTS_PER_MM = 72f / 25.4f

/**
 * Gives Python the outlines of the music font's glyphs for an SVG, so the picture needs no font
 * to be shown: SVG path data, one staff space to the unit, origin on the baseline. Python calls
 * [outline] through Chaquopy.
 */
class Outliner(music: Typeface) {
    private val paint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        typeface = music
        textSize = SMUFL_EM * UNIT
    }

    fun outline(point: Int): String = synchronized(paint) {
        val text = String(Character.toChars(point))
        val path = Path()
        paint.getTextPath(text, 0, text.length, 0f, 0f, path)
        val points = path.approximate(ERROR)
        val data = StringBuilder()
        var i = 0
        while (i + 2 < points.size) {
            val jump = i == 0 || points[i] == points[i - 3] // a repeated fraction starts a contour
            if (jump && i > 0) data.append('Z')
            data.append(if (jump) 'M' else 'L')
            data.append(short(points[i + 1] / UNIT)).append(' ').append(short(points[i + 2] / UNIT))
            i += 3
        }
        if (data.isNotEmpty()) data.append('Z')
        data.toString()
    }

    private fun short(value: Float): String =
        "%.3f".format(java.util.Locale.ROOT, value).trimEnd('0').trimEnd('.').ifEmpty { "0" }

    private companion object {
        /** A SMuFL font's em is four staff spaces. */
        const val SMUFL_EM = 4f

        /** Pixels per staff space the outline is traced at. */
        const val UNIT = 100f

        /** How far the traced lines may stray from the curves, in those pixels. */
        const val ERROR = 0.1f
    }
}
