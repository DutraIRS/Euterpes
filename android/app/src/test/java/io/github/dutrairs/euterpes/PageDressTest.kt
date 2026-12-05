package io.github.dutrairs.euterpes

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class PageDressTest {
    @Test
    fun defaultsAndFirstPage() {
        val dress = PageDress()
        assertTrue(dress.texts(0, 3).isEmpty())
        assertEquals(listOf(DressText("bottom", "center", "2")), dress.texts(1, 3))
        assertEquals(listOf(DressText("bottom", "center", "1")), dress.copy(onFirst = true).texts(0, 3))
    }

    @Test
    fun templatesAndPositionsFollowDesktop() {
        val dress = PageDress(
            where = "top-right", start = -2, onFirst = true,
            header = "{title} — {composer} {page}/{pages}",
            footer = "{page} of {pages} {unknown}", title = "Song", composer = "Ada",
        )
        assertEquals(
            listOf(DressText("bottom", "left", "-2 of 5 {unknown}"), DressText("top", "right", "-2")),
            dress.texts(0, 5),
        )
        assertEquals(
            listOf(
                DressText("top", "left", "Song — Ada -1/5"),
                DressText("bottom", "left", "-1 of 5 {unknown}"),
                DressText("top", "right", "-1"),
            ), dress.texts(1, 5),
        )
        for (position in PageNumberPositions.drop(1)) {
            val (edge, side) = position.split("-")
            assertEquals(DressText(edge, side, "-1"), dress.copy(where = position).texts(1, 5).last())
        }
        assertEquals(2, dress.copy(where = "off").texts(1, 5).size)
    }

    @Test
    fun physicalBandsScaleEquallyOnScreenAndPdf() {
        val text = DressText("bottom", "right", "1")
        val screen = dressBand(text, 120f, 170f, 10f, 3f)
        val pdf = dressBand(text, 120f, 170f, 10f, 6f)
        assertEquals(330f, screen.x, 0.001f)
        assertEquals(480f, screen.top, 0.001f)
        assertEquals(30f, screen.margin, 0.001f)
        assertEquals(screen.x * 2, pdf.x, 0.001f)
        assertEquals(screen.top * 2, pdf.top, 0.001f)
        assertEquals(screen.margin * 2, pdf.margin, 0.001f)
    }

    @Test
    fun portraitAndLandscapeBandsFollowTheActualPageEdges() {
        val right = DressText("top", "right", "1")
        val bottom = DressText("bottom", "center", "1")
        for ((width, height) in listOf(210f to 297f, 297f to 210f)) {
            val topBand = dressBand(right, width, height, 20f, 1f)
            val bottomBand = dressBand(bottom, width, height, 20f, 1f)
            assertEquals(width - 20f, topBand.x, 0.001f)
            assertEquals(0f, topBand.top, 0.001f)
            assertEquals(width / 2f, bottomBand.x, 0.001f)
            assertEquals(height - 20f, bottomBand.top, 0.001f)
        }
        // A rounded PDF page height can differ from its width-derived music scale.
        val band = dressBand(bottom, 595f, 842f, 56.7f, 1f)
        assertEquals(842f - 56.7f, band.top, 0.001f)
    }

    @Test
    fun multilineTemplatesAreVerticallyCentered() {
        assertEquals(listOf("one" to 94f, "two" to 106f), dressLines("one\ntwo", 100f, 12f))
        assertEquals(listOf("one" to 100f), dressLines("one", 100f, 12f))
        assertEquals(listOf("one" to 94f, "" to 106f), dressLines("one\n", 100f, 12f))
    }
}
