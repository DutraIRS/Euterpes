package io.github.dutrairs.euterpes

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class CaretFollowTest {
    @Test
    fun the_note_under_the_cursor_is_chosen() {
        assertEquals(7, caretFollow(7, emptyList(), null))
        assertEquals(7, caretFollow(7, listOf(3, 4), followed = 3))
    }

    @Test
    fun a_note_already_chosen_alone_is_left_as_it_is() {
        assertNull(caretFollow(7, listOf(7), followed = 7))
    }

    @Test
    fun off_any_note_the_cursor_lets_go_of_its_own_note_only() {
        assertEquals(CARET_LETS_GO, caretFollow(-1, listOf(7), followed = 7))
        assertNull(caretFollow(-1, listOf(7), followed = null)) // chosen on the score
        assertNull(caretFollow(-1, listOf(7, 8), followed = 7))
        assertNull(caretFollow(-1, emptyList(), followed = 7))
    }
}
