package io.github.dutrairs.euterpes

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class CommandForTest {
    @Test
    fun words_are_written_above_the_note() {
        assertEquals("text dolce", commandFor("text", "  dolce "))
    }

    @Test
    fun an_empty_box_clears_the_words_as_its_prompt_says() {
        assertEquals("text ", commandFor("text", ""))
        assertEquals("text ", commandFor("text", "   "))
    }

    @Test
    fun a_metre_is_written_or_refused() {
        assertEquals("time 3+2/8", commandFor("time other", "3 + 2 / 8"))
        assertNull(commandFor("time other", "three"))
    }
}
