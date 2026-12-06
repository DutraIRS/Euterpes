package io.github.dutrairs.euterpes

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class HistoryTest {
    @Test
    fun undo_goes_back_step_by_step_and_redo_forward_again() {
        val history = History<String>(limit = 10)
        history.remember("text")
        history.remember("text + ink")
        // Now "text + ink + words": the words come off first, then the ink.
        assertEquals("text + ink", history.undo("text + ink + words"))
        assertEquals("text", history.undo("text + ink"))
        assertFalse(history.canUndo)
        assertNull(history.undo("text"))
        assertEquals("text + ink", history.redo("text"))
        assertEquals("text + ink + words", history.redo("text + ink"))
        assertFalse(history.canRedo)
        assertNull(history.redo("text + ink + words"))
    }

    @Test
    fun a_new_change_forgets_what_redo_had() {
        val history = History<String>(limit = 10)
        history.remember("a")
        history.undo("b")
        assertTrue(history.canRedo)
        history.remember("a")
        assertFalse(history.canRedo)
        assertTrue(history.canUndo)
    }

    @Test
    fun only_the_latest_steps_are_kept() {
        val history = History<Int>(limit = 3)
        (1..5).forEach(history::remember)
        assertEquals(5, history.undo(6))
        assertEquals(4, history.undo(5))
        assertEquals(3, history.undo(4))
        assertNull(history.undo(3))
    }

    @Test
    fun clearing_forgets_both_ways() {
        val history = History<String>(limit = 10)
        history.remember("a")
        history.remember("b")
        history.undo("c")
        history.clear()
        assertFalse(history.canUndo)
        assertFalse(history.canRedo)
    }
}
