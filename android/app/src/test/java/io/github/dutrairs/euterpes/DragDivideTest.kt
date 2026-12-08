package io.github.dutrairs.euterpes

import org.junit.Assert.assertEquals
import org.junit.Test

class DragDivideTest {
    @Test
    fun the_divide_moves_as_far_as_the_finger() {
        assertEquals(430f, dragDivide(380f, 50f, 800f))
        assertEquals(330f, dragDivide(380f, -50f, 800f))
    }

    @Test
    fun the_text_keeps_its_least_width() {
        assertEquals(AppState.NARROWEST_TEXT, dragDivide(380f, -500f, 800f))
    }

    @Test
    fun the_text_grows_no_wider_than_allowed() {
        assertEquals(800f, dragDivide(780f, 100f, 800f))
    }

    @Test
    fun a_narrower_screen_drags_from_the_width_shown() {
        // Kept at 700 dp on a wide screen, shown at 500 on a turned one: dragging starts from 500.
        assertEquals(480f, dragDivide(700f, -20f, 500f))
    }

    @Test
    fun a_screen_too_narrow_still_keeps_the_least() {
        assertEquals(AppState.NARROWEST_TEXT, dragDivide(380f, 10f, 150f))
    }
}
