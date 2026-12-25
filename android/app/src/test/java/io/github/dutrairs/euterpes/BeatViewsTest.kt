package io.github.dutrairs.euterpes

import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import kotlin.math.abs
import kotlin.math.hypot

/** The ball going round a figure with a side for each beat, as tests/ui/test_polygon_view.py. */
class BeatViewsTest {
    private val box = Size(360f, 360f)
    private val wall = 2f

    /** How far a point is from the line the side after a corner lies on. */
    private fun away(figure: PolygonFigure, side: Int, point: Offset): Float {
        val count = figure.corners.size
        val from = figure.corners[side.mod(count)]
        val along = figure.corners[(side + 1).mod(count)] - from
        return abs(along.x * (point.y - from.y) - along.y * (point.x - from.x)) / along.getDistance()
    }

    @Test
    fun `the figure has a side for each beat, stands flat and begins at the top`() {
        for (count in listOf(3, 4, 5, 6, 7, 12)) {
            val corners = polygonCorners(count)
            assertEquals(count, corners.size)
            val sides = corners.indices.map { (corners[(it + 1) % count] - corners[it]).getDistance() }
            assertEquals("$count: all its sides are as long", sides.maxOf { it }, sides.minOf { it }, 1e-4f)
            val lowest = corners.map { it.y }.sorted().takeLast(2)
            assertEquals("$count stands on a flat side", lowest[0], lowest[1], 1e-4f)
            assertEquals("$count begins at the top", corners.minOf { it.y }, corners[0].y, 1e-4f)
            assertTrue("$count: the left one of two", corners[0].x < 1e-4f)
            for (index in corners.indices) {
                val here = corners[index]
                val next = corners[(index + 1) % count]
                assertTrue("$count goes round as a clock does", here.x * next.y - here.y * next.x > 0f)
            }
        }
    }

    @Test
    fun `the figure stands in the middle of its box and fills it one way`() {
        for (count in listOf(3, 4, 5, 8)) {
            val corners = polygonFigure(count, box).corners
            val wide = corners.maxOf { it.x } - corners.minOf { it.x }
            val tall = corners.maxOf { it.y } - corners.minOf { it.y }
            assertEquals("$count", box.width / 2, (corners.maxOf { it.x } + corners.minOf { it.x }) / 2, 0.01f)
            assertEquals("$count", box.height / 2, (corners.maxOf { it.y } + corners.minOf { it.y }) / 2, 0.01f)
            assertEquals("$count", box.width, maxOf(wide, tall), 0.01f)
        }
    }

    @Test
    fun `the ball rolls along one side a beat and is in the corner on the click`() {
        for (count in listOf(3, 4, 5, 6, 9)) {
            val figure = polygonFigure(count, box)
            val touching = figure.radius + wall / 2
            for (beat in 0 until count) {
                val onClick = polygonBall(figure, beat.toFloat() / count, wall)
                assertEquals("$count: it has run into this side", touching, away(figure, beat, onClick), 0.02f)
                assertEquals("$count: along the one before", touching, away(figure, beat - 1, onClick), 0.02f)
                val halfWay = polygonBall(figure, (beat + 0.5f) / count, wall)
                assertEquals("$count: it rolls along the side", touching, away(figure, beat, halfWay), 0.02f)
                assertTrue("$count: and has left the one before", away(figure, beat - 1, halfWay) > 1.5f * touching)
            }
        }
    }

    @Test
    fun `two beats go from wall to wall and back`() {
        val figure = polygonFigure(2, box)
        val touching = figure.radius + wall / 2
        assertEquals(figure.middle.x - figure.reach + touching, polygonBall(figure, 0f, wall).x, 0.01f)
        assertEquals(figure.middle.x + figure.reach - touching, polygonBall(figure, 0.5f, wall).x, 0.01f)
        for (through in listOf(0.25f, 0.75f)) {
            assertEquals(figure.middle.x, polygonBall(figure, through, wall).x, 0.01f)
            assertEquals(figure.middle.y, polygonBall(figure, through, wall).y, 0.01f)
        }
    }

    @Test
    fun `one beat goes round a circle from the top as a clock does`() {
        val figure = polygonFigure(1, box)
        val top = polygonBall(figure, 0f, wall)
        val quarter = polygonBall(figure, 0.25f, wall)
        assertEquals(figure.middle.x, top.x, 0.01f)
        assertTrue(top.y < figure.middle.y)
        assertTrue(quarter.x > figure.middle.x)
        assertEquals(figure.middle.y, quarter.y, 0.01f)
        for (point in listOf(top, quarter)) {
            val away = hypot(point.x - figure.middle.x, point.y - figure.middle.y)
            assertEquals("against the rim", figure.reach - figure.radius - wall / 2, away, 0.01f)
        }
    }
}
