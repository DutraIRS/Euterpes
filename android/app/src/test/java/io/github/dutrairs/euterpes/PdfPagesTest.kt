package io.github.dutrairs.euterpes

import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.nio.ByteBuffer
import java.util.zip.CRC32

/** A PDF's pages are drawn as fine as a scan worth reading, and say how fine. */
class PdfPagesTest {
    @Test
    fun a_sheet_is_drawn_at_the_desktops_resolution() {
        assertEquals(300f, readingDpi(595, 842), 0f) // A4
        assertEquals(300f, readingDpi(842, 1191), 0f) // A3
    }

    @Test
    fun a_poster_is_drawn_coarser_so_that_it_fits_the_phones_memory() {
        val dpi = readingDpi(2384, 3370) // A0
        assertTrue(dpi < 300f)
        assertEquals(20_000_000f, 2384 * dpi / 72 * (3370 * dpi / 72), 1000f)
    }

    @Test
    fun a_picture_says_its_resolution_after_its_header() {
        val head = ByteArray(33) { it.toByte() }
        val rest = ByteArray(5) { 99 }
        val told = withResolution(head + rest, 300f)
        assertArrayEquals(head, told.copyOfRange(0, 33))
        assertArrayEquals(rest, told.copyOfRange(told.size - 5, told.size))
        val chunk = ByteBuffer.wrap(told, 33, told.size - 38)
        assertEquals(9, chunk.getInt())
        val body = ByteArray(13).also(chunk::get)
        assertEquals("pHYs", String(body, 0, 4))
        assertEquals(11811, ByteBuffer.wrap(body, 4, 4).getInt()) // points to the metre
        assertEquals(11811, ByteBuffer.wrap(body, 8, 4).getInt())
        assertEquals(1, body[12].toInt()) // the unit is the metre
        assertEquals(CRC32().apply { update(body) }.value.toInt(), chunk.getInt())
        assertEquals(0, chunk.remaining())
    }
}
