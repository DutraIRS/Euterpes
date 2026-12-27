package io.github.dutrairs.euterpes

import org.junit.Assert.assertEquals
import org.junit.Test

class ChangedAtTest {
    @Test
    fun an_accidental_taken_back_stands_at_its_note() {
        assertEquals("{ c'4 d".length, changedAt("{ c'4 dis'4 e'4 }", "{ c'4 d'4 e'4 }"))
    }

    @Test
    fun a_note_that_comes_back_is_the_place_and_one_taken_back_leaves_the_next() {
        assertEquals("{ c'4 ".length, changedAt("{ c'4 e'4 }", "{ c'4 d'4 e'4 }"))
        assertEquals("{ c'4 ".length, changedAt("{ c'4 d'4 e'4 }", "{ c'4 e'4 }"))
    }

    @Test
    fun a_text_that_only_grew_or_shrank_differs_at_its_end() {
        assertEquals(2, changedAt("ab", "abc"))
        assertEquals(2, changedAt("abc", "ab"))
    }
}
