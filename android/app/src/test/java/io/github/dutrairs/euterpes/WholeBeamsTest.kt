package io.github.dutrairs.euterpes

import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertSame
import org.junit.Test

class WholeBeamsTest {
    /** A level stretch of a beam from [left] to [right], half a space thick. */
    private fun stretch(left: Float, right: Float, event: Int, top: Float = 0f) =
        PolygonItem(floatArrayOf(left, top, right, top, right, top + 0.5f, left, top + 0.5f), event)

    @Test
    fun stretchesThatMeetAreOneBeam() {
        val stretches = listOf(stretch(0f, 2f, 1), stretch(2f, 4f, 2), stretch(4f, 6f, 3))
        val beam = wholeBeams(stretches).single() as BeamItem
        assertArrayEquals(floatArrayOf(0f, 0f, 6f, 0f, 6f, 0.5f, 0f, 0.5f), beam.points, 0f)
        assertEquals(listOf(1, 2, 3), beam.stretches.map { it.event })
    }

    @Test
    fun beamsApartAndOtherItemsStayAsTheyAre() {
        val line = LineItem(0f, 0f, 1f, 0f, 0.1f)
        val first = stretch(0f, 2f, 1)
        val under = stretch(0f, 2f, 1, top = 0.8f)
        val items = listOf(first, under, line, stretch(2f, 4f, 2, top = 0.8f))
        val found = wholeBeams(items)
        assertEquals(4, found.size)
        assertSame(first, found[0])
        assertSame(under, found[1])
        assertSame(line, found[2])
    }
}
