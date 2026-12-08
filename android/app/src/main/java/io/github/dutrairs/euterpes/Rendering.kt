package io.github.dutrairs.euterpes

import java.io.File
import java.io.OutputStream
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

/** A sound handed over a block at a time, so that a long one is never held whole. */
interface Samples {
    /** How many samples it is. */
    val frames: Int

    /**
     * Give [take] the samples, from -1 to 1, in order: each time the first `count` of a block of
     * at most [size], which is used again for the next.
     */
    fun blocks(size: Int = Renderer.BLOCK, take: (block: FloatArray, count: Int) -> Unit)
}

/** Raw 16-bit little-endian mono PCM, which the MP3 encoder takes and a WAV file holds. */
fun Samples.writePcm(out: OutputStream) {
    var bytes = ByteBuffer.allocate(0)
    blocks { block, count ->
        if (bytes.capacity() < count * 2) bytes = ByteBuffer.allocate(count * 2).order(ByteOrder.LITTLE_ENDIAN)
        bytes.clear()
        for (i in 0 until count) bytes.putShort((block[i].coerceIn(-1f, 1f) * 32767f).toInt().toShort())
        out.write(bytes.array(), 0, count * 2)
    }
}

/** A 16-bit mono PCM WAV file. */
fun Samples.writeWav(out: OutputStream, rate: Int = Renderer.RATE) {
    val data = frames * 2
    val header = ByteBuffer.allocate(44).order(ByteOrder.LITTLE_ENDIAN).apply {
        put("RIFF".toByteArray()); putInt(36 + data); put("WAVE".toByteArray())
        put("fmt ".toByteArray()); putInt(16); putShort(1); putShort(1)
        putInt(rate); putInt(rate * 2); putShort(2); putShort(16)
        put("data".toByteArray()); putInt(data)
    }
    out.write(header.array())
    writePcm(out)
}

/** The same, in a file of its own. */
fun Samples.writeWav(file: File) {
    file.outputStream().use { writeWav(it) }
}

/**
 * The desktop's additive synthesiser (euterpes/dsp/synth.py) rendering a performance offline,
 * for WAV export: each note a handful of sine partials under one envelope, a quick attack, a
 * slow fade like a struck string and a short release, the mix softened by tanh. The constants
 * are the desktop's, so a WAV from the phone sounds as one from the computer.
 */
object Renderer {
    const val RATE = 44100

    /** How many samples are made at once. */
    const val BLOCK = 16_384
    const val ATTACK = 0.004
    const val DECAY = 1.2
    const val SUSTAIN = 0.3
    const val RELEASE = 0.12
    const val TAIL = 2.0
    const val VOICE_GAIN = 0.3
    const val NYQUIST_SHARE = 0.45
    const val SILENT = 6.9 // exp(-6.9) is a fall of 60 dB
    const val RENORMALISE = 4096
    val PARTIALS = doubleArrayOf(1.0, 0.5, 0.3, 0.18, 0.1, 0.05)

    /** The loudness of a note at a sample from its start, released after [held] samples. */
    fun envelope(offset: Int, held: Int, rate: Int = RATE): Double {
        val seconds = offset.toDouble() / rate
        var level = min(seconds / ATTACK, 1.0) * (SUSTAIN + (1 - SUSTAIN) * exp(-seconds / DECAY))
        if (offset >= held) level *= exp(-SILENT * (offset - held).toDouble() / rate / RELEASE)
        return level
    }
}

/**
 * A performance synthesised a block at a time, with two seconds after the last note. Each note
 * keeps its partials' turning from one block to the next and is added to the mix in the order of
 * [notes], so the samples are the same however the blocks fall.
 */
class Performance(private val notes: List<RenderedNote>, private val rate: Int = Renderer.RATE) : Samples {
    override val frames: Int =
        max((((notes.maxOfOrNull { it.end } ?: 0.0) + Renderer.TAIL) * rate).roundToInt(), 1)

    private fun first(note: RenderedNote): Int = (note.start * rate).roundToInt()

    override fun blocks(size: Int, take: (block: FloatArray, count: Int) -> Unit) {
        // The notes by when they start: each is taken up as its first block comes.
        val waiting = notes.indices.sortedBy { first(notes[it]) }
        var next = 0
        val sounding = ArrayList<Voice>()
        val mix = DoubleArray(size)
        val block = FloatArray(size)
        var from = 0
        while (from < frames) {
            val count = min(size, frames - from)
            val to = from + count
            mix.fill(0.0)
            var joined = false
            while (next < waiting.size && first(notes[waiting[next]]) < to) {
                sounding += Voice(waiting[next], notes[waiting[next]])
                next++
                joined = true
            }
            if (joined) sounding.sortBy { it.number }
            for (voice in sounding) voice.add(mix, from, to)
            sounding.removeAll { it.done }
            for (i in 0 until count) block[i] = tanh(mix[i]).toFloat()
            take(block, count)
            from = to
        }
    }

    /** A note while it sounds, its partials turned by rotation rather than a sine per sample. */
    private inner class Voice(val number: Int, note: RenderedNote) {
        private val start = first(note)
        private val held = max((note.end * rate).roundToInt(), start + 1) - start
        private val length = min(held + (Renderer.RELEASE * rate).roundToInt(), frames - start)
        private val gain = Renderer.VOICE_GAIN * (note.velocity.coerceIn(1, 127) / 127.0).pow(1.5)
        private val frequency = 440.0 * 2.0.pow((note.pitch - 69) / 12.0)
        private val count =
            (Renderer.NYQUIST_SHARE * rate / frequency).toInt().coerceIn(1, Renderer.PARTIALS.size)
        private val total = Renderer.PARTIALS.take(count).sum()
        private val sines = DoubleArray(count)
        private val cosines = DoubleArray(count) { 1.0 }
        private val stepSin = DoubleArray(count) { sin(2 * PI * frequency * (it + 1) / rate) }
        private val stepCos = DoubleArray(count) { cos(2 * PI * frequency * (it + 1) / rate) }
        private var reached = 0

        val done: Boolean get() = reached >= length

        /** Add the note's samples that fall from [from] to [to] to the mix of that stretch. */
        fun add(mix: DoubleArray, from: Int, to: Int) {
            val last = min(length, to - start)
            for (offset in reached until last) {
                var wave = 0.0
                for (k in 0 until count) {
                    wave += Renderer.PARTIALS[k] * sines[k]
                    val s = sines[k] * stepCos[k] + cosines[k] * stepSin[k]
                    cosines[k] = cosines[k] * stepCos[k] - sines[k] * stepSin[k]
                    sines[k] = s
                }
                if (offset % Renderer.RENORMALISE == 0) renormalise()
                mix[start + offset - from] += gain * wave / total * Renderer.envelope(offset, held, rate)
            }
            reached = max(reached, last)
        }

        /** Keeps each rotating partial on the unit circle, against rounding over long notes. */
        private fun renormalise() {
            for (k in sines.indices) {
                val radius = kotlin.math.sqrt(sines[k] * sines[k] + cosines[k] * cosines[k])
                sines[k] /= radius
                cosines[k] /= radius
            }
        }
    }
}
