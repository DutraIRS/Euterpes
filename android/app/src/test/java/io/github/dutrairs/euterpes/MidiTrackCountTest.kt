package io.github.dutrairs.euterpes

import org.junit.Assert.assertEquals
import org.junit.Assert.assertThrows
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder

class MidiTrackCountTest {
    @get:Rule
    val temporary = TemporaryFolder()

    @Test
    fun one_track_is_the_intentional_silent_practice_file() {
        assertEquals(1, midiTrackCount(midi(1)))
    }

    @Test
    fun accompaniment_and_click_tracks_are_not_treated_as_silent() {
        assertEquals(2, midiTrackCount(midi(2)))
        assertEquals(3, midiTrackCount(midi(3)))
    }

    @Test
    fun malformed_headers_remain_errors() {
        val file = temporary.newFile("broken.mid").apply { writeBytes(ByteArray(14)) }

        assertThrows(IllegalStateException::class.java) { midiTrackCount(file) }
    }

    private fun midi(tracks: Int) = temporary.newFile("$tracks.mid").apply {
        writeBytes(
            byteArrayOf(
                'M'.code.toByte(), 'T'.code.toByte(), 'h'.code.toByte(), 'd'.code.toByte(),
                0, 0, 0, 6, 0, 1, (tracks ushr 8).toByte(), tracks.toByte(),
                1, 0xE0.toByte(),
            ),
        )
    }
}
