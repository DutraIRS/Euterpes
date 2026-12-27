package io.github.dutrairs.euterpes

import org.junit.Assert.assertEquals
import org.junit.Test

/** The line written on stays in sight, and the text moves no more than that takes. */
class ScrolledToSeeTest {
    @Test
    fun what_is_in_sight_moves_nothing() {
        assertEquals(100, scrolledToSee(150f, 170f, now = 100, size = 200))
        assertEquals(100, scrolledToSee(100f, 300f, now = 100, size = 200))
    }

    @Test
    fun a_line_the_keyboard_covers_comes_up_to_its_edge() {
        assertEquals(0, scrolledToSee(480f, 500f, now = 0, size = 600))
        assertEquals(300, scrolledToSee(480f, 500f, now = 0, size = 200))
    }

    @Test
    fun a_line_over_the_view_comes_down_to_the_top() {
        assertEquals(80, scrolledToSee(80f, 100f, now = 300, size = 200))
        assertEquals(0, scrolledToSee(-10f, 20f, now = 300, size = 200))
    }

    @Test
    fun of_what_is_longer_than_the_view_the_start_is_shown() {
        assertEquals(50, scrolledToSee(50f, 400f, now = 0, size = 100))
    }
}
