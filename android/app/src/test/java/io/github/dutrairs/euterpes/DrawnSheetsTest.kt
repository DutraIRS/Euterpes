package io.github.dutrairs.euterpes

import androidx.compose.ui.geometry.Rect
import androidx.compose.ui.geometry.Size
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class DrawnSheetsTest {
    private val drawn = Rect(0f, 100f, 400f, 900f)

    @Test
    fun aDrawingServesWhileTheViewStaysInIt() {
        assertTrue(serves(drawn, 10f, Rect(0f, 100f, 400f, 500f), 10f))
        assertTrue(serves(drawn, 10f, Rect(0f, 500f, 400f, 900.4f), 10f)) // what rounding leaves past the edge
        assertFalse(serves(drawn, 10f, Rect(0f, 500f, 400f, 902f), 10f))
        assertFalse(serves(drawn, 10f, Rect(0f, 90f, 400f, 500f), 10f))
    }

    @Test
    fun aDrawingIsStretchedOnlySoFar() {
        assertTrue(serves(drawn, 10f, Rect(0f, 200f, 480f, 600f), 12f))
        assertFalse(serves(drawn, 10f, Rect(0f, 400f, 480f, 600f), 16f))
        assertFalse(serves(drawn, 10f, Rect(0f, 100f, 200f, 300f), 6f))
    }

    @Test
    fun asMuchAsTheViewIsDrawnRoundItWithinTheSheet() {
        val area = around(Rect(0f, 500f, 400f, 800f), Size(400f, 300f), Size(400f, 1000f))
        assertEquals(Rect(0f, 200f, 400f, 1000f), area)
    }
}
