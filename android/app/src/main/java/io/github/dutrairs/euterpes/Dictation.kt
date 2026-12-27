package io.github.dutrairs.euterpes

import android.content.Context
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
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

/** One part of a dictation's mark, as the desktop's detail line has it: its points of the most. */
class Points(val key: String, val name: String, val tip: String, val points: Int, val most: Int)

/**
 * A dictation's answer marked against the melody: the points of each part and their sum, the
 * melody's notes heard right and wrong, and what to do next.
 */
class DictationResult(
    val total: Int,
    val maximum: Int,
    val perfect: Boolean,
    val points: List<Points>,
    val right: Set<Int>,
    val wrong: Set<Int>,
    val say: String,
)

/**
 * Dictation, as on the desktop: a melody heard, as often as wanted, and written on an empty staff
 * of its own with the Write page's tools, never on the open piece; Check marks the answer and
 * shows the melody under it. The core makes the melody, keeps the answer and marks it
 * (`euterpes.mobile_games`); the answer staff is silent, as the desktop's: hearing is cheating.
 */
class Dictation(
    private val state: AppState,
    private val context: Context,
    private val scope: CoroutineScope,
) : StaffTools {
    private val preferences = context.getSharedPreferences("euterpes", Context.MODE_PRIVATE)

    /** Each level, as its number and its words, and the clefs, as their names and words. */
    var levels by mutableStateOf<List<Pair<Int, String>>>(emptyList())
        private set
    var clefs by mutableStateOf<List<Pair<String, String>>>(emptyList())
        private set

    /** The writing tools of the answer, in the desktop's groups. */
    var tools by mutableStateOf<List<SymbolGroup>>(emptyList())
        private set

    /** The words of dictation's buttons and lines, in the desktop's translations. */
    var words by mutableStateOf<Map<String, String>>(emptyMap())
        private set

    var level by mutableIntStateOf(1)
        private set
    var bars by mutableIntStateOf(DEFAULT_BARS)
        private set
    var clef by mutableStateOf("treble")
        private set
    var firstNote by mutableStateOf(true)
        private set

    /** The melody's key and time, as "G major · 3/4". */
    var about by mutableStateOf("")
        private set

    /** The answer and the melody engraved, or null while they are made. */
    var answerSheets by mutableStateOf<Sheets?>(null)
        private set
    var melodySheets by mutableStateOf<Sheets?>(null)
        private set
    val answerView = ScoreViewState()
    val melodyView = ScoreViewState()

    /** The tool armed on the answer, the notes chosen on it, and whether a span waits for its end. */
    var armed by mutableStateOf<String?>(null)
        private set
    var chosen by mutableStateOf<List<Int>>(emptyList())
        private set
    var waiting by mutableStateOf(false)
        private set
    var canUndo by mutableStateOf(false)
        private set
    var canRedo by mutableStateOf(false)
        private set

    /** The answer's mark, once checked; null hides the melody and the figure. */
    var result by mutableStateOf<DictationResult?>(null)
        private set

    /** Whether the melody or the answer is heard, where the music is, and which of the two. */
    var listening by mutableStateOf(false)
        private set
    var position by mutableFloatStateOf(0f)
        private set
    var hearingAnswer by mutableStateOf(false)
        private set

    /** The group of tools a phone shows under the answer; null folds them away. */
    var section by mutableStateOf<String?>(null)

    private val sound = Player()
    private var lead = 0f
    private val measurer = Measurer()
    private var making = 0

    /** Each Play, and each stop of it, so that one still loading never plays once stopped. */
    private var hearing = 0
    private var loadingSound = false

    /** Whether the core holds a melody, and whether the choices are read. */
    private var made by mutableStateOf(false)
    private var loaded by mutableStateOf(false)
    private var loading = false

    /** One call to the answer at a time, each reading the answer as the one before left it. */
    private val lock = Mutex()

    /** Whether the answer changed but could not be engraved again: taps on it would be lost. */
    private var stale = false

    /** A word of dictation: its translation, or the key while the words are on their way. */
    fun word(key: String): String = words[key] ?: key

    /** Whether there is a melody to hear and an answer staff to write on. */
    val ready: Boolean get() = made && answerSheets != null

    /** Whether the choices are read, so that a new melody can be made. */
    val choosable: Boolean get() = loaded

    /** The sheets of what is heard: the answer's or the melody's. */
    val heardSheets: Sheets? get() = if (hearingAnswer) answerSheets else melodySheets

    /** The tab is shown: read the choices the first time, and make a melody if none is made. */
    fun show() {
        stopListening()
        when {
            !loaded -> load()
            !made -> newMelody()
            answerSheets == null || melodySheets == null -> paperChanged()
        }
    }

    private fun load() {
        if (loading) return
        loading = true
        scope.launch {
            try {
                val json = state.guarded { Core.call("dictation_choices") } ?: return@launch
                val read = JSONObject(json)
                levels = rows(read.getJSONArray("levels")).map { it.getInt(0) to it.getString(1) }
                clefs = rows(read.getJSONArray("clefs")).map { it.getString(0) to it.getString(1) }
                val groups = read.getJSONArray("tools")
                tools = (0 until groups.length()).map { at ->
                    val group = groups.getJSONObject(at)
                    val symbols = rows(group.getJSONArray("symbols")).map(Symbol::parse)
                    SymbolGroup(group.getString("caption"), "dictation", symbols)
                }
                val found = read.getJSONObject("words")
                words = found.keys().asSequence().associateWith(found::getString)
                level = preferences.getInt("game dictation level", 1).coerceIn(1, levels.size.coerceAtLeast(1))
                bars = preferences.getInt("game dictation bars", DEFAULT_BARS).coerceIn(1, MOST_BARS)
                clef = (preferences.getString("game dictation clef", "treble") ?: "treble")
                    .takeIf { name -> clefs.isEmpty() || clefs.any { it.first == name } } ?: "treble"
                firstNote = preferences.getBoolean("game dictation first", true)
                if (section == null) section = tools.firstOrNull()?.caption // the Note group
                loaded = true
                if (!made) newMelody()
            } finally {
                loading = false
            }
        }
    }

    private fun rows(array: JSONArray): List<JSONArray> = (0 until array.length()).map(array::getJSONArray)

    private fun ints(array: JSONArray): List<Int> = (0 until array.length()).map(array::getInt)

    /** Another melody at the chosen level, with an empty answer staff. */
    fun newMelody() {
        if (!loaded) return
        val mine = ++making
        stopListening()
        unfoldTools()
        scope.launch {
            lock.withLock {
                val json = state.guarded { Core.call("dictation_new", level, bars, clef, firstNote) } ?: return@withLock
                made = true // the core holds this melody now, wanted or not
                val read = JSONObject(json)
                about = read.getString("about")
                apply(read, engraveAnswer = false)
                result = null
                remember()
                if (mine != making) return@withLock
                engrave("melody")
                if (mine == making) engrave("answer")
            }
        }
    }

    fun chooseLevel(chosen: Int) {
        if (!loaded) return
        level = chosen
        newMelody()
    }

    fun chooseBars(count: Int) {
        val chosen = count.coerceIn(1, MOST_BARS)
        if (chosen == bars || !loaded) return // at a limit, as the desktop's box, nothing
        bars = chosen
        newMelody()
    }

    fun chooseClef(chosen: String) {
        if (!loaded) return
        clef = chosen
        newMelody()
    }

    /** Give the first note or not: an answer not yet written on begins again with it or without. */
    fun chooseFirstNote(given: Boolean) {
        firstNote = given
        preferences.edit().putBoolean("game dictation first", given).apply()
        if (!made) return
        answer { Core.call("dictation_first_note", given) }
    }

    private fun remember() {
        preferences.edit()
            .putInt("game dictation level", level)
            .putInt("game dictation bars", bars)
            .putString("game dictation clef", clef)
            .putBoolean("game dictation first", firstNote)
            .apply()
    }

    /** Arm a writing tool, or put it down when it is armed already. */
    fun tool(command: String) = answer { Core.call("dictation_tool", command) }

    /** Put the armed tool down and let go of the notes chosen. */
    fun stopTool() = answer { Core.call("dictation_stop") }

    /** Turn the notes chosen into rests. */
    fun delete() = answer { Core.call("dictation_tool", "delete") }

    /** Move the notes chosen a step or an octave ("up", "down", "octave up", "octave down"). */
    fun move(command: String) = answer { Core.call("dictation_command", command) }

    fun undo() = answer { Core.call("dictation_undo") }

    fun redo() = answer { Core.call("dictation_redo") }

    /** Start the answer again: an empty staff, with the first note if it is given. */
    fun clear() {
        unfoldTools()
        answer { Core.call("dictation_clear") }
    }

    /** A new answer brings back the tools a phone folded away at Check. */
    private fun unfoldTools() {
        if (section == null) section = tools.firstOrNull()?.caption
    }

    override val writes get() = armed?.startsWith("value ") == true
    override val ghost = GhostNote(scope) {} // silent: hearing is cheating

    override fun aim(page: Int, x: Float, y: Float) =
        ghost.follow { state.guarded { Core.call("dictation_aim", page, x.toDouble(), y.toDouble()) } }

    /** A tap on the answer staff, on its sheet: the armed tool there, or a note chosen. */
    override fun tap(page: Int, x: Float, y: Float, hold: Boolean, reach: Float) {
        val on = answerSheets ?: return
        scope.launch {
            lock.withLock {
                if (on !== answerSheets) return@withLock // read against an answer since changed
                if (stale) { // the answer changed but failed to engrave: engrave it, drop the tap
                    engrave("answer", fit = false)
                    return@withLock
                }
                val json = state.guarded {
                    Core.call("dictation_tap", page, x.toDouble(), y.toDouble(), hold, reach.toDouble())
                } ?: return@withLock
                apply(JSONObject(json))
            }
        }
    }

    private fun answer(call: suspend () -> String) {
        if (!made) return
        scope.launch {
            lock.withLock {
                val json = state.guarded { call() } ?: return@withLock
                apply(JSONObject(json))
            }
        }
    }

    /** Take in the core's reply about the answer; always under [lock]. It never plays a sound. */
    private suspend fun apply(read: JSONObject, engraveAnswer: Boolean = true) {
        armed = if (read.isNull("armed")) null else read.getString("armed")
        chosen = ints(read.getJSONArray("chosen"))
        waiting = read.optBoolean("waiting")
        canUndo = read.optBoolean("can_undo")
        canRedo = read.optBoolean("can_redo")
        read.optString("message").takeIf { it.isNotEmpty() }?.let { state.flash(it) }
        if (!read.optBoolean("checked")) result = null
        // Engraved again in the same lock, so that the next tap reads the answer as it is now.
        if (engraveAnswer && read.optBoolean("changed")) engrave("answer", fit = false)
    }

    /** Mark the answer against the melody, and show the melody under it. */
    fun check() {
        if (!made) return
        scope.launch {
            lock.withLock {
                val json = state.guarded { Core.call("dictation_check") } ?: return@withLock
                val read = JSONObject(json)
                val points = rows(read.getJSONArray("points")).map {
                    Points(it.getString(0), it.getString(1), it.getString(2), it.getInt(3), it.getInt(4))
                }
                result = DictationResult(
                    read.getInt("total"),
                    read.getInt("maximum"),
                    read.getBoolean("perfect"),
                    points,
                    ints(read.getJSONArray("right")).toSet(),
                    ints(read.getJSONArray("wrong")).toSet(),
                    read.getString("say"),
                )
                if (state.compact) section = null // the melody and the figure take the tools' room
                stopListening()
            }
        }
    }

    /** Hear the melody, after a bar of count-in; again, stop it. */
    fun play() = listen("melody")

    /** Hear the answer, once it is checked; again, stop it. */
    fun playAnswer() {
        if (result != null || (listening && hearingAnswer)) listen("answer")
    }

    /** Hear one staff: again, stop it; while the other is heard, stop that and hear this one. */
    private fun listen(which: String) {
        if (listening) {
            val same = hearingAnswer == (which == "answer")
            stopListening()
            if (same) return
        }
        if (!ready || loadingSound) return // one at a time: dictation.mid is not written under a load
        state.stop() // the score's own playback
        state.claimAudio()
        val mine = making
        val ticket = ++hearing
        loadingSound = true
        scope.launch {
            try {
                val file = File(context.cacheDir, "dictation.mid")
                val read = state.guarded {
                    val about = JSONObject(Core.call("dictation_midi", file.absolutePath, which))
                    if (!withContext(Dispatchers.IO) { sound.load(file) }) return@guarded null
                    about
                } ?: return@launch
                if (mine != making || ticket != hearing) return@launch // stopped, or another melody, meanwhile
                lead = read.getDouble("lead").toFloat()
                hearingAnswer = which == "answer"
                listening = true
                state.followMetronome() // a bar of count-in, then the notes alone
                sound.play()
            } finally {
                loadingSound = false
            }
        }
    }

    fun stopListening() {
        hearing++ // a Play still loading must not play
        if (!listening) return
        listening = false
        sound.stop()
        position = 0f
        state.followMetronome()
    }

    /** Called on every frame: follow the music heard. */
    fun tick() {
        if (!listening) return
        if (sound.finished) {
            stopListening()
            return
        }
        position = sound.seconds - state.pictureDelay / 1000f - lead // what is seen waits for what is heard
    }

    fun release() {
        sound.release()
    }

    /** The answer and the melody engraved again for the other layout's paper. */
    fun paperChanged() {
        if (!made) return
        val mine = making
        scope.launch {
            lock.withLock {
                if (mine != making) return@withLock
                engrave("melody")
                engrave("answer")
            }
        }
    }

    /**
     * Engrave the answer or the melody. With [fit], the view fits it afresh (a new melody, other
     * paper); a change to the answer keeps the zoom and the place it is written at.
     */
    private suspend fun engrave(which: String, fit: Boolean = true) {
        val (width, height, margin) = if (state.compact) AppState.PHONE_PAPER else state.options.sheet
        val json = state.guarded {
            Core.call("dictation_engrave", which, width, height, margin, measurer, "scroll", 0.0)
        }
        if (json == null) { // said already; taps go on doing nothing until it is engraved
            if (which == "answer") stale = true
            return
        }
        val parsed = withContext(Dispatchers.Default) { Sheets.parse(json) }
        if (which == "answer") {
            answerSheets = parsed
            stale = false
        } else {
            melodySheets = parsed
        }
        if (!fit) return
        val view = if (which == "answer") answerView else melodyView
        view.fitting = true
        view.scrollX = 0f
        view.scrollY = 0f
    }

    companion object {
        const val DEFAULT_BARS = 4
        const val MOST_BARS = 8
    }
}
