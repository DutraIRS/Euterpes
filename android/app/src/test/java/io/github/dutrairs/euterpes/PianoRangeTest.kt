package io.github.dutrairs.euterpes

import org.junit.Assert.assertEquals
import org.junit.Test

class PianoRangeTest {
    @Test
    fun the_arrows_reach_the_bottom_of_the_piano_and_stop_there() {
        var first = 60
        repeat(10) { first = lower(first) }
        assertEquals(21, first) // A0
    }

    @Test
    fun the_arrows_reach_the_top_of_the_piano_with_the_whole_window_showing() {
        var phone = 60
        repeat(10) { phone = higher(phone, 24) }
        assertEquals(108 - 24, phone) // the last window ends on C8
        var tablet = 36
        repeat(10) { tablet = higher(tablet, 60) }
        assertEquals(108 - 60, tablet)
    }

    @Test
    fun every_window_starts_on_a_white_key() {
        val whites = setOf(0, 2, 4, 5, 7, 9, 11)
        for (span in listOf(24, 60)) {
            var first = if (span == 24) 60 else 36
            val seen = mutableSetOf(first)
            repeat(10) { first = lower(first); seen += first }
            repeat(20) { first = higher(first, span); seen += first }
            for (start in seen) {
                assertEquals("window from $start", true, start % 12 in whites)
                assertEquals("window to ${start + span}", true, (start + span) % 12 in whites)
            }
        }
    }
}
