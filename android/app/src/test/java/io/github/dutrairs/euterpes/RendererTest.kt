package io.github.dutrairs.euterpes

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import kotlin.math.abs

/** The WAV export's synthesiser, checked against what the desktop's does. */
class RendererTest {
    @Test
    fun aNoteSoundsWhereItIsAndTheTailFollows() {
        val samples = Renderer.render(listOf(RenderedNote(0.5, 1.0, 69, 100)))
        assertEquals((3.0 * Renderer.RATE).toInt(), samples.size) // the note's end and two seconds
        assertTrue(samples.take(Renderer.RATE / 2).all { it == 0f })
        val loudest = samples.maxOf { abs(it) }
        assertTrue(loudest > 0.1f && loudest < 1f)
        assertTrue(samples.drop(Renderer.RATE * 2).all { abs(it) < 1e-3f }) // released and gone
    }

    @Test
    fun theEnvelopeRisesFadesAndFallsBySixtyDecibels() {
        assertEquals(0.0, Renderer.envelope(0, 1000), 1e-9)
        val peak = Renderer.envelope((0.004 * Renderer.RATE).toInt(), 100_000)
        assertEquals(1.0, peak, 0.01)
        val held = Renderer.RATE
        val released = Renderer.envelope(held + (0.12 * Renderer.RATE).toInt(), held)
        assertEquals(Renderer.envelope(held, held) * 0.001, released, 1e-4)
    }

    @Test
    fun aWavFileHasItsHeader() {
        val bytes = Renderer.wav(floatArrayOf(0f, 1f, -1f))
        assertEquals("RIFF", String(bytes, 0, 4))
        assertEquals("WAVE", String(bytes, 8, 4))
        assertEquals(44 + 6, bytes.size)
        assertEquals(0x7fff, (bytes[46].toInt() and 0xff) or (bytes[47].toInt() shl 8 and 0xff00))
    }
}
