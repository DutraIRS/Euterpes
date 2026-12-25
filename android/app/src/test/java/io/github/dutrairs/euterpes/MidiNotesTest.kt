package io.github.dutrairs.euterpes

import org.junit.Assert.assertEquals
import org.junit.Test

class MidiNotesTest {
    private fun bytes(vararg values: Int) = ByteArray(values.size) { values[it].toByte() }

    private fun read(vararg values: Int, status: Int = 0) =
        bytes(*values).let { midiNotes(it, 0, it.size, status) }

    @Test
    fun notesAreReadWithRunningStatusAndReleasesOfBothKinds() {
        val (notes, status) = read(0x90, 60, 100, 62, 90, 60, 0, 0x80, 62, 40)
        assertEquals(listOf(60 to 100, 62 to 90, 60 to 0, 62 to 0), notes)
        assertEquals(0x80, status)
    }

    @Test
    fun otherMessagesAndClocksArePassedOver() {
        val (notes, _) = read(0xB0, 1, 127, 0x91, 60, 0xF8, 100, 0xC0, 5, 0xF0, 1, 2, 0xF7, 3, 4)
        assertEquals(listOf(60 to 100), notes)
    }

    @Test
    fun theSustainPedalIsReadAmongTheNotes() {
        val (notes, _) = read(0xB0, 64, 127, 64, 20, 0x90, 60, 100)
        assertEquals(listOf(PEDAL to 1, PEDAL to 0, 60 to 100), notes)
    }

    @Test
    fun theStatusCarriesIntoTheNextStretch() {
        val (_, status) = read(0x90, 60, 100)
        assertEquals(listOf(64 to 80), read(64, 80, status = status).first)
    }
}
