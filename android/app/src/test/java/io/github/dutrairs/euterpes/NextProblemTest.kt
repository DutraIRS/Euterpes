package io.github.dutrairs.euterpes

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class NextProblemTest {
    private fun at(start: Int) = TextProblem(start, start + 1, 1, "", "", error = true)

    private val problems = listOf(at(4), at(10), at(25))

    @Test
    fun the_first_shown_is_the_one_at_or_after_the_cursor() {
        assertEquals(0, nextProblem(problems, shown = null, caret = 0))
        assertEquals(1, nextProblem(problems, shown = null, caret = 10))
        assertEquals(2, nextProblem(problems, shown = null, caret = 11))
    }

    @Test
    fun after_the_last_it_starts_again_from_the_top() {
        assertEquals(0, nextProblem(problems, shown = null, caret = 30))
        assertEquals(0, nextProblem(problems, shown = 2, caret = 0))
    }

    @Test
    fun next_goes_on_from_the_one_shown_whatever_the_cursor() {
        assertEquals(2, nextProblem(problems, shown = 1, caret = 0))
        // Two at one place are both shown in turn.
        assertEquals(1, nextProblem(listOf(at(4), at(4)), shown = 0, caret = 0))
    }

    @Test
    fun no_problems_none_shown() {
        assertNull(nextProblem(emptyList(), shown = null, caret = 0))
    }
}
