package io.github.dutrairs.euterpes

import android.content.Context
import android.os.SystemClock
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import org.json.JSONArray
import org.json.JSONObject

/** The time signatures a recording can be in, as the desktop's window offers them. */
val RECORD_METRES = listOf(2 to 4, 3 to 4, 4 to 4, 5 to 4, 6 to 8, 9 to 8, 12 to 8, 2 to 2)

/** The note values a recording's rhythm can be rounded to, by their lower number: 1/8, 1/16, 1/32. */
val RECORD_GRIDS = listOf(8, 16, 32)

/**
 * A recording's clock, which the core is told of with every call, in seconds. With the metronome
 * it is what the speaker has played of the clicks, from [origin], the clock's time of the first
 * click: a note is placed against the clicks as they were heard when it was played. Without the
 * metronome it counts from [began]. Moments are given on the clock of elapsedRealtimeNanos.
 */
internal class RecordClock(private val origin: Double, private val began: Long, private val clicking: Boolean) {
    /** The clock's time of the moment [at], worked out at [now], when [heard] seconds of clicks had played. */
    fun at(at: Long, now: Long, heard: Double): Double =
        if (clicking) origin + heard - (now - at) / 1e9 else (at - began) / 1e9
}

/**
 * Recording into notation, as the desktop's Record: a piece played on the on-screen keys, a MIDI
 * keyboard or the microphone, against the metronome, is written down by the core and opened as a
 * new score (`euterpes.mobile_recording`, over the desktop's own recorder and notation).
 *
 * The app sounds the clicks and the notes, so it keeps the time and tells the core of it with
 * every call: with the metronome a note is placed by what the speaker had played of the clicks,
 * less the input delay measured in Practice ([PracticeRun.delayMs]). Notes are kept in memory
 * only, and the microphone is open only while recording; the score written from them is unsaved
 * until the player saves it, [AppState] keeping a draft of it meanwhile.
 */
class Recorder(
    private val state: AppState,
    private val context: Context,
    private val scope: CoroutineScope,
) : PianoKeys {
    private val preferences = context.getSharedPreferences("euterpes", Context.MODE_PRIVATE)

    private fun keep(edit: android.content.SharedPreferences.Editor.() -> Unit) {
        preferences.edit().apply(edit).apply()
    }

    /** Whether the window is open. */
    var open by mutableStateOf(false)
        private set

    // The choices, kept between runs -------------------------------------------------------------

    /** What is played on: "keys", "mic", or "midi:" and a keyboard's name, as in Practice. */
    var input by mutableStateOf(preferences.getString("record input", null) ?: PracticeRun.KEYS_INPUT)
        private set

    /** Crotchets a minute, as a tempo mark is written. */
    var tempo by mutableIntStateOf(preferences.getInt("record tempo", DEFAULT_TEMPO).coerceIn(SLOWEST, FASTEST))
        private set

    /** The time signature, by its place in [RECORD_METRES]. */
    var metre by mutableIntStateOf(
        preferences.getInt("record metre", RECORD_METRES.indexOf(4 to 4)).coerceIn(RECORD_METRES.indices),
    )
        private set

    /** The note value positions are rounded to, by its place in [RECORD_GRIDS]. */
    var grid by mutableIntStateOf(
        preferences.getInt("record grid", RECORD_GRIDS.indexOf(16)).coerceIn(RECORD_GRIDS.indices),
    )
        private set

    /** Whether the metronome clicks; without it the first note starts the first bar. */
    var metronome by mutableStateOf(preferences.getBoolean("record metronome", true))
        private set

    /** Whole bars of clicks before the first bar, with the metronome. */
    var countIn by mutableIntStateOf(preferences.getInt("record count in", 1).coerceIn(0, MAX_COUNT_IN))
        private set

    /** Change the choices; none can change while recording, as on the desktop. */
    fun change(
        tempo: Int = this.tempo,
        metre: Int = this.metre,
        grid: Int = this.grid,
        metronome: Boolean = this.metronome,
        countIn: Int = this.countIn,
    ) {
        if (running) return
        this.tempo = tempo.coerceIn(SLOWEST, FASTEST)
        this.metre = metre.coerceIn(RECORD_METRES.indices)
        this.grid = grid.coerceIn(RECORD_GRIDS.indices)
        this.metronome = metronome
        this.countIn = countIn.coerceIn(0, MAX_COUNT_IN)
        keep {
            putInt("record tempo", this@Recorder.tempo)
            putInt("record metre", this@Recorder.metre)
            putInt("record grid", this@Recorder.grid)
            putBoolean("record metronome", this@Recorder.metronome)
            putInt("record count in", this@Recorder.countIn)
        }
    }

    fun chooseInput(chosen: String) {
        if (running) return
        input = chosen
        keep { putString("record input", chosen) }
        openMidi()
    }

    // The keys ------------------------------------------------------------------------------------

    private val midi = MidiKeys(context)
    private val microphone = Microphone()
    private val voices = Voices()
    private val clicks = Metronome()

    /** The MIDI keyboards found the last time they were looked for. */
    var keyboards by mutableStateOf<List<String>>(emptyList())
        private set

    override var held by mutableStateOf<Set<Int>>(emptySet())
        private set

    /** Nothing is waited for: a recording takes whatever is played. */
    override val hints: Set<Int> get() = emptySet()

    /** Keys pressed and released since the last tick: pitch, velocity and when. */
    private val keys = mutableListOf<Triple<Int, Int, Long>>()

    override fun press(pitch: Int) {
        if (pitch !in held) played(pitch, VELOCITY, SystemClock.elapsedRealtimeNanos())
    }

    override fun release(pitch: Int) {
        if (pitch in held) played(pitch, 0, SystemClock.elapsedRealtimeNanos())
    }

    /**
     * A key of the screen or of a MIDI keyboard, velocity 0 for a release: sounded and lit, and
     * taken while recording, whatever the input chosen, as on the desktop.
     */
    private fun played(pitch: Int, velocity: Int, at: Long) {
        if (velocity > 0) {
            held = held + pitch
            voices.noteOn(pitch)
        } else {
            held = held - pitch
            voices.noteOff(pitch)
        }
        if (live) keys += Triple(pitch, velocity, at)
    }

    /** Look for MIDI keyboards again and open the one chosen; one gone, the screen's keys instead. */
    fun findKeyboards() {
        keyboards = midi.names()
        val name = input.removePrefix(PracticeRun.MIDI_INPUT)
        if (name != input && name !in keyboards) input = PracticeRun.KEYS_INPUT // kept for when it is back
        midi.close()
        openMidi()
    }

    private fun openMidi() {
        val name = input.removePrefix(PracticeRun.MIDI_INPUT)
        if (name == input || !open) {
            midi.close()
            return
        }
        midi.open(name, ::played) { status = context.getString(R.string.midi_failed, name) }
    }

    // The window ----------------------------------------------------------------------------------

    /** What is happening, under the choices. */
    var status by mutableStateOf("")
        private set

    /** Open the window, listing the MIDI keyboards connected now. */
    fun show() {
        open = true
        status = context.getString(R.string.record_choose)
        findKeyboards()
    }

    /** Close the window: a recording going on is thrown away, as on the desktop. */
    fun close() {
        cancel()
        midi.close()
        voices.close()
        held = emptySet()
        open = false
    }

    // The recording -------------------------------------------------------------------------------

    var running by mutableStateOf(false)
        private set

    /** The core's recorder has begun: only then are keys taken. */
    private var live = false
    private var generation = 0
    private var clock = RecordClock(0.0, 0L, false)

    /** The input delay taken off what is played, in seconds. */
    private var late = 0.0

    /** Start: the microphone opened if it is the input, then the core's recorder and the clicks. */
    fun start() {
        if (running) return
        if (input != PracticeRun.MIC_INPUT) {
            begin()
            return
        }
        state.withMicrophone(tell = { status = it }, stillWanted = { open && !running }) {
            if (microphone.start()) begin() else status = context.getString(R.string.mic_failed)
        }
    }

    private fun begin() {
        state.stop() // the score's own playback, and the metronome of the bottom bar
        if (state.metronomeOn) state.setMetronome(false)
        val mine = ++generation
        running = true
        live = false
        keys.clear()
        late = state.practice.delayMs / 1000.0
        status = context.getString(R.string.record_going)
        val (upper, lower) = RECORD_METRES[metre]
        val clicking = metronome
        val options = JSONObject()
            .put("tempo", tempo)
            .put("time", JSONArray(listOf(upper, lower)))
            .put("count_in", countIn)
            .put("metronome", clicking)
            .put("microphone", input == PracticeRun.MIC_INPUT)
            .put("grid", RECORD_GRIDS[grid])
            .put("reference", state.reference.toDouble())
            .put("title", context.getString(R.string.recording_name))
            .put("now", 0.0)
            .toString()
        scope.launch {
            val json = state.guarded { Core.call("record_start", options) }
            if (mine != generation) return@launch // closed or stopped meanwhile
            if (json == null) {
                stopInputs()
                running = false
                status = context.getString(R.string.record_choose)
                return@launch
            }
            val read = JSONObject(json)
            microphone.drain() // what was heard before the start is not taken
            clock = RecordClock(read.getDouble("origin"), SystemClock.elapsedRealtimeNanos(), clicking)
            if (clicking) clicks.start(read.getDouble("per_minute"), upper, true)
            live = true
            while (running && mine == generation) {
                delay(TICK_MS)
                if (mine == generation) tick(mine)
            }
        }
    }

    /** Give the core what was played since the last tick, and say where the recording is. */
    private suspend fun tick(mine: Int) {
        val (played, heard, now) = gather()
        val json = state.guarded { Core.call("record_tick", played, heard, now) }
        if (mine != generation) return
        if (json == null) {
            cancel()
            return
        }
        val read = JSONObject(json)
        when {
            !read.getBoolean("active") -> finish() // it reached its limit
            read.getBoolean("counting_in") -> status = context.getString(R.string.record_counting)
            else -> status = context.getString(R.string.record_at, read.getInt("bar"), read.getInt("beat"))
        }
    }

    /** The keys and the microphone's frames since the last call, and the time now, on the recording's clock. */
    private fun gather(): Triple<String, String, Double> {
        val now = SystemClock.elapsedRealtimeNanos()
        val heard = clicks.heard()
        fun on(at: Long) = clock.at(at, now, heard)
        val played = JSONArray(keys.map { (pitch, velocity, at) -> JSONArray(listOf(pitch, velocity, on(at) - late)) })
        keys.clear()
        val frames = JSONArray(
            microphone.drain().map { JSONArray(listOf(on(it.at) - late, it.frequency ?: 0.0, it.level)) },
        )
        return Triple(played.toString(), frames.toString(), on(now))
    }

    /** Stop and make the score: what was played is written down and opened as a new score. */
    fun finish() {
        if (!running) return
        if (!live) { // the core has not begun: nothing was taken yet
            cancel()
            return
        }
        val mine = ++generation
        val (played, heard, now) = gather()
        stopInputs()
        val rounded = context.getString(GRID_INLINE[grid])
        scope.launch {
            val json = state.guarded { Core.call("record_stop", played, heard, now) }
            if (mine != generation) return@launch
            running = false
            if (json == null) {
                status = context.getString(R.string.record_choose)
                return@launch
            }
            val read = JSONObject(json)
            if (read.isNull("opened")) {
                status = context.getString(R.string.record_nothing)
                return@launch
            }
            var note = context.getString(R.string.record_done, rounded)
            if (read.getBoolean("truncated")) {
                val minutes = read.getInt("minutes")
                note += " " + context.resources.getQuantityString(R.plurals.record_limit, minutes, minutes)
            }
            close()
            state.showRecorded(read.getJSONObject("opened"), note)
        }
    }

    /** Throw away a recording going on, as when the window is closed. */
    private fun cancel() {
        if (!running) return
        generation++
        stopInputs()
        running = false
        status = context.getString(R.string.record_choose)
        scope.launch { state.guarded { Core.call("record_cancel") } }
    }

    private fun stopInputs() {
        live = false
        clicks.close()
        microphone.stop()
        keys.clear()
    }

    fun release() {
        clicks.close()
        voices.close()
        midi.close()
        microphone.stop()
    }

    companion object {
        /** The tempo the window starts at, and its bounds, in crotchets a minute, as the desktop's. */
        const val DEFAULT_TEMPO = 80
        const val SLOWEST = 30
        const val FASTEST = 240

        /** The most bars of count-in, as on the desktop. */
        const val MAX_COUNT_IN = 4

        /** How often the core is given what was played, in milliseconds, as the desktop's. */
        private const val TICK_MS = 40L

        /** How hard a key of the screen is struck, as the desktop's keyboard. */
        private const val VELOCITY = 96

        /** The names of [RECORD_GRIDS] in a list, and inside a sentence. */
        val GRID_NAMES = listOf(R.string.grid_quavers, R.string.grid_semiquavers, R.string.grid_demisemiquavers)
        val GRID_INLINE = listOf(
            R.string.grid_quavers_inline,
            R.string.grid_semiquavers_inline,
            R.string.grid_demisemiquavers_inline,
        )
    }
}
