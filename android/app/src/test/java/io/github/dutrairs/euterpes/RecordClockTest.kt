package io.github.dutrairs.euterpes

import org.junit.Assert.assertEquals
import org.junit.Test

class RecordClockTest {
    private val second = 1_000_000_000L

    @Test
    fun with_the_metronome_a_key_is_placed_by_the_clicks_heard_when_it_was_pressed() {
        val clock = RecordClock(origin = 0.05, began = 0L, clicking = true)
        // When 10 s had gone by the speaker had played 2 s of clicks: a key a quarter of a
        // second before came when 1.75 s of them had played, 0.05 s after the first click's time.
        assertEquals(1.8, clock.at(10 * second - second / 4, 10 * second, heard = 2.0), 1e-9)
        assertEquals(2.05, clock.at(10 * second, 10 * second, heard = 2.0), 1e-9)
    }

    @Test
    fun without_the_metronome_the_clock_counts_from_the_start() {
        val clock = RecordClock(origin = 0.05, began = 5 * second, clicking = false)
        assertEquals(1.5, clock.at(6 * second + second / 2, 9 * second, heard = 3.0), 1e-9)
        assertEquals(0.0, clock.at(5 * second, 9 * second, heard = 3.0), 1e-9)
    }

    @Test
    fun the_choices_are_the_desktop_s() {
        assertEquals(
            listOf("2/4", "3/4", "4/4", "5/4", "6/8", "9/8", "12/8", "2/2"),
            RECORD_METRES.map { (upper, lower) -> "$upper/$lower" },
        )
        assertEquals(listOf(8, 16, 32), RECORD_GRIDS)
        assertEquals(RECORD_GRIDS.size, Recorder.GRID_NAMES.size)
        assertEquals(RECORD_GRIDS.size, Recorder.GRID_INLINE.size)
    }
}
