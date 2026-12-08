package io.github.dutrairs.euterpes

import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import java.io.ByteArrayOutputStream
import java.nio.ByteBuffer
import java.nio.ByteOrder
import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.cos
import kotlin.math.exp
import kotlin.math.max
import kotlin.math.min
import kotlin.math.pow
import kotlin.math.roundToInt
import kotlin.math.sin
import kotlin.math.sqrt
import kotlin.math.tanh
import kotlin.random.Random

/** The WAV export's synthesiser, checked against what the desktop's does. */
class RendererTest {
    @get:Rule
    val folder = TemporaryFolder()

    private fun all(sound: Samples, size: Int = Renderer.BLOCK): FloatArray {
        val samples = FloatArray(sound.frames)
        var at = 0
        sound.blocks(size) { block, count ->
            block.copyInto(samples, at, 0, count)
            at += count
        }
        assertEquals(sound.frames, at)
        return samples
    }

    @Test
    fun aNoteSoundsWhereItIsAndTheTailFollows() {
        val samples = all(Performance(listOf(RenderedNote(0.5, 1.0, 69, 100))))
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
        val three = object : Samples {
            override val frames = 3
            override fun blocks(size: Int, take: (FloatArray, Int) -> Unit) = take(floatArrayOf(0f, 1f, -1f), 3)
        }
        val bytes = ByteArrayOutputStream().also { three.writeWav(it) }.toByteArray()
        assertEquals("RIFF", String(bytes, 0, 4))
        assertEquals("WAVE", String(bytes, 8, 4))
        assertEquals(44 + 6, bytes.size)
        assertEquals(0x7fff, (bytes[46].toInt() and 0xff) or (bytes[47].toInt() shl 8 and 0xff00))
    }

    /** Notes out of order, overlapping, very long and very short, high and low, loud and soft. */
    private fun someNotes(): List<RenderedNote> {
        val random = Random(7)
        return List(150) {
            val start = random.nextDouble(0.0, 8.0)
            val long = if (it % 11 == 0) random.nextDouble(2.0, 6.0) else random.nextDouble(0.0, 0.6)
            RenderedNote(start, start + long, random.nextInt(21, 109), random.nextInt(1, 128))
        }
    }

    @Test
    fun inBlocksThePerformanceIsTheSameSampleForSample() {
        val notes = someNotes()
        val whole = renderedWhole(notes)
        for (size in listOf(997, 4096, Renderer.BLOCK, whole.size + 5)) {
            assertArrayEquals("blocks of $size", whole, all(Performance(notes), size), 0f)
        }
    }

    @Test
    fun inBlocksATakeIsTheSameSampleForSample() {
        val notes = someNotes()
        val clicks = List(40) { it * 0.31 - 0.02 to (it % 4 == 0) }
        val heard = ShortArray(5 * SAMPLE_RATE + 3) { (it * 31 % 20011 - 10000).toShort() }
        val recording = folder.newFile("heard.wav")
        WavWriter(recording).apply {
            write(heard, heard.size)
            close()
        }
        // The take shorter than its notes, or longer; the recording begun late, early, or none.
        for ((duration, began) in listOf(4.0 to 0.7, 12.5 to -1.3, 3.0 to 9.0)) {
            for (microphone in listOf(recording, null)) {
                val whole = mixedWhole(notes, duration, clicks, if (microphone == null) null else heard, began)
                for (size in listOf(1009, Renderer.BLOCK)) {
                    val made = all(TakeMix(notes, duration, clicks, microphone, began), size)
                    assertArrayEquals("$duration s from $began in $size", whole, made, 0f)
                }
            }
        }
    }

    @Test
    fun theBytesWrittenAreTheSamplesAsSixteenBits() {
        val notes = someNotes()
        val whole = renderedWhole(notes)
        val expected = ByteBuffer.allocate(whole.size * 2).order(ByteOrder.LITTLE_ENDIAN)
        for (sample in whole) expected.putShort((sample.coerceIn(-1f, 1f) * 32767f).toInt().toShort())
        val written = ByteArrayOutputStream().also { Performance(notes).writePcm(it) }.toByteArray()
        assertArrayEquals(expected.array(), written)
    }

    // The synthesiser as it was, the whole piece in memory: what the blocks must give again. --

    private fun renderedWhole(notes: List<RenderedNote>, rate: Int = Renderer.RATE): FloatArray {
        val partials = doubleArrayOf(1.0, 0.5, 0.3, 0.18, 0.1, 0.05)
        val duration = (notes.maxOfOrNull { it.end } ?: 0.0) + 2.0
        val mix = DoubleArray(max((duration * rate).roundToInt(), 1))
        for (note in notes) {
            val start = (note.start * rate).roundToInt()
            val held = max((note.end * rate).roundToInt(), start + 1) - start
            val length = min(held + (0.12 * rate).roundToInt(), mix.size - start)
            if (length <= 0) continue
            val gain = 0.3 * (note.velocity.coerceIn(1, 127) / 127.0).pow(1.5)
            val frequency = 440.0 * 2.0.pow((note.pitch - 69) / 12.0)
            val count = (0.45 * rate / frequency).toInt().coerceIn(1, partials.size)
            val total = partials.take(count).sum()
            val sines = DoubleArray(count)
            val cosines = DoubleArray(count) { 1.0 }
            val stepSin = DoubleArray(count) { sin(2 * PI * frequency * (it + 1) / rate) }
            val stepCos = DoubleArray(count) { cos(2 * PI * frequency * (it + 1) / rate) }
            for (offset in 0 until length) {
                var wave = 0.0
                for (k in 0 until count) {
                    wave += partials[k] * sines[k]
                    val s = sines[k] * stepCos[k] + cosines[k] * stepSin[k]
                    cosines[k] = cosines[k] * stepCos[k] - sines[k] * stepSin[k]
                    sines[k] = s
                }
                if (offset % 4096 == 0) {
                    for (k in sines.indices) {
                        val radius = sqrt(sines[k] * sines[k] + cosines[k] * cosines[k])
                        sines[k] /= radius
                        cosines[k] /= radius
                    }
                }
                mix[start + offset] += gain * wave / total * Renderer.envelope(offset, held, rate)
            }
        }
        return FloatArray(mix.size) { tanh(mix[it]).toFloat() }
    }

    private fun mixedWhole(
        notes: List<RenderedNote>,
        duration: Double,
        clicks: List<Pair<Double, Boolean>>,
        heard: ShortArray?,
        began: Double,
    ): FloatArray {
        val length = ((duration + 1.0) * SAMPLE_RATE).roundToInt()
        val played = renderedWhole(notes)
        val mix = FloatArray(max(length, 1)) { if (it < played.size) played[it] else 0f }
        for ((moment, accent) in clicks) {
            val start = (moment * SAMPLE_RATE).roundToInt()
            val hertz = if (accent) 1568.0 else 1046.5
            val gain = if (accent) 0.9 else 0.6
            for (n in 0 until (0.04 * SAMPLE_RATE).toInt()) {
                if (start + n !in mix.indices) continue
                val time = n.toDouble() / SAMPLE_RATE
                mix[start + n] += (gain * sin(2 * PI * hertz * time) * exp(-time / 0.006)).toFloat()
            }
        }
        if (heard != null) {
            val offset = (began * SAMPLE_RATE).roundToInt()
            for (n in max(-offset, 0) until min(heard.size, mix.size - offset)) mix[offset + n] += heard[n] / 32767f
        }
        for (i in mix.indices) mix[i] = mix[i].coerceIn(-1f, 1f)
        return mix
    }
}
