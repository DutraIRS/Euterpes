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
        val screen = dressBand(text, 120f, 170f, even(10f), 3f)
        val pdf = dressBand(text, 120f, 170f, even(10f), 6f)
        assertEquals(330f, screen.x, 0.001f)
        assertEquals(480f, screen.top, 0.001f)
        assertEquals(30f, screen.depth, 0.001f)
        assertEquals(screen.x * 2, pdf.x, 0.001f)
        assertEquals(screen.top * 2, pdf.top, 0.001f)
        assertEquals(screen.depth * 2, pdf.depth, 0.001f)
    }

    @Test
    fun eachSideHasItsOwnRim() {
        val rims = Rims(top = 25f, bottom = 12f, left = 30f, right = 8f)
        val top = dressBand(DressText("top", "left", "1"), 148f, 210f, rims, 1f)
        val bottom = dressBand(DressText("bottom", "right", "1"), 148f, 210f, rims, 1f)
        assertEquals(30f, top.x, 0.001f)
        assertEquals(25f, top.depth, 0.001f)
        assertEquals(140f, bottom.x, 0.001f)
        assertEquals(198f, bottom.top, 0.001f)
        assertEquals(12f, bottom.depth, 0.001f)
        val middle = dressBand(DressText("bottom", "center", "1"), 148f, 210f, rims, 1f)
        assertEquals(85f, middle.x, 0.001f) // the middle of the music, as on the desktop
    }

    private fun even(rim: Float) = Rims(rim, rim, rim, rim)

    @Test
    fun portraitAndLandscapeBandsFollowTheActualPageEdges() {
        val right = DressText("top", "right", "1")
        val bottom = DressText("bottom", "center", "1")
        for ((width, height) in listOf(210f to 297f, 297f to 210f)) {
            val topBand = dressBand(right, width, height, even(20f), 1f)
            val bottomBand = dressBand(bottom, width, height, even(20f), 1f)
            assertEquals(width - 20f, topBand.x, 0.001f)
            assertEquals(0f, topBand.top, 0.001f)
            assertEquals(width / 2f, bottomBand.x, 0.001f)
            assertEquals(height - 20f, bottomBand.top, 0.001f)
        }
        // A rounded PDF page height can differ from its width-derived music scale.
        val band = dressBand(bottom, 595f, 842f, even(56.7f), 1f)
        assertEquals(842f - 56.7f, band.top, 0.001f)
    }

    @Test
    fun multilineTemplatesAreVerticallyCentered() {
        assertEquals(listOf("one" to 94f, "two" to 106f), dressLines("one\ntwo", 100f, 12f))
        assertEquals(listOf("one" to 100f), dressLines("one", 100f, 12f))
        assertEquals(listOf("one" to 94f, "" to 106f), dressLines("one\n", 100f, 12f))
    }
}
