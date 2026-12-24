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
import java.io.DataInputStream
import java.io.File
import kotlin.math.abs

/** The number of tracks in a Standard MIDI File header. */
internal fun midiTrackCount(file: File): Int {
    val header = file.inputStream().use { input ->
        val bytes = ByteArray(14)
        DataInputStream(input).readFully(bytes)
        bytes
    }
    check(
        header.copyOfRange(0, 4).contentEquals("MThd".toByteArray()) &&
            header.copyOfRange(4, 8).contentEquals(byteArrayOf(0, 0, 0, 6)),
    ) { "Invalid MIDI header" }
    return (header[10].toInt() and 0xff) shl 8 or (header[11].toInt() and 0xff)
}

/** A suggestion of what to practice next, with the bars to loop and the staff, if it names any. */
class Advice(val text: String, val firstBar: Int?, val lastBar: Int?, val staff: Int?)

/**
 * How a run went, or is going. A data class: each tick makes one anew, and only a changed one
 * has the screen composed again.
 */
data class RunSummary(
    val expected: Int = 0,
    val found: Int = 0,
    val accuracy: Int = 0,
    val onTime: Int = 0,
    val correct: Int = 0,
    val early: Int = 0,
    val late: Int = 0,
    val wrong: Int = 0,
    val missed: Int = 0,
    val short: Int = 0,
    val long: Int = 0,
) {
    companion object {
        fun of(json: JSONObject) = RunSummary(
            json.getInt("expected"), json.getInt("found"), json.getInt("accuracy"),
            json.getInt("on_time"), json.getInt("correct"), json.getInt("early"),
            json.getInt("late"), json.getInt("wrong"), json.getInt("missed"),
            json.optInt("short"), json.optInt("long"),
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
) : PianoKeys {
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
    val picture = Picture()

    /** Changes with every frame while something on the score moves: reading it keeps it drawn. */
    var frame by mutableLongStateOf(0L)
        private set

    private var recordFlag by flag("practice record", false)

    /** Whether runs are recorded, to be watched again. */
    var record: Boolean
        get() = recordFlag
        set(value) {
            recordFlag = value
            keep { putBoolean("practice record", value) }
        }

    /** The microphone's sound of the run being recorded. */
    private var taking: WavWriter? = null

    /** A run ended: keep its recording, if it was recorded. */
    private fun keepTake() {
        val wav = taking
        taking = null
        microphone.writeTo(null)
        wav?.close()
        scope.launch {
            val path = wav?.file?.absolutePath.orEmpty()
            val age = if (wav == null) 0.0 else (SystemClock.elapsedRealtimeNanos() - wavBegan) / 1e9
            val kept = state.guarded { Core.call("practice_keep", path, age) }
            withContext(Dispatchers.IO) { wav?.file?.delete() } // moved beside the take if kept
            if (kept == "true") state.flash(context.getString(R.string.run_recorded))
        }
    }

    private var wavBegan = 0L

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
        pedalDown = false
        val name = input.removePrefix(MIDI_INPUT)
        if (name == input) {
            midi.close()
            return
        }
        midi.open(name, ::midiNote, ::midiPedal) { state.flash(context.getString(R.string.midi_failed, name)) }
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

    /** The MIDI keyboard's sustain pedal: while it is down, a key let go is still held. */
    private var pedalDown = false

    private fun midiPedal(down: Boolean, at: Long) {
        pedalDown = down
        if (running) keys += Triple(PEDAL, if (down) 1 else 0, at)
    }

    /** The input delay measured by tapping along with clicks, in milliseconds. */
    var delayMs by number("practice delay", 0)
        private set

    fun changeDelay(ms: Int) {
        delayMs = ms.coerceIn(0, MAX_DELAY)
        keep { putInt("practice delay", delayMs) }
    }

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

    // The games ---------------------------------------------------------------------------------

    /** The games, whose bars a run plays instead of the piece while one is shown. */
    val games = Games(state, context, scope) { if (!running) clearRun() } // other bars: the run's marks go

    /** Dictation, written on its own staff apart from the piece; it has no run. */
    val dictation = Dictation(state, context, scope)

    private val inGame get() = games.kind != null

    /**
     * Show a game ([Games.RHYTHM], [Games.SIGHT]), dictation ([Games.DICTATION]) or, with null,
     * the piece: a run ends there.
     */
    fun showGame(kind: String?) {
        if (kind == games.kind) return
        stop()
        clearRun()
        games.show(kind)
        if (kind == Games.DICTATION) dictation.show() else dictation.stopListening()
    }

    /** Take a run's marks, cursor and counts off the page. */
    private fun clearRun() {
        generation++
        shown = false
        hints = emptySet()
        picture.clear()
        position = 0f
        summary = RunSummary()
        last = null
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

    /** The keys of the notes waited for. */
    override var hints by mutableStateOf<Set<Int>>(emptySet())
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

    /** Keys pressed and released since the last tick: pitch ([PEDAL] for the pedal), velocity and when. */
    private val keys = mutableListOf<Triple<Int, Int, Long>>()

    /** The keys held now, to light them on the keyboard. */
    override var held by mutableStateOf<Set<Int>>(emptySet())
        private set

    override fun press(pitch: Int) {
        if (pitch in held) return
        held = held + pitch
        tapCalibration()
        heard(pitch, VELOCITY)
        if (echo) voices.noteOn(pitch)
    }

    override fun release(pitch: Int) {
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
        if (games.kind == Games.DICTATION) return // dictation is written, not played: no run
        if (staves.isEmpty() && !inGame) {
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
        state.claimAudio()
        if (running) dropTake() // begun again: the run before is not kept
        games.stopListening()
        games.result = null
        val game = inGame
        val mine = ++generation
        running = true
        live = false
        shown = true
        picture.clear()
        last = null
        keys.clear()
        midiPedal(pedalDown, SystemClock.elapsedRealtimeNanos()) // it may be down as the run starts
        if (look.bars && !game) picture.loadBars(state, scope) // a game's bars have none
        state.followMetronome()
        scope.launch {
            percent = when {
                game -> 100 // a game's tempo is its own
                loopOn && loopSlower -> loopStart
                else -> state.tempoPercent
            }
            if (!write(percent)) {
                if (mine == generation) abandon()
                return@launch
            }
            if (mine != generation) return@launch
            if (record && input == MIC_INPUT && !game) { // a game's runs are not kept
                taking = WavWriter(File(context.cacheDir, "microphone.wav"))
                wavBegan = SystemClock.elapsedRealtimeNanos()
                microphone.writeTo(taking)
            }
            val json = state.guarded {
                if (game) Core.call("game_start", gameOptions()) else Core.call("practice_start", options())
            }
            if (mine != generation) return@launch // a newer run, or stopped: not this one's to end
            if (json == null) {
                abandon()
                return@launch
            }
            apply(JSONObject(json))
            live = true
        }
    }

    /** A run that could not begin: let go of what was opened for it, the microphone first. */
    private fun abandon() {
        running = false
        microphone.stop()
        dropTake()
        sound.stop()
        state.followMetronome()
    }

    /** Close and throw away the recording of a run that is not kept. */
    private fun dropTake() {
        microphone.writeTo(null)
        taking?.let {
            it.close()
            it.file.delete()
        }
        taking = null
    }

    /** A game run's choices: the input's, as the piece's run has them. */
    private fun gameOptions(): String = JSONObject()
        .put("keys", input != MIC_INPUT)
        .put("octave_free", anyOctave)
        .put("delay_ms", delayMs)
        .put("reference", state.reference.toDouble()) // the tuner's A4 names what the microphone hears
        .toString()

    private fun options(): String {
        val taken = if (!record) {
            JSONObject.NULL
        } else {
            JSONObject()
                .put("title", state.title.ifEmpty { context.getString(R.string.untitled) })
                .put("text", state.scoreText)
                .put("microphone", input == MIC_INPUT)
        }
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
            .put("keys", input != MIC_INPUT) // keys tell where a note is let go
            .put("percent", state.tempoPercent)
            .put("count_in", state.countIn)
            .put("delay_ms", delayMs)
            .put("reference", state.reference.toDouble())
            .put("loop", loop)
            .put("record", taken)
            .toString()
    }

    /** Write what the run should sound like at a tempo, and load it. */
    private suspend fun write(tempo: Int): Boolean = writing.withLock {
        state.guarded {
            val file = File(context.cacheDir, "practice.mid")
            val silent = if (hearPart) "" else JSONArray(staves.sorted()).toString()
            val made = JSONObject(
                if (inGame) { // the bar of count-in, and the beat if it is clicked: the notes are played
                    Core.call("game_midi", file.absolutePath, games.beat, false)
                } else {
                    Core.call("write_midi_file", file.absolutePath, tempo, state.metronomeOn, state.countIn, silent)
                },
            )
            // A run whose heard parts hold nothing (one staff, practiced) may make no file
            // the player takes: it then runs in silence.  Test that intended shape instead of
            // hiding a corrupt file or MediaPlayer failure.
            val loaded = withContext(Dispatchers.IO) {
                if (midiTrackCount(file) == 1) {
                    sound.release()
                    true
                } else {
                    sound.load(file)
                }
            }
            if (!loaded) return@guarded false
            lead = made.getDouble("lead").toFloat()
            true
        } ?: false
    }

    /** Stop the run, and the game's bars heard: the bar's Stop, leaving the app, a call. */
    fun stop() {
        games.stopListening()
        dictation.stopListening()
        if (!running) return
        generation++
        running = false
        microphone.stop()
        sound.stop()
        state.followMetronome()
        val game = inGame
        val mine = generation
        scope.launch {
            val json = state.guarded { Core.call(if (game) "game_stop" else "practice_stop") } ?: return@launch
            if (mine == generation) apply(JSONObject(json)) // not once another game is shown
            if (!game) keepTake()
        }
    }

    /** The Practice page is left: stop the run and take its marks off the score. */
    fun leave() {
        midi.close()
        microphone.stop()
        closeCalibration()
        voices.close()
        held = emptySet()
        games.stopListening()
        dictation.stopListening()
        // The figure and the result words go with the marks, or they would greet a bare staff.
        summary = RunSummary()
        games.result = null
        if (!shown && !running) return
        generation++
        running = false
        shown = false
        sound.stop()
        hints = emptySet()
        picture.clear()
        dropTake()
        position = 0f
        scope.launch {
            state.guarded {
                Core.call("practice_leave")
                Core.call("game_leave")
            }
        }
    }

    /** Called on every frame: send the keys to the core and follow where it says the music is. */
    fun tick() {
        val time = System.nanoTime()
        picture.spend(time, look)
        games.tick()
        dictation.tick()
        if (picture.moving || running || games.listening || dictation.listening) frame = time
        if (!running || !live || busy) return
        busy = true
        val mine = generation
        val now = SystemClock.elapsedRealtimeNanos()
        val sent = JSONArray(keys.map { JSONArray(listOf(it.first, it.second, (now - it.third) / 1e9)) })
        keys.clear()
        val heard = JSONArray(
            microphone.drain().map { JSONArray(listOf((now - it.at) / 1e9, it.frequency ?: 0.0, it.level)) },
        )
        val ticked = if (inGame) "game_tick" else "practice_tick"
        scope.launch {
            val json = state.guarded { Core.call(ticked, sent.toString(), heard.toString()) }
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
        picture.awaited = ints(read.getJSONArray("awaited")).toSet()
        hints = ints(read.getJSONArray("hints")).toSet()
        read.optJSONArray("last")?.let { last = LastNote(it.getString(0), it.getInt(1)) }
        if (!inGame) read.optJSONArray("suggestions")?.let { advice = advice(it) }
        read.optJSONObject("result")?.let { games.result = GameResult(it.getInt("accuracy"), it.getBoolean("perfect")) }
        picture.apply(read, look)
        if (!read.getBoolean("active") && running) { // the music reached its end
            running = false
            microphone.stop()
            sound.stop()
            state.followMetronome()
            if (!inGame) keepTake()
        }
        if (!running) {
            picture.awaited = emptySet()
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
        games.release()
        dictation.release()
        voices.close()
        midi.close()
        microphone.stop()
        clicks.close()
    }

    companion object {
        const val KEYS_INPUT = "keys"
        const val MIC_INPUT = "mic"
        const val MIDI_INPUT = "midi:"

        /** The longest input delay, in milliseconds, as the desktop's. */
        const val MAX_DELAY = 400

        /** The calibration's clicks a minute, and how long they go on, in milliseconds. */
        private const val CALIBRATION_TEMPO = 100
        private const val CALIBRATION_LASTS = 11_100L
        private const val VELOCITY = 96
        private const val WAITING_DRIFT = 0.05f
        private const val RUNNING_DRIFT = 0.15f

    }
}
