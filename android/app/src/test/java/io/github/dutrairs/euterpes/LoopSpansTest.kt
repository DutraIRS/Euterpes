package io.github.dutrairs.euterpes

import org.junit.Assert.assertEquals
import org.junit.Test

/** The shading of a loop on the lines of music it covers. */
class LoopSpansTest {
    /** Two lines of two bars, a bar 2.4 s: each line's notes, then its end at the next line's start. */
    private val sheets = Sheets(
        width = 100f,
        height = 100f,
        pages = listOf(emptyList()),
        cursor = listOf(
            CursorRow(0.0f, 0, 0, 10f, 0f, 8f, 1),
            CursorRow(2.4f, 0, 0, 50f, 0f, 8f, 2),
            CursorRow(4.8f, 0, 0, 90f, 0f, 8f, 2), // the first line's end
            CursorRow(4.8f, 0, 1, 10f, 20f, 28f, 3),
            CursorRow(7.2f, 0, 1, 50f, 20f, 28f, 4),
            CursorRow(9.6f, 0, 1, 90f, 20f, 28f, 4),
        ),
    )

    @Test
    fun aLoopFromTheStartOfALineShadesThatLineAlone() {
        val spans = sheets.spans(4.8f, 9.6f)
        assertEquals(listOf(1), spans.map { it.line })
        assertEquals(10f - Sheets.HEAD_HALF, spans.single().left, 0.01f)
        assertEquals(90f, spans.single().right, 0.01f)
    }

    @Test
    fun aLoopOverALineBreakShadesBothLines() {
        assertEquals(listOf(0, 1), sheets.spans(2.4f, 7.2f).map { it.line })
    }
}
