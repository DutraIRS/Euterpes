package io.github.dutrairs.euterpes

import org.json.JSONObject
import java.io.File
import java.io.RandomAccessFile
import java.nio.ByteBuffer
import java.nio.ByteOrder
import kotlin.math.PI
import kotlin.math.exp
import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToInt
import kotlin.math.sin

/**
 * The sound of a practice run as it is written, mono 16-bit at the microphone's rate. The header
 * is filled in when it ends.
 */
class WavWriter(val file: File, private val rate: Int = SAMPLE_RATE) {
    private val out = RandomAccessFile(file, "rw").apply {
        setLength(0)
        write(ByteArray(HEADER))
    }
    private var frames = 0
    private var open = true

    @Synchronized
    fun write(samples: ShortArray, count: Int) {
        if (!open || frames >= LIMIT) return
        val bytes = ByteBuffer.allocate(count * 2).order(ByteOrder.LITTLE_ENDIAN)
        for (i in 0 until count) bytes.putShort(samples[i])
        out.write(bytes.array())
        frames += count
    }

    @Synchronized
    fun close() {
        if (!open) return
        open = false
        val data = frames * 2
        val header = ByteBuffer.allocate(HEADER).order(ByteOrder.LITTLE_ENDIAN).apply {
            put("RIFF".toByteArray()); putInt(36 + data); put("WAVE".toByteArray())
            put("fmt ".toByteArray()); putInt(16); putShort(1); putShort(1)
            putInt(rate); putInt(rate * 2); putShort(2); putShort(16)
            put("data".toByteArray()); putInt(data)
        }
        out.seek(0)
        out.write(header.array())
        out.close()
    }

    companion object {
        const val HEADER = 44

        /** A take stops growing after half an hour, as on the desktop. */
        private const val LIMIT = 30 * 60 * SAMPLE_RATE
    }
}

/**
 * A take's whole sound, as the desktop mixes it (euterpes/dsp/take_mix.py): the notes and clicks
 * once more, and over them the microphone's recording from where it began. It is made a block at
 * a time, the recording read as it is needed, so half an hour of it is never held whole.
 *
 * @param clicks when each click of the metronome sounds, in seconds, and whether it is accented.
 * @param microphone the recording, a file [WavWriter] wrote, or null.
 * @param began the moment of the take the recording begins at, in seconds.
 */
class TakeMix(
    notes: List<RenderedNote>,
    duration: Double,
    private val clicks: List<Pair<Double, Boolean>>,
    private val microphone: File?,
    began: Double,
) : Samples {
    private val played = Performance(notes)
    private val offset = (began * SAMPLE_RATE).roundToInt()
    override val frames: Int = max(((duration + 1.0) * SAMPLE_RATE).roundToInt(), 1)

    override fun blocks(size: Int, take: (block: FloatArray, count: Int) -> Unit) {
        val recording = microphone?.let { RandomAccessFile(it, "r") }
        try {
            val heard = recording?.let { max((it.length() - WavWriter.HEADER) / 2, 0L).toInt() } ?: 0
            val mix = FloatArray(size)
            var from = 0
            fun give(notes: FloatArray?, found: Int) {
                val count = min(size, frames - from)
                if (count <= 0) return
                for (i in 0 until count) mix[i] = if (notes != null && i < found) notes[i] else 0f
                addClicks(mix, from, from + count)
                if (recording != null) addRecording(mix, from, from + count, recording, heard)
                for (i in 0 until count) mix[i] = mix[i].coerceIn(-1f, 1f)
                take(mix, count)
                from += count
            }
            played.blocks(size) { block, count -> give(block, count) }
            while (from < frames) give(null, 0) // the take may go on after its last note
        } finally {
            recording?.close()
        }
    }

    private fun addClicks(mix: FloatArray, from: Int, to: Int) {
        val long = (0.04 * SAMPLE_RATE).toInt()
        for ((moment, accent) in clicks) {
            val start = (moment * SAMPLE_RATE).roundToInt()
            val hertz = if (accent) 1568.0 else 1046.5
            val gain = if (accent) 0.9 else 0.6
            for (n in max(from - start, 0) until min(long, to - start)) {
                val time = n.toDouble() / SAMPLE_RATE
                mix[start + n - from] += (gain * sin(2 * PI * hertz * time) * exp(-time / 0.006)).toFloat()
            }
        }
    }

    private fun addRecording(mix: FloatArray, from: Int, to: Int, recording: RandomAccessFile, heard: Int) {
        val first = max(max(-offset, 0), from - offset)
        val last = min(min(heard, frames - offset), to - offset)
        if (first >= last) return
        val bytes = ByteArray((last - first) * 2)
        recording.seek(WavWriter.HEADER + first * 2L)
        recording.readFully(bytes)
        val samples = ByteBuffer.wrap(bytes).order(ByteOrder.LITTLE_ENDIAN)
        for (n in first until last) mix[offset + n - from] += samples.short / 32767f
    }
}

/** The take's sound the core describes (`recording_sound`). */
fun takeSound(sound: JSONObject): Samples {
    val rows = sound.getJSONArray("notes")
    val notes = (0 until rows.length()).map {
        val row = rows.getJSONArray(it)
        RenderedNote(row.getDouble(0), row.getDouble(1), row.getInt(2), row.getInt(3))
    }
    val ticks = sound.getJSONArray("clicks")
    val clicks = (0 until ticks.length()).map {
        ticks.getJSONArray(it).let { row -> row.getDouble(0) to row.getBoolean(1) }
    }
    val recording = sound.getString("microphone")
    return TakeMix(
        notes, sound.getDouble("duration"), clicks,
        if (recording.isEmpty()) null else File(recording),
        if (recording.isEmpty()) 0.0 else sound.getDouble("offset"),
    )
}
