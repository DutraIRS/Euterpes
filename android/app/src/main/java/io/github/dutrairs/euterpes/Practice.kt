package io.github.dutrairs.euterpes

import android.content.Context
import android.os.SystemClock
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import kotlin.math.abs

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
        state.stop() // the score's own playback
        val mine = ++generation
        running = true
        live = false
        shown = true
        marks = emptyMap()
        last = null
        keys.clear()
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
        sound.stop()
        state.followMetronome()
        scope.launch {
            val json = state.guarded { Core.call("practice_stop") } ?: return@launch
            apply(JSONObject(json))
        }
    }

    /** The Practice page is left: stop the run and take its marks off the score. */
    fun leave() {
        if (!shown && !running) return
        generation++
        running = false
        shown = false
        sound.stop()
        voices.close()
        held = emptySet()
        awaited = emptySet()
        hints = emptySet()
        marks = emptyMap()
        position = 0f
        scope.launch { state.guarded { Core.call("practice_leave") } }
    }

    /** Called on every frame: send the keys to the core and follow where it says the music is. */
    fun tick() {
        if (!running || !live || busy) return
        busy = true
        val mine = generation
        val now = SystemClock.elapsedRealtimeNanos()
        val sent = JSONArray(keys.map { JSONArray(listOf(it.first, it.second, (now - it.third) / 1e9)) })
        keys.clear()
        scope.launch {
            val json = state.guarded { Core.call("practice_tick", sent.toString()) }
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
        if (!read.getBoolean("active") && running) { // the music reached its end
            running = false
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
    }

    private companion object {
        const val VELOCITY = 96
        const val WAITING_DRIFT = 0.05f
        const val RUNNING_DRIFT = 0.15f
    }
}
