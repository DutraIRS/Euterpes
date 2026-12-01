package io.github.dutrairs.euterpes

import android.content.Context
import android.os.SystemClock
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.cos
import kotlin.math.sin

/** A suggestion of what to practice next, with the bars to loop and the staff, if it names any. */
class Advice(val text: String, val firstBar: Int?, val lastBar: Int?, val staff: Int?)

/** How a run went, or is going. */
class RunSummary(
    val expected: Int = 0,
    val found: Int = 0,
    val accuracy: Int = 0,
    val onTime: Int = 0,
    val correct: Int = 0,
    val early: Int = 0,
    val late: Int = 0,
    val wrong: Int = 0,
    val missed: Int = 0,
) {
    companion object {
        fun of(json: JSONObject) = RunSummary(
            json.getInt("expected"), json.getInt("found"), json.getInt("accuracy"),
            json.getInt("on_time"), json.getInt("correct"), json.getInt("early"),
            json.getInt("late"), json.getInt("wrong"), json.getInt("missed"),
        )
    }
}

/** The calibration as it stands: taps counted, the delay found, or too few taps in time. */
class Calibrating(val counted: Int = 0, val delayMs: Int? = null, val tooFew: Boolean = false)

/** How the last note went: the verdict and how far off its time, in milliseconds. */
class LastNote(val verdict: String, val milliseconds: Int)

/**
 * Practice: the player's choices, and the run going on. The core judges the run and says where
 * the music is (`euterpes.mobile_practice`); this sounds it, from a MIDI file of the parts to be
 * heard, kept where the core's transport is.
 */
class PracticeRun(
    private val state: AppState,
    private val context: Context,
    private val scope: CoroutineScope,
) {
    private val preferences = context.getSharedPreferences("euterpes", Context.MODE_PRIVATE)

    private fun flag(key: String, otherwise: Boolean) = mutableStateOf(preferences.getBoolean(key, otherwise))
    private fun number(key: String, otherwise: Int) = mutableIntStateOf(preferences.getInt(key, otherwise))
    private fun keep(edit: android.content.SharedPreferences.Editor.() -> Unit) {
        preferences.edit().apply(edit).apply()
    }

    // The choices, remembered as the desktop remembers them ----------------------------------

    /** The staves ticked as the player's part. */
    var staves by mutableStateOf(setOf(0))
        private set

    fun choose(staff: Int, on: Boolean) {
        staves = if (on) staves + staff else staves - staff
    }

    private var waitFlag by flag("practice wait", true)
    var waitForMe: Boolean
        get() = waitFlag
        set(value) {
            waitFlag = value
            keep { putBoolean("practice wait", value) }
        }

    private var hearFlag by flag("practice hear", false)
    var hearPart: Boolean
        get() = hearFlag
        set(value) {
            hearFlag = value
            keep { putBoolean("practice hear", value) }
        }

    private var echoFlag by flag("practice echo", true)
    var echo: Boolean
        get() = echoFlag
        set(value) {
            echoFlag = value
            keep { putBoolean("practice echo", value) }
        }

    private var octaveFlag by flag("practice any octave", false)
    var anyOctave: Boolean
        get() = octaveFlag
        set(value) {
            octaveFlag = value
            keep { putBoolean("practice any octave", value) }
        }

    private var pianoFlag by flag("practice piano", true)
    var pianoShown: Boolean
        get() = pianoFlag
        set(value) {
            pianoFlag = value
            keep { putBoolean("practice piano", value) }
        }

    var loopOn by flag("loop on", false)
        private set
    var loopFrom by number("loop from", 1)
        private set
    var loopTo by number("loop to", 4)
        private set
    var loopSlower by flag("loop slower", false)
        private set
    var loopStart by number("loop start", 60)
        private set
    var loopStep by number("loop step", 10)
        private set

    fun changeLoop(
        on: Boolean = loopOn,
        from: Int = loopFrom,
        to: Int = loopTo,
        slower: Boolean = loopSlower,
        start: Int = loopStart,
        step: Int = loopStep,
    ) {
        loopOn = on
        loopFrom = from.coerceIn(firstBar, lastBar)
        loopTo = to.coerceIn(firstBar, lastBar)
        loopSlower = slower
        loopStart = start.coerceIn(25, 100)
        loopStep = step.coerceIn(0, 25)
        keep {
            putBoolean("loop on", loopOn)
            putInt("loop from", loopFrom)
            putInt("loop to", loopTo)
            putBoolean("loop slower", loopSlower)
            putInt("loop start", loopStart)
            putInt("loop step", loopStep)
        }
    }

    // What the score shows of the playing ------------------------------------------------------

    val look = PracticeLook(context)

    /** A played note on a sheet: where, how far it reaches (or not yet), and its ledger line. */
    class Shadow(val page: Int, val x: Float, val y: Float, val end: Float?, val ledger: Boolean)

    /** A duration bar: its event, its sheet, from where to where, at what height. */
    class Bar(val event: Int, val page: Int, val x: Float, val end: Float, val y: Float)

    var shadows by mutableStateOf<List<Shadow>>(emptyList())
        private set
    var bars by mutableStateOf<List<Bar>>(emptyList())
        private set

    /** The notes sounding now and when they began, on the clock, for their pulse. */
    private var sounding: List<Int> = emptyList()
    private var soundingSince = 0L

    /** The notes hit and when, while their effects last. */
    private val hits = HashMap<Int, Pair<Long, String>>()

    /** Changes with every frame while something on the score moves: reading it keeps it drawn. */
    var frame by mutableLongStateOf(0L)
        private set

    /** Get the bars of the score as it is engraved now. */
    fun loadBars() {
        scope.launch {
            val json = state.guarded { Core.call("practice_bars") } ?: return@launch
            val rows = JSONArray(json)
            bars = (0 until rows.length()).map {
                val r = rows.getJSONArray(it)
                Bar(r.getInt(0), r.getInt(1), r.getDouble(2).toFloat(), r.getDouble(3).toFloat(), r.getDouble(4).toFloat())
            }
        }
    }

    private fun life() = BURST_SECONDS * if ("fireworks" in look.effects) FIREWORK_LIFE else 1f

    /** The notes grown or shaken now: the pulse at the cursor, the awaited chord, the hits. */
    fun moved(): Map<Int, Moved> {
        val now = frame
        val found = HashMap<Int, Moved>()
        val effects = look.effects
        if (look.pulse) {
            val elapsed = (now - soundingSince) / 1e9
            if ("head" in effects && elapsed in 0.0..PULSE_SECONDS) {
                val grow = 1f + PULSE_GROWTH * sin(PI * elapsed / PULSE_SECONDS).toFloat()
                for (event in sounding) found[event] = Moved(grow)
            }
            if (awaited.isNotEmpty()) {
                val breath = 1f + BREATH_GROWTH * (1f - cos(2 * PI * (now / 1e9) / BREATH_SECONDS).toFloat()) / 2f
                for (event in awaited) found[event] = Moved(breath)
            }
        }
        if ("shake" in effects) {
            for ((event, hit) in hits) {
                val p = ((now - hit.first) / 1e9 / BURST_SECONDS).toFloat()
                if (p < 0f || p >= 1f) continue
                val grow = 1f + SHAKE_GROWTH * sin(PI.toFloat() * p)
                val push = SHAKE_REACH * sin(2f * PI.toFloat() * SHAKES * p) * (1f - p)
                found[event] = Moved(grow, push, headOnly = false)
            }
        }
        return found
    }

    /** The bursts to paint now: each note's event, how far along, and its verdict. */
    fun bursting(): List<Triple<Int, Float, String>> {
        val now = frame
        return hits.mapNotNull { (event, hit) ->
            val p = ((now - hit.first) / 1e9 / BURST_SECONDS).toFloat()
            if (p >= 0f && p * BURST_SECONDS < life()) Triple(event, p, hit.second) else null
        }
    }

    private fun judged(rows: JSONArray) {
        val now = System.nanoTime()
        for (i in 0 until rows.length()) {
            val row = rows.getJSONArray(i)
            val verdict = row.getString(0)
            val good = verdict == "correct" || verdict == "early" || verdict == "late"
            if (good && !row.isNull(1) && (look.effects - "head").isNotEmpty()) {
                hits[row.getInt(1)] = now to verdict
            }
        }
    }

    // The input ---------------------------------------------------------------------------------

    private val midi = MidiKeys(context)
    private val microphone = Microphone()

    /** What is played on: "keys", "mic", or "midi:" and a keyboard's name. */
    var input by mutableStateOf(preferences.getString("practice input", KEYS_INPUT) ?: KEYS_INPUT)
        private set

    /** The MIDI keyboards found the last time they were looked for. */
    var keyboards by mutableStateOf<List<String>>(emptyList())
        private set

    fun chooseInput(chosen: String) {
        stop()
        input = chosen
        keep { putString("practice input", chosen) }
        openMidi()
    }

    /** Look for MIDI keyboards again and open the chosen one. */
    fun findKeyboards() {
        keyboards = midi.names()
        midi.close()
        openMidi()
    }

    private fun openMidi() {
        val name = input.removePrefix(MIDI_INPUT)
        if (name == input) {
            midi.close()
            return
        }
        midi.open(name, ::midiNote) { state.flash(context.getString(R.string.midi_failed, name)) }
    }

    private fun midiNote(pitch: Int, velocity: Int, at: Long) {
        if (velocity > 0) {
            held = held + pitch
            tapCalibration(at)
            if (echo) voices.noteOn(pitch)
        } else {
            held = held - pitch
            voices.noteOff(pitch)
        }
        if (running) keys += Triple(pitch, velocity, at)
    }

    /** The input delay measured by tapping along with clicks, in milliseconds. */
    var delayMs by number("practice delay", 0)
        private set

    /** The calibration going on: the taps counted, or a result; null when closed. */
    var calibration by mutableStateOf<Calibrating?>(null)
        private set
    private val clicks = Metronome()
    /** The calibration is timed by what its metronome has played, which leaves out its start. */
    private val taps = mutableListOf<Double>()
    private var calibrationJob: Job? = null

    /** Click at 100 a minute and measure how late the taps that answer arrive. */
    fun calibrate() {
        stop()
        if (state.metronomeOn) state.setMetronome(false)
        taps.clear()
        calibration = Calibrating()
        clicks.start(CALIBRATION_TEMPO, 4, true)
        calibrationJob?.cancel()
        calibrationJob = scope.launch {
            delay(CALIBRATION_LASTS)
            clicks.close()
            if (calibration?.delayMs == null) calibration = Calibrating(tooFew = true)
        }
    }

    fun tapCalibration(at: Long = SystemClock.elapsedRealtimeNanos()) {
        val now = calibration ?: return
        if (now.delayMs != null || now.tooFew) return
        val ago = (SystemClock.elapsedRealtimeNanos() - at) / 1e9
        taps += clicks.heard() - ago
        val sent = JSONArray(taps).toString()
        scope.launch {
            val json = state.guarded { JSONObject(Core.call("practice_calibration", sent)) } ?: return@launch
            if (calibration == null || calibration?.delayMs != null) return@launch
            val found = if (json.isNull("delay_ms")) null else json.getInt("delay_ms")
            calibration = Calibrating(json.getInt("counted"), found)
            if (found != null) {
                clicks.close()
                calibrationJob?.cancel()
                delayMs = found
                keep { putInt("practice delay", found) }
            }
        }
    }

    fun closeCalibration() {
        calibrationJob?.cancel()
        clicks.close()
        calibration = null
    }

    /** The microphone's global mute, or leaving, stops a run that listens. */
    fun microphoneMuted() {
        if (running && input == MIC_INPUT) stop()
    }

    // The score practiced ---------------------------------------------------------------------

    var parts by mutableStateOf<List<String>>(emptyList())
        private set
    var firstBar by mutableIntStateOf(0)
        private set
    var lastBar by mutableIntStateOf(9999)
        private set
    var advice by mutableStateOf<List<Advice>>(emptyList())
        private set

    /** Offer the staves of the score now open, keeping the choice while it fits. */
    fun refresh() {
        scope.launch {
            val json = state.guarded { Core.call("practice_about") } ?: return@launch
            show(JSONObject(json))
        }
    }

    private fun show(about: JSONObject) {
        val names = about.getJSONArray("parts")
        val found = (0 until names.length()).map(names::getString)
        if (found.size != parts.size) staves = setOf(0)
        parts = found
        firstBar = about.getInt("first_bar")
        lastBar = about.getInt("last_bar")
        advice = advice(about.getJSONArray("suggestions"))
    }

    private fun advice(rows: JSONArray) = (0 until rows.length()).map {
        val row = rows.getJSONObject(it)
        fun whole(key: String) = if (row.isNull(key)) null else row.getInt(key)
        Advice(row.getString("text"), whole("first_bar"), whole("last_bar"), whole("staff"))
    }

    /** A suggestion's "Loop these bars": loop them, and practice that staff alone. */
    fun loop(chosen: Advice) {
        val first = chosen.firstBar ?: return
        val last = chosen.lastBar ?: return
        changeLoop(on = true, from = first, to = last)
        chosen.staff?.let { staves = setOf(it) }
    }

    fun forget() {
        scope.launch {
            val json = state.guarded { Core.call("practice_forget") } ?: return@launch
            show(JSONObject(json))
        }
    }

    // The run -----------------------------------------------------------------------------------

    var running by mutableStateOf(false)
        private set

    /** Whether the marks and the cursor of a run are on the score. */
    var shown by mutableStateOf(false)
        private set
    var summary by mutableStateOf(RunSummary())
        private set
    var last by mutableStateOf<LastNote?>(null)
        private set

    /** The verdict of each written event judged, the notes waited for, and their keys. */
    var marks by mutableStateOf<Map<Int, String>>(emptyMap())
        private set
    var awaited by mutableStateOf<Set<Int>>(emptySet())
        private set
    var hints by mutableStateOf<Set<Int>>(emptySet())
        private set

    /** Where the music is, in seconds of the performance at the written tempo. */
    var position by mutableStateOf(0f)
        private set

    private val sound = Player()
    private val voices = Voices()
    private var percent = 100
    private var lead = 0f
    private var busy = false

    /** The core has begun the run: only then is it ticked. */
    private var live = false
    private var generation = 0
    private val writing = Mutex()

    /** Keys pressed and released since the last tick: pitch, velocity and when. */
    private val keys = mutableListOf<Triple<Int, Int, Long>>()

    /** The keys held now, to light them on the keyboard. */
    var held by mutableStateOf<Set<Int>>(emptySet())
        private set

    fun press(pitch: Int) {
        if (pitch in held) return
        held = held + pitch
        tapCalibration()
        heard(pitch, VELOCITY)
        if (echo) voices.noteOn(pitch)
    }

    fun release(pitch: Int) {
        if (pitch !in held) return
        held = held - pitch
        heard(pitch, 0)
        voices.noteOff(pitch)
    }

    private fun heard(pitch: Int, velocity: Int) {
        if (running) keys += Triple(pitch, velocity, SystemClock.elapsedRealtimeNanos())
    }

    /** Start a run from the top, or the loop's start; during one, begin it again. */
    fun start() {
        if (staves.isEmpty()) {
            state.flash(context.getString(R.string.tick_a_staff))
            return
        }
        if (input != MIC_INPUT) {
            begin()
            return
        }
        state.withMicrophone { // asks Android the first time; refused or muted, it says so
            if (microphone.start()) begin() else state.flash(context.getString(R.string.mic_failed))
        }
    }

    private fun begin() {
        state.stop() // the score's own playback
        val mine = ++generation
        running = true
        live = false
        shown = true
        marks = emptyMap()
        last = null
        keys.clear()
        shadows = emptyList()
        hits.clear()
        sounding = emptyList()
        if (look.bars) loadBars()
        state.followMetronome()
        scope.launch {
            percent = if (loopOn && loopSlower) loopStart else state.tempoPercent
            if (!write(percent)) {
                if (mine == generation) running = false
                return@launch
            }
            if (mine != generation) return@launch
            val json = state.guarded { Core.call("practice_start", options()) }
            if (json == null) {
                running = false
                return@launch
            }
            if (mine != generation) return@launch
            apply(JSONObject(json))
            live = true
        }
    }

    private fun options(): String {
        val loop = if (!loopOn) {
            JSONObject.NULL
        } else {
            JSONObject()
                .put("from", loopFrom).put("to", loopTo).put("slower", loopSlower)
                .put("start", loopStart).put("step", loopStep)
        }
        return JSONObject()
            .put("staves", JSONArray(staves.sorted()))
            .put("mode", if (waitForMe) "wait" else "tempo")
            .put("hear_part", hearPart)
            .put("octave_free", anyOctave)
            .put("percent", state.tempoPercent)
            .put("count_in", state.countIn)
            .put("delay_ms", delayMs)
            .put("reference", state.reference.toDouble())
            .put("loop", loop)
            .toString()
    }

    /** Write what the run should sound like at a tempo, and load it. */
    private suspend fun write(tempo: Int): Boolean = writing.withLock {
        state.guarded {
            val file = File(context.cacheDir, "practice.mid")
            val silent = if (hearPart) "" else JSONArray(staves.sorted()).toString()
            val made = JSONObject(
                Core.call("write_midi_file", file.absolutePath, tempo, state.metronomeOn, state.countIn, silent),
            )
            // A run whose heard parts hold nothing (one staff, practiced) may make no file
            // the player takes: it then runs in silence.
            withContext(Dispatchers.IO) { runCatching { sound.load(file) }.onFailure { sound.release() } }
            lead = made.getDouble("lead").toFloat()
            true
        } ?: false
    }

    fun stop() {
        if (!running) return
        generation++
        running = false
        microphone.stop()
        sound.stop()
        state.followMetronome()
        scope.launch {
            val json = state.guarded { Core.call("practice_stop") } ?: return@launch
            apply(JSONObject(json))
        }
    }

    /** The Practice page is left: stop the run and take its marks off the score. */
    fun leave() {
        midi.close()
        microphone.stop()
        closeCalibration()
        voices.close()
        held = emptySet()
        if (!shown && !running) return
        generation++
        running = false
        shown = false
        sound.stop()
        awaited = emptySet()
        hints = emptySet()
        marks = emptyMap()
        shadows = emptyList()
        hits.clear()
        sounding = emptyList()
        position = 0f
        scope.launch { state.guarded { Core.call("practice_leave") } }
    }

    /** Called on every frame: send the keys to the core and follow where it says the music is. */
    fun tick() {
        val now0 = System.nanoTime()
        hits.entries.removeAll { (now0 - it.value.first) / 1e9 > life() }
        if (hits.isNotEmpty() || running) frame = now0
        if (!running || !live || busy) return
        busy = true
        val mine = generation
        val now = SystemClock.elapsedRealtimeNanos()
        val sent = JSONArray(keys.map { JSONArray(listOf(it.first, it.second, (now - it.third) / 1e9)) })
        keys.clear()
        val heard = JSONArray(
            microphone.drain().map { JSONArray(listOf((now - it.at) / 1e9, it.frequency ?: 0.0, it.level)) },
        )
        scope.launch {
            val json = state.guarded { Core.call("practice_tick", sent.toString(), heard.toString()) }
            if (json != null && mine == generation) {
                val read = JSONObject(json)
                apply(read)
                if (running) follow(read)
            }
            busy = false
        }
    }

    private fun apply(read: JSONObject) {
        position = read.getDouble("position").toFloat()
        summary = RunSummary.of(read.getJSONObject("summary"))
        awaited = ints(read.getJSONArray("awaited")).toSet()
        hints = ints(read.getJSONArray("hints")).toSet()
        read.optJSONObject("marks")?.let { found ->
            marks = found.keys().asSequence().associate { it.toInt() to found.getString(it) }
        }
        read.optJSONArray("last")?.let { last = LastNote(it.getString(0), it.getInt(1)) }
        read.optJSONArray("suggestions")?.let { advice = advice(it) }
        read.optJSONArray("judged")?.let(::judged)
        read.optJSONArray("shadow")?.let { rows ->
            shadows = (0 until rows.length()).map {
                val r = rows.getJSONArray(it)
                Shadow(
                    r.getInt(0), r.getDouble(1).toFloat(), r.getDouble(2).toFloat(),
                    if (r.isNull(3)) null else r.getDouble(3).toFloat(), r.getInt(4) == 1,
                )
            }
        }
        val now = read.optJSONArray("sounding")?.let(::ints).orEmpty()
        if (now != sounding) {
            sounding = now
            soundingSince = System.nanoTime() - (read.optDouble("since", 0.0) * 1e9).toLong()
        }
        if (!read.getBoolean("active") && running) { // the music reached its end
            running = false
            microphone.stop()
            sound.stop()
            state.followMetronome()
        }
        if (!running) {
            awaited = emptySet()
            hints = emptySet()
        }
    }

    private fun ints(rows: JSONArray) = (0 until rows.length()).map(rows::getInt)

    /** Keep the sound where the music is: silent while it waits, in step while it runs. */
    private suspend fun follow(read: JSONObject) {
        val tempo = read.getInt("percent")
        if (tempo != percent) { // a loop's next pass is faster
            percent = tempo
            sound.pause()
            if (!write(tempo)) return
        }
        val at = (lead + position * 100f / percent).coerceAtLeast(0f)
        val off = abs(sound.seconds - at)
        if (read.getBoolean("waiting")) {
            sound.pause()
            if (off > WAITING_DRIFT) sound.seek(at)
        } else {
            if (off > RUNNING_DRIFT) sound.seek(at)
            if (!sound.playing && !sound.finished) sound.play()
        }
    }

    fun release() {
        sound.release()
        voices.close()
        midi.close()
        microphone.stop()
        clicks.close()
    }

    companion object {
        const val KEYS_INPUT = "keys"
        const val MIC_INPUT = "mic"
        const val MIDI_INPUT = "midi:"

        /** The calibration's clicks a minute, and how long they go on, in milliseconds. */
        private const val CALIBRATION_TEMPO = 100
        private const val CALIBRATION_LASTS = 11_100L
        private const val VELOCITY = 96
        private const val WAITING_DRIFT = 0.05f
        private const val RUNNING_DRIFT = 0.15f

        // The desktop's measures (euterpes/ui/practice_display.py).
        private const val BURST_SECONDS = 0.7
        private const val PULSE_SECONDS = 0.35
        private const val PULSE_GROWTH = 0.7f
        private const val SHAKE_GROWTH = 0.5f
        private const val SHAKE_REACH = 0.35f
        private const val SHAKES = 4
        private const val BREATH_SECONDS = 0.9
        private const val BREATH_GROWTH = 0.25f
    }
}
