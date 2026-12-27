package io.github.dutrairs.euterpes

import android.graphics.Bitmap
import android.graphics.Color
import android.graphics.pdf.PdfRenderer
import android.os.ParcelFileDescriptor
import java.io.ByteArrayOutputStream
import java.io.File
import java.nio.ByteBuffer
import java.util.zip.CRC32
import kotlin.math.roundToInt
import kotlin.math.sqrt

/** The resolution pages are drawn at to be read: as the desktop does, as fine as a good scan. */
private const val READING_DPI = 300f

/** A PDF counts in points: so many to the inch. */
private const val POINTS = 72f

/** The most pixels of a page to be read, beyond an A3 page's 17 million: a poster is drawn coarser. */
private const val MOST_PIXELS = 20_000_000f

/** Where the first chunk of a PNG file ends: its signature, and the header with the size. */
private const val PNG_HEAD = 33

/** Let [read] have an open PDF. It throws for a file that is damaged or asks for a password. */
inline fun <T> readingPdf(file: File, read: (PdfRenderer) -> T): T =
    ParcelFileDescriptor.open(file, ParcelFileDescriptor.MODE_READ_ONLY).use { PdfRenderer(it).use(read) }

/** The page as a picture of a size, on white: a PDF paints no paper. */
fun PdfRenderer.Page.picture(width: Int, height: Int): Bitmap =
    Bitmap.createBitmap(width, height, Bitmap.Config.ARGB_8888).also {
        it.eraseColor(Color.WHITE)
        render(it, null, null, PdfRenderer.Page.RENDER_MODE_FOR_DISPLAY)
    }

/**
 * Draw the pages of a [pdf] into a [folder] as PNG pictures named in their order, for homr, which
 * reads pictures: the phone's Python has no reader of PDF files, and Android has. Gives back how
 * many; none, and no folder, when they are no longer [wanted] or the file cannot be drawn.
 */
fun drawPages(pdf: File, folder: File, wanted: () -> Boolean): Int {
    try {
        folder.mkdirs()
        val count = readingPdf(pdf) { renderer ->
            for (number in 0 until renderer.pageCount) {
                if (!wanted()) return@readingPdf 0
                val name = "page${number.toString().padStart(4, '0')}.png"
                File(folder, name).writeBytes(renderer.openPage(number).use(::readable))
            }
            renderer.pageCount
        }
        if (count > 0) return count
    } catch (_: Exception) {
        // Damaged, locked, or no room left: the core says that it could not be drawn.
    }
    folder.deleteRecursively()
    return 0
}

/** A page as the PNG file that is read, which says how fine it was drawn. */
private fun readable(page: PdfRenderer.Page): ByteArray {
    val dpi = readingDpi(page.width, page.height)
    val drawn = page.picture((page.width * dpi / POINTS).roundToInt(), (page.height * dpi / POINTS).roundToInt())
    val png = ByteArrayOutputStream()
    drawn.compress(Bitmap.CompressFormat.PNG, 100, png)
    drawn.recycle() // some 35 MB, before the next
    return withResolution(png.toByteArray(), dpi)
}

/** The resolution to draw a page of so many points at. */
fun readingDpi(width: Int, height: Int): Float = minOf(READING_DPI, POINTS * sqrt(MOST_PIXELS / width / height))

/**
 * A PNG file that says its resolution, by which the core knows the size of the paper and of the
 * staff: Android writes none.
 */
fun withResolution(png: ByteArray, dpi: Float): ByteArray {
    val perMetre = (dpi / 0.0254f).roundToInt()
    val body = ByteBuffer.allocate(13).put("pHYs".toByteArray()).putInt(perMetre).putInt(perMetre).put(1).array()
    val sum = CRC32().apply { update(body) }.value.toInt()
    return ByteBuffer.allocate(png.size + body.size + 8)
        .put(png, 0, PNG_HEAD)
        .putInt(body.size - 4).put(body).putInt(sum)
        .put(png, PNG_HEAD, png.size - PNG_HEAD)
        .array()
}
