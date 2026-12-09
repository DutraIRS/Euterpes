package io.github.dutrairs.euterpes

import android.annotation.SuppressLint
import android.media.AudioFormat
import android.media.AudioRecord
import android.media.MediaRecorder
import android.os.SystemClock
import kotlin.math.abs
import kotlin.math.log2
import kotlin.math.roundToInt
import kotlin.math.sqrt

/**
 * Pitch tracking with the YIN method, as the desktop's (euterpes/dsp/pitch.py): the period of a
 * sound is the shift at which it looks most like itself. One voice at a time, robust to the loud
 * overtones that fool a simple spectrum peak. The same frame, threshold, range and silence level.
 */
class YinTracker(
    val sampleRate: Int = SAMPLE_RATE,
    private val frame: Int = FRAME,
    private val threshold: Double = THRESHOLD,
    lowest: Double = LOWEST,
    highest: Double = HIGHEST,
) {
    private val longest = minOf((sampleRate / lowest).toInt(), frame / 2)
    private val shortest = maxOf((sampleRate / highest).toInt(), 2)
    private val curve = DoubleArray(longest + 1)

    /** The pitch in hertz of one frame of [frame] samples, or null; and its root mean square level. */
    fun analyse(samples: FloatArray): Pair<Double?, Double> {
        var power = 0.0
        for (sample in samples) power += sample * sample
        val level = sqrt(power / samples.size)
        if (level < SILENCE) return null to level
        val period = period(samples) ?: return null to level
        return sampleRate / period to level
    }

    /**
     * The first dip under the threshold of YIN's cumulative mean normalised difference, refined
     * between samples. The curve is made only as far as that dip: a shift's value rests on the
     * shorter shifts alone, and most sounds repeat long before the longest period looked for.
     */
    private fun period(samples: FloatArray): Double? {
        val window = samples.size - longest
        var running = 0.0
        var made = 0
        curve[0] = 1.0
        fun at(wanted: Int): Double {
            while (made < wanted) {
                val shift = ++made
                var sum = 0.0
                for (j in 0 until window) {
                    val step = samples[j] - samples[j + shift]
                    sum += step * step
                }
                running += sum
                curve[shift] = if (running > 0) sum * shift / running else 1.0
            }
            return curve[wanted]
        }
        var shift = (shortest until longest).firstOrNull { at(it) < threshold } ?: return null
        while (shift + 1 < longest && at(shift + 1) < curve[shift]) shift++
        val before = curve[shift - 1]
        val here = curve[shift]
        val after = at(shift + 1)
        val bend = before - 2 * here + after
        val step = if (bend > 0) (before - after) / (2 * bend) else 0.0
        return shift + step.coerceIn(-1.0, 1.0)
    }

    companion object {
        /** Samples analysed at once: about 58 ms, enough to find a period of 40 Hz. */
        const val FRAME = 2560

        /** How unlike itself a sound may be at its period and still have a pitch. */
        const val THRESHOLD = 0.15

        /** The lowest and highest pitches looked for, in hertz. */
        const val LOWEST = 40.0
        const val HIGHEST = 4300.0

        /** Frames quieter than this root mean square level have no pitch. */
        const val SILENCE = 0.005
    }
}

/** What the tuner shows: the note heard (or the one compared with) and how many cents off. */
data class TunerReading(val frequency: Double, val midi: Int, val cents: Double, val name: String, val octave: Int)

private val SharpNames = listOf("C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A", "A♯", "B")

/** The ways of naming notes Options offers (euterpes/core/naming.py). */
const val LETTERS = "letters"
const val GERMAN = "german"
const val SOLFEGE = "solfege"

/** How notes are named, as Options chose: [LETTERS], [GERMAN] or [SOLFEGE]. */
@Volatile var Naming = LETTERS

private val Syllables = mapOf(
    'C' to "Do", 'D' to "Re", 'E' to "Mi", 'F' to "Fa", 'G' to "Sol", 'A' to "La", 'B' to "Si",
)

/**
 * A note's name written in letters (`C`, `F♯4`, `B♭`), in the naming system chosen: `Fa♯4` in
 * solfège; in German letters `H` for B and `B` for B♭. Anything else is left as it is.
 */
fun named(text: String, system: String = Naming): String {
    if (text.isEmpty() || text[0] !in Syllables || (text.length > 1 && text[1].isLetter())) return text
    return when (system) {
        SOLFEGE -> Syllables.getValue(text[0]) + text.substring(1)
        GERMAN -> when {
            text[0] != 'B' -> text
            text.startsWith("B♭") -> "B" + text.substring(2)
            else -> "H" + text.substring(1)
        }
        else -> text
    }
}

/** The name of a MIDI note without its octave, in the system chosen. */
private fun nameOf(midi: Int): String = named(SharpNames[midi.mod(12)])

/** The MIDI number of a frequency, with a fraction, at a tuning of A4 (euterpes/core/tuning.py). */
fun midiOf(frequency: Double, reference: Double): Double = 69 + 12 * log2(frequency / reference)

/** The nearest note to a frequency and how far from it the frequency is, -50 to 50 cents. */
fun readingOf(frequency: Double, reference: Double): TunerReading {
    val exact = midiOf(frequency, reference)
    val nearest = exact.roundToInt()
    return TunerReading(frequency, nearest, (exact - nearest) * 100, nameOf(nearest), nearest / 12 - 1)
}

/** How far a frequency is from one chosen note: not folded, so a whole tone low reads -200. */
fun readingAgainst(frequency: Double, target: Int, reference: Double): TunerReading =
    TunerReading(frequency, target, (midiOf(frequency, reference) - target) * 100, nameOf(target), target / 12 - 1)

/** A note within this many cents of its target counts as in tune. */
const val IN_TUNE_CENTS = 5.0

/** A frame heard: when it began (the clock of elapsedRealtimeNanos), its pitch and level. */
class MicFrame(val at: Long, val frequency: Double?, val level: Double)

/**
 * The microphone, heard on a thread of its own: every [HOP] samples the last frame is tracked,
 * and the newest pitch is left for the screen to take on its next frame. Nothing is kept or
 * sent anywhere; the sound is gone once analysed.
 */
class Microphone {
    /**
     * One run of listening: its thread goes on while its own flag is up. A flag shared with the
     * run after it would let a thread still reading when stopped see it up again, and go on.
     */
    private class Run {
        @Volatile var on = true
    }

    @Volatile private var run: Run? = null

    /** Frames tracked since listening started, and the pitch of the newest (null in silence). */
    @Volatile var frames = 0L
        private set
    @Volatile var latest: Double? = null
        private set

    val listening: Boolean get() = run?.on == true

    private val kept = java.util.concurrent.ConcurrentLinkedQueue<MicFrame>()

    @Volatile private var writer: WavWriter? = null

    /** Write all that is heard from now on to a recording, or stop writing with null. */
    fun writeTo(recording: WavWriter?) {
        writer = recording
    }

    /** The frames heard since the last call, oldest first; at most the last few seconds'. */
    fun drain(): List<MicFrame> = generateSequence { kept.poll() }.toList()

    /** Start listening; false when the microphone could not be opened. */
    @SuppressLint("MissingPermission") // the caller asks for the permission first
    fun start(): Boolean {
        if (listening) return true
        val minimum = AudioRecord.getMinBufferSize(
            SAMPLE_RATE, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT,
        )
        if (minimum <= 0) return false
        val record = try {
            AudioRecord(
                MediaRecorder.AudioSource.MIC, SAMPLE_RATE, AudioFormat.CHANNEL_IN_MONO,
                AudioFormat.ENCODING_PCM_16BIT, maxOf(minimum, YinTracker.FRAME * 4),
            )
        } catch (_: Exception) {
            return false
        }
        if (record.state != AudioRecord.STATE_INITIALIZED) {
            record.release()
            return false
        }
        val mine = Run()
        run = mine
        frames = 0
        latest = null
        kept.clear()
        record.startRecording()
        Thread({ hear(record, mine) }, "euterpes-microphone").start()
        return true
    }

    private fun hear(record: AudioRecord, mine: Run) {
        val tracker = YinTracker() // its own: the thread before may still be on its last frame
        val block = ShortArray(HOP)
        val frame = FloatArray(YinTracker.FRAME)
        var filled = 0
        while (mine.on) {
            val read = record.read(block, 0, HOP)
            if (run.let { it != null && it !== mine }) break // listening anew: this is no one's
            if (read < 0) { // the microphone is gone: to read again would only spin
                mine.on = false
                break
            }
            if (read == 0) continue
            writer?.write(block, read)
            // Slide the frame along by what was read and append it.
            System.arraycopy(frame, read, frame, 0, frame.size - read)
            for (i in 0 until read) frame[frame.size - read + i] = block[i] / 32768f
            filled = minOf(filled + read, frame.size)
            if (filled < frame.size) continue
            val (pitch, level) = tracker.analyse(frame)
            latest = pitch
            frames++
            val began = SystemClock.elapsedRealtimeNanos() - YinTracker.FRAME * 1_000_000_000L / SAMPLE_RATE
            kept.add(MicFrame(began, pitch, level))
            while (kept.size > KEPT) kept.poll() // nothing takes them while only the tuner listens
        }
        record.stop()
        record.release()
    }

    /** Stop listening and let the microphone go. */
    fun stop() {
        run?.on = false
        run = null
        latest = null
    }

    companion object {
        /** Samples between two analyses: a pitch about 43 times a second. */
        const val HOP = 1024

        /** The most frames kept for practice between two of its ticks: about three seconds. */
        const val KEPT = 128
    }
}

/** How far the needle moves towards a new reading at each frame: steady, but quick. */
const val EASING = 0.35

/** Frames of silence before the last note fades from the display. */
const val HOLD_FRAMES = 20

/** Whether a reading is in tune, by the eased needle the gauge shows. */
fun inTune(needle: Double) = abs(needle) <= IN_TUNE_CENTS
