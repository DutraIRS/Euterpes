package io.github.dutrairs.euterpes

import androidx.compose.ui.geometry.Size
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class MetronomeGhostTest {
    private val phone = Size(1080f, 1500f)
    private val tablet = Size(2560f, 1200f)

    @Test
    fun `it stands in the middle of the view and never past it`() {
        for (view in BeatView.entries) for (size in listOf(phone, tablet)) {
            val whole = ghostBox(view, size, GHOST_LARGEST)
            assertEquals(size.width / 2, whole.center.x, 0.5f)
            assertEquals(size.height / 2, whole.center.y, 0.5f)
            assertTrue("$view", whole.width <= size.width + 0.5f && whole.height <= size.height + 0.5f)
            assertTrue("$view", whole.width >= size.width - 0.5f || whole.height >= size.height - 0.5f)
        }
    }

    @Test
    fun `half as big is half as high and as wide`() {
        val whole = ghostBox(BeatView.PENDULUM, tablet, 100)
        val half = ghostBox(BeatView.PENDULUM, tablet, 50)
        assertEquals(whole.height / 2, half.height, 0.5f)
        assertEquals(whole.width / 2, half.width, 0.5f)
    }

    @Test
    fun `while a score plays the bar has the score's beats`() {
        val clicks = listOf(1 to 3, 2 to 3, 3 to 3, 1 to 2, 2 to 2).mapIndexed { index, (beat, perBar) ->
            ScoreClick(index.toDouble(), beat == 1, beat, perBar)
        }
        assertEquals(3, swingAt(clicks, 2.5)?.perBar)
        assertEquals(2, swingAt(clicks, 3.5)?.perBar)
        assertEquals(1, swingAt(clicks, 3.5)?.beat)
    }

    @Test
    fun `the stick leans to its side on a click and stands upright at rest`() {
        assertEquals(0f, leanOf(null, 1f), 0f)
        val click = Swing(2.0, 3, false, 4)
        assertTrue(leanOf(click, 1f) > 20f)
        assertEquals(-leanOf(click, 1f), leanOf(click, -1f), 1e-4f)
        assertEquals(-leanOf(click, 1f), leanOf(click.copy(beats = 3.0), 1f), 1e-4f)
    }
}
