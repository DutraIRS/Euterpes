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
import kotlinx.coroutines.withContext
import org.json.JSONObject
import java.io.File

/** How a game's run went: the share of it right, and whether every note was. */
class GameResult(val accuracy: Int, val perfect: Boolean)

/**
 * The games of the Practice page, as on the desktop: a few bars never seen before, to tap in
 * time (the rhythm) or to play at sight (sight-reading). The core makes, engraves and judges
 * them apart from the open piece (`euterpes.mobile_games`), which is never touched; a run is
 * the Practice page's own, which [PracticeRun] ticks while a game is shown. [takeRunOff] takes
 * the last run's marks, cursor and counts off when other bars come or the bars are heard.
 */
class Games(
    private val state: AppState,
    private val context: Context,
    private val scope: CoroutineScope,
    private val takeRunOff: () -> Unit = {},
) {
    private val preferences = context.getSharedPreferences("euterpes", Context.MODE_PRIVATE)

    /** The game shown: [RHYTHM], [SIGHT] or [DICTATION]; null when the piece is. */
    var kind by mutableStateOf<String?>(null)
        private set

    /** The game's bars engraved, or null while they are made. */
    var sheets by mutableStateOf<Sheets?>(null)
        private set
    val view = ScoreViewState()

    /** Each level, as its number and its words. */
    var levels by mutableStateOf<List<Pair<Int, String>>>(emptyList())
        private set
    private var tempos: List<Int> = emptyList()

    /** The clefs sight-reading can be written in, as their names and words; none for rhythm. */
    var clefs by mutableStateOf<List<Pair<String, String>>>(emptyList())
        private set

    /** The words of the games' buttons, in the desktop's translations. */
    var words by mutableStateOf<Map<String, String>>(emptyMap())
        private set

    var level by mutableIntStateOf(1)
        private set
    var bars by mutableIntStateOf(DEFAULT_BARS)
        private set
    var tempo by mutableIntStateOf(80)
        private set
    var clef by mutableStateOf("treble")
        private set

    private var beatFlag by mutableStateOf(true)

    /** Whether the beat is clicked through the bars, after the bar of count-in: each game's own. */
    var beat: Boolean
        get() = beatFlag
        set(value) {
            beatFlag = value
            val game = kind ?: return
            preferences.edit().putBoolean("game $game beat", value).apply()
        }

    /** How the last run went, once it came to its end. */
    var result by mutableStateOf<GameResult?>(null)

    /** Whether the bars are being heard, and where the music is, in their seconds. */
    var listening by mutableStateOf(false)
        private set
    var position by mutableFloatStateOf(0f)
        private set

    private val sound = Player()
    private var lead = 0f
    private val measurer = Measurer()
    private var making = 0

    /** Each Listen, and each stop of it, so that one still loading never plays once stopped. */
    private var hearing = 0
    private var loadingSound = false

    /** The game whose bars the core holds, and the game whose levels and tempos are read. */
    private var madeKind: String? = null
    private var loaded by mutableStateOf<String?>(null)

    /** Whether the bars can be made again or changed: the game shown has its choices read. */
    val choosable: Boolean get() = kind != null && loaded == kind

    /** A word of the games: its translation, or the key while the words are on their way. */
    fun word(key: String): String = words[key] ?: key

    /** Read the words of the games' buttons, for the tabs, before a game is chosen. */
    fun loadWords() {
        if (words.isNotEmpty()) return
        scope.launch {
            val json = state.guarded { Core.call("game_choices", RHYTHM) } ?: return@launch
            words = wordsOf(JSONObject(json))
        }
    }

    private fun wordsOf(read: JSONObject): Map<String, String> {
        val found = read.getJSONObject("words")
        return found.keys().asSequence().associateWith(found::getString)
    }

    /**
     * Show a game, with the level, bars and tempo it was left at, or the piece with null. Coming
     * back from the piece to the game the core still holds keeps its bars, as on the desktop.
     */
    fun show(chosen: String?) {
        stopListening()
        result = null
        kind = chosen
        if (chosen == null || chosen == DICTATION) return // dictation is its own: [Dictation]
        beatFlag = preferences.getBoolean("game $chosen beat", true)
        if (chosen == madeKind && loaded == chosen && sheets != null) return
        sheets = null
        loaded = null
        val mine = ++making
        scope.launch {
            val json = state.guarded { Core.call("game_choices", chosen) } ?: return@launch
            if (mine != making) return@launch
            val read = JSONObject(json)
            words = wordsOf(read)
            val rows = read.getJSONArray("levels")
            levels = (0 until rows.length()).map { rows.getJSONArray(it).let { row -> row.getInt(0) to row.getString(1) } }
            val speeds = read.getJSONArray("tempos")
            tempos = (0 until speeds.length()).map(speeds::getInt)
            val kinds = read.getJSONArray("clefs")
            clefs = (0 until kinds.length()).map { kinds.getJSONArray(it).let { row -> row.getString(0) to row.getString(1) } }
            level = preferences.getInt("game $chosen level", 1).coerceIn(1, levels.size.coerceAtLeast(1))
            bars = preferences.getInt("game $chosen bars", DEFAULT_BARS).coerceIn(1, MOST_BARS)
            tempo = preferences.getInt("game $chosen tempo", tempoOf(level))
            clef = preferences.getString("game sight clef", "treble") ?: "treble"
            loaded = chosen
            if (kind == chosen) make(mine) // not once gone on to the piece or the dictation
        }
    }

    private fun tempoOf(level: Int) = tempos.getOrElse(level - 1) { 80 }

    /** Other bars at the chosen level; not before the game's choices are read. */
    fun newBars() {
        if (!choosable) return
        takeRunOff()
        val mine = ++making
        scope.launch { make(mine) }
    }

    fun chooseLevel(chosen: Int) {
        if (!choosable) return
        level = chosen
        tempo = tempoOf(chosen) // each level's own pace, as on the desktop
        newBars()
    }

    fun chooseBars(count: Int) {
        val chosen = count.coerceIn(1, MOST_BARS)
        if (chosen == bars || !choosable) return // at a limit, as the desktop's box, nothing
        bars = chosen
        newBars()
    }

    fun chooseClef(chosen: String) {
        if (!choosable) return
        clef = chosen
        newBars()
    }

    /** The same bars at another tempo, which their tempo mark shows. */
    fun chooseTempo(chosen: Int) {
        val pace = chosen.coerceIn(MIN_TEMPO, MAX_TEMPO)
        if (pace == tempo || !choosable || sheets == null) return // only bars made have a tempo
        tempo = pace
        takeRunOff()
        stopListening()
        result = null
        remember()
        val mine = ++making
        scope.launch {
            state.guarded { Core.call("game_tempo", tempo) } ?: return@launch
            if (mine == making) engrave(mine)
        }
    }

    private suspend fun make(mine: Int) {
        val game = kind ?: return
        stopListening()
        result = null
        state.guarded { Core.call("game_new", game, level, bars, tempo, clef) } ?: return
        madeKind = game // the core holds these bars now, wanted or not
        if (mine != making) return
        remember() // only a choice that made bars is kept for the next time
        engrave(mine)
    }

    /**
     * The same bars engraved again for the other layout's paper, the phone's or the tablet's: also
     * while the piece is shown, as coming back to the game keeps its bars.
     */
    fun paperChanged() {
        if (madeKind == null || sheets == null) return
        val mine = making // not a new generation: bars on their way are still wanted
        scope.launch { engrave(mine) }
    }

    private suspend fun engrave(mine: Int) {
        val (width, height, margin) = if (state.compact) AppState.PHONE_PAPER else state.options.sheet
        val json = state.guarded { Core.call("game_engrave", width, height, margin, measurer) } ?: return
        val parsed = withContext(Dispatchers.Default) { Sheets.parse(json) }
        if (mine != making) return
        sheets = parsed
        view.fitting = true
        view.scrollX = 0f
        view.scrollY = 0f
    }

    private fun remember() {
        val game = kind ?: return
        preferences.edit()
            .putInt("game $game level", level)
            .putInt("game $game bars", bars)
            .putInt("game $game tempo", tempo)
            .apply { if (game == SIGHT) putString("game sight clef", clef) }
            .apply()
    }

    /** Hear the bars, after a bar of clicks; again, stop them. */
    fun listen() {
        if (listening) {
            stopListening()
            return
        }
        if (sheets == null || loadingSound) return // one at a time: game.mid is not written under a load
        state.stop() // the score's own playback
        state.claimAudio()
        result = null
        takeRunOff() // the run's marks go, as on the desktop
        val mine = making
        val ticket = ++hearing
        loadingSound = true
        scope.launch {
            try {
                val file = File(context.cacheDir, "game.mid")
                val read = state.guarded {
                    val about = JSONObject(Core.call("game_midi", file.absolutePath, beat, true))
                    if (!withContext(Dispatchers.IO) { sound.load(file) }) return@guarded null
                    about
                } ?: return@launch
                if (mine != making || ticket != hearing) return@launch // stopped, or other bars, meanwhile
                lead = read.getDouble("lead").toFloat()
                listening = true
                state.followMetronome() // the bars carry their own clicks
                sound.play()
            } finally {
                loadingSound = false
            }
        }
    }

    fun stopListening() {
        hearing++ // a Listen still loading must not play
        if (!listening) return
        listening = false
        sound.stop()
        position = 0f
        state.followMetronome()
    }

    /** Called on every frame: follow the bars heard. */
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

    companion object {
        const val RHYTHM = "rhythm"
        const val SIGHT = "sight"

        /** The Dictation tab: shown as a game is, but made, written and marked by [Dictation]. */
        const val DICTATION = "dictation"

        /** The note the Tap button plays: B4, the rhythm's own, as on the desktop. */
        const val TAP_PITCH = 71

        const val DEFAULT_BARS = 4
        const val MOST_BARS = 8
        const val MIN_TEMPO = 30
        const val MAX_TEMPO = 200
    }
}
