package io.github.dutrairs.euterpes

import java.io.ByteArrayOutputStream
import java.nio.ByteBuffer
import java.nio.ByteOrder
import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.exp
import kotlin.math.max
import kotlin.math.min
import kotlin.math.pow
import kotlin.math.roundToInt
import kotlin.math.sin
import kotlin.math.tanh

/** One note of the performance: seconds at the written tempo, its MIDI pitch and loudness. */
class RenderedNote(val start: Double, val end: Double, val pitch: Int, val velocity: Int)

/**
 * The desktop's additive synthesiser (euterpes/dsp/synth.py) rendering a whole performance
 * offline, for WAV export: each note a handful of sine partials under one envelope, a quick
 * attack, a slow fade like a struck string and a short release, the mix softened by tanh. The
 * constants are the desktop's, so a WAV from the phone sounds as one from the computer.
 */
object Renderer {
    const val RATE = 44100
    private const val ATTACK = 0.004
    private const val DECAY = 1.2
    private const val SUSTAIN = 0.3
    private const val RELEASE = 0.12
    private const val TAIL = 2.0
    private const val VOICE_GAIN = 0.3
    private const val NYQUIST_SHARE = 0.45
    private const val SILENT = 6.9 // exp(-6.9) is a fall of 60 dB
    private val PARTIALS = doubleArrayOf(1.0, 0.5, 0.3, 0.18, 0.1, 0.05)

    /** The whole performance as samples within -1 to 1, with two seconds after the last note. */
    fun render(notes: List<RenderedNote>, rate: Int = RATE, stop: () -> Boolean = { false }): FloatArray {
        val duration = (notes.maxOfOrNull { it.end } ?: 0.0) + TAIL
        val mix = DoubleArray(max((duration * rate).roundToInt(), 1))
        for (note in notes) {
            if (stop()) break
            add(mix, note, rate)
        }
        return FloatArray(mix.size) { tanh(mix[it]).toFloat() }
    }

    /** Add one note to the mix, its partials turned by rotation rather than a sine per sample. */
    private fun add(mix: DoubleArray, note: RenderedNote, rate: Int) {
        val start = (note.start * rate).roundToInt()
        val held = max((note.end * rate).roundToInt(), start + 1) - start
        val length = min(held + (RELEASE * rate).roundToInt(), mix.size - start)
        if (length <= 0) return
        val gain = VOICE_GAIN * (note.velocity.coerceIn(1, 127) / 127.0).pow(1.5)
        val frequency = 440.0 * 2.0.pow((note.pitch - 69) / 12.0)
        val count = (NYQUIST_SHARE * rate / frequency).toInt().coerceIn(1, PARTIALS.size)
        val total = PARTIALS.take(count).sum()
        val sines = DoubleArray(count)
        val cosines = DoubleArray(count) { 1.0 }
        val stepSin = DoubleArray(count) { sin(2 * PI * frequency * (it + 1) / rate) }
        val stepCos = DoubleArray(count) { cos(2 * PI * frequency * (it + 1) / rate) }
        for (offset in 0 until length) {
            var wave = 0.0
            for (k in 0 until count) {
                wave += PARTIALS[k] * sines[k]
                val s = sines[k] * stepCos[k] + cosines[k] * stepSin[k]
                cosines[k] = cosines[k] * stepCos[k] - sines[k] * stepSin[k]
                sines[k] = s
            }
            if (offset % RENORMALISE == 0) renormalise(sines, cosines)
            mix[start + offset] += gain * wave / total * envelope(offset, held, rate)
        }
    }

    /** Keeps each rotating partial on the unit circle, against rounding over long notes. */
    private fun renormalise(sines: DoubleArray, cosines: DoubleArray) {
        for (k in sines.indices) {
            val radius = kotlin.math.sqrt(sines[k] * sines[k] + cosines[k] * cosines[k])
            sines[k] /= radius
            cosines[k] /= radius
        }
    }

    /** The loudness of a note at a sample from its start, released after [held] samples. */
    fun envelope(offset: Int, held: Int, rate: Int = RATE): Double {
        val seconds = offset.toDouble() / rate
        var level = min(seconds / ATTACK, 1.0) * (SUSTAIN + (1 - SUSTAIN) * exp(-seconds / DECAY))
        if (offset >= held) level *= exp(-SILENT * (offset - held).toDouble() / rate / RELEASE)
        return level
    }

    /** Mono samples as raw 16-bit little-endian PCM: what the MP3 encoder takes. */
    fun pcm(samples: FloatArray): ByteArray {
        val body = ByteBuffer.allocate(samples.size * 2).order(ByteOrder.LITTLE_ENDIAN)
        for (sample in samples) body.putShort((sample.coerceIn(-1f, 1f) * 32767f).toInt().toShort())
        return body.array()
    }

    /** Mono samples as a 16-bit PCM WAV file. */
    fun wav(samples: FloatArray, rate: Int = RATE): ByteArray {
        val data = samples.size * 2
        val header = ByteBuffer.allocate(44).order(ByteOrder.LITTLE_ENDIAN).apply {
            put("RIFF".toByteArray()); putInt(36 + data); put("WAVE".toByteArray())
            put("fmt ".toByteArray()); putInt(16); putShort(1); putShort(1)
            putInt(rate); putInt(rate * 2); putShort(2); putShort(16)
            put("data".toByteArray()); putInt(data)
        }
        val body = ByteBuffer.allocate(data).order(ByteOrder.LITTLE_ENDIAN)
        for (sample in samples) body.putShort((sample.coerceIn(-1f, 1f) * 32767f).toInt().toShort())
        return ByteArrayOutputStream(44 + data).apply {
            write(header.array())
            write(body.array())
        }.toByteArray()
    }

    private const val RENORMALISE = 4096
}
