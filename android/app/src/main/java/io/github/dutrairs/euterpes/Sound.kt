package io.github.dutrairs.euterpes

import android.media.AudioAttributes
import android.media.AudioFormat
import android.media.AudioTrack
import android.util.Log
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.json.JSONObject
import java.io.File
import java.nio.ByteBuffer
import java.nio.ByteOrder
import kotlin.math.PI
import kotlin.math.exp
import kotlin.math.floor
import kotlin.math.pow
import kotlin.math.sin

const val SAMPLE_RATE = 44100

/**
 * A stream of sound made as it plays, on a thread of its own: the metronome's clicks and the
 * tuner's tone. Subclasses fill blocks of samples; [muted] silences every stream at once, as the
 * desktop's speaker button does.
 */
abstract class SoundStream {
    /**
     * One run of the stream: its thread goes on while its own flag is up. A flag shared with the
     * run after it would let a thread still writing when closed see it up again, and play on.
     */
    private class Run {
        @Volatile var on = true
    }

    private var run: Run? = null
    protected var track: AudioTrack? = null

    /** Fill [block] (samples from -1 to 1) for the frames from [first] on. */
    protected abstract fun render(block: FloatArray, first: Long)

    val playing: Boolean get() = run?.on == true

    /**
     * Whether nothing sounds now. A stream silent for [IDLE_SECONDS] ends by itself, as an open
     * one keeps the phone's audio awake; the next sound opens it again. What ends the silence is
     * changed under this stream's lock, before [open], so no sound falls between the two.
     */
    protected open val silent: Boolean get() = false

    protected fun open() {
        if (playing) return
        val size = AudioTrack.getMinBufferSize(
            SAMPLE_RATE, AudioFormat.CHANNEL_OUT_MONO, AudioFormat.ENCODING_PCM_16BIT,
        ).coerceAtLeast(BLOCK * 4)
        val made = AudioTrack.Builder()
            .setAudioAttributes(
                AudioAttributes.Builder()
                    .setUsage(AudioAttributes.USAGE_MEDIA)
                    .setContentType(AudioAttributes.CONTENT_TYPE_MUSIC)
                    .build(),
            )
            .setAudioFormat(
                AudioFormat.Builder()
                    .setSampleRate(SAMPLE_RATE)
                    .setEncoding(AudioFormat.ENCODING_PCM_16BIT)
                    .setChannelMask(AudioFormat.CHANNEL_OUT_MONO)
                    .build(),
            )
            .setBufferSizeInBytes(size)
            .setTransferMode(AudioTrack.MODE_STREAM)
            .setPerformanceMode(AudioTrack.PERFORMANCE_MODE_LOW_LATENCY)
            .build()
        track = made
        val mine = Run()
        run = mine
        made.play()
        Thread({ pump(made, mine) }, "euterpes-sound").apply {
            priority = Thread.MAX_PRIORITY
            start()
        }
    }

    private fun pump(made: AudioTrack, mine: Run) {
        val block = FloatArray(BLOCK)
        val samples = ShortArray(BLOCK)
        var frame = 0L
        var quiet = 0 // frames in a row with nothing to sound
        while (mine.on) {
            render(block, frame)
            val gain = if (muted) 0f else 1f
            for (i in 0 until BLOCK) {
                samples[i] = (block[i].coerceIn(-1f, 1f) * gain * Short.MAX_VALUE).toInt().toShort()
            }
            if (made.write(samples, 0, BLOCK) < 0) mine.on = false // the track is gone
            frame += BLOCK
            quiet = if (silent) quiet + BLOCK else 0
            if (quiet >= IDLE_SECONDS * SAMPLE_RATE) synchronized(this) { if (silent) mine.on = false }
        }
        made.stop()
        made.release()
    }

    /** Stop the sound and let its thread end. */
    open fun close() {
        run?.on = false
        run = null
        track = null
    }

    /** Frames the speaker has played since the stream opened. */
    protected fun playedFrames(): Long = track?.playbackHeadPosition?.toLong() ?: 0L

    companion object {
        const val BLOCK = 512

        /** How long a stream with nothing to sound stays open. */
        private const val IDLE_SECONDS = 5

        @Volatile var muted = false
    }
}

/**
 * Where the pendulum is: clicks gone by with a fraction, the beat in its bar, its accent, and how
 * many clicks a whole bar has there.
 */
data class Swing(val beats: Double, val beat: Int, val accent: Boolean, val perBar: Int)

/** A click of the score's metronome: when in the file, whether accented, its beat, the bar's beats. */
class ScoreClick(val seconds: Double, val accent: Boolean, val beat: Int, val perBar: Int)

/**
 * The pendulum over the score's clicks, whatever their spacing, as the desktop's
 * (euterpes/core/metronome.py); null with fewer than two.
 */
fun swingAt(clicks: List<ScoreClick>, seconds: Double): Swing? {
    if (clicks.size < 2) return null
    val found = clicks.binarySearchBy(seconds) { it.seconds }
    val last = if (found >= 0) found else -found - 2
    val index = last.coerceIn(0, clicks.size - 2)
    val start = clicks[index].seconds
    val end = clicks[index + 1].seconds
    val fraction = if (end > start) (seconds - start) / (end - start) else 0.0
    val click = clicks[last.coerceAtLeast(0)]
    return Swing(index + fraction, click.beat, click.accent, click.perBar)
}

/**
 * The metronome's clicks, as the desktop sounds them (euterpes/dsp/click.py): a sine burst that
 * dies away in a few milliseconds, higher and louder on an accented first beat.
 */
class Metronome : SoundStream() {
    @Volatile var perMinute = 90.0
        private set
    @Volatile var beatsPerBar = 4
        private set
    @Volatile var accentFirst = true
        private set

    private val accentClick = click(1568.0, 0.9)
    private val plainClick = click(1046.5, 0.6)

    /** Start ticking at a tempo, or start again from the first beat with new settings. */
    fun start(perMinute: Int, beatsPerBar: Int, accentFirst: Boolean) =
        start(perMinute.toDouble(), beatsPerBar, accentFirst)

    /**
     * The same at a tempo that need not be whole: a recording in 2/2 at 81 crotchets a minute
     * clicks 40.5 minims.
     */
    fun start(perMinute: Double, beatsPerBar: Int, accentFirst: Boolean) {
        close()
        this.perMinute = perMinute
        this.beatsPerBar = beatsPerBar
        this.accentFirst = accentFirst
        open()
    }

    private val period: Double get() = 60.0 * SAMPLE_RATE / perMinute

    override fun render(block: FloatArray, first: Long) {
        val period = period
        for (i in block.indices) {
            val frame = first + i
            val number = floor(frame / period).toLong()
            val offset = (frame - floor(number * period)).toInt()
            val accented = accentFirst && number % beatsPerBar == 0L
            val sound = if (accented) accentClick else plainClick
            block[i] = if (offset < sound.size) sound[offset] else 0f
        }
    }

    /**
     * Where the pendulum is seen, by what the speaker has played, [late] seconds behind it so it
     * swings with the clicks heard; null when stopped.
     */
    fun swing(late: Float = 0f): Swing? {
        if (!playing) return null
        val beats = ((playedFrames() - late * SAMPLE_RATE) / period).coerceAtLeast(0.0)
        val index = (floor(beats).toLong() % beatsPerBar).toInt()
        return Swing(beats, index + 1, accentFirst && index == 0, beatsPerBar)
    }

    /** Seconds of clicks the speaker has played since they started. */
    fun heard(): Double = playedFrames().toDouble() / SAMPLE_RATE

    private fun click(frequency: Double, gain: Double): FloatArray {
        val length = (CLICK_SECONDS * SAMPLE_RATE).toInt()
        return FloatArray(length) {
            val time = it.toDouble() / SAMPLE_RATE
            (gain * sin(2 * PI * frequency * time) * exp(-time / DECAY_SECONDS)).toFloat()
        }
    }

    private companion object {
        const val CLICK_SECONDS = 0.04
        const val DECAY_SECONDS = 0.006
    }
}

/**
 * The on-screen keys' notes in the chosen soundfont, as `key_sounds` renders them: one note every
 * [step] semitones from [low], each [span] samples long at [rate] samples a second.
 */
class KeyBank(val samples: ShortArray, val rate: Int, val low: Int, val step: Int, val count: Int, val span: Int) {
    companion object {
        /** The bank `key_sounds` described, its WAV file read in full (about 5 MB). */
        fun read(about: JSONObject): KeyBank {
            val bytes = File(about.getString("file")).readBytes()
            val buffer = ByteBuffer.wrap(bytes).order(ByteOrder.LITTLE_ENDIAN)
            var at = 12 // past "RIFF", the size and "WAVE": the chunks, to the samples'
            while (at + 8 <= bytes.size) {
                val name = String(bytes, at, 4, Charsets.US_ASCII)
                val size = buffer.getInt(at + 4)
                if (name == "data") {
                    val samples = ShortArray(minOf(size, bytes.size - at - 8) / 2)
                    buffer.position(at + 8)
                    buffer.asShortBuffer().get(samples)
                    return KeyBank(
                        samples, about.getInt("rate"), about.getInt("low"), about.getInt("step"),
                        about.getInt("count"), about.getInt("span"),
                    )
                }
                at += 8 + size + (size and 1)
            }
            throw java.io.IOException("No samples in ${about.getString("file")}")
        }
    }
}

/**
 * Which sound the on-screen keys play: the chosen soundfont's, once its notes are rendered
 * ([Core.keySounds], kept for the next time), else the built-in one. Changed from the main thread.
 */
object KeySounds {
    @Volatile var bank: KeyBank? = null
        private set
    private var wanted: Pair<String, String>? = null

    /** Play the keys in [font]'s [preset], or in the built-in sound when [font] is null. */
    fun use(font: File?, preset: String, folder: File, scope: CoroutineScope) {
        val key = font?.let { it.path to preset }
        if (key == wanted) return
        wanted = key
        bank = null // the built-in sound until the new one is ready: the old one is another's
        if (key == null) return
        scope.launch {
            val about = runCatching { JSONObject(Core.keySounds(folder.path, key.first, key.second)) }
                .getOrElse { error -> Log.w(TAG, "The keys' sound could not be rendered", error); return@launch }
            if (about.has("error")) {
                Log.w(TAG, "The keys' sound could not be rendered: ${about.getString("error")}")
                return@launch
            }
            val read = withContext(Dispatchers.IO) {
                runCatching { KeyBank.read(about) }.onFailure { Log.w(TAG, "The keys' sound could not be read", it) }.getOrNull()
            }
            if (wanted == key) bank = read
        }
    }

    private const val TAG = "Euterpes"
}

/**
 * The notes played on the on-screen piano, sounded at once. In the chosen soundfont when its
 * notes are ready ([KeySounds]): the nearest rendered note, shifted to the key's pitch, fading
 * quickly once let go. Else each a few soft harmonics that fade in quickly, die away slowly
 * while held and quickly once let go.
 */
class Voices : SoundStream() {
    private class Voice(val pitch: Int, val step: Double, val bank: KeyBank?) {
        var phase = 0.0
        var gain = 0.0
        var struck = false

        /** For a soundfont's note: where in its rendered note, and how fast to go through it. */
        var place = 0.0
        val start: Int
        val rate: Double

        init {
            if (bank != null) {
                val nearest = ((pitch - bank.low + bank.step / 2) / bank.step).coerceIn(0, bank.count - 1)
                start = nearest * bank.span
                rate = 2.0.pow((pitch - bank.low - nearest * bank.step) / 12.0) * bank.rate / SAMPLE_RATE
                gain = 1.0
            } else {
                start = 0
                rate = 0.0
            }
        }

        @Volatile var released = false
    }

    private val sounding = java.util.concurrent.CopyOnWriteArrayList<Voice>()

    fun noteOn(pitch: Int) {
        noteOff(pitch)
        val hertz = 440.0 * 2.0.pow((pitch - 69) / 12.0)
        val voice = Voice(pitch, 2 * PI * hertz / SAMPLE_RATE, KeySounds.bank)
        synchronized(this) { sounding += voice }
        open()
    }

    override val silent: Boolean get() = sounding.isEmpty()

    fun noteOff(pitch: Int) {
        for (voice in sounding) if (voice.pitch == pitch) voice.released = true
    }

    /** A soundfont's note: its rendered samples, shifted, faded once let go. */
    private fun sample(voice: Voice, bank: KeyBank, block: FloatArray, let: Double) {
        val last = bank.span - 2
        for (i in block.indices) {
            val at = voice.place.toInt()
            if (at > last || voice.gain < SILENT) {
                sounding.remove(voice)
                return
            }
            val fraction = voice.place - at
            val a = bank.samples[voice.start + at]
            val b = bank.samples[voice.start + at + 1]
            block[i] += (voice.gain * SAMPLED * (a + (b - a) * fraction) / 32768.0).toFloat()
            voice.place += voice.rate
            if (voice.released) voice.gain *= let
        }
    }

    override fun render(block: FloatArray, first: Long) {
        block.fill(0f)
        val attack = LEVEL / (ATTACK_SECONDS * SAMPLE_RATE)
        val held = SILENT.pow(1.0 / (HELD_SECONDS * SAMPLE_RATE))
        val let = SILENT.pow(1.0 / (RELEASE_SECONDS * SAMPLE_RATE))
        for (voice in sounding) {
            val bank = voice.bank
            if (bank != null) {
                sample(voice, bank, block, let)
                continue
            }
            for (i in block.indices) {
                if (!voice.struck && !voice.released) {
                    voice.gain += attack
                    if (voice.gain >= LEVEL) voice.struck = true
                } else {
                    voice.gain *= if (voice.released) let else held
                }
                val wave = sin(voice.phase) + 0.35 * sin(2 * voice.phase) + 0.15 * sin(3 * voice.phase)
                block[i] += (voice.gain * wave / 1.5).toFloat()
                voice.phase = (voice.phase + voice.step) % (2 * PI)
            }
            if ((voice.struck || voice.released) && voice.gain < LEVEL * SILENT) sounding.remove(voice)
        }
    }

    override fun close() {
        super.close()
        sounding.clear()
    }

    private companion object {
        const val LEVEL = 0.22
        const val SAMPLED = 0.9
        const val ATTACK_SECONDS = 0.008
        const val HELD_SECONDS = 4.0
        const val RELEASE_SECONDS = 0.15
        const val SILENT = 1e-3
    }
}

/**
 * The tuner's reference tone, as the desktop makes it (euterpes/dsp/tone.py): a fundamental with
 * a few soft harmonics, fading in and out so it never clicks; struck, it dies away.
 */
class ReferenceTone : SoundStream() {
    @Volatile private var frequency = 440.0
    @Volatile private var target = 0.0
    @Volatile private var decay = 1.0
    private var gain = 0.0
    private var phase = 0.0

    /** Sound a frequency until [stop], or move a sounding tone to it. */
    fun play(hertz: Double) {
        synchronized(this) {
            frequency = hertz
            decay = 1.0
            target = LEVEL
        }
        open()
    }

    /** Sound a frequency once, dying away as a plucked string does. */
    fun strike(hertz: Double) {
        synchronized(this) {
            frequency = hertz
            gain = LEVEL
            target = LEVEL
            decay = SILENT.pow(1.0 / (STRIKE_SECONDS * SAMPLE_RATE))
        }
        open()
    }

    /** Fade the tone out. */
    fun stop() {
        target = 0.0
        decay = 1.0
    }

    override fun render(block: FloatArray, first: Long) {
        val step = 2 * PI * frequency / SAMPLE_RATE
        val fade = LEVEL / (FADE_SECONDS * SAMPLE_RATE)
        val partials = PARTIALS.withIndex().filter { (frequency * (it.index + 1)) < SAMPLE_RATE * 0.45 }
        val total = partials.sumOf { it.value }
        for (i in block.indices) {
            if (decay < 1.0) {
                gain *= decay
                target = gain
            } else if (gain < target) {
                gain = minOf(gain + fade, target)
            } else if (gain > target) {
                gain = maxOf(gain - fade, target)
            }
            var sample = 0.0
            for ((index, weight) in partials) sample += weight * sin(phase * (index + 1))
            block[i] = (gain * sample / total).toFloat()
            phase = (phase + step) % (2 * PI)
        }
    }

    /** Whether a held tone sounds (or is fading out). */
    val sounding: Boolean get() = playing && (target > 0.0 || gain > INAUDIBLE)

    override val silent: Boolean get() = target <= INAUDIBLE && gain <= INAUDIBLE

    private companion object {
        const val LEVEL = 0.25
        const val FADE_SECONDS = 0.03
        const val STRIKE_SECONDS = 2.5
        const val SILENT = 1e-3
        const val INAUDIBLE = 1e-4
        val PARTIALS = listOf(1.0, 0.45, 0.25, 0.12)
    }
}
