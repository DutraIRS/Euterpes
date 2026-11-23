package io.github.dutrairs.euterpes

import android.content.Context
import android.util.Log
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import java.io.File

/** The pages of the navigation rail, in the desktop's order. */
enum class Page { WRITE, PRACTICE, TUNER, METRONOME, COMPOSITION, LIBRARY }

/** A folder of the library, as the facade gives it: Title Case name, folders, pieces. */
class LibraryFolder(
    val name: String,
    val path: List<String>,
    val folders: List<LibraryFolder>,
    val pieces: List<LibraryPiece>,
)

/** A piece of the library, with what is known of it, one fact to a line. */
class LibraryPiece(val slug: String, val title: String, val composer: String, val details: List<String>)

/**
 * Everything the screen shows and the actions on it: the open score and its engraving, playback,
 * the library, the metronome and the tuner's tone. Python is called through [Core]; the rest is
 * Compose state that the pages read.
 */
class AppState(private val context: Context, private val scope: CoroutineScope) {
    private val preferences = context.getSharedPreferences("euterpes", Context.MODE_PRIVATE)

    var ready by mutableStateOf(false)
        private set
    var failure by mutableStateOf<String?>(null)
        private set
    var page by mutableStateOf(Page.WRITE)
    var themeName by mutableStateOf(preferences.getString("theme", "system") ?: "system")
        private set
    var version = ""
        private set
    var sponsorUrl = ""
        private set

    // The score ----------------------------------------------------------------------------

    var title by mutableStateOf("")
        private set
    var scoreText by mutableStateOf("")
        private set

    /** Counts changes to the text from outside the text panel (edits, Undo, a new score). */
    var textVersion by mutableIntStateOf(0)
        private set
    var problems by mutableIntStateOf(0)
        private set
    var sheets by mutableStateOf<Sheets?>(null)
        private set
    var engraving by mutableStateOf(false)
        private set
    var showText by mutableStateOf(preferences.getBoolean("text panel", true))
        private set
    var ribbonTab by mutableIntStateOf(3)
    val view = ScoreViewState()
    private val measurer = Measurer()

    // Playback ------------------------------------------------------------------------------

    private val player = Player()
    var playing by mutableStateOf(false)
        private set
    var seconds by mutableFloatStateOf(0f)
        private set
    var tempoPercent by mutableIntStateOf(100)
        private set
    private var stretch = 1f
    var muted by mutableStateOf(false)
        private set
    var message by mutableStateOf("")
        private set
    private var messageJob: Job? = null

    /** Seconds of the performance at the written tempo, where the cursor is. */
    val writtenSeconds: Float get() = seconds / stretch

    // The library ---------------------------------------------------------------------------

    var library by mutableStateOf<LibraryFolder?>(null)
        private set
    var chosenPiece by mutableStateOf<LibraryPiece?>(null)

    // The metronome -------------------------------------------------------------------------

    val metronome = Metronome()
    var metronomeOn by mutableStateOf(false)
        private set
    var perMinute by mutableIntStateOf(preferences.getInt("tempo", 90))
        private set
    var beatsPerBar by mutableIntStateOf(preferences.getInt("beats", 4))
        private set
    var accentFirst by mutableStateOf(preferences.getBoolean("accent", true))
        private set
    var tempoWord by mutableStateOf("")
        private set
    var swing by mutableStateOf<Swing?>(null)
        private set

    // The tuner -----------------------------------------------------------------------------

    val tone = ReferenceTone()
    var reference by mutableFloatStateOf(preferences.getFloat("a4", 440f))
        private set
    var toneMidi by mutableIntStateOf(preferences.getInt("tone", 69))
        private set
    var instrument by mutableStateOf(preferences.getString("instrument", "chromatic") ?: "chromatic")
        private set
    var toneOn by mutableStateOf(false)
        private set
    var strings by mutableStateOf<Map<String, List<TunerNote>>>(emptyMap())
        private set

    /** Start Python, fill the library on the first run, and open the opening score. */
    fun start() = scope.launch {
        try {
            val names = Core.start(context)
            version = names.getString("version")
            sponsorUrl = names.getString("sponsor")
            ready = true
            loadLibrary()
            loadPalette()
            refreshTempoWord()
            loadStrings()
            openPiece(OPENING_PIECE, showWrite = true, announce = false)
        } catch (error: Exception) {
            Log.e(TAG, "Python did not start", error)
            failure = error.toString()
        }
    }

    private fun save(edit: android.content.SharedPreferences.Editor.() -> Unit) {
        preferences.edit().apply(edit).apply()
    }

    fun chooseTheme(name: String) {
        themeName = name
        save { putString("theme", name) }
    }

    /** Show a short message in the bar for a few seconds. */
    fun flash(text: String) {
        message = text
        messageJob?.cancel()
        messageJob = scope.launch {
            delay(6000)
            message = ""
        }
    }

    private suspend fun <T> guarded(block: suspend () -> T): T? = try {
        block()
    } catch (error: Exception) {
        Log.e(TAG, "A call to the core failed", error)
        flash(context.getString(R.string.something_wrong, error.message ?: error.toString()))
        null
    }

    // The library ---------------------------------------------------------------------------

    private suspend fun loadLibrary() {
        val json = guarded { Core.call("library_tree") } ?: return
        library = withContext(Dispatchers.Default) { folder(JSONObject(json)) }
    }

    private fun folder(json: JSONObject): LibraryFolder {
        val folders = json.getJSONArray("folders")
        val pieces = json.getJSONArray("pieces")
        return LibraryFolder(
            json.getString("name"),
            json.getJSONArray("path").strings(),
            (0 until folders.length()).map { folder(folders.getJSONObject(it)) },
            (0 until pieces.length()).map {
                val piece = pieces.getJSONObject(it)
                LibraryPiece(
                    piece.getString("slug"), piece.getString("title"),
                    piece.getString("composer"), piece.getJSONArray("details").strings(),
                )
            },
        )
    }

    private fun JSONArray.strings() = (0 until length()).map { getString(it) }

    /** Open a library piece, engrave it and get it ready to play, then show the Write page. */
    fun openPiece(slug: String, showWrite: Boolean = true, announce: Boolean = true) =
        scope.launch {
            stop()
            engraving = true
            val opened = guarded { JSONObject(Core.call("open_piece", slug)) }
            if (opened == null) {
                engraving = false
                return@launch
            }
            title = opened.getString("title")
            scoreText = opened.getString("text")
            textVersion++
            undone.clear() // a new score starts a new history
            redone.clear()
            canUndo = false
            canRedo = false
            chosen = emptyList()
            problems = opened.getInt("problems")
            if (showWrite) page = Page.WRITE
            engrave()
            prepareMidi()
            if (announce) flash(context.getString(R.string.opened, title))
            if (problems > 0) flash(context.getString(R.string.problems, problems))
        }

    /** Engrave the open score; a new score starts fitted at its top, an edited one stays put. */
    private suspend fun engrave(keepView: Boolean = false) {
        engraving = true
        val json = guarded { Core.call("engrave", 210.0, 297.0, 20.0, measurer) }
        if (json != null) {
            sheets = withContext(Dispatchers.Default) { Sheets.parse(json) }
            if (!keepView) {
                view.fitting = true
                view.scrollX = 0f
                view.scrollY = 0f
            }
        }
        engraving = false
    }

    // Editing ------------------------------------------------------------------------------

    /** The notes chosen on the staff, the primary one last, and which of its notes. */
    var chosen by mutableStateOf<List<Int>>(emptyList())
        private set
    private var chosenNote = 0
    var palette by mutableStateOf<PaletteData?>(null)
        private set

    /** A command that needs words, a number or a choice first: its dialog is open. */
    var asking by mutableStateOf<String?>(null)
    private val undone = ArrayDeque<String>()
    private val redone = ArrayDeque<String>()
    var canUndo by mutableStateOf(false)
        private set
    var canRedo by mutableStateOf(false)
        private set
    private var typing: Job? = null
    private var typedFrom = ""

    private suspend fun loadPalette() {
        val json = guarded { Core.call("palette") } ?: return
        palette = withContext(Dispatchers.Default) { PaletteData.parse(json) }
    }

    /** Choose the note tapped on the staff, or none (a tap on bare paper). */
    fun choose(found: Pair<Int, Int>?) {
        chosen = if (found == null) emptyList() else listOf(found.first)
        chosenNote = found?.second?.coerceAtLeast(0) ?: 0
    }

    /** Do a palette symbol or a tool on the chosen notes, as the desktop's staff editor does. */
    fun command(command: String) {
        if (command in ASKED) {
            asking = command
            return
        }
        if (chosen.isEmpty()) {
            flash(context.getString(R.string.choose_first))
            return
        }
        scope.launch {
            val json = guarded {
                Core.call("edit", command, JSONArray(chosen).toString(), chosenNote)
            } ?: return@launch
            val done = JSONObject(json)
            val message = done.optString("message")
            if (message.isNotEmpty()) flash(message)
            if (done.getBoolean("changed")) {
                remember(scoreText)
                show(done)
            }
            val ids = done.getJSONArray("chosen")
            chosen = (0 until ids.length()).map { ids.getInt(it) }
        }
    }

    private fun remember(before: String) {
        undone.addLast(before)
        if (undone.size > HISTORY) undone.removeFirst()
        redone.clear()
        canUndo = true
        canRedo = false
    }

    /** Show a score's text the core has read again: the text, its problems, the score, sound. */
    private suspend fun show(read: JSONObject) {
        scoreText = read.getString("text")
        textVersion++
        problems = read.getInt("problems")
        engrave(keepView = true)
        prepareMidi()
    }

    fun undo() = step(undone, redone)

    fun redo() = step(redone, undone)

    private fun step(from: ArrayDeque<String>, to: ArrayDeque<String>) {
        val text = from.removeLastOrNull() ?: return
        to.addLast(scoreText)
        canUndo = undone.isNotEmpty()
        canRedo = redone.isNotEmpty()
        chosen = emptyList()
        scope.launch {
            val read = guarded { JSONObject(Core.call("set_text", text)) } ?: return@launch
            show(read)
        }
    }

    /** Text typed in the text panel: shown at once, read again once typing pauses. */
    fun type(text: String) {
        if (text == scoreText) return
        if (typing?.isActive != true) typedFrom = scoreText // one Undo takes back the whole burst
        scoreText = text
        typing?.cancel()
        typing = scope.launch {
            delay(TYPING_PAUSE)
            remember(typedFrom)
            val read = guarded { JSONObject(Core.call("set_text", text)) } ?: return@launch
            chosen = emptyList()
            problems = read.getInt("problems")
            engrave(keepView = true)
            prepareMidi()
        }
    }

    // Playback ------------------------------------------------------------------------------

    private suspend fun prepareMidi() {
        val file = File(context.cacheDir, "score.mid")
        guarded {
            Core.call("write_midi_file", file.absolutePath, tempoPercent)
            withContext(Dispatchers.IO) { player.load(file) }
        }
        stretch = 100f / tempoPercent
    }

    fun playPause() {
        if (player.playing) {
            player.pause()
        } else {
            player.play()
        }
        playing = player.playing
    }

    /** Stop and go back to the start. */
    fun stop() {
        player.stop()
        playing = false
        seconds = 0f
    }

    /** Change the tempo, in per cent of the written tempo, keeping the place in the music. */
    fun changeTempo(percent: Int) {
        val chosen = percent.coerceIn(25, 200)
        if (chosen == tempoPercent) return
        val written = writtenSeconds
        val wasPlaying = player.playing
        player.pause()
        tempoPercent = chosen
        scope.launch {
            prepareMidi()
            player.seek(written * stretch)
            seconds = written * stretch
            if (wasPlaying) player.play()
            playing = player.playing
        }
    }

    fun toggleMute() {
        muted = !muted
        SoundStream.muted = muted
        player.applyVolume()
    }

    /** Called on every frame: follow playback, the metronome and the tone. */
    fun tick() {
        if (player.loaded) {
            seconds = player.seconds
            if (player.finished && playing) {
                playing = false
            }
        }
        swing = if (metronomeOn) metronome.swing() else null
        if (toneOn && !tone.sounding) toneOn = false
    }

    // The score view ------------------------------------------------------------------------

    fun toggleText() {
        showText = !showText
        view.fitting = true
        save { putBoolean("text panel", showText) }
    }

    // The metronome -------------------------------------------------------------------------

    fun setMetronome(on: Boolean) {
        metronomeOn = on
        if (on) metronome.start(perMinute, beatsPerBar, accentFirst) else metronome.close()
    }

    fun changePerMinute(value: Int, restart: Boolean = true) {
        perMinute = value.coerceIn(SLOWEST, FASTEST)
        save { putInt("tempo", perMinute) }
        refreshTempoWord()
        if (restart && metronomeOn) metronome.start(perMinute, beatsPerBar, accentFirst)
    }

    fun changeBeats(value: Int) {
        beatsPerBar = value.coerceIn(1, 12)
        save { putInt("beats", beatsPerBar) }
        if (metronomeOn) metronome.start(perMinute, beatsPerBar, accentFirst)
    }

    fun changeAccent(on: Boolean) {
        accentFirst = on
        save { putBoolean("accent", on) }
        if (metronomeOn) metronome.start(perMinute, beatsPerBar, accentFirst)
    }

    fun tapTempo() = scope.launch {
        val found = guarded { Core.number("tap", System.nanoTime() / 1e9) } ?: return@launch
        if (found > 0) changePerMinute(Math.round(found).toInt())
    }

    private fun refreshTempoWord() = scope.launch {
        tempoWord = guarded { Core.call("tempo_word", perMinute) } ?: ""
    }

    // The tuner -----------------------------------------------------------------------------

    private suspend fun loadStrings() {
        val json = guarded { Core.call("tuner_strings", reference.toDouble()) } ?: return
        val root = JSONObject(json)
        strings = root.keys().asSequence().associateWith { key ->
            val notes = root.getJSONArray(key)
            (0 until notes.length()).map { TunerNote.of(notes.getJSONObject(it)) }
        }
    }

    fun chooseInstrument(key: String) {
        instrument = key
        save { putString("instrument", key) }
        strings[key]?.firstOrNull()?.let { first ->
            if (strings[key]?.none { it.midi == toneMidi } == true) chooseTone(first.midi)
        }
    }

    fun chooseTone(midi: Int) {
        toneMidi = midi.coerceIn(12, 119)
        save { putInt("tone", toneMidi) }
        if (toneOn) tone.play(frequency(toneMidi))
    }

    fun changeReference(hertz: Float) {
        reference = hertz.coerceIn(400f, 480f)
        save { putFloat("a4", reference) }
        if (toneOn) tone.play(frequency(toneMidi))
        scope.launch { loadStrings() }
    }

    /** The frequency of a MIDI note at the chosen tuning of A4. */
    fun frequency(midi: Int): Double = reference * Math.pow(2.0, (midi - 69) / 12.0)

    fun toggleTone() {
        toneOn = !toneOn
        if (toneOn) tone.play(frequency(toneMidi)) else tone.stop()
    }

    fun strike() {
        toneOn = false
        tone.strike(frequency(toneMidi))
    }

    /** Leaving the app silences it: the music pauses, the metronome and the tone stop. */
    fun pauseForBackground() {
        if (player.playing) player.pause()
        playing = false
        if (metronomeOn) setMetronome(false)
        if (toneOn) toggleTone()
    }

    /** Whether the Options dialog is open. */
    var optionsOpen by mutableStateOf(false)

    fun release() {
        player.release()
        metronome.close()
        tone.close()
    }

    companion object {
        const val TAG = "Euterpes"
        const val OPENING_PIECE = "seikilos-epitaph"
        const val SLOWEST = 30
        const val FASTEST = 250

        /** Commands that ask for something first: words, a tempo, a metre, a key. */
        val ASKED = setOf("text", "tempo", "time other", "key other")

        /** How many steps Undo goes back. */
        const val HISTORY = 100

        /** How long typing pauses before the score is read again, in milliseconds. */
        const val TYPING_PAUSE = 600L
    }
}

/** A palette symbol: what it does, its music-font glyph (or words), and its name. */
class Symbol(val command: String, val glyph: String, val tip: String)

/** Symbols that belong together on a ribbon tab, under a caption. */
class SymbolGroup(val caption: String, val tab: String, val symbols: List<Symbol>)

/** The desktop's palette, from the core: its groups, and every key Another key… offers. */
class PaletteData(val groups: List<SymbolGroup>, val keys: List<Pair<String, String>>) {
    /** The groups of a ribbon tab: "write", "marks" or "score". */
    fun tab(name: String) = groups.filter { it.tab == name }

    companion object {
        fun parse(json: String): PaletteData {
            val root = JSONObject(json)
            val groups = root.getJSONArray("groups")
            val keys = root.getJSONArray("keys")
            return PaletteData(
                (0 until groups.length()).map { index ->
                    val group = groups.getJSONObject(index)
                    val symbols = group.getJSONArray("symbols")
                    SymbolGroup(
                        group.getString("caption"),
                        group.getString("tab"),
                        (0 until symbols.length()).map {
                            val s = symbols.getJSONArray(it)
                            Symbol(s.getString(0), s.getString(1), s.getString(2))
                        },
                    )
                },
                (0 until keys.length()).map { keys.getJSONArray(it).let { k -> k.getString(0) to k.getString(1) } },
            )
        }
    }
}

/** A note the tuner can sound: its MIDI number, name, octave and frequency. */
class TunerNote(val midi: Int, val name: String, val octave: Int, val hertz: Double) {
    companion object {
        fun of(json: JSONObject) = TunerNote(
            json.getInt("midi"), json.getString("name"), json.getInt("octave"),
            json.getDouble("hz"),
        )
    }
}
