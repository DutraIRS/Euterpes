package io.github.dutrairs.euterpes

import android.media.MediaCodec
import android.media.MediaExtractor
import android.media.MediaFormat
import java.io.File
import java.io.IOException
import java.nio.ByteOrder

/**
 * The recordings Import listens to on the phone, by their endings. The desktop decodes them
 * with miniaudio, which has no Android build; here Android's own decoders turn each into a
 * mono 16-bit WAV beside it, which the core then listens to as the desktop listens to a WAV
 * (`euterpes/adapters/sound_files.py`).
 */
val RECORDING_ENDINGS = setOf("wav", "mp3", "flac", "ogg", "oga", "opus", "m4a", "aac", "amr", "3gp")

/** The longest stretch of a recording decoded, in seconds: the desktop's twenty minutes. */
private const val LONGEST = 20 * 60

/** How long the decoder is waited for at each step, in microseconds. */
private const val WAIT = 10_000L

/**
 * Decode [source] into a mono 16-bit WAV file [target] at the recording's own rate: its first
 * audio track, its channels mixed, its first twenty minutes.
 *
 * @throws IOException If it holds no sound Android can decode.
 */
fun decodeToWav(source: File, target: File) {
    val extractor = MediaExtractor()
    try {
        extractor.setDataSource(source.absolutePath)
        val track = (0 until extractor.trackCount).firstOrNull {
            extractor.getTrackFormat(it).getString(MediaFormat.KEY_MIME)?.startsWith("audio/") == true
        } ?: throw IOException("${source.name} holds no sound")
        extractor.selectTrack(track)
        val format = extractor.getTrackFormat(track)
        val codec = MediaCodec.createDecoderByType(format.getString(MediaFormat.KEY_MIME)!!)
        try {
            codec.configure(format, null, null, 0)
            codec.start()
            decodeTrack(extractor, codec, format, target)
        } finally {
            codec.release()
        }
    } catch (error: IllegalStateException) {
        throw IOException("${source.name} cannot be decoded", error)
    } catch (error: IllegalArgumentException) {
        throw IOException("${source.name} cannot be decoded", error)
    } finally {
        extractor.release()
    }
}

private fun decodeTrack(extractor: MediaExtractor, codec: MediaCodec, format: MediaFormat, target: File) {
    var rate = format.getInteger(MediaFormat.KEY_SAMPLE_RATE)
    var channels = format.getInteger(MediaFormat.KEY_CHANNEL_COUNT)
    var floats = false
    var writer: WavWriter? = null
    val info = MediaCodec.BufferInfo()
    var fed = false
    var written = 0L
    try {
        while (true) {
            if (!fed) {
                val slot = codec.dequeueInputBuffer(WAIT)
                if (slot >= 0) {
                    val size = extractor.readSampleData(codec.getInputBuffer(slot)!!, 0)
                    if (size < 0) {
                        codec.queueInputBuffer(slot, 0, 0, 0, MediaCodec.BUFFER_FLAG_END_OF_STREAM)
                        fed = true
                    } else {
                        codec.queueInputBuffer(slot, 0, size, extractor.sampleTime, 0)
                        extractor.advance()
                    }
                }
            }
            val slot = codec.dequeueOutputBuffer(info, WAIT)
            if (slot == MediaCodec.INFO_OUTPUT_FORMAT_CHANGED) {
                val out = codec.outputFormat
                rate = out.getInteger(MediaFormat.KEY_SAMPLE_RATE)
                channels = out.getInteger(MediaFormat.KEY_CHANNEL_COUNT)
                floats = out.containsKey(MediaFormat.KEY_PCM_ENCODING) &&
                    out.getInteger(MediaFormat.KEY_PCM_ENCODING) == android.media.AudioFormat.ENCODING_PCM_FLOAT
                continue
            }
            if (slot < 0) continue
            val wav = writer ?: WavWriter(target, rate).also { writer = it }
            val buffer = codec.getOutputBuffer(slot)!!.order(ByteOrder.LITTLE_ENDIAN)
            buffer.position(info.offset)
            buffer.limit(info.offset + info.size)
            val frames = info.size / (channels * if (floats) 4 else 2)
            val mono = ShortArray(frames)
            for (i in 0 until frames) {
                var sum = 0f
                repeat(channels) { sum += if (floats) buffer.float else buffer.short / 32768f }
                mono[i] = (sum / channels * 32767f).coerceIn(-32768f, 32767f).toInt().toShort()
            }
            codec.releaseOutputBuffer(slot, false)
            val room = (LONGEST.toLong() * rate - written).coerceAtLeast(0).toInt()
            wav.write(mono, minOf(frames, room))
            written += minOf(frames, room)
            if (info.flags and MediaCodec.BUFFER_FLAG_END_OF_STREAM != 0 || room <= frames) break
        }
    } finally {
        (writer ?: WavWriter(target, rate)).close()
    }
}
