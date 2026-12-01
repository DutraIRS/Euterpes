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
        private const val HEADER = 44

        /** A take stops growing after half an hour, as on the desktop. */
        private const val LIMIT = 30 * 60 * SAMPLE_RATE

        /** The samples of a WAV file this class wrote, from -1 to 1. */
        fun read(file: File): FloatArray {
            val bytes = file.readBytes()
            if (bytes.size <= HEADER) return FloatArray(0)
            val body = ByteBuffer.wrap(bytes, HEADER, bytes.size - HEADER).order(ByteOrder.LITTLE_ENDIAN)
            return FloatArray((bytes.size - HEADER) / 2) { body.short / 32767f }
        }
    }
}

/**
 * A take's whole sound, as the desktop mixes it (euterpes/dsp/take_mix.py): the notes and clicks
 * once more, and over them the microphone's recording from where it began.
 */
fun takeSound(sound: JSONObject): FloatArray {
    val rows = sound.getJSONArray("notes")
    val notes = (0 until rows.length()).map {
        val row = rows.getJSONArray(it)
        RenderedNote(row.getDouble(0), row.getDouble(1), row.getInt(2), row.getInt(3))
    }
    val length = ((sound.getDouble("duration") + 1.0) * SAMPLE_RATE).roundToInt()
    val played = Renderer.render(notes)
    val mix = FloatArray(max(length, 1)) { if (it < played.size) played[it] else 0f }
    val clicks = sound.getJSONArray("clicks")
    for (i in 0 until clicks.length()) {
        val click = clicks.getJSONArray(i)
        val accent = click.getBoolean(1)
        val start = (click.getDouble(0) * SAMPLE_RATE).roundToInt()
        val hertz = if (accent) 1568.0 else 1046.5
        val gain = if (accent) 0.9 else 0.6
        for (n in 0 until (0.04 * SAMPLE_RATE).toInt()) {
            if (start + n !in mix.indices) continue
            val time = n.toDouble() / SAMPLE_RATE
            mix[start + n] += (gain * sin(2 * PI * hertz * time) * exp(-time / 0.006)).toFloat()
        }
    }
    val recording = sound.getString("microphone")
    if (recording.isNotEmpty()) {
        val heard = WavWriter.read(File(recording))
        val offset = (sound.getDouble("offset") * SAMPLE_RATE).roundToInt()
        for (n in max(-offset, 0) until min(heard.size, mix.size - offset)) mix[offset + n] += heard[n]
    }
    for (i in mix.indices) mix[i] = mix[i].coerceIn(-1f, 1f)
    return mix
}
