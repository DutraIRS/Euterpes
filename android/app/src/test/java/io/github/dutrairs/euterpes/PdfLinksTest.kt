package io.github.dutrairs.euterpes

import org.junit.Assert.assertEquals
import org.junit.Assert.assertSame
import org.junit.Assert.assertTrue
import org.junit.Test

/** Links added to a PDF as PdfDocument writes one, by an incremental update. */
class PdfLinksTest {
    /** A two-page PDF laid out as Android's PdfDocument (Skia) writes them. */
    private fun twoPages(): ByteArray {
        val objects = listOf(
            "<</Producer (Skia/PDF)>>",
            "<</Type /Page\n/Resources <</Font <</F4 4 0 R>>>>\n/MediaBox [0 0 595 842]\n/Parent 5 0 R>>",
            "<</Type /Page\n/Resources <</Font <</F4 4 0 R>>>>\n/MediaBox [0 0 595 842]\n/Parent 5 0 R>>",
            "<</Type /Font>>",
            "<</Type /Pages\n/Count 2\n/Kids [2 0 R 3 0 R]>>",
            "<</Type /Catalog\n/Pages 5 0 R>>",
        )
        val out = StringBuilder("%PDF-1.4\n")
        val offsets = objects.mapIndexed { index, body ->
            out.length.also { out.append("${index + 1} 0 obj\n$body\nendobj\n") }
        }
        val xref = out.length
        out.append("xref\n0 7\n0000000000 65535 f \n")
        offsets.forEach { out.append("%010d 00000 n \n".format(it)) }
        out.append("trailer\n<</Size 7\n/Root 6 0 R\n/Info 1 0 R>>\nstartxref\n$xref\n%%EOF\n")
        return out.toString().toByteArray(Charsets.ISO_8859_1)
    }

    @Test
    fun aLinkIsAddedToItsPageAfterTheOriginal() {
        val original = twoPages()
        val link = PdfLink(100f, 90f, 300f, 102f, "https://en.wikipedia.org/wiki/Seikilos_epitaph")
        val linked = PdfLinks.add(original, listOf(emptyList(), listOf(link)))
        val text = String(linked, Charsets.ISO_8859_1)

        assertTrue(text.startsWith(String(original, Charsets.ISO_8859_1))) // nothing rewritten
        val update = text.substring(original.size)
        assertTrue(update.contains("7 0 obj\n<</Type /Annot /Subtype /Link /Rect [100.00 90.00 300.00 102.00]"))
        assertTrue(update.contains("/URI (https://en.wikipedia.org/wiki/Seikilos_epitaph)"))
        assertTrue(update.contains("3 0 obj\n<</Type /Page") && update.contains("/Annots [7 0 R]>>"))
        assertTrue(!update.contains("2 0 obj")) // the first page has no link
        assertTrue(update.contains("/Size 8 /Root 6 0 R /Info 1 0 R /Prev "))
        // Every offset in the new table points at its object.
        Regex("(\\d+) 1\\n(\\d{10}) 00000 n").findAll(update).forEach {
            val (number, offset) = it.destructured
            assertTrue(text.startsWith("$number 0 obj", offset.toInt()))
        }
        val start = Regex("startxref\\n(\\d+)").findAll(text).last().groupValues[1].toInt()
        assertEquals("xref", text.substring(start, start + 4))
    }

    @Test
    fun noLinksLeaveThePdfAsItIs() {
        val original = twoPages()
        assertSame(original, PdfLinks.add(original, listOf(emptyList(), emptyList())))
    }

    @Test
    fun brackets_in_an_address_are_escaped() {
        val linked = PdfLinks.add(twoPages(), listOf(listOf(PdfLink(0f, 0f, 1f, 1f, "a(b)c\\d")), emptyList()))
        assertTrue(String(linked, Charsets.ISO_8859_1).contains("/URI (a\\(b\\)c\\\\d)"))
    }
}
