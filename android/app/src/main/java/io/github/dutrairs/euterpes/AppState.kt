package io.github.dutrairs.euterpes

import android.content.Context
import android.os.SystemClock
import android.util.Log
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Rect
import androidx.compose.ui.text.TextRange
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateMapOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.runtime.snapshotFlow
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.TimeoutCancellationException
import kotlinx.coroutines.async
import kotlinx.coroutines.coroutineScope
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.collectLatest
import kotlinx.coroutines.launch
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.io.IOException

/** The pages of the navigation rail, in the desktop's order. */
enum class Page { WRITE, PRACTICE, TOOLS, LIBRARY, OPTIONS }

/** A text block being written: where it goes, or which it is, and whether its text is LaTeX. */
data class AnnotationEntry(
    val page: Int,
    val point: Offset,
    val number: Int? = null,
    val text: String = "",
    val kind: String = "text",
)

/** An error or a warning in the score's text, as the desktop marks and lists it. */
data class TextProblem(
    val start: Int,
    val end: Int,
    val line: Int,
    val written: String,
    val message: String,
    val error: Boolean,
)

/** The problems the core found in the text it read: the "marks" of its answer. */
fun textProblems(read: JSONObject): List<TextProblem> {
    val marks = read.optJSONArray("marks") ?: return emptyList()
    return (0 until marks.length()).map {
        val mark = marks.getJSONObject(it)
        TextProblem(
            mark.getInt("start"),
            mark.getInt("end"),
            mark.getInt("line"),
            mark.getString("written"),
            mark.getString("message"),
            mark.getBoolean("error"),
        )
    }
}

/** The problem after the one at [shown], or the first at or after the cursor [caret], as the desktop's. */
fun nextProblem(problems: List<TextProblem>, shown: Int?, caret: Int): Int? = when {
    problems.isEmpty() -> null
    shown != null -> (shown + 1) % problems.size
    else -> problems.indexOfFirst { it.start >= caret }.takeIf { it >= 0 } ?: 0
}

/** [caretFollow]'s answer when the score lets go of the note the text cursor chose. */
const val CARET_LETS_GO = -1

/**
 * What the score does when the text cursor moves onto [event] (-1 for no note), as the desktop's
 * score follows its editor: the note to choose, [CARET_LETS_GO], or null for nothing. A cursor
 * off any note lets go only of the note it chose itself ([followed]), never of notes chosen
 * on the score.
 */
fun caretFollow(event: Int, chosen: List<Int>, followed: Int?): Int? = when {
    event >= 0 -> event.takeIf { chosen != listOf(event) }
    followed != null && chosen == listOf(followed) -> CARET_LETS_GO
    else -> null
}

/**
 * Where [after] first differs from [before]: at the note Undo or Redo changed, whose choice they
 * give back, as the desktop's editor puts its cursor there.
 */
fun changedAt(before: String, after: String): Int = before.commonPrefixWith(after).length

/** A piece read from a file: its LilyPond text, and a first guess at its title and composer. */
data class ReadPiece(val text: String, val title: String, val composer: String)

/** A file of several [pieces], named [name], and what to do with the one chosen. */
class PiecesAsk(val pieces: List<ReadPiece>, val name: String, val take: (ReadPiece) -> Unit)

/** The pieces `read_import` found in a file: each of a file with several, or its one. */
fun readPieces(read: JSONObject): List<ReadPiece> {
    fun piece(it: JSONObject) = ReadPiece(it.getString("text"), it.optString("title"), it.optString("composer"))
    val found = read.optJSONArray("pieces") ?: return listOf(piece(read))
    return (0 until found.length()).map { piece(found.getJSONObject(it)) }.ifEmpty { listOf(piece(read)) }
}

/**
 * The text panel [width] dp wide once the divide is dragged [by] dp: no narrower than
 * [AppState.NARROWEST_TEXT], nor wider than [widest], which a turned tablet may have made smaller.
 */
fun dragDivide(width: Float, by: Float, widest: Float): Float =
    (width.coerceAtMost(widest) + by).coerceIn(AppState.NARROWEST_TEXT, maxOf(AppState.NARROWEST_TEXT, widest))

private data class EngravingRequest(
    val textVersion: Int,
    val width: Double,
    val height: Double,
    val margin: Double,
    val look: String,
    val view: String,
    val line: Double,
    val constant: Boolean,
    val annotations: String,
    val typed: Int,
)

/** A folder of the library, as the facade gives it: Title Case name, folders, pieces. */
class LibraryFolder(
    val name: String,
    val path: List<String>,
    val folders: List<LibraryFolder>,
    val pieces: List<LibraryPiece>,
)

/**
 * A piece of the library, with what is known of it, one fact to a line; its folder's path from
 * the library's root, and its PDF if it has one.
 */
class LibraryPiece(
    val slug: String,
    val path: String,
    val title: String,
    val composer: String,
    val details: List<String>,
    val pdf: String,
)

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
    private var shownPage by mutableStateOf(Page.WRITE)

    val practice by lazy { PracticeRun(this, context, scope) }
    val recordings by lazy { Recordings(this, context, scope) }
    val soundFonts by lazy { SoundFonts(this, context, scope) }

    /** How far the soundfont's sound is rendered, 0 to 1, while it is; null otherwise. */
    var soundShare by mutableStateOf<Float?>(null)
        private set
    private var soundJob: Job? = null
    val recorder by lazy { Recorder(this, context, scope) }
    val quest by lazy { Quest(this, context, scope) }

    /** What tells of another app taking the audio, or the headphones being unplugged. */
    private val audio = AudioGuard(context, taken = { interrupted(false) }, unplugged = { interrupted(true) })

    /** Notes tapped in the score, edits made on it and scores saved: the adventure watches them. */
    var noteTaps = 0
        private set
    var staffEdits = 0
        private set
    var saves = 0
        private set

    /** The page shown; leaving Tools closes what the tuner opened, as on the desktop. */
    var page: Page
        get() = shownPage
        set(value) {
            if (value != Page.TOOLS) leaveTuner()
            if (value != Page.PRACTICE && shownPage == Page.PRACTICE) practice.leave()
            if (value == Page.PRACTICE && shownPage != Page.PRACTICE) stop()
            if (value != Page.WRITE && shownPage == Page.WRITE) putToolsDown()
            if (value != shownPage && messagePage != null) {
                messageJob?.cancel()
                message = ""
                messagePage = null
            }
            shownPage = value
        }

    private var shownTool by mutableStateOf(
        Tool.entries.firstOrNull { it.name == preferences.getString("tool", null) } ?: Tool.METRONOME,
    )

    /** Which page of Tools is shown, remembered between runs. */
    var tool: Tool
        get() = shownTool
        set(value) {
            if (value != Tool.TUNER) leaveTuner()
            shownTool = value
            save { putString("tool", value.name) }
        }

    /** Show a page of Tools. */
    fun openTool(chosen: Tool) {
        tool = chosen
        page = Page.TOOLS
    }
    var themeName by mutableStateOf(preferences.getString("theme", "system") ?: "system")
        private set
    var version = ""
        private set
    var sponsorUrl = ""
        private set

    /** The documentation, and the page that starts a report of a problem, as the desktop's Help menu. */
    var docsUrl = ""
        private set
    var reportUrl = ""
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

    /** The errors and warnings of the text, marked in the text panel and listed one at a time. */
    var textProblems by mutableStateOf<List<TextProblem>>(emptyList())
        private set

    /** The problem the window shows, an index into [textProblems]; null with the window closed. */
    var problemShown by mutableStateOf<Int?>(null)
        private set

    /** What the text panel is asked to select, and a count that changes with each request. */
    var textMark by mutableStateOf<TextRange?>(null)
        private set
    var markVersion by mutableIntStateOf(0)
        private set

    /** Where the text panel's cursor is, for the first problem shown to be the one after it. */
    var caret = 0
    var sheets by mutableStateOf<Sheets?>(null)
        private set
    var engraving by mutableStateOf(false)
        private set
    var showText by mutableStateOf(preferences.getBoolean("text panel", true))
        private set
    var ribbonTab by mutableIntStateOf(VIEW_TAB)

    /** True on a phone-sized screen: the phone's layout, and the score on narrow paper. */
    var compact by mutableStateOf(false)
        private set

    /** Whether that phone lies on its side: a wide and low score, its tools beside it. */
    private var low = false

    /** The paper music beside or over its tools is engraved on: Options' sheet, or a phone's strip. */
    val strip: Triple<Double, Double, Double> get() = if (compact) PHONE_PAPER else options.sheet

    /** The open score's, which on a phone on its side has the width of the screen. */
    private val sheet get() = if (compact && low) LOW_PAPER else strip

    /** The name of the piece being opened, whose music is not here yet, or null. */
    var opening by mutableStateOf<String?>(null)
        private set

    /** On a phone, whether the text is shown in place of the score (there is no room for both). */
    var textView by mutableStateOf(false)
        private set

    /** On a phone, the palette tab open above the bottom bar, or -1 for none. */
    var paletteTab by mutableIntStateOf(-1)

    /** The section shown of each of the phone's ribbon tabs, by its name; the first if none. */
    val paletteSections = mutableStateMapOf<Int, String>()

    /** Whether the text is in sight: its panel on a tablet, its view on a phone. */
    val textShown: Boolean get() = if (compact) textView else showText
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
    var muted by mutableStateOf(preferences.getBoolean("muted", false))
        private set
    var message by mutableStateOf("")
        private set
    private var messageJob: Job? = null

    /** The page the message speaks of, if only one: it goes when another page is shown. */
    private var messagePage: Page? = null

    /** The seconds of count-in at the start of the file being played, and its clicks. */
    private var lead = 0f
    private var scoreClicks: List<ScoreClick> = emptyList()
    private val loading = Mutex()
    private var reloading = 0

    /** Seconds of the performance at the written tempo, where the cursor is. */
    val writtenSeconds: Float get() = seconds / stretch

    // The library ---------------------------------------------------------------------------

    var library by mutableStateOf<LibraryFolder?>(null)
        private set
    var chosenPiece by mutableStateOf<LibraryPiece?>(null)

    /** What the search finds, while something is searched for; else null. */
    var foundPieces by mutableStateOf<LibraryFolder?>(null)
        private set
    var librarySearch by mutableStateOf("")
        private set
    var libraryAsk by mutableStateOf<LibraryAsk?>(null)

    /** Set by the window: asks Android for a file to read, then calls back with it. */
    var chooseFile: ((then: (android.net.Uri?) -> Unit) -> Unit)? = null

    /** Set by the window: asks Android to let the app read a folder, [from] the place of a file. */
    var chooseFolder: ((from: android.net.Uri, then: (android.net.Uri?) -> Unit) -> Unit)? = null

    /** Set by the window: asks Android for several files to read. */
    var chooseFiles: ((then: (List<android.net.Uri>) -> Unit) -> Unit)? = null

    /** Set by the window: the camera app takes a picture into the file, then says if it did. */
    var takePicture: ((File, then: (Boolean) -> Unit) -> Unit)? = null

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

    /** Bars of clicks before the music when the score plays from the top. */
    var countIn by mutableIntStateOf(preferences.getInt("count in", 0))
        private set

    fun changeCountIn(bars: Int) {
        val chosen = bars.coerceIn(0, MAX_COUNT_IN)
        if (chosen == countIn) return
        reload {
            countIn = chosen
            save { putInt("count in", chosen) }
        }
    }

    /** Which way every pendulum swings first: the side its stick was let go on, right at first. */
    var swingSide by mutableFloatStateOf(1f)

    /** How the Metronome page shows the beat: the pendulum or one of the desktop's other views. */
    var beatView by mutableStateOf(BeatView.of(preferences.getString("beat view", null)))
        private set

    fun chooseBeatView(view: BeatView) {
        beatView = view
        save { putString("beat view", view.key) }
    }

    /** Whether the metronome shows behind the score's notes while it ticks. */
    var behindScore by mutableStateOf(preferences.getBoolean("behind score", false))
        private set

    /** How big it is there, in hundredths of what fits in the view. */
    var behindScoreSize by mutableIntStateOf(preferences.getInt("behind score size", 60))
        private set

    fun showBehindScore(shown: Boolean) {
        behindScore = shown
        save { putBoolean("behind score", shown) }
    }

    fun changeBehindScoreSize(percent: Int) {
        behindScoreSize = percent.coerceIn(GHOST_SMALLEST, GHOST_LARGEST)
        save { putInt("behind score size", behindScoreSize) }
    }

    /**
     * How long the picture (the cursor, the pendulums, the beat views) waits for the sound, in
     * milliseconds: Android plays sound a little after it says it has, by a delay each phone has
     * its own of, so the player sets it by ear, as the desktop's option.
     */
    var pictureDelay by mutableIntStateOf(preferences.getInt("picture delay", 0))
        private set

    fun changePictureDelay(ms: Int) {
        pictureDelay = ms.coerceIn(0, MAX_PICTURE_DELAY)
        save { putInt("picture delay", pictureDelay) }
    }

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

    /** Every MIDI note's spellings with their octaves, the plain one first. */
    var noteNames by mutableStateOf<List<List<String>>>(emptyList())
        private set

    /** The session's chart and summary, which the core works out from the readings sent it. */
    var chart by mutableStateOf(TuningChartData())
        private set
    var session by mutableStateOf<Session?>(null)
        private set
    private val unsent = mutableListOf<Pair<Double, Double>>()

    // Listening -----------------------------------------------------------------------------

    private val microphone = Microphone()

    /**
     * The microphone's global mute, as the desktop's bar has it: muted, nothing in the program
     * opens the microphone. Remembered between runs.
     */
    var micMuted by mutableStateOf(preferences.getBoolean("mic muted", false))
        private set
    var listening by mutableStateOf(false)
        private set

    /** Compare with the chosen note or string instead of the nearest note, as the desktop can. */
    var compareChosen by mutableStateOf(preferences.getBoolean("compare chosen", false))
        private set

    /** The note heard and how far off, or null; and the cents the needle shows, eased. */
    var heard by mutableStateOf<TunerReading?>(null)
        private set
    var needle by mutableFloatStateOf(0f)
        private set
    private var heardFrames = 0L
    private var quiet = 0

    /** Set by the window: asks Android for the microphone, then calls back with the answer. */
    var askMicrophone: ((granted: (Boolean) -> Unit) -> Unit)? = null

    /**
     * Start Python, fill the library on the first run, and show the score left unsaved, or else
     * open the opening one.
     */
    fun start() = scope.launch {
        // Copies of files imported, and sounds being written, when the app was last closed
        // midway: nothing reads them now.
        withContext(Dispatchers.IO) {
            File(context.cacheDir, IMPORTS).deleteRecursively()
            File(context.cacheDir, SOUNDS).deleteRecursively()
        }
        launch { Core.clearScan(context) }
        try {
            val left = withContext(Dispatchers.IO) { drafts.read() }
            val names = Core.start(context)
            version = names.getString("version")
            sponsorUrl = names.getString("sponsor")
            docsUrl = names.optString("docs")
            reportUrl = names.optString("report")
            opening = "" // the first score has no name before it is read
            ready = true
            loadLibrary()
            applyLook() // before the palette: keys are named in letters or solfège
            loadPalette()
            refreshTempoWord()
            loadStrings()
            loadNoteNames()
            soundFonts.load()
            useKeySounds()
            val restored = left != null && restoreDraft(left)
            followDrafts()
            settled = true
            val handed = handedOver
            handedOver = null
            if (restored) {
                // A file handed over waits: first, whether to save the changes brought back.
                handed?.let { openHandedOver(it.first, it.second) }
            } else if (handed == null || !importFrom(handed.first, handed.second)) {
                openFirst()
            }
            quest.load()
        } catch (error: Exception) {
            Log.e(TAG, "Python did not start", error)
            failure = error.toString()
        }
    }

    init {
        SoundStream.muted = muted // silenced last time, silent still
    }

    /** The score's options, and those of names, colours, the editor and exporting. */
    val options = ScoreOptions(context)

    /**
     * A choice that changes how the score is engraved or its notes named: tell the core, then
     * engrave again. [refit] fits the sheets afresh, for a paper of another size.
     */
    fun lookChanged(refit: Boolean = false) {
        relook?.cancel()
        relook = scope.launch {
            delay(LOOK_PAUSE) // several taps on − or + engrave once
            applyLook()
            loadPalette() // the keys' names follow letters or solfège
            loadNoteNames()
            loadStrings()
            if (sheets != null) inPlace { engrave(keepView = !refit) }
        }
    }

    private var relook: Job? = null

    private suspend fun applyLook() {
        Naming = options.noteNames
        guarded { Core.call("score_look", options.look()) }
    }

    private var shownOptionsPage by mutableIntStateOf(preferences.getInt("options_page", 0))

    /** The page of Options shown, remembered between runs, as Tools' page is. */
    var optionsPage: Int
        get() = shownOptionsPage
        set(value) {
            if (value == shownOptionsPage) return
            shownOptionsPage = value
            save { putInt("options_page", value) }
        }

    /** Open the piece that was open last time, if Options asks and it is still there. */
    private suspend fun openFirst() {
        val last = options.lastPiece.takeIf { options.openLast && it.isNotEmpty() }
        val found = last?.let { runCatching { JSONObject(Core.call("open_piece", it)) }.getOrNull() }
        if (found == null) {
            openPiece(OPENING_PIECE, announce = false)
        } else {
            begin(found, showWrite = true)
        }
    }

    private fun save(edit: android.content.SharedPreferences.Editor.() -> Unit) {
        preferences.edit().apply(edit).apply()
    }

    fun chooseTheme(name: String) {
        themeName = name
        save { putString("theme", name) }
    }

    /** Say what a file [read] tells the player to look at, long enough to write it down. */
    private fun flashNote(read: JSONObject) =
        read.optString("note").takeIf { it.isNotEmpty() }?.let { flash(it, millis = 30_000) }

    /** Show a short message in the bar for a few seconds; one [about] a page goes as it is left. */
    fun flash(text: String, about: Page? = null, millis: Long = 6000) {
        message = text
        messagePage = about
        messageJob?.cancel()
        messageJob = scope.launch {
            delay(millis)
            message = ""
        }
    }

    suspend fun <T> guarded(block: suspend () -> T): T? = try {
        block()
    } catch (stopped: CancellationException) {
        throw stopped // called off, as a drag is when the note is let go: nothing went wrong
    } catch (error: Exception) {
        failed(error)
        null
    } catch (error: OutOfMemoryError) {
        failed(error) // a picture or a file too large for the phone is said, not a crash
        null
    }

    private fun failed(error: Throwable) {
        if (error is NoScanModels) { // not a fault: this copy of the app reads no pictures
            flash(error.message.orEmpty())
            return
        }
        Log.e(TAG, "A call to the core failed", error)
        flash(context.getString(R.string.something_wrong, error.message ?: error.toString()))
    }

    // The library ---------------------------------------------------------------------------

    private suspend fun readLibrary(query: String): LibraryFolder? {
        val json = guarded { Core.call("library_tree", query) } ?: return null
        return withContext(Dispatchers.Default) { folder(JSONObject(json)) }
    }

    /** Read the library again; the piece chosen stays chosen while it is still shown. */
    private suspend fun loadLibrary() {
        library = readLibrary("") ?: return
        foundPieces = if (librarySearch.isBlank()) null else readLibrary(librarySearch)
        val chosen = chosenPiece?.path ?: return
        chosenPiece = (foundPieces ?: library)?.let { pieceIn(it, chosen) }
    }

    private var searching: Job? = null

    /** Show the pieces a search finds, as it is typed; a piece chosen and not found is let go. */
    fun searchLibrary(query: String) {
        librarySearch = query
        searching?.cancel()
        if (query.isBlank()) {
            foundPieces = null
            return
        }
        searching = scope.launch {
            delay(SEARCH_PAUSE) // one search for a word typed, not one for each of its letters
            val found = readLibrary(query)
            if (query != librarySearch) return@launch // an older search answers too late
            foundPieces = found
            val chosen = chosenPiece?.path ?: return@launch
            if (found != null && pieceIn(found, chosen) == null) chosenPiece = null // its details would stand alone
        }
    }

    /** The piece at [path] in [folder] or in a folder within it, if there. */
    private fun pieceIn(folder: LibraryFolder, path: String): LibraryPiece? =
        folder.pieces.firstOrNull { it.path == path } ?: folder.folders.firstNotNullOfOrNull { pieceIn(it, path) }

    /** Make, rename, move or remove a category or a piece, as the core does it. */
    fun changeLibrary(action: String, path: String, argument: String = "") {
        scope.launch {
            val json = guarded { Core.call("library_change", action, path, argument) } ?: return@launch
            val done = JSONObject(json)
            val error = done.getString("error")
            if (error.isNotEmpty()) flash(error)
            // Save follows the open piece renamed or moved; removed, it asks for a title again.
            owner = done.getString("owner")
            keepDraftSoon()
            if (action != "new category") chosenPiece = null // its path may have changed
            loadLibrary()
        }
    }

    /** Choose a file of music to add to the library; the open score is never touched. */
    fun addFromFile() {
        chooseFile?.invoke { uri ->
            if (uri == null) return@invoke
            scope.launch {
                val read = guarded {
                    val copy = copyIn(uri)
                    try {
                        readCopy(copy)
                    } finally {
                        withContext(Dispatchers.IO) { copy.parentFile?.deleteRecursively() }
                    }
                } ?: return@launch
                val error = read.getString("error")
                if (error.isNotEmpty()) {
                    flash(error)
                    return@launch
                }
                whichPiece(read, displayName(uri)) { piece ->
                    libraryAsk = LibraryAsk.Add(piece.text, piece.title, piece.composer)
                    flashNote(read)
                }
            }
        }
    }

    /** A file of several pieces, and what to do with the one the player chooses. */
    var piecesAsk by mutableStateOf<PiecesAsk?>(null)

    /**
     * Do [take] with the piece a file read holds, or, when it holds several, with the one the
     * player chooses, as the desktop asks.
     */
    private suspend fun whichPiece(read: JSONObject, name: String, take: suspend (ReadPiece) -> Unit) {
        val pieces = readPieces(read)
        if (pieces.size == 1) {
            take(pieces[0])
            return
        }
        val stem = name.substringAfterLast('/').substringBeforeLast('.')
        piecesAsk = PiecesAsk(pieces, stem) { piece -> scope.launch { take(piece) } }
    }

    /** Choose a file of music and show its contents as the current, unsaved score. */
    fun importScore() = whenSaved {
        chooseFile?.invoke { uri ->
            if (uri == null) return@invoke
            scope.launch { importFrom(uri) }
        }
    }

    /** A file handed over by another app before the start was done: opened in place of the last piece. */
    private var handedOver: Pair<android.net.Uri, String?>? = null

    /** Whether the start is done with the draft left: a file handed over before waits for it. */
    private var settled = false

    /**
     * Another app opens a file with Euterpes or shares one to it, as a file dropped on the
     * desktop's window: it is imported as the current, unsaved score.
     */
    fun openHandedOver(uri: android.net.Uri, type: String?) {
        if (!settled) {
            handedOver = uri to type // start() opens it once the core is up
            return
        }
        whenSaved { scope.launch { importFrom(uri, type) } }
    }

    /**
     * Read a file of music and show it as the current, unsaved score; false if it could not be,
     * or if the player is still to choose among its pieces.
     */
    private suspend fun importFrom(uri: android.net.Uri, type: String? = null): Boolean {
        val name = displayName(uri).substringAfterLast('/')
        if (name.lowercase().endsWith(".ly")) return openInPlace(uri, name)
        val read = guarded {
            val copy = copyIn(uri, type)
            try {
                readCopy(copy)
            } finally {
                withContext(Dispatchers.IO) { copy.parentFile?.deleteRecursively() }
            }
        } ?: return false
        return showRead(read, name)
    }

    /**
     * Show the piece a file read holds as the current, unsaved score, or the one the player
     * chooses among several; false if it could not be read, or the choice is still to come.
     */
    private suspend fun showRead(read: JSONObject, name: String): Boolean {
        if (read.getString("error").isNotEmpty()) {
            flash(read.getString("error"))
            return false
        }
        var shown = false
        whichPiece(read, name) { piece ->
            val opened = guarded { JSONObject(Core.call("open_text", piece.text)) } ?: return@whichPiece
            begin(opened, showWrite = true, kept = false)
            shown = true
            flashNote(read)
        }
        return shown
    }

    /**
     * Read a file copied in: the music of a picture or a PDF through homr, any other file by the
     * core's importer. Null when the player called the reading off.
     */
    private suspend fun readCopy(copy: File): JSONObject? =
        when (copy.extension.lowercase()) {
            in PICTURE_ENDINGS, PDF_ENDING -> scanned(copy)
            in RECORDING_ENDINGS -> listenedTo(copy)
            else -> JSONObject(Core.call("read_import", copy.absolutePath))
        }

    /** Whether the reading [ScanningDialog] waits for is a recording's, not a page's. */
    var hearingRecording by mutableStateOf(false)
        private set

    /**
     * The music of a recording, decoded by Android into a WAV beside it and listened to by the
     * core as the desktop listens; null if the player called it off meanwhile.
     */
    private suspend fun listenedTo(recording: File): JSONObject? {
        val turn = ++scanTurn
        scanning = true
        hearingRecording = true
        try {
            // Its own folder, inside the copy's (deleted with it), so the title is the file's name.
            val wav = File(recording.parentFile, "decoded/${recording.nameWithoutExtension}.wav")
            wav.parentFile?.mkdirs()
            val read = withContext(Dispatchers.IO) {
                try {
                    decodeToWav(recording, wav)
                } catch (_: IOException) {
                    return@withContext JSONObject().put("error", context.getString(R.string.listen_cannot_decode))
                }
                JSONObject(Core.listen(wav.absolutePath))
            }
            return read.takeIf { turn == scanTurn }
        } finally {
            if (turn == scanTurn) {
                scanning = false
                hearingRecording = false
            }
        }
    }

    /** Whether the app came with homr's models, and so has Scan. */
    val canScan: Boolean by lazy { ScanModels.shipped(context) }

    /** Whether a page is being read; [ScanningDialog] shows it. */
    var scanning by mutableStateOf(false)
        private set

    /** How many pages are being read: one of a picture, all of a PDF once they are drawn. */
    var scanPages by mutableIntStateOf(1)
        private set

    /** How much of them is read, from 0 to 1. */
    var scanShare by mutableFloatStateOf(0f)
        private set

    /** Counts readings begun or called off: a reading answers only if it is still the last. */
    @Volatile
    private var scanTurn = 0

    /**
     * The music of a picture, or of a PDF's pages, read by homr; null if the player called it off
     * meanwhile. homr asks after each staff whether to go on, so a reading called off ends there.
     */
    private suspend fun scanned(file: File): JSONObject? {
        val turn = ++scanTurn
        val wanted = { turn == scanTurn }
        scanPages = 1
        scanShare = 0f
        scanning = true
        try {
            var drawn = ""
            if (file.extension.lowercase() == PDF_ENDING) {
                val folder = File(file.parentFile, "pages")
                scanPages = withContext(Dispatchers.IO) { drawPages(file, folder, wanted) }
                drawn = folder.absolutePath
            }
            if (!wanted()) return null
            val follower = ScanFollower { share ->
                wanted().also { if (it) scanShare = share }
            }
            return JSONObject(Core.scan(context, file.absolutePath, drawn, follower)).takeIf { wanted() }
        } finally {
            if (wanted()) scanning = false
        }
    }

    /**
     * Call off the page being read: homr gives up after the staff it is on, its models let go of,
     * and nothing of it is opened. A recording being listened to finishes unseen.
     */
    fun cancelScan() {
        scanTurn++
        scanning = false
        hearingRecording = false
    }

    /**
     * Photograph a page with the camera app and show its music as the current, unsaved score,
     * once the open score's changes are seen to.
     */
    fun scanScore() {
        if (!canScan) { // the button shows anyway, so the way in is found, and says why not
            flash(context.getString(R.string.scan_no_models))
            return
        }
        whenSaved { takeScan() }
    }

    private fun takeScan() {
        val picture = File(context.cacheDir, "camera/scan.jpg")
        picture.parentFile?.mkdirs()
        picture.delete()
        takePicture?.invoke(picture) { taken ->
            if (!taken) return@invoke
            scope.launch {
                val read = try {
                    guarded { scanned(picture) }
                } finally {
                    withContext(Dispatchers.IO) { picture.delete() }
                } ?: return@launch
                showRead(read, picture.name)
            }
        }
    }

    /** The LilyPond file the open score is, which Save writes back to; null for any other score. */
    var fileInPlace by mutableStateOf<android.net.Uri?>(null)
        private set

    /**
     * A LilyPond file opened as itself, as the desktop opens one: its own text, unchanged, and
     * Save writing back to it when Android lets the app write there; false if it could not be
     * read, or is not UTF-8 text, which the core says.
     */
    private suspend fun openInPlace(uri: android.net.Uri, name: String): Boolean {
        val opened = guarded {
            val copy = copyIn(uri)
            try {
                JSONObject(Core.call("open_file", copy.absolutePath))
            } finally {
                withContext(Dispatchers.IO) { copy.parentFile?.deleteRecursively() }
            }
        } ?: return false
        if (opened.getString("error").isNotEmpty()) {
            flash(opened.getString("error"))
            return false
        }
        begin(opened, showWrite = true)
        if (title.isEmpty()) title = name.substringBeforeLast('.')
        fileInPlace = uri.takeIf { writable(it) }
        fileInPlace?.let { holdOn(it) }
        findIncluded(uri, missingFiles(opened))
        return true
    }

    // Included files --------------------------------------------------------------------------

    private val included = IncludedFiles(File(context.noBackupFilesDir, INCLUDED))

    /** The folder of the copies the open score's includes are read from; "" for none. */
    private var includedFolder by mutableStateOf("")

    /** How many scores have been shown: what was asked of one is not done to the next. */
    private var shownScores = 0

    /** The question for the files the open score includes that the app may not read. */
    var missingIncludes by mutableStateOf<MissingIncludes?>(null)
        private set

    /**
     * Read the files [missing] from a folder the player let the app read before, where it holds
     * the score at [source]; ask for them when some are still missing.
     */
    private suspend fun findIncluded(source: android.net.Uri, missing: List<List<String>>) {
        var still = missing
        val shown = shownScores
        for (tree in heldFolders()) {
            if (still.isEmpty()) return
            val within = scoreFolderIn(tree, source) ?: continue
            still = readFrom(tree, within, still) ?: return
        }
        if (still.isNotEmpty() && shown == shownScores) {
            missingIncludes = MissingIncludes(source, still, again = false, shown = shown)
        }
    }

    /** The score's folder within [tree], or null when the addresses do not say it is in there. */
    private fun scoreFolderIn(tree: android.net.Uri, source: android.net.Uri): String? {
        if (!android.provider.DocumentsContract.isDocumentUri(context, source) || source.authority != tree.authority) return null
        return runCatching {
            folderWithin(
                android.provider.DocumentsContract.getTreeDocumentId(tree),
                android.provider.DocumentsContract.getDocumentId(source),
            )
        }.getOrNull()
    }

    /**
     * Copy what [tree] holds of the files missing and read the score again, as long as that finds
     * more, since an included file may include others. What is still missing, or null when the
     * score shown is no longer the one asked about.
     */
    private suspend fun readFrom(tree: android.net.Uri, within: String, missing: List<List<String>>): List<List<String>>? {
        var still = missing
        while (still.isNotEmpty()) {
            val copied = withContext(Dispatchers.IO) { included.fetch(context.contentResolver, tree, within, still) }
            if (copied == 0) break
            still = readAgain(within) ?: return null
        }
        return still
    }

    /** Read the open score with the copies beside it; what it still does not find, or null. */
    private suspend fun readAgain(within: String): List<List<String>>? {
        val shown = shownScores
        val text = scoreText
        val folder = withContext(Dispatchers.IO) { included.folder(within).absolutePath }
        val read = guarded { JSONObject(Core.call("open_text", text, folder)) } ?: return null
        if (shown != shownScores) return null
        includedFolder = folder
        if (scoreText != text) return emptyList() // typed meanwhile: the next reading finds them
        show(read)
        read.getString("title").takeIf { it.isNotEmpty() }?.let { title = it }
        message = if (problems > 0) problemsFound() else ""
        return missingFiles(read)
    }

    /** The answer to the question for the included files: a folder, the files, or neither. */
    fun answerMissing(folder: Boolean?) {
        val asked = missingIncludes ?: return
        missingIncludes = null
        when (folder) {
            true -> chooseFolder?.invoke(asked.source) { tree -> if (tree != null) scope.launch { fromFolder(asked, tree) } }
            false -> chooseFiles?.invoke { chosen -> if (chosen.isNotEmpty()) scope.launch { fromFiles(asked, chosen) } }
            null -> Unit
        }
    }

    private suspend fun fromFolder(asked: MissingIncludes, tree: android.net.Uri) {
        if (asked.shown != shownScores) return
        holdFolder(tree)
        // A folder whose place beside the score Android does not tell counts as the score's own.
        val still = readFrom(tree, scoreFolderIn(tree, asked.source) ?: "", asked.missing) ?: return
        askAgain(asked, still)
    }

    private suspend fun fromFiles(asked: MissingIncludes, chosen: List<android.net.Uri>) {
        if (asked.shown != shownScores) return
        val within = included.within(includedFolder) ?: PICKED
        val copied = withContext(Dispatchers.IO) {
            val named = chosen.associateBy { displayName(it).substringAfterLast('/') }
            included.take(context.contentResolver, named, within, asked.missing)
        }
        val still = if (copied == 0) asked.missing else readAgain(within) ?: return
        askAgain(asked, still)
    }

    private fun askAgain(asked: MissingIncludes, still: List<List<String>>) {
        if (still.isEmpty() || asked.shown != shownScores) return
        missingIncludes = MissingIncludes(asked.source, still, again = true, shown = asked.shown)
    }

    /** The folders the player let the app read, the latest first. */
    private fun heldFolders(): List<android.net.Uri> = context.contentResolver.persistedUriPermissions
        .filter { it.isReadPermission && android.provider.DocumentsContract.isTreeUri(it.uri) }
        .sortedByDescending { it.persistedTime }
        .map { it.uri }

    /** Keep the leave to read [tree] for the next time, the few latest folders kept. */
    private fun holdFolder(tree: android.net.Uri) {
        val resolver = context.contentResolver
        val read = android.content.Intent.FLAG_GRANT_READ_URI_PERMISSION
        runCatching { resolver.takePersistableUriPermission(tree, read) }
        for (old in heldFolders().drop(HELD_FOLDERS)) {
            runCatching { resolver.releasePersistableUriPermission(old, read) }
        }
    }

    /**
     * Ask Android to let the app go on writing to the file opened, so that a draft of it brought
     * back later can still be saved there; the file held before is let go. A file another app
     * lends only for now cannot be held: Save then says so, and keeps the score in the library.
     */
    private fun holdOn(uri: android.net.Uri) {
        val resolver = context.contentResolver
        val both = android.content.Intent.FLAG_GRANT_READ_URI_PERMISSION or
            android.content.Intent.FLAG_GRANT_WRITE_URI_PERMISSION
        for (held in resolver.persistedUriPermissions) {
            // Folders let be read for included files are kept: see holdFolder.
            if (held.uri == uri || android.provider.DocumentsContract.isTreeUri(held.uri)) continue
            runCatching { resolver.releasePersistableUriPermission(held.uri, both) }
        }
        runCatching { resolver.takePersistableUriPermission(uri, both) }
    }

    /**
     * Whether a file given to the app is a document its place lets be written, as a file chosen
     * to open is on most phones. Should the writing still be refused, Save says so and asks for
     * a title in the library instead.
     */
    private fun writable(uri: android.net.Uri): Boolean {
        if (!android.provider.DocumentsContract.isDocumentUri(context, uri)) return false
        val flags = runCatching {
            context.contentResolver.query(uri, arrayOf(android.provider.DocumentsContract.Document.COLUMN_FLAGS), null, null, null)
                ?.use { if (it.moveToFirst()) it.getInt(0) else 0 }
        }.getOrNull() ?: 0
        return flags and android.provider.DocumentsContract.Document.FLAG_SUPPORTS_WRITE != 0
    }

    /** Save the score's text over the LilyPond file it was opened from, as the desktop's Save does. */
    private fun saveInPlace(uri: android.net.Uri, then: (() -> Unit)?) {
        val text = scoreText
        val annotations = annotationData
        val name = title.ifEmpty { context.getString(R.string.untitled) }
        scope.launch {
            val written = withContext(Dispatchers.IO) {
                runCatching { writeOver(uri, text.toByteArray(Charsets.UTF_8)) }
            }
            written.exceptionOrNull()?.let {
                // Refused after all: the score goes into the library, under a title asked for.
                flash(context.getString(R.string.not_saved, name, it.message ?: it.javaClass.simpleName))
                fileInPlace = null
                saveScore(then)
                return@launch
            }
            savedText = text
            savedAnnotations = annotations
            saves++
            keepDraftSoon()
            // Annotations live beside a library piece; a file elsewhere keeps its text alone.
            flash(context.getString(if (annotations.isEmpty()) R.string.saved else R.string.saved_text_only, name))
            then?.invoke()
        }
    }

    /**
     * Write [bytes] over a document, cut to their length. Some places refuse "wt"; their plain
     * "w" may keep the old file's tail after a shorter text, so the file is opened to read and
     * write instead and cut where the text ends. A place that allows neither throws, and Save
     * puts the score in the library instead: the file is never left half old.
     */
    private fun writeOver(uri: android.net.Uri, bytes: ByteArray) {
        val resolver = context.contentResolver
        val out = try {
            resolver.openOutputStream(uri, "wt")
        } catch (_: Exception) {
            null
        }
        if (out != null) {
            out.use { it.write(bytes) }
            return
        }
        val descriptor = resolver.openFileDescriptor(uri, "rw") ?: error(context.getString(R.string.not_written))
        descriptor.use {
            java.io.FileOutputStream(it.fileDescriptor).use { stream ->
                val channel = stream.channel
                channel.position(0)
                stream.write(bytes)
                channel.truncate(bytes.size.toLong())
            }
        }
    }

    /**
     * A copy of a chosen file, under its own name, which says what kind of file it is. A name
     * without a known ending takes one from the [type] the sender gave, when there is one.
     */
    private suspend fun copyIn(uri: android.net.Uri, type: String? = null): File = withContext(Dispatchers.IO) {
        val given = displayName(uri).substringAfterLast('/').ifBlank { "score" }
        val ending = given.substringAfterLast('.', "").lowercase()
        val kind = type?.lowercase()
        // Android's decoders tell a recording by its content, so any sound named one is read.
        val sound = ".m4a".takeIf { kind?.startsWith("audio/") == true && "midi" !in kind }
        val name = if (ending in READABLE_ENDINGS) given else given + (ENDING_OF_TYPE[kind] ?: sound ?: "")
        // A folder for this file alone, deleted with it: a reading called off still runs on, and
        // must neither lose its file to the next import nor take the next one's with it.
        val shared = File(context.cacheDir, IMPORTS).apply { mkdirs() }
        val folder = java.nio.file.Files.createTempDirectory(shared.toPath(), "in").toFile()
        val copy = File(folder, name)
        try {
            val source = context.contentResolver.openInputStream(uri)
                ?: error(context.getString(R.string.not_read))
            source.use { input -> copy.outputStream().use(input::copyTo) }
        } catch (failure: Throwable) {
            folder.deleteRecursively()
            throw failure
        }
        copy
    }

    /** Add a piece read from a file, with the details the player gave. */
    fun addPiece(text: String, details: Map<String, String>) {
        scope.launch {
            val json = guarded {
                Core.call("add_piece", text, JSONObject(details).toString(), details["folder"].orEmpty())
            } ?: return@launch
            loadLibrary()
            flash(context.getString(R.string.added_piece, JSONObject(json).getString("title")))
        }
    }

    /** A piece without a PDF, engraved by the core and drawn as pictures [width] pixels wide. */
    suspend fun engravedPages(piece: LibraryPiece, width: Int): List<android.graphics.Bitmap> {
        val json = guarded { Core.preview(piece.path, measurer) } ?: return emptyList()
        return withContext(Dispatchers.Default) {
            SheetWriter(music).pictures(Sheets.parse(json), width, PREVIEW_PAGES)
        }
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
                    piece.getString("slug"), piece.getString("path"), piece.getString("title"),
                    piece.getString("composer"), piece.getJSONArray("details").strings(),
                    piece.getString("pdf"),
                )
            },
        )
    }

    private fun JSONArray.strings() = (0 until length()).map { getString(it) }

    /** Every folder of the library, depth first: its path (`romantic/chopin`) and its name shown. */
    fun libraryFolders(): List<Pair<String, String>> {
        val found = mutableListOf<Pair<String, String>>()
        fun walk(folder: LibraryFolder, names: List<String>) {
            for (inner in folder.folders) {
                val shown = names + inner.name
                found += inner.path.joinToString("/") to shown.joinToString(" › ")
                walk(inner, shown)
            }
        }
        library?.let { walk(it, emptyList()) }
        return found
    }

    /**
     * Open a library piece on the Write page, engrave it and get it ready to play. The page shows
     * at once, empty under the piece's [name]: a long piece takes a while to read, and the tap
     * is seen to have worked.
     */
    fun openPiece(path: String, name: String = "", announce: Boolean = true) = whenSaved {
        stop()
        opening = name
        page = Page.WRITE
        scope.launch {
            val opened = guarded { JSONObject(Core.call("open_piece", path)) }
            if (opened == null) { // said already; the score that was open is still there
                opening = null
                return@launch
            }
            options.lastPiece = path
            begin(opened, showWrite = false)
            // A phone has the title over the score already, and the message would cover it.
            if (announce && !compact) flash(context.getString(R.string.opened, title))
        }
    }

    /** Start a new score from the desktop's own, once the open one's changes are seen to. */
    fun newScore() = whenSaved {
        scope.launch {
            val opened = guarded { JSONObject(Core.call("new_score")) } ?: return@launch
            begin(opened, showWrite = true)
            title = ""
        }
    }

    /**
     * Open the Record window, as the desktop's Record, once the open score's changes are seen
     * to: what is played there becomes a new score.
     */
    fun recordScore() = whenSaved { recorder.show() }

    /** A recording written down: shown as the current, unsaved score, with a note on it. */
    fun showRecorded(opened: JSONObject, note: String) {
        scope.launch {
            begin(opened, showWrite = true, kept = false)
            flash(note)
        }
    }

    /**
     * Show a score just opened: its text with a new history, engraved and ready to play. With
     * [showWrite], the Write page comes up at once, before the engraving. A score not [kept]
     * anywhere yet is unsaved from the start. [left] is the draft it comes back from, with its
     * changes.
     */
    private suspend fun begin(
        opened: JSONObject,
        showWrite: Boolean,
        kept: Boolean = true,
        left: Draft? = null,
    ) {
        typing?.cancel() // letters of the last score never reach this one
        unread = false
        typedFrom = null
        stop()
        solo = null // a part or bars chosen in the last piece mean nothing in this one
        loop = null
        annotationMode = null
        selectedAnnotation = null
        annotationEntry = null
        shownScores++
        sheets = null // the last score's music never stands under this one's title
        shownEngraving = null
        opening = null
        missingIncludes = null
        includedFolder = left?.included.orEmpty()
        if (left == null) included.clear() // the last score's copies
        val marks = opened.optJSONArray("annotations")
        annotationData = left?.annotations
            ?: marks?.let { (0 until it.length()).map { i -> it.getJSONObject(i).toString() } }.orEmpty()
        savedAnnotations = left?.savedAnnotations ?: annotationData
        annotationGeneration++
        title = left?.title ?: opened.getString("title")
        scoreText = opened.getString("text")
        savedText = left?.savedText ?: savedTextOf(scoreText, kept)
        owner = opened.optString("owner") // the library piece it is, if any
        // A LilyPond file opened in place says so once it is shown; a draft of one knows it.
        fileInPlace = left?.file?.takeIf { it.isNotEmpty() }?.let(android.net.Uri::parse)
        textVersion++
        history.clear() // a new score starts a new history
        canUndo = false
        canRedo = false
        chosen = emptyList()
        problems = opened.getInt("problems")
        countedIn()
        problemShown = null
        textMark = null
        foundProblems(opened)
        if (left != null && left.countedIn.isNotEmpty()) {
            anchored = left.countedIn // the marks still count in the text from before the typing
            anchoredProblems = 0
            followNotes()
        }
        if (showWrite) page = Page.WRITE
        keepDraftSoon() // before the engraving: the app may be in the background, and closed there
        prepareScore()
        if (problems > 0) flash(problemsFound())
    }

    private fun problemsFound() = context.resources.getQuantityString(R.plurals.problems, problems, problems)

    // The draft ------------------------------------------------------------------------------

    /** The unsaved score, kept where only the app can read it, and left out of backups. */
    private val drafts = DraftStore(File(context.noBackupFilesDir, DRAFT))

    /** Whether the start has had its say about the draft left: nothing is written before. */
    private var keeping = false

    /** The open score as a draft, or null while it has no unsaved changes. */
    private fun draft(): Draft? = if (!dirty) null else Draft(
        title, scoreText, savedText, annotationData, savedAnnotations, owner, fileInPlace?.toString().orEmpty(),
        includedFolder,
        if (annotationData.isEmpty() || anchored == scoreText) "" else anchored,
    )

    private fun writeDraft(draft: Draft?, ticket: Long) {
        runCatching { drafts.keep(draft, ticket) }
            .onFailure { Log.w(TAG, "The draft could not be kept", it) }
    }

    /**
     * Keep the draft before returning, or remove it once there are no changes to keep: for the
     * window being left, after which Android may close the app at any time.
     */
    fun keepDraft() {
        if (keeping) writeDraft(draft(), drafts.ticket())
    }

    /** The same without holding up the screen, which syncing the file to storage would. */
    private fun keepDraftSoon() {
        if (!keeping) return
        val draft = draft()
        val ticket = drafts.ticket()
        scope.launch(Dispatchers.IO) { writeDraft(draft, ticket) }
    }

    /** Keep the draft as the score changes, once the changes pause. */
    private fun followDrafts() {
        keeping = true
        scope.launch {
            snapshotFlow { draft() }.collectLatest {
                if (it != null) delay(DRAFT_PAUSE) // not at every letter typed
                val ticket = drafts.ticket()
                withContext(Dispatchers.IO) { writeDraft(it, ticket) }
            }
        }
    }

    /**
     * Show the score left with unsaved changes as it was left, Save going where it did; false
     * when it could not be, and the draft then stays to be tried again.
     */
    private suspend fun restoreDraft(left: Draft): Boolean {
        val opened = guarded { JSONObject(Core.call("open_draft", left.text, left.owner, left.included)) } ?: return false
        drafts.shown()
        begin(opened, showWrite = true, left = left)
        fileInPlace?.let { findIncluded(it, missingFiles(opened)) }
        return true
    }

    // Saving --------------------------------------------------------------------------------

    /** The text as last opened or saved: the score has changes while its text differs. */
    private var savedText by mutableStateOf("")
    private var savedAnnotations by mutableStateOf<List<String>>(emptyList())

    /** The library piece Save writes back to, its path from the library's root; "" for none. */
    private var owner by mutableStateOf("")
    val dirty: Boolean get() = unsavedChanges(scoreText, savedText, annotationData, savedAnnotations)

    /** What waits on the question "Save the changes?": New, or another piece to open. */
    var confirming by mutableStateOf<(() -> Unit)?>(null)
    private var afterSave: (() -> Unit)? = null

    /** Do something that replaces the score, asking first if its changes are unsaved. */
    private fun whenSaved(action: () -> Unit) {
        if (dirty) confirming = action else action()
    }

    /** The answer to "Save the changes?": save then go on, go on without saving, or stay. */
    fun answerConfirm(save: Boolean?) {
        val action = confirming ?: return
        confirming = null
        when (save) {
            true -> saveScore(then = action)
            false -> action()
            null -> Unit
        }
    }

    /**
     * Save the score: over the LilyPond file it was opened from, over the player's own piece,
     * or under a title asked for first.
     */
    fun saveScore(then: (() -> Unit)? = null) {
        fileInPlace?.let { return saveInPlace(it, then) }
        if (owner.isEmpty()) {
            afterSave = then
            asking = SAVE_AS
            return
        }
        val text = scoreText
        val annotations = annotationData
        val counted = anchored
        scope.launch {
            guarded { Core.call("save_score", text, annotationJson(annotations), counted) } ?: return@launch
            savedText = text
            savedAnnotations = annotations
            saves++
            keepDraftSoon()
            loadLibrary() // its PDF is gone if the music changed: the preview follows
            flash(context.getString(R.string.saved, title.ifEmpty { context.getString(R.string.untitled) }))
            then?.invoke()
        }
    }

    /** Save a new score into the library under a title, in a folder of it (a path) or at its top. */
    fun saveAs(name: String, folder: String = "") {
        val text = scoreText
        val annotations = annotationData
        val counted = anchored
        val then = afterSave
        afterSave = null
        scope.launch {
            val saved = guarded {
                JSONObject(Core.call("save_new", text, name, folder, annotationJson(annotations), counted))
            } ?: return@launch
            savedText = text
            savedAnnotations = annotations
            owner = saved.getString("owner")
            saves++
            title = saved.getString("title")
            options.lastPiece = owner
            keepDraftSoon()
            loadLibrary()
            flash(context.getString(R.string.saved, title))
            then?.invoke()
        }
    }

    /** A save under a title was called off: what waited on it waits no more. */
    fun cancelSaveAs() {
        afterSave = null
    }

    // Export --------------------------------------------------------------------------------

    /** Set by the window: asks where to write a file, with a name and type, then calls back. */
    var createFile: ((name: String, mime: String, then: (android.net.Uri?) -> Unit) -> Unit)? = null

    /** The export being written, while one is (audio takes a few seconds), or null. */
    var exporting by mutableStateOf<ExportKind?>(null)
        private set
    private val music by lazy {
        androidx.core.content.res.ResourcesCompat.getFont(context, R.font.bravura) ?: android.graphics.Typeface.DEFAULT
    }

    /** Ask where, then write the score as PDF, a picture, MIDI, audio, MusicXML or its text. */
    fun export(kind: ExportKind) {
        if (exporting != null) {
            flash(context.getString(R.string.still_exporting))
            return
        }
        if (!options.exportWarn || kind == ExportKind.LILYPOND && annotationData.isEmpty()) {
            askWhere(kind)
            return
        }
        scope.launch {
            flushTyping()
            val format = if (kind == ExportKind.JPEG) "jpg" else kind.name.lowercase()
            val lost = if (kind == ExportKind.LILYPOND) emptyList() else
                guarded { JSONArray(Core.call("export_losses", format)).strings() } ?: return@launch
            val hasAnnotations = annotationData.isNotEmpty()
            val visual = kind in setOf(ExportKind.PDF, ExportKind.PNG, ExportKind.JPEG, ExportKind.SVG)
            val warnings = if (!hasAnnotations) lost else lost + context.getString(
                if (visual) R.string.annotation_export_visible else R.string.annotation_export_omitted
            )
            if (warnings.isEmpty()) askWhere(kind) else losing = Losing(kind, warnings, hasAnnotations)
        }
    }

    /** What the format chosen cannot hold, asked about before it is written; or null. */
    var losing by mutableStateOf<Losing?>(null)
        private set

    /** The answer to the warning: export all the same, perhaps never to be told again. */
    fun answerLosses(go: Boolean, quiet: Boolean = false) {
        val asked = losing ?: return
        losing = null
        if (!go) return
        if (quiet) options.exportWarn = false
        askWhere(asked.kind)
    }

    private fun askWhere(kind: ExportKind) {
        val stem = title.ifBlank { context.getString(R.string.untitled) }.replace(Regex("[\\\\/:*?\"<>|]"), " ").trim()
        createFile?.invoke("$stem.${kind.suffix}", kind.mime) { uri ->
            if (uri != null) writeExport(kind, uri)
        }
    }

    /** Whether the file takes a copy of the score inside it: asked for, and its format can carry one. */
    private fun carries(kind: ExportKind) =
        options.exportCopy && kind != ExportKind.LILYPOND && kind != ExportKind.PDF

    /** The file with a copy of the score inside it, where its format can carry one. */
    private suspend fun carrying(kind: ExportKind, bytes: ByteArray): ByteArray {
        if (!carries(kind)) return bytes
        val file = File(context.cacheDir, "carry.${kind.suffix}")
        return try {
            withContext(Dispatchers.IO) { file.writeBytes(bytes) }
            Core.call("export_carry", file.absolutePath)
            withContext(Dispatchers.IO) { file.readBytes() }
        } finally {
            file.delete()
        }
    }

    /** Ask where, then write what [bytes] gives to a file of a name and type. */
    fun writeFile(name: String, mime: String, bytes: suspend () -> ByteArray) = askAndWrite(name, mime) { uri ->
        val made = bytes()
        put(uri) { it.write(made) }
    }

    /** Ask where, then write the sound [made] gives as a WAV or MP3 file, however long it is. */
    fun writeSound(name: String, kind: ExportKind, made: suspend () -> Samples) = askAndWrite(name, kind.mime) { uri ->
        val spare = spareSound(kind.suffix)
        try {
            writeSoundFile(made(), kind, spare)
            put(uri) { out -> spare.inputStream().use { it.copyTo(out) } }
        } finally {
            spare.delete()
        }
    }

    /** Ask where, then [write] to the place chosen and say it is saved. */
    private fun askAndWrite(name: String, mime: String, write: suspend (android.net.Uri) -> Unit) {
        createFile?.invoke(name, mime) { uri ->
            if (uri == null) return@invoke
            scope.launch {
                val written = guarded {
                    write(uri)
                    displayName(uri)
                }
                if (written != null) flash(context.getString(R.string.saved, written))
            }
        }
    }

    /** Write over the place the player chose. */
    private suspend fun put(uri: android.net.Uri, write: (java.io.OutputStream) -> Unit) = withContext(Dispatchers.IO) {
        context.contentResolver.openOutputStream(uri, "wt")?.use(write)
            ?: error(context.getString(R.string.not_written))
    }

    /** A file of its own in the cache for a sound being written; any left behind go at the next start. */
    private fun spareSound(suffix: String): File =
        File.createTempFile("sound", ".$suffix", File(context.cacheDir, SOUNDS).apply { mkdirs() })

    /** Write [sound] to [file] as WAV or MP3, a block at a time: half an hour is never held whole. */
    private suspend fun writeSoundFile(sound: Samples, kind: ExportKind, file: File) {
        if (kind != ExportKind.MP3) {
            withContext(Dispatchers.Default) { sound.writeWav(file) }
            return
        }
        val raw = spareSound("pcm")
        try {
            withContext(Dispatchers.Default) { raw.outputStream().use { sound.writePcm(it) } }
            val failure = Core.call("encode_mp3", raw.absolutePath, file.absolutePath, Renderer.RATE)
            if (failure.isNotEmpty()) error(failure)
        } finally {
            raw.delete()
        }
    }

    /** Whether the picture last exported had to be drawn small, the piece being long. */
    private var smallPicture = false

    private fun writeExport(kind: ExportKind, uri: android.net.Uri) = scope.launch {
        exporting = kind
        smallPicture = false
        val audio = kind == ExportKind.WAV || kind == ExportKind.MP3
        if (audio) flash(context.getString(R.string.rendering))
        val font = if (audio) soundFonts.chosen else null
        val written = guarded {
            if (audio) {
                // A long piece's sound is never held whole: it goes from file to file to the place chosen.
                val spare = spareSound(kind.suffix)
                try {
                    val sound = if (font != null) soundfontFile(kind, font, spare) else builtInFile(kind, spare)
                    if (carries(kind)) Core.call("export_carry", sound.absolutePath)
                    put(uri) { out -> sound.inputStream().use { it.copyTo(out) } }
                } finally {
                    spare.delete()
                }
            } else {
                val bytes = carrying(kind, exportBytes(kind))
                put(uri) { it.write(bytes) }
            }
            displayName(uri)
        }
        exporting = null
        val said = if (smallPicture) R.string.saved_small_picture else R.string.saved
        if (written != null) flash(context.getString(said, written))
    }

    /** The score's sound in the built-in sound, written to [spare] as a WAV or MP3 file. */
    private suspend fun builtInFile(kind: ExportKind, spare: File): File {
        flushTyping()
        val told = Core.call("performance_notes")
        val notes = withContext(Dispatchers.Default) {
            val rows = JSONArray(told)
            (0 until rows.length()).map {
                val row = rows.getJSONArray(it)
                RenderedNote(row.getDouble(0), row.getDouble(1), row.getInt(2), row.getInt(3))
            }
        }
        writeSoundFile(Performance(notes), kind, spare)
        return spare
    }

    /** The file's bytes, from the core's latest reading of the text (typing read at once). */
    private suspend fun exportBytes(kind: ExportKind): ByteArray {
        flushTyping()
        return when (kind) {
            ExportKind.LILYPOND -> scoreText.toByteArray()
            ExportKind.MUSICXML -> Core.call("export_musicxml").toByteArray()
            ExportKind.SVG -> Core.call("export_svg", Outliner(music), measurer, annotationJson(annotationData)).toByteArray()
            ExportKind.MIDI -> {
                val file = File(context.cacheDir, "export.mid")
                Core.call("write_midi_file", file.absolutePath, 100)
                withContext(Dispatchers.IO) { file.readBytes().also { file.delete() } }
            }
            ExportKind.PDF -> {
                val (width, height, margin) = options.sheet
                Core.call("score_look", options.look())
                val json = Core.call(
                    "engrave", width, height, margin, measurer, PAGES, 0.0, false, false,
                    annotationJson(annotationData),
                )
                val sheets = Sheets.parse(json)
                val dress = options.pageDress(sheets)
                withContext(Dispatchers.Default) { SheetWriter(music).pdf(sheets, dress) }
            }
            ExportKind.PNG, ExportKind.JPEG -> {
                val json = Core.call("engrave_picture", measurer, annotationJson(annotationData))
                withContext(Dispatchers.Default) {
                    val writer = SheetWriter(music)
                    val sheets = Sheets.parse(json)
                    val longest = if (kind == ExportKind.JPEG) JPEG_SIDE else Float.MAX_VALUE
                    smallPicture = pictureIsSmall(sheets.width, sheets.height, longest)
                    if (kind == ExportKind.PNG) writer.png(sheets) else writer.jpeg(sheets)
                }
            }
            // Written from file to file: soundfontFile and builtInFile.
            ExportKind.WAV, ExportKind.MP3 -> error("a sound is not held whole")
        }
    }

    /**
     * The score's sound in the chosen soundfont, as a WAV or MP3 file: rendered as the desktop
     * renders it, at the written tempo. The render is an export's own, so playback prepared
     * meanwhile (a note typed, the tempo changed) neither stops it nor is stopped by it.
     *
     * Gives back the file: the kept WAV itself when it goes out as it is, else [spare], which
     * holds the MP3, or the WAV's copy that takes the score inside it.
     */
    private suspend fun soundfontFile(kind: ExportKind, font: File, spare: File): File {
        flushTyping()
        val made = JSONObject(
            Core.call(
                "prepare_sound", soundFonts.sounds.absolutePath, font.absolutePath, soundFonts.preset,
                100, false, 0, "", -1, true,
            ),
        )
        if (!made.getBoolean("ready")) {
            val problem = Core.render(made.getInt("token"))
            if (problem.isNotEmpty()) error(problem)
        }
        val wav = File(made.getString("file"))
        if (kind == ExportKind.WAV) {
            if (!carries(kind)) return wav
            withContext(Dispatchers.IO) { wav.copyTo(spare, overwrite = true) }
            return spare
        }
        val raw = File(context.cacheDir, "soundfont.pcm")
        try {
            withContext(Dispatchers.IO) {
                java.io.DataInputStream(wav.inputStream().buffered()).use { input ->
                    input.readFully(ByteArray(WAV_HEADER)) // the samples alone, as LAME takes them
                    raw.outputStream().use { input.copyTo(it) }
                }
            }
            val failure = Core.call("encode_mp3", raw.absolutePath, spare.absolutePath, made.getInt("rate"))
            if (failure.isNotEmpty()) error(failure)
        } finally {
            raw.delete()
        }
        return spare
    }

    /** The name the picker gave the file, as the player sees it in their files. */
    private fun displayName(uri: android.net.Uri): String =
        runCatching { // the file's app may refuse, or be gone: the address's end then names it
            context.contentResolver.query(uri, arrayOf(android.provider.OpenableColumns.DISPLAY_NAME), null, null, null)
                ?.use { if (it.moveToFirst()) it.getString(0) else null }
        }.getOrNull() ?: uri.lastPathSegment.orEmpty()

    /**
     * What the engraving shown was asked for: the same again is not engraved again.
     */
    private var shownEngraving: EngravingRequest? = null

    /** The engravings under way: the score is being drawn anew while there is any. */
    private var drawing = 0

    /**
     * Engrave the open score; a new score starts fitted at its top, an edited one stays put.
     * A tablet shows A4 sheets, as the desktop; a phone a strip of paper, so the staff keeps a
     * readable size and the music reflows to the screen.
     */
    private suspend fun engrave(keepView: Boolean = false) {
        drawing++
        engraving = true
        try {
            do {
                val paper = sheet
                val (width, height, margin) = paper
                val line = lineFor()
                val annotations = annotationJson(annotationData)
                val request = EngravingRequest(
                    textVersion, width, height, margin, options.look(), options.view,
                    kotlin.math.round(line * 4) / 4, options.constantSpeed, annotations, typedVersion,
                )
                if (request == shownEngraving) continue
                val json = guarded {
                    Core.call(
                        "engrave", width, height, margin, measurer, options.view, line,
                        options.constantSpeed, true, annotations, compact,
                    )
                }
                if (json != null) {
                    sheets = withContext(Dispatchers.Default) { Sheets.parse(json) }
                    shownEngraving = request
                    if (!keepView || paper != sheet) {
                        view.fitting = true
                        view.scrollX = 0f
                        view.scrollY = 0f
                    }
                }
            } while (paper != sheet) // the screen changed size while engraving
        } finally {
            if (--drawing == 0) engraving = false
        }
    }

    /**
     * How wide a scroll's lines are, in staff spaces: the view's width at the zoom the score will
     * have, less the music's room round it. Before fitting a new score, Python chooses the line.
     */
    private fun lineFor(): Double {
        // Python knows the new score's physical scale; let it choose the fitted line.
        if (view.width <= 0 || (view.fitting && shownEngraving?.textVersion != textVersion)) return 0.0
        return view.width / view.zoom.toDouble() - 4
    }

    /** A scroll whose width or zoom changed: lay its lines out again to the new width. */
    fun reflow(line: Float) {
        val shown = sheets ?: return
        if (options.view != SCROLL || engraving || kotlin.math.abs(shown.line - line) < 0.5f) return
        scope.launch { inPlace { engrave(keepView = true) } }
    }

    /** Make a [change] of how the score is laid out; the music first in view is still first after it. */
    private inline fun inPlace(change: () -> Unit) {
        val moment = sheets?.let(view::momentShown)
        change()
        val now = sheets ?: return
        if (view.fitting) view.fit(now)
        if (moment != null) view.showFrom(now, moment)
    }

    /** Show the score as pages, one long scroll, or one line that follows the music. */
    fun showAs(chosen: String) {
        if (options.view == chosen) return
        options.view = chosen
        scope.launch { inPlace { engrave() } }
    }

    /** Show the pages two at a time, as a book's spread, or one by one. */
    fun togglePairs() {
        options.twoPages = !options.twoPages
        view.fitting = true
        inPlace { view.together = if (options.twoPages) 2 else 1 }
    }

    /** Turn the paper on its side, or upright again. */
    fun togglePaperSide() {
        options.landscape = !options.landscape
        lookChanged(refit = true)
    }

    /** Space the notes by time, so the cursor moves at one speed, or as an engraver does. */
    fun setConstantSpeed(on: Boolean) {
        options.constantSpeed = on
        scope.launch { inPlace { engrave(keepView = true) } }
    }

    /**
     * Take the layout of the screen as it is now, a tablet's or a phone's, upright or on its
     * side, and engrave the score again for its paper, at the music that was in view.
     */
    fun useLayout(phone: Boolean, onSide: Boolean) {
        if (phone == compact && onSide == low) return
        val strips = phone != compact
        compact = phone
        low = onSide
        if (strips) {
            paletteTab = -1
            practice.games.paperChanged()
            practice.dictation.paperChanged()
        }
        if (sheets == null || engraving) return // an engraving under way goes on to this paper
        scope.launch { inPlace { engrave() } }
    }

    // Editing ------------------------------------------------------------------------------

    /** The notes chosen on the staff, the primary one last. */
    var chosen by mutableStateOf<List<Int>>(emptyList())
        private set

    /** The armed tool's command, or null: each tap on the staff then applies it. */
    var armed by mutableStateOf<String?>(null)
        private set

    /** Whether a span tool has its first note and waits for its last. */
    var waiting by mutableStateOf(false)
        private set

    /** The box open on a note for its syllable or chord name, and where it stands. */
    var entry by mutableStateOf<WordEntry?>(null)
        private set

    /** The box's sheet and the middle of its top there, in staff spaces. */
    var entryPlace by mutableStateOf<Pair<Int, Offset>?>(null)
        private set

    /** Ask where the box stands, once the score is engraved. */
    fun loadEntryPlace() {
        scope.launch {
            gestures.withLock {
                val json = guarded { Core.call("staff_entry_place") } ?: return@withLock
                val found = JSONArray(json)
                entryPlace = if (found.length() == 0) {
                    null
                } else {
                    found.getInt(0) to Offset(found.getDouble(1).toFloat(), found.getDouble(2).toFloat())
                }
            }
        }
    }

    /** Write what the box holds on its note, then go on [step] notes (0: close it). */
    fun typeWord(text: String, hyphen: Boolean, step: Int) =
        staff { Core.call("staff_word", text, hyphen, step) }

    /** One gesture on the staff at a time: the next is read once the score is engraved again. */
    private val gestures = Mutex()
    private val preview = Voices()
    private var hearing: Job? = null
    var palette by mutableStateOf<PaletteData?>(null)
        private set

    /** A command that needs words, a number or a choice first: its dialog is open. */
    var asking by mutableStateOf<String?>(null)
    /**
     * The text and the annotations as they were before each change, for Undo and Redo, and the
     * text the annotations count in.
     */
    private data class Written(val text: String, val annotations: List<String>, val anchored: String)

    /** The text the annotations' numbers count in, and how many errors it has. */
    private var anchored = ""
    private var anchoredProblems = 0

    private val history = History<Written>(HISTORY)
    var canUndo by mutableStateOf(false)
        private set
    var canRedo by mutableStateOf(false)
        private set

    /** The reading of what was typed: waiting for typing to pause, or under way. */
    private var typing: Job? = null

    /** The text before the typing that Undo does not hold yet, or null. */
    private var typedFrom: String? = null

    /** Whether the core has yet to read what was typed. */
    private var unread = false

    /** Counts readings of typed text by the core: each one asks for a new engraving. */
    private var typedVersion = 0

    // Instruments ---------------------------------------------------------------------------

    /** The instruments a staff can be given, and the open score's staves, once asked for. */
    var instruments by mutableStateOf<InstrumentChoices?>(null)
        private set

    /** Ask for the staves again; the ones shown stay until the new ones come, so nothing flickers. */
    fun loadInstruments() {
        scope.launch {
            val json = guarded { Core.call("instruments") } ?: return@launch
            val read = InstrumentChoices.parse(json)
            instruments = read
            // A staff heard alone and since taken out (as text typed can) leaves all parts heard.
            if (solo != null && read.staves.none { it.number == solo }) followSolo(null)
        }
    }

    /** Whether the Instruments window is open, as the desktop's, beside the score. */
    var instrumentsOpen by mutableStateOf(false)

    fun openInstruments() {
        instruments = null // another score's staves are not shown while this one's come
        loadInstruments()
        rangeCheck = null
        instrumentsOpen = true
    }

    fun addInstrument(name: String) = change({ Core.call("add_instrument", name) }) { loadInstruments() }

    fun changeInstrument(staff: Int, name: String) =
        change({ Core.call("change_instrument", staff, name) }) { loadInstruments() }

    fun renameStaff(staff: Int, name: String) =
        change({ Core.call("rename_instrument", staff, name) }) { loadInstruments() }

    /** Move a staff one place; the part heard alone stays the same part, at its new place. */
    fun moveStaff(staff: Int, step: Int) =
        change({ Core.call("move_instrument", staff, step) }) { changed ->
            if (changed) followSolo(
                when (solo) {
                    staff -> staff + step
                    staff + step -> staff
                    else -> solo
                },
            )
            loadInstruments()
        }

    /** Take a staff out; heard alone, all parts are heard again, and the staves below move up. */
    fun removeStaff(staff: Int) = change({ Core.call("remove_instrument", staff) }) { changed ->
        rangeCheck = null
        if (changed) solo?.let { followSolo(if (it == staff) null else if (it > staff) it - 1 else it) }
        loadInstruments()
    }

    /** Hear [staff] alone after the staves changed, when it is not the one heard alone already. */
    private fun followSolo(staff: Int?) {
        if (staff != solo) reload { solo = staff }
    }

    /** The notes of a staff outside an instrument's range: its own, or the one its name speaks of. */
    var rangeCheck by mutableStateOf<RangeCheck?>(null)
        private set

    fun checkRange(staff: Int, instrument: String = "") {
        scope.launch {
            val json = guarded { Core.call("range_check", staff, instrument) } ?: return@launch
            rangeCheck = RangeCheck.parse(staff, json)
        }
    }

    /** Choose a note found out of range, or elsewhere, and bring it into view, as a tap on it would. */
    fun showEvent(event: Int) {
        staff { Core.call("staff_choose", JSONArray(listOf(event)).toString()) }
        reveal(event)
    }

    private fun reveal(event: Int) {
        val shown = sheets ?: return
        val head = shown.heads[event] ?: return
        view.revealPoint(shown, head.page, head.x, head.y)
    }

    /**
     * A selection command done at once, whatever is armed, as the desktop's keys do it: up and
     * down a step or an octave, and choosing every note.
     */
    fun selectionCommand(command: String) {
        editing = true
        staff { Core.call("staff_command", command) }
    }

    // Titles and transposing, as the desktop's windows -------------------------------------------

    var titleFields by mutableStateOf<List<TitleField>?>(null)
        private set

    /** Open the Titles window, filled in with the header as it is. */
    fun askTitles() {
        afterTyping {
            val json = guarded { Core.call("titles") } ?: return@afterTyping
            val rows = JSONArray(json)
            titleFields = (0 until rows.length()).map {
                rows.getJSONArray(it).let { row -> TitleField(row.getString(0), row.getString(1), row.getString(2)) }
            }
        }
    }

    fun closeTitles() {
        titleFields = null
    }

    /** Write the header's fields as one Undo step. */
    fun setTitles(values: Map<String, String>) {
        titleFields = null
        change { Core.call("set_score_titles", JSONObject(values).toString()) }
    }

    var transposeChoices by mutableStateOf<TransposeChoices?>(null)
        private set

    fun askTranspose() {
        scope.launch {
            val json = guarded { Core.call("transpose_choices") } ?: return@launch
            transposeChoices = TransposeChoices.parse(json)
        }
    }

    fun closeTranspose() {
        transposeChoices = null
    }

    /** Transpose by an interval, or to a key of the music's mode; the chosen notes, or all of them. */
    fun transpose(steps: Int, semitones: Int, toKey: Int?, whole: Boolean) {
        transposeChoices = null
        val notes = JSONArray(if (whole) emptyList() else chosen).toString()
        change {
            if (toKey == null) Core.call("transpose_by", steps, semitones, notes)
            else Core.call("transpose_to", toKey, notes)
        }
    }

    fun extractPart(staff: Int) {
        afterTyping {
            val result = guarded { JSONObject(Core.call("extract_instrument_part", staff)) } ?: return@afterTyping
            val error = result.optString("error")
            if (error.isNotEmpty()) {
                flash(error)
                return@afterTyping
            }
            val name = instruments?.staves?.firstOrNull { it.number == staff }?.label
                ?: context.getString(R.string.untitled)
            writeFile("$name.ly", "text/x-lilypond") {
                result.getString("text").toByteArray()
            }
        }
    }

    private suspend fun loadPalette() {
        val json = guarded { Core.call("palette") } ?: return
        palette = withContext(Dispatchers.Default) { PaletteData.parse(json) }
    }

    /**
     * Whether a tap on the score chooses a note. Off, the music moves freely under the fingers
     * to read it: dragging, flinging, pinching and double-tapping never choose anything.
     */
    var editing by mutableStateOf(false)
        private set

    private var annotationData by mutableStateOf<List<String>>(emptyList())
    private var annotationGeneration = 0
    var annotationMode by mutableStateOf<String?>(null)
        private set
    var selectedAnnotation by mutableStateOf<Int?>(null)
        private set
    var annotationEntry by mutableStateOf<AnnotationEntry?>(null)
        private set
    var penColour by mutableStateOf("#202020")
    var penWidth by mutableFloatStateOf(0.2f)
    var penOpacity by mutableFloatStateOf(1f)

    private fun annotationJson(items: List<String>): String =
        JSONArray(items.map { JSONObject(it) }).toString()

    fun armAnnotation(mode: String) {
        require(mode in listOf("ink", "text", "latex", "select"))
        editing = true
        annotationMode = if (annotationMode == mode) null else mode
        selectedAnnotation = null
        staff { Core.call("staff_stop") }
    }

    fun chooseAnnotation(number: Int?) {
        selectedAnnotation = number
    }

    /** Why a LaTeX block could not be drawn, shown in its window until the text is changed. */
    var annotationProblem by mutableStateOf("")
        private set

    /** A LaTeX block is being drawn: its window waits. */
    var annotationDrawing by mutableStateOf(false)
        private set

    fun askAnnotationText(page: Int, point: Offset) {
        annotationProblem = ""
        annotationEntry = AnnotationEntry(page, point, kind = if (annotationMode == "latex") "latex" else "text")
    }

    fun editSelectedAnnotation() {
        val selected = selectedAnnotation ?: return
        val raw = annotationData.firstOrNull { JSONObject(it).getInt("number") == selected } ?: return
        val item = JSONObject(raw)
        val kind = item.getString("kind")
        if (kind != "text" && kind != "latex") return
        annotationProblem = ""
        annotationEntry = AnnotationEntry(0, Offset.Zero, selected, item.getString("text"), kind)
    }

    val selectedAnnotationIsText: Boolean
        get() = annotationData.any {
            val item = JSONObject(it)
            item.getInt("number") == selectedAnnotation && item.getString("kind") in listOf("text", "latex")
        }

    fun cancelAnnotationText() {
        if (annotationDrawing) return
        annotationEntry = null
        annotationProblem = ""
    }

    fun forgetAnnotationProblem() {
        annotationProblem = ""
    }

    fun finishAnnotationText(text: String) {
        val entry = annotationEntry ?: return
        if (annotationDrawing) return
        if (text.isBlank() || (entry.number != null && text == entry.text)) {
            annotationEntry = null
            return
        }
        if (entry.kind != "latex") {
            annotationEntry = null
            placeAnnotationText(entry, text, "")
            return
        }
        // A LaTeX block is drawn first; what cannot be drawn keeps its window open to be put right.
        annotationDrawing = true
        scope.launch {
            try {
                val written = JSONObject(Core.call("latex_page", text))
                val problem = written.getString("error")
                if (problem.isNotEmpty()) {
                    annotationProblem = problem
                    return@launch
                }
                val image = LatexPicture.draw(context, written.getString("page"))
                annotationEntry = null
                annotationProblem = ""
                placeAnnotationText(entry, text, image)
            } catch (refused: LatexPicture.Refused) {
                annotationProblem = refused.message.orEmpty().ifEmpty { context.getString(R.string.latex_empty) }
            } catch (late: TimeoutCancellationException) {
                annotationProblem = context.getString(R.string.something_wrong, late.message ?: "")
            } catch (stopped: CancellationException) {
                throw stopped
            } catch (error: Exception) {
                Log.e(TAG, "A LaTeX block could not be drawn", error)
                annotationProblem = context.getString(R.string.something_wrong, error.message ?: error.toString())
            } finally {
                annotationDrawing = false
            }
        }
    }

    /** Put a written block on the score, or change the one being edited; [image] draws LaTeX. */
    private fun placeAnnotationText(entry: AnnotationEntry, text: String, image: String) {
        if (entry.number == null) {
            createAnnotation(entry.kind, entry.page, listOf(entry.point), text, image)
            return
        }
        rememberAnnotations()
        annotationData = annotationData.map { raw ->
            val item = JSONObject(raw)
            if (item.getInt("number") != entry.number) {
                raw
            } else {
                item.put("text", text)
                if (entry.kind == "latex") item.put("image", image)
                item.toString()
            }
        }
        val shown = sheets
        scope.launch {
            showMarks(shown) { marks ->
                marks.map { if (it.number == entry.number) it.copy(text = text, image = image) else it }
            }
        }
    }

    /**
     * Show the annotations as they are now: [change] is what was done to those of the sheets
     * [shown]. The sheets stay the same, for the score engraved again would take their place and
     * break off the stroke of the pen begun meanwhile. They are engraved again only when the
     * score itself has changed since, or is changing.
     */
    private suspend fun showMarks(shown: Sheets?, change: (List<AnnotationMark>) -> List<AnnotationMark>) {
        if (shown == null || shown !== sheets || engraving) {
            engrave(keepView = true)
            return
        }
        shown.annotations = change(shown.annotations)
        shownEngraving = shownEngraving?.copy(annotations = annotationJson(annotationData))
    }

    fun createAnnotation(kind: String, page: Int, points: List<Offset>, text: String = "", image: String = "") {
        if (points.isEmpty()) return
        val generation = annotationGeneration
        val shown = sheets
        val colour = penColour
        val width = penWidth
        val opacity = penOpacity
        scope.launch {
            gestures.withLock {
                if (generation != annotationGeneration || shown !== sheets || engraving) {
                    flash(context.getString(R.string.annotation_changed))
                    return@withLock
                }
                val number = (annotationData.maxOfOrNull { JSONObject(it).getInt("number") } ?: 0) + 1
                val pointJson = JSONArray(points.map { JSONArray(listOf(it.x, it.y)) }).toString()
                val made = guarded {
                    Core.call(
                        "annotation_create", number, kind, page, pointJson, text, colour, width.toDouble(), opacity.toDouble(), image,
                    )
                } ?: return@withLock
                if (generation != annotationGeneration) return@withLock
                rememberAnnotations()
                annotationData = annotationData + made
                val mark = AnnotationMark.read(JSONObject(made)).copy(page = page, points = points)
                showMarks(shown) { it + mark }
            }
        }
    }

    fun moveAnnotation(number: Int, fromPage: Int, toPage: Int, delta: Offset) {
        val generation = annotationGeneration
        val shown = sheets
        scope.launch {
            gestures.withLock {
                if (generation != annotationGeneration || shown !== sheets || engraving) {
                    flash(context.getString(R.string.annotation_changed))
                    return@withLock
                }
                val raw = annotationData.firstOrNull { JSONObject(it).getInt("number") == number } ?: return@withLock
                val moved = guarded {
                    Core.call("annotation_move", raw, delta.x.toDouble(), delta.y.toDouble(), fromPage, toPage)
                } ?: return@withLock
                if (generation != annotationGeneration || moved == raw) return@withLock
                rememberAnnotations()
                annotationData = annotationData.map { if (it == raw) moved else it }
                showMarks(shown) { marks -> marks.map { if (it.number == number) it.moved(toPage, delta) else it } }
            }
        }
    }

    fun deleteSelectedAnnotation() {
        val number = selectedAnnotation ?: return
        if (annotationData.none { JSONObject(it).getInt("number") == number }) return
        rememberAnnotations()
        annotationData = annotationData.filterNot { JSONObject(it).getInt("number") == number }
        selectedAnnotation = null
        val shown = sheets
        scope.launch { showMarks(shown) { marks -> marks.filterNot { it.number == number } } }
    }

    fun toggleEditing() {
        editing = !editing
        if (!editing) {
            paletteTab = -1
            annotationMode = null
            selectedAnnotation = null
            staff { Core.call("staff_stop") }
        } else if (compact) {
            paletteTab = 0 // the note values, first of all there is to write with
        }
        flash(context.getString(if (editing) R.string.editing_on else R.string.editing_off), Page.WRITE)
    }

    /** Whether Back has something to undo in the app before it leaves it. */
    val stepsBack: Boolean
        get() = page != Page.WRITE || annotationMode != null || armed != null || editing ||
            (compact && textView)

    /** Android's Back: one step out, the tool in hand first, then the text, Edit and the page. */
    fun stepBack() {
        when {
            page != Page.WRITE -> page = Page.WRITE
            annotationMode != null -> {
                annotationMode = null
                selectedAnnotation = null
            }
            armed != null -> stopTool()
            compact && textView -> textView = false
            editing -> toggleEditing()
        }
    }

    /**
     * A palette symbol or a ribbon button, as on the desktop: a changing tool arms (the same
     * again puts it down) and a selection command acts on the notes chosen.
     */
    fun command(command: String) {
        annotationMode = null
        selectedAnnotation = null
        if (command in ASKED) {
            asking = command
            return
        }
        editing = true // arming passes into Edit, as on the desktop
        staff { Core.call("staff_tool", command) }
    }

    /** Put the armed tool down and choose nothing. */
    fun stopTool() = staff { Core.call("staff_stop") }

    /** Leaving the Write page puts down the tool in hand, staff or annotation, as on the desktop. */
    private fun putToolsDown() {
        annotationMode = null
        selectedAnnotation = null
        if (armed != null) stopTool()
    }

    /** What the fingers do to the open score. */
    val staffTools = object : StaffTools {
        override val writes get() = armed?.startsWith("value ") == true
        override val ghost = GhostNote(scope, ::sound)

        override fun tap(page: Int, x: Float, y: Float, hold: Boolean, reach: Float) {
            if (sheets?.headNear(page, x, y, reach) != null) noteTaps++
            placed({ Core.call("staff_tap", page, x.toDouble(), y.toDouble(), hold, reach.toDouble()) }) { after ->
                // One note chosen by a tap: the text panel selects where it is written.
                if (!hold && after.size == 1 && showText) selectInText(after[0])
            }
        }

        override fun aim(page: Int, x: Float, y: Float) =
            ghost.follow { guarded { Core.call("staff_aim", page, x.toDouble(), y.toDouble()) } }
    }

    /** A box drawn on a sheet from one corner to the other. */
    fun staffBox(page: Int, x1: Float, y1: Float, x2: Float, y2: Float) =
        placed({ Core.call("staff_box", page, x1.toDouble(), y1.toDouble(), x2.toDouble(), y2.toDouble()) })

    /** The signs and the chosen bars a Bar tool shows on the score. */
    var barMarks by mutableStateOf(BarMarks())
        private set

    /** Ask what a Bar tool shows, after the tool, the choice or the engraving changed. */
    fun loadBarMarks() {
        if (armed !in BAR_TOOLS) {
            barMarks = BarMarks()
            return
        }
        scope.launch {
            gestures.withLock {
                val json = guarded { Core.call("staff_marks") } ?: return@withLock
                barMarks = BarMarks.parse(json)
            }
        }
    }

    /** A bar is dragged onto another with a Bar tool. */
    fun staffBarDropped(page: Int, x1: Float, y1: Float, x2: Float, y2: Float) =
        placed({ Core.call("staff_bar_drag", page, x1.toDouble(), y1.toDouble(), x2.toDouble(), y2.toDouble()) })

    /** A note is being dragged on a sheet: show and name where it would land. */
    fun staffDragged(page: Int, x1: Float, y1: Float, x2: Float, y2: Float) = staffTools.ghost.follow {
        guarded { Core.call("staff_drag", page, x1.toDouble(), y1.toDouble(), x2.toDouble(), y2.toDouble()) }
    }

    /** The note is let go: it moves there. */
    fun staffDropped(page: Int, x1: Float, y1: Float, x2: Float, y2: Float) {
        staffTools.ghost.letGo()
        placed({ Core.call("staff_drag", page, x1.toDouble(), y1.toDouble(), x2.toDouble(), y2.toDouble(), true) })
    }

    /** Do something with the staff's tools and show what came of it. */
    private fun staff(call: suspend () -> String) = staff(call, null)

    /**
     * As [staff], for a gesture placed on the sheets shown: its places mean nothing on another
     * engraving, so it is dropped when the score is drawn anew before the core can read it.
     */
    private fun placed(call: suspend () -> String, chose: (suspend (List<Int>) -> Unit)? = null) {
        val on = sheets ?: return
        if (!engraving) staff(call, chose, on)
    }

    /**
     * As [staff], then [chose] with the notes chosen when the text did not change; [on] is the
     * engraving a gesture was placed on, if it was placed.
     */
    private fun staff(call: suspend () -> String, chose: (suspend (List<Int>) -> Unit)?, on: Sheets? = null) {
        afterTyping {
            if (on != null && (on !== sheets || engraving)) return@afterTyping
            val before = scoreText
            val json = guarded { call() } ?: return@afterTyping
            val done = JSONObject(json)
            armed = if (done.isNull("armed")) null else done.getString("armed")
            waiting = done.getBoolean("waiting")
            entry = done.optJSONObject("entry")?.let {
                WordEntry(it.getString("kind"), it.getString("text"))
            }
            if (entry == null) entryPlace = null
            val message = done.getString("message")
            if (message.isNotEmpty()) flash(message)
            val ids = done.getJSONArray("chosen")
            val after = (0 until ids.length()).map { ids.getInt(it) }
            if (done.getBoolean("changed")) {
                // Typed while the edit was made: what was typed stays, and is read again.
                if (scoreText != before) return@afterTyping
                remember(scoreText)
                chosen = after
                staffEdits++
                show(done)
            } else {
                chosen = after
                chose?.invoke(after)
            }
            if (!done.isNull("sound")) sound(done.getInt("sound"))
        }
    }

    /**
     * Do something with the score's text as it stands, one such thing at a time: what was typed
     * and still waits for the pause is read first, since an edit made without it would lose it.
     */
    private fun afterTyping(act: suspend () -> Unit) {
        scope.launch {
            gestures.withLock {
                readTyped()
                if (!unread) act()
            }
        }
    }

    /** Let a note tapped or written be heard for a moment. */
    private fun sound(pitch: Int) {
        hearing?.cancel()
        preview.noteOn(pitch)
        hearing = scope.launch {
            delay(PREVIEW)
            preview.noteOff(pitch)
            delay(PREVIEW_TAIL)
            preview.close()
        }
    }

    /** Make an editing call to the core and show what it did. */
    private fun change(call: suspend () -> String) = change(call, null)

    /**
     * As [change], then [then] once the change is shown (the Instruments window reads the staves
     * again), told whether the score changed: the core may refuse.
     */
    private fun change(call: suspend () -> String, then: ((changed: Boolean) -> Unit)?) {
        afterTyping {
            val before = scoreText
            val json = guarded { call() } ?: return@afterTyping
            val done = JSONObject(json)
            val error = done.optString("error")
            if (error.isNotEmpty()) {
                flash(error)
                return@afterTyping
            }
            val message = done.optString("message")
            if (message.isNotEmpty()) flash(message)
            val changed = done.getBoolean("changed")
            if (changed) {
                if (scoreText != before) return@afterTyping // typed meanwhile: that stays
                remember(scoreText)
                show(done)
            }
            val ids = done.getJSONArray("chosen")
            chosen = (0 until ids.length()).map { ids.getInt(it) }
            waiting = false
            entry = null
            entryPlace = null
            then?.invoke(changed)
        }
    }

    /** The text is about to change from [before]: a step Undo can take back. */
    private fun remember(before: String) {
        history.remember(Written(before, annotationData, anchored))
        canUndo = true
        canRedo = false
    }

    /** The annotations are about to change: a step Undo can take back, as on the desktop. */
    private fun rememberAnnotations() {
        rememberTyping() // first, so that Undo takes the two back in the order they were made
        remember(scoreText)
        if (!unread) countedIn() // the marks as they show are the ones being changed
    }

    /** Make the burst of typing a step of Undo's, if it is not one yet. */
    private fun rememberTyping() {
        val before = typedFrom ?: return
        typedFrom = null
        if (before != scoreText) remember(before)
    }

    /** Show a score's text the core has read again: the text, its problems, the score, sound. */
    private suspend fun show(read: JSONObject) {
        scoreText = read.getString("text")
        textVersion++
        problems = read.getInt("problems")
        foundProblems(read)
        followNotes()
        prepareScore(keepView = true)
    }

    /**
     * Keep each annotation with its note through the edit just read, as the desktop does. A text
     * with more errors than the one they count in is most likely half typed: they wait for it.
     */
    private suspend fun followNotes() {
        if (annotationData.isNotEmpty() && anchored != scoreText) {
            if (problems > anchoredProblems) return
            val before = annotationData
            val found = guarded { JSONArray(Core.call("annotations_follow", anchored, annotationJson(before))) }
                ?: return
            if (annotationData !== before) return // changed meanwhile
            annotationData = before.mapIndexed { index, raw ->
                val item = JSONObject(raw)
                if (found.isNull(index) || item.optInt("anchor", -1) == found.getInt(index)) {
                    raw
                } else {
                    item.put("anchor", found.getInt(index)).toString()
                }
            }
            // Saved before they followed: the core counted them anew in the text it saved, so
            // only following is no change to save.
            if (savedText == scoreText && savedAnnotations == before) savedAnnotations = annotationData
        }
        countedIn()
    }

    /** The annotations count in the score as it now reads. */
    private fun countedIn() {
        anchored = scoreText
        anchoredProblems = problems
    }

    /** The problems of the text just read: the window closes if the one it showed is gone. */
    private fun foundProblems(read: JSONObject) {
        textProblems = textProblems(read)
        if ((problemShown ?: 0) >= textProblems.size) problemShown = null
    }

    /** Show the next problem in the text, as the desktop's button does: selected, and told in a window. */
    fun nextProblem() {
        val number = nextProblem(textProblems, problemShown, caret) ?: return
        val problem = textProblems[number]
        problemShown = number
        page = Page.WRITE
        if (!textShown) toggleText()
        textMark = TextRange(problem.start, problem.end)
        markVersion++
    }

    fun closeProblem() {
        problemShown = null
    }

    fun undo() = step { history.undo(it) }

    fun redo() = step { history.redo(it) }

    /**
     * Go back or forward to what [take] gives for the score as it is: its text read again if it
     * differs, its annotations shown.
     */
    private fun step(take: (Written) -> Written?) {
        scope.launch {
            gestures.withLock {
                // Typing not read yet is a step too: Undo right after it takes it back.
                rememberTyping()
                val written = take(Written(scoreText, annotationData, anchored)) ?: return@withLock
                canUndo = history.canUndo
                canRedo = history.canRedo
                chosen = emptyList()
                anchored = written.anchored // what the annotations coming back count in
                if (written.annotations != annotationData) {
                    annotationGeneration++ // a stroke on its way belonged to what was there
                    annotationData = written.annotations
                    if (annotationData.none { JSONObject(it).getInt("number") == selectedAnnotation }) selectedAnnotation = null
                }
                val text = written.text
                if (text == scoreText && !unread) {
                    engrave(keepView = true)
                    return@withLock
                }
                typing?.cancel()
                val before = scoreText
                val read = guarded { JSONObject(Core.call("set_text", text)) } ?: return@withLock
                if (scoreText != before) return@withLock // typed meanwhile: that stays
                unread = false
                show(read)
                showChange(changedAt(before, text))
            }
        }
    }

    /**
     * Bring the note written at [place] in the text into view, if there is one, and choose it.
     * It is only shown while a tool is in hand, which choosing would put down, and out of Edit.
     */
    private suspend fun showChange(place: Int) {
        val event = guarded { Core.call("text_event", place).toInt() } ?: return
        if (event < 0) return
        if (editing && armed == null) showEvent(event) else reveal(event)
    }

    /** Text typed in the text panel: shown at once, read again once typing pauses. */
    fun type(text: String) {
        if (text == scoreText) return
        // One Undo takes back the whole burst. A burst ends once it is in Undo's history, though
        // the score may still be being read or engraved when typing goes on.
        if (typedFrom == null) typedFrom = scoreText
        scoreText = text
        unread = true
        typing?.cancel()
        typing = scope.launch {
            delay(TYPING_PAUSE)
            gestures.withLock { readTyped() }
        }
    }

    /** Have the core read now what was typed, if it has not yet. */
    private suspend fun flushTyping() = gestures.withLock { readTyped() }

    /** Have the core read what was typed and show it. Called holding [gestures]. */
    private suspend fun readTyped() {
        if (!unread) return
        rememberTyping()
        val text = scoreText
        val read = guarded { JSONObject(Core.call("set_text", text)) } ?: return
        if (text != scoreText) return // typed on meanwhile: its own reading follows
        unread = false
        // Not textVersion, which would make the text panel's field anew under the cursor.
        typedVersion++
        chosen = emptyList()
        problems = read.getInt("problems")
        foundProblems(read)
        followNotes()
        prepareScore(keepView = true)
    }

    /** The note the text panel's cursor last chose on the score, as the desktop's score follows it. */
    private var followed: Int? = null
    private var following: Job? = null

    /**
     * The text panel's cursor moved to [at] without the text changing: the note written there
     * is chosen on the score and brought into view, as on the desktop. A cursor off any note
     * lets go of the one it chose, not of notes chosen on the score.
     */
    fun followCaret(at: Int) {
        caret = at
        if (typing?.isActive == true || sheets == null) return // the score is behind the text
        following?.cancel()
        following = scope.launch {
            val event = guarded { Core.call("text_event", at).toInt() } ?: return@launch
            when (val follow = caretFollow(event, chosen, followed)) {
                null -> Unit
                CARET_LETS_GO -> {
                    followed = null
                    staff { Core.call("staff_choose", "[]") }
                }
                else -> {
                    followed = follow
                    showEvent(follow)
                }
            }
        }
    }

    /** A note chosen on the score by a tap: its text selected in the text panel, as on the desktop. */
    private suspend fun selectInText(event: Int) {
        val span = guarded { JSONArray(Core.call("event_text", event)) } ?: return
        if (span.length() != 2) return
        followed = event
        textMark = TextRange(span.getInt(0), span.getInt(1))
        caret = span.getInt(1)
        markVersion++
    }

    // Playback ------------------------------------------------------------------------------

    /** Parse the engraved JSON while the Python thread writes the MIDI, instead of doing both serially. */
    private suspend fun prepareScore(keepView: Boolean = false) = coroutineScope {
        val picture = async { engrave(keepView) }
        val sound = async { prepareMidi() }
        picture.await()
        sound.await()
    }

    /**
     * Write the score as it is to be heard (tempo, metronome, count-in) and load it.
     *
     * With a soundfont chosen, a sound rendered before for exactly this plays at once; else the
     * built-in sound plays while the soundfont's is rendered, and gives way to it when it is
     * ready, at the same moment of the music.
     */
    private suspend fun prepareMidi() = loading.withLock {
        val file = File(context.cacheDir, "score.mid")
        val percent = tempoPercent
        val alone = solo ?: -1
        val looped = loop
        val font = soundFonts.chosen
        soundJob?.cancel()
        soundShare = null
        guarded {
            val rendered = font?.let {
                JSONObject(
                    Core.call(
                        "prepare_sound", soundFonts.sounds.absolutePath, it.absolutePath, soundFonts.preset,
                        percent, metronomeOn, countIn, "", alone,
                    ),
                )
            }
            val ready = rendered?.getBoolean("ready") == true
            if (font == null) Core.call("cancel_sound")
            val made = if (ready) rendered!! else JSONObject(
                Core.call("write_midi_file", file.absolutePath, percent, metronomeOn, countIn, "", alone),
            )
            // The loop keeps its bars through an edit, wherever they now fall in time.
            if (looped != null) loop = PlayLoop.parse(Core.call("play_loop", "[]", looped.first, looped.last))
            val heard = if (ready) File(rendered!!.getString("file")) else file
            if (!withContext(Dispatchers.IO) { player.load(heard) }) return@guarded
            if (rendered != null && !ready) renderSound(rendered.getInt("token"), File(rendered.getString("file")))
            lead = made.getDouble("lead").toFloat()
            val rows = made.getJSONArray("clicks")
            scoreClicks = (0 until rows.length()).map {
                val row = rows.getJSONArray(it)
                ScoreClick(row.getDouble(0), row.getBoolean(1), row.getInt(2), row.getInt(3))
            }
        }
        stretch = 100f / percent
    }

    /**
     * Render the soundfont's sound on its own thread, and play it when it is ready. Whatever
     * goes wrong in the core is said, never left to close the app: nothing above catches it.
     */
    private fun renderSound(token: Int, file: File) {
        soundShare = 0f
        soundJob = scope.launch {
            val watcher = launch {
                try {
                    while (true) {
                        delay(400)
                        soundShare = Core.number("sound_progress", token).toFloat()
                    }
                } catch (stopped: CancellationException) {
                    throw stopped
                } catch (error: Exception) {
                    Log.w(TAG, "The soundfont's progress could not be read", error)
                }
            }
            val problem = try {
                Core.render(token)
            } catch (stopped: CancellationException) {
                throw stopped
            } catch (error: Exception) {
                Log.e(TAG, "The soundfont's sound could not be rendered", error)
                error.message ?: error.toString()
            } finally {
                watcher.cancel()
            }
            soundShare = null
            when (problem) {
                "" -> loading.withLock { useSound(file) }
                "cancelled" -> {}
                else -> flash(context.getString(R.string.soundfont_failed, problem))
            }
        }
    }

    /** Change to a rendered sound at the moment the music is at, playing on if it was. */
    private suspend fun useSound(file: File) {
        val wasPlaying = player.playing
        val at = player.seconds
        if (!withContext(Dispatchers.IO) { player.load(file) }) return
        if (at > 0f) player.seek(at)
        if (wasPlaying && playing) player.play() // unless paused while the sound loaded
    }

    /** The soundfont or its sound was changed in Options: hear the score, and the keys, with it. */
    fun soundChanged() {
        useKeySounds()
        reload {}
    }

    /** The on-screen keys play the chosen soundfont's sound, once its notes are rendered. */
    private fun useKeySounds() =
        KeySounds.use(soundFonts.chosen, soundFonts.preset, File(context.cacheDir, "keys"), scope)

    /**
     * Make a change to what is heard and write the sound again, keeping the place in the music:
     * at the very start the count-in comes first again.
     */
    private fun reload(change: () -> Unit) {
        if (!player.loaded) {
            change()
            return
        }
        val written = writtenSeconds
        val atStart = !playing && seconds == 0f
        player.pause()
        change()
        reloading++
        scope.launch {
            prepareMidi()
            reloading--
            if (reloading > 0) return@launch // a newer change finishes the job
            val at = if (atStart) 0f else written * stretch
            player.seek(if (atStart) 0f else at + lead)
            seconds = at
            if (playing) player.play()
            playing = player.playing
            followMetronome()
        }
    }

    fun playPause() {
        if (page == Page.PRACTICE) { // the bar's Play runs practice there; on a game, Listen, as on the desktop
            when {
                practice.running -> practice.stop()
                practice.games.kind == Games.DICTATION -> // the melody, as the desktop's Play; again, it stops
                    if (practice.dictation.listening) practice.dictation.stopListening() else practice.dictation.play()
                practice.games.kind != null -> practice.games.listen() // again, it stops the bars
                else -> practice.start()
            }
            return
        }
        if (playing) {
            player.pause()
            playing = false
        } else {
            // With a loop, playing starts at its start if the cursor is outside it.
            loop?.let { if (writtenSeconds < it.start || writtenSeconds >= it.end) startAt(it.start) }
            claimAudio()
            player.play()
            playing = player.playing
        }
        followMetronome()
    }

    /** Whether the bar's Play is for a game's bars: a game is shown on the Practice page. */
    private val onGame get() = page == Page.PRACTICE && practice.games.kind != null

    /** Whether the bar's Play has something to play: the piece, or on a game its bars. */
    val playable get() = if (onGame) {
        if (practice.games.kind == Games.DICTATION) practice.dictation.ready else practice.games.sheets != null
    } else {
        sheets != null
    }

    /** Whether the bar shows Pause: the piece plays, a run goes on or a game's bars are heard. */
    val showsPause get() = playing || practice.running || practice.games.listening || practice.dictation.listening

    /** Music is about to sound: other apps' music pauses, and this one's when theirs comes back. */
    fun claimAudio() = audio.claim()

    /**
     * Another app took the audio, or the headphones were [unplugged]: pause what plays. Unplugged,
     * the metronome and the tone stop too, rather than carry on out of the speaker.
     */
    private fun interrupted(unplugged: Boolean) {
        val sounding = playing || practice.running || practice.games.listening || practice.dictation.listening
        if (player.playing) player.pause()
        playing = false
        practice.stop()
        recordings.pause()
        // The metronome's clicks within the music pause with it: it must not tick on by itself.
        if ((unplugged || sounding) && metronomeOn) setMetronome(false)
        if (unplugged && toneOn) toggleTone()
    }

    /** Move where the music plays from to a moment at the written tempo, playing or not. */
    private fun startAt(written: Float) {
        if (!player.loaded || reloading > 0) return
        val at = written * stretch
        player.seek(at + lead)
        seconds = at
        loopedBack = SystemClock.uptimeMillis()
    }

    /** Play from here: a tap on the music while reading puts the cursor on the note there. */
    fun startFrom(page: Int, x: Float, y: Float) {
        val written = sheets?.secondsAt(page, x, y) ?: return
        startAt(written)
    }

    /** The staff heard alone, as the desktop's Solo menu, by its number; null for all parts. */
    var solo by mutableStateOf<Int?>(null)
        private set

    fun hearAlone(staff: Int?) {
        if (staff == solo) return
        reload { solo = staff }
    }

    /** The bars repeated while the score plays, or null; they shade the score. */
    var loop by mutableStateOf<PlayLoop?>(null)
        private set

    /** When playback last jumped, so that a seek still under way is not taken for the loop's end. */
    private var loopedBack = 0L

    /** The Loop button: repeat the bars of the chosen notes, or stop repeating. */
    fun toggleLoop() {
        if (loop != null) {
            loop = null
            return
        }
        val notes = JSONArray(chosen).toString()
        scope.launch {
            val found = guarded { PlayLoop.parse(Core.call("play_loop", notes)) }
            if (found == null) {
                flash(context.getString(R.string.loop_select_first))
                return@launch
            }
            loop = found
            flash(context.getString(R.string.loop_bars, found.first, found.last))
            if (writtenSeconds < found.start || writtenSeconds >= found.end) startAt(found.start)
        }
    }

    /**
     * The one metronome, as on the desktop: while the score plays it clicks with the score (the
     * clicks are in the sound), and otherwise it ticks on its own. A game's bars heard carry
     * their own clicks too.
     */
    fun followMetronome() {
        if (!metronomeOn || playing || practice.running || practice.games.listening || practice.dictation.listening) {
            metronome.close()
        } else if (!metronome.playing) {
            metronome.start(perMinute, beatsPerBar, accentFirst)
        }
    }

    /** Start the metronome ticking on its own again, after a change to how it ticks. */
    private fun restartPulse() {
        if (metronomeOn && !playing && !practice.running && !practice.games.listening && !practice.dictation.listening) metronome.start(perMinute, beatsPerBar, accentFirst)
    }

    /** Stop and go back to the start. */
    fun stop() {
        player.stop()
        playing = false
        seconds = 0f
        if (sheets?.view == FOLLOW) view.scrollX = 0f // the line is back at its start
        followMetronome()
    }

    /** Change the tempo, in per cent of the written tempo, keeping the place in the music. */
    fun changeTempo(percent: Int) {
        val chosen = percent.coerceIn(TEMPO_LOWEST, TEMPO_HIGHEST)
        if (chosen == tempoPercent) return
        reload { tempoPercent = chosen }
    }

    fun toggleMute() {
        muted = !muted
        save { putBoolean("muted", muted) }
        SoundStream.muted = muted
        player.applyVolume()
    }

    /**
     * Whether something changes from frame to frame: the music, a game's bars or a recording
     * playing, the metronome, the tone, listening, or a practice run. Otherwise the app sleeps
     * between frames, in place of waking on every one of the screen's.
     */
    val moving: Boolean
        get() = playing || metronomeOn || toneOn || listening || practice.running ||
            practice.games.listening || practice.dictation.listening || recordings.playing

    /** The effects of hits still fading out after a run or a replay has stopped. */
    val settling: Boolean
        get() = practice.picture.moving || recordings.picture.moving

    /** Called on every frame while something is [moving]: follow playback, the metronome and the tone. */
    fun tick() {
        val late = pictureDelay / 1000f // what is seen waits for what is heard
        if (player.loaded && reloading == 0) {
            val looped = loop
            val settled = SystemClock.uptimeMillis() - loopedBack > SEEK_SETTLE
            if (playing && looped != null && settled && (player.finished || player.seconds - lead >= looped.end * stretch)) {
                startAt(looped.start) // round again
                if (!player.playing) player.play()
            }
            val heard = if (playing) player.seconds - late else player.seconds
            seconds = (heard - lead).coerceAtLeast(0f) // the count-in shows the start
            if (player.finished && playing) {
                playing = false
                followMetronome()
            }
        }
        swing = when {
            !metronomeOn || practice.running -> null
            playing -> swingAt(scoreClicks, (player.seconds - late).toDouble())
            else -> metronome.swing(late)
        }
        if (toneOn && !tone.sounding) toneOn = false
        if (listening) {
            if (microphone.listening) {
                follow()
            } else { // reading it failed: say so, rather than show a tuner that hears nothing
                stopListening()
                flash(context.getString(R.string.mic_failed))
            }
        }
        practice.tick()
        recordings.tick()
    }

    // The score view ------------------------------------------------------------------------

    /** How wide the text panel is on a tablet, in dp, as the divide was last dragged. */
    var textWidth by mutableFloatStateOf(preferences.getFloat("text width", TEXT_WIDTH))
        private set

    /** The divide dragged by [by] dp. */
    fun resizeText(by: Float, widest: Float) {
        textWidth = dragDivide(textWidth, by, widest)
        view.fitting = true
    }

    fun keepTextWidth() = save { putFloat("text width", textWidth) }

    fun toggleText() {
        if (compact) {
            textView = !textView
            return
        }
        showText = !showText
        view.fitting = true
        save { putBoolean("text panel", showText) }
    }

    // The metronome -------------------------------------------------------------------------

    fun setMetronome(on: Boolean) {
        if (on == metronomeOn) return
        reload { metronomeOn = on }
        followMetronome()
    }

    fun changePerMinute(value: Int, restart: Boolean = true) {
        perMinute = value.coerceIn(SLOWEST, FASTEST)
        save { putInt("tempo", perMinute) }
        refreshTempoWord()
        if (restart) restartPulse()
    }

    fun changeBeats(value: Int) {
        beatsPerBar = value.coerceIn(1, 12)
        save { putInt("beats", beatsPerBar) }
        restartPulse()
    }

    fun changeAccent(on: Boolean) {
        accentFirst = on
        save { putBoolean("accent", on) }
        restartPulse()
    }

    fun tapTempo() = scope.launch {
        val found = guarded { Core.number("tap", System.nanoTime() / 1e9) } ?: return@launch
        if (found > 0) changePerMinute(Math.round(found).toInt())
    }

    private fun refreshTempoWord() = scope.launch {
        tempoWord = guarded { Core.call("tempo_word", perMinute) } ?: ""
    }

    // The tuner -----------------------------------------------------------------------------

    private suspend fun loadNoteNames() {
        val json = guarded { Core.call("note_names") } ?: return
        val notes = JSONArray(json)
        noteNames = (0 until notes.length()).map { notes.getJSONArray(it).strings() }
    }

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

    // Listening -----------------------------------------------------------------------------

    /** Listen to the microphone, or stop; muted, say so instead of listening. */
    fun toggleListening() {
        if (listening) {
            stopListening()
            return
        }
        if (micMuted) {
            flash(context.getString(R.string.mic_muted_first))
            return
        }
        val ask = askMicrophone
        if (ask == null) {
            startListening()
        } else {
            ask { granted ->
                if (!granted) {
                    flash(context.getString(R.string.mic_refused))
                } else if (page == Page.TOOLS && tool == Tool.TUNER) {
                    startListening()
                }
            }
        }
    }

    private fun startListening() {
        if (!microphone.start()) {
            flash(context.getString(R.string.mic_failed))
            return
        }
        listening = true
        heardFrames = 0
        quiet = 0
        heard = null
        needle = 0f
        chart = TuningChartData()
        unsent.clear()
    }

    private fun stopListening() {
        microphone.stop()
        listening = false
        heard = null
        needle = 0f
        endSession()
    }

    /** Listening stopped: say how it went, then start afresh. Nothing is kept. */
    private fun endSession() {
        sendReadings()
        chart = TuningChartData()
        scope.launch {
            val json = guarded { Core.call("tuning_end") } ?: return@launch
            session = if (json == "null") {
                session?.let { Session(true, it.summary) }
            } else {
                Session(true, SessionSummary.of(JSONObject(json)))
            }
        }
    }

    /** Hand the core the readings gathered, and show the session as it now stands. */
    private fun sendReadings() {
        if (unsent.isEmpty()) return
        val rows = JSONArray(unsent.map { JSONArray(listOf(it.first, it.second)) }).toString()
        unsent.clear()
        val unfolded = compareChosen
        scope.launch {
            val json = guarded { Core.call("tuning_add", rows, unfolded) } ?: return@launch
            if (!listening) return@launch
            val root = JSONObject(json)
            val points = root.getJSONArray("readings")
            chart = TuningChartData(
                (0 until points.length()).map {
                    val point = points.getJSONArray(it)
                    point.getDouble(0).toFloat() to point.getDouble(1).toFloat()
                },
                root.getDouble("slice").toFloat(),
            )
            session = root.optJSONObject("summary")?.let { Session(false, SessionSummary.of(it)) }
        }
    }

    /** Leaving the tuner closes what it opened: the microphone and the tone. */
    private fun leaveTuner() {
        if (listening) stopListening()
        if (toneOn) toggleTone()
        tone.stop() // a struck note too
    }

    /**
     * Do something that listens, once the microphone may be used: not muted, and allowed. Else
     * [tell] why not; after Android has asked, only if it is [stillWanted] (Practice is shown).
     */
    fun withMicrophone(
        tell: (String) -> Unit = ::flash,
        stillWanted: () -> Boolean = { page == Page.PRACTICE },
        listen: () -> Unit,
    ) {
        if (micMuted) {
            tell(context.getString(R.string.mic_muted_first))
            return
        }
        val ask = askMicrophone
        if (ask == null) {
            listen()
            return
        }
        ask { granted ->
            if (!granted) {
                tell(context.getString(R.string.mic_refused))
            } else if (stillWanted()) {
                listen()
            }
        }
    }

    /** The microphone's global mute: muting stops anything listening. */
    fun toggleMic() {
        micMuted = !micMuted
        save { putBoolean("mic muted", micMuted) }
        if (micMuted && listening) stopListening()
        if (micMuted) practice.microphoneMuted()
    }

    fun changeCompareChosen(on: Boolean) {
        compareChosen = on
        save { putBoolean("compare chosen", on) }
    }

    /**
     * Show the newest pitch, as the desktop's tuner does: a new note moves the needle at once,
     * the same note eases it there, and silence keeps the last note a moment before clearing.
     */
    private fun follow() {
        val frames = microphone.frames
        if (frames == heardFrames) return
        val steps = (frames - heardFrames).toInt()
        heardFrames = frames
        val hertz = microphone.latest
        if (hertz == null) {
            quiet += steps
            if (quiet > HOLD_FRAMES) {
                heard = null
                needle = 0f
            }
            return
        }
        quiet = 0
        val found = if (compareChosen) {
            readingAgainst(hertz, toneMidi, reference.toDouble())
        } else {
            readingOf(hertz, reference.toDouble())
        }
        val last = heard
        needle = if (last == null || last.midi != found.midi) {
            found.cents.toFloat()
        } else {
            needle + (found.cents.toFloat() - needle) * EASING.toFloat()
        }
        heard = found
        // With no goal note set the wheel turns to the note heard; a held tone keeps its note.
        if (!compareChosen) toneMidi = found.midi.coerceIn(0, 127)
        unsent += frames.toDouble() * Microphone.HOP / SAMPLE_RATE to found.cents
        if (unsent.size >= READINGS_AT_ONCE) sendReadings()
    }

    /**
     * Leaving the app silences it: the music pauses, the metronome, tone and listening stop, and
     * a recording into notation ends as its Stop would end it.
     */
    fun pauseForBackground() {
        if (player.playing) player.pause()
        playing = false
        practice.stop()
        practice.closeCalibration()
        recordings.pause()
        recorder.finish()
        if (metronomeOn) setMetronome(false)
        leaveTuner()
        audio.letGo()
    }

    fun release() {
        audio.close()
        soundJob?.cancel()
        Core.stopSounds() // a render left going would write a sound for no one, at the battery's cost
        player.release()
        metronome.close()
        tone.close()
        microphone.stop()
        practice.release()
        recorder.release()
    }

    companion object {
        const val TAG = "Euterpes"

        /** The folder in the cache where each file imported is copied, in a folder of its own. */
        const val IMPORTS = "import"

        /** The folder in the cache where a sound being exported is written. */
        const val SOUNDS = "sounds"

        /** The file of the unsaved score, and how long changes pause before it is written, in ms. */
        const val DRAFT = "draft"

        /** The most folders the app keeps the leave to read, for the files scores include. */
        const val HELD_FOLDERS = 8
        const val DRAFT_PAUSE = 500L
        /** How long a change of the score's look waits for the next, in milliseconds. */
        const val LOOK_PAUSE = 300L

        const val OPENING_PIECE = "seikilos-epitaph"
        const val SLOWEST = 30
        const val FASTEST = 250

        /** The longest the picture may wait for the sound, in milliseconds, as on the desktop. */
        const val MAX_PICTURE_DELAY = 500

        /** The most bars of count-in, as on the desktop. */
        const val MAX_COUNT_IN = 4

        /** The ribbon's View tab, shown first. */
        const val VIEW_TAB = 4


        /** Tuner readings gathered before the core is given them. */
        const val READINGS_AT_ONCE = 4

        /** Commands that ask for something first: words, a tempo, a metre, a key. */
        val ASKED = setOf("text", "emoji", "tempo", "time other", "key other")

        /** How long a tapped or written note sounds, and its tail, in milliseconds. */
        const val PREVIEW = 280L
        const val PREVIEW_TAIL = 400L

        /** The question Save asks of a score that is not yet one of the player's own. */
        const val SAVE_AS = "save as"

        /** The pictures whose music homr reads on the phone (`scan_picture`). */
        val PICTURE_ENDINGS = setOf("png", "jpg", "jpeg")

        /** A PDF, whose pages Android draws for homr ([drawPages]). */
        const val PDF_ENDING = "pdf"

        /** The file endings the core reads on Android (`read_import`, and pages by homr). */
        val READABLE_ENDINGS = setOf(
            "ly", "ily", "musicxml", "xml", "mxl", "mei", "abc", "mid", "midi", "tex", "lytex", "latex",
        ) + PICTURE_ENDINGS + PDF_ENDING + RECORDING_ENDINGS

        /** The ending a handed-over file without one is given, by the type its sender named. */
        val ENDING_OF_TYPE = mapOf(
            "text/x-lilypond" to ".ly",
            "text/plain" to ".ly",
            "application/vnd.recordare.musicxml+xml" to ".musicxml",
            "application/vnd.recordare.musicxml" to ".mxl",
            "application/xml" to ".xml",
            "text/xml" to ".xml",
            "audio/midi" to ".mid",
            "audio/x-midi" to ".mid",
            "audio/sp-midi" to ".mid",
            "application/x-tex" to ".tex",
            "text/x-tex" to ".tex",
            "image/png" to ".png",
            "image/jpeg" to ".jpg",
            "application/pdf" to ".$PDF_ENDING",
            "application/mei+xml" to ".mei",
            "text/vnd.abc" to ".abc",
            "audio/wav" to ".wav",
            "audio/x-wav" to ".wav",
            "audio/mpeg" to ".mp3",
            "audio/flac" to ".flac",
            "audio/x-flac" to ".flac",
            "audio/ogg" to ".ogg",
            "audio/opus" to ".opus",
            "audio/mp4" to ".m4a",
            "audio/x-m4a" to ".m4a",
            "audio/aac" to ".aac",
        )

        /** How many steps Undo goes back. */
        const val HISTORY = 100

        /** The text panel's width on a tablet at first, and its least, in dp. */
        const val TEXT_WIDTH = 380f
        const val NARROWEST_TEXT = 200f

        /** How long typing pauses before the score is read again, in milliseconds. */
        const val TYPING_PAUSE = 600L

        /** How long the library's search waits for another letter, in milliseconds. */
        const val SEARCH_PAUSE = 200L

        /** The tempo's bounds, in per cent of the written tempo, as the desktop's. */
        const val TEMPO_LOWEST = 25
        const val TEMPO_HIGHEST = 400

        /** How long a jump in the music may take to land, in milliseconds. */
        const val SEEK_SETTLE = 250L

        /** Paper as wide, as high and with margins as wide, in millimetres: the desktop's A4. */
        val A4 = Triple(210.0, 297.0, 20.0)

        /**
         * A phone's paper: half as wide as A4 with narrow margins, so the staff, at the same size
         * in millimetres, is twice as large on a screen 360 to 420 dp wide.
         */
        val PHONE_PAPER = Triple(100.0, 170.0, 6.0)

        /** The same on its side: wider, so a line holds more bars, but not too small beside the tools. */
        val LOW_PAPER = Triple(150.0, 170.0, 6.0)
    }
}

/** A palette symbol: what it does, its music-font glyph (or words), its tip, and its name alone. */
class Symbol(val command: String, val glyph: String, val tip: String, val name: String) {
    companion object {
        /** A symbol as the core lists it. */
        fun parse(row: JSONArray) = Symbol(row.getString(0), row.getString(1), row.getString(2), row.getString(3))
    }
}

/** Bars repeated while the score plays: their numbers, and where they start and end at the written tempo. */
class PlayLoop(val first: Int, val last: Int, val start: Float, val end: Float) {
    companion object {
        /** The facade's answer, or null when there are no bars to repeat. */
        fun parse(json: String): PlayLoop? {
            val found = JSONObject(json)
            if (!found.has("start")) return null
            return PlayLoop(
                found.getInt("first"), found.getInt("last"),
                found.getDouble("start").toFloat(), found.getDouble("end").toFloat(),
            )
        }
    }
}

/** Symbols that belong together on a ribbon tab, under a caption. */
class SymbolGroup(val caption: String, val tab: String, val symbols: List<Symbol>)

/**
 * The desktop's palette, from the core: its groups and every key Another key… offers.
 */
class PaletteData(
    val groups: List<SymbolGroup>,
    val keys: List<Pair<String, String>>,
) {
    /** The groups of a ribbon tab: "write", "marks" or "score". */
    fun tab(name: String) = groups.filter { it.tab == name }

    private val shown = groups.flatMap { it.symbols }.mapTo(HashSet()) { it.command }

    /**
     * True while the button of [command] is lit: the [armed] tool is its own or, for a button that
     * asks first ("…"), what was written in answer, unless that has a button to itself.
     */
    fun isLit(command: String, armed: String?): Boolean {
        if (armed == null || armed == command) return armed != null
        return command in AppState.ASKED && armed !in shown &&
            armed.substringBefore(' ') == command.substringBefore(' ')
    }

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
                        (0 until symbols.length()).map { Symbol.parse(symbols.getJSONArray(it)) },
                    )
                },
                (0 until keys.length()).map { keys.getJSONArray(it).let { k -> k.getString(0) to k.getString(1) } },
            )
        }
    }
}

/** A Bar tool's ⊕ signs, each on a sheet, and the chosen bars as rectangles on sheets. */
class BarMarks(
    val handles: List<Pair<Int, Offset>> = emptyList(),
    val tint: List<Pair<Int, Rect>> = emptyList(),
) {
    companion object {
        fun parse(json: String): BarMarks {
            val root = JSONObject(json)
            val signs = root.getJSONArray("handles")
            val bands = root.getJSONArray("tint")
            return BarMarks(
                (0 until signs.length()).map {
                    val s = signs.getJSONArray(it)
                    s.getInt(0) to Offset(s.getDouble(1).toFloat(), s.getDouble(2).toFloat())
                },
                (0 until bands.length()).map {
                    val b = bands.getJSONArray(it)
                    b.getInt(0) to Rect(
                        b.getDouble(1).toFloat(), b.getDouble(2).toFloat(),
                        b.getDouble(3).toFloat(), b.getDouble(4).toFloat(),
                    )
                },
            )
        }
    }
}

/** A box open on a note: `lyrics` or `chord`, and the words the note has. */
class WordEntry(val kind: String, val text: String)

/** An export asked about: its format, and what of the score it cannot hold. */
class Losing(val kind: ExportKind, val lost: List<String>, val hasAnnotations: Boolean)

/** A staff of the score: its number, how it is called, and its instrument if it names one. */
class StaffInfo(
    val number: Int,
    val label: String,
    val instrument: String,
    val range: StaffRange?,
)

class StaffRange(val lowest: String, val highest: String, val outOfRange: Int)

/**
 * What the Instruments window offers: every instrument's name as the core knows it, the same
 * names as they are shown (translated), and the staves to give them to.
 */
class InstrumentChoices(val names: List<String>, val shown: List<String>, val staves: List<StaffInfo>) {
    /** An instrument's name as it is shown. */
    fun shownOf(name: String) = shown.getOrNull(names.indexOf(name)) ?: name

    companion object {
        fun parse(json: String): InstrumentChoices {
            val root = JSONObject(json)
            val names = root.getJSONArray("instruments")
            val shown = root.optJSONArray("shown") ?: names
            val staves = root.getJSONArray("staves")
            return InstrumentChoices(
                (0 until names.length()).map(names::getString),
                (0 until shown.length()).map(shown::getString),
                (0 until staves.length()).map {
                    val staff = staves.getJSONObject(it)
                    val range = staff.optJSONObject("range")?.let {
                        StaffRange(
                            it.getString("lowest"),
                            it.getString("highest"),
                            it.getInt("out"),
                        )
                    }
                    StaffInfo(
                        staff.getInt("number"),
                        staff.getString("label"),
                        staff.getString("instrument"),
                        range,
                    )
                },
            )
        }
    }
}

/**
 * A staff's notes checked against an instrument's range: the instrument (empty for none), what
 * was found, and the notes outside, each its event and where it is ("C3 in bar 4").
 */
class RangeCheck(val staff: Int, val instrument: String, val message: String, val notes: List<Pair<Int, String>>) {
    companion object {
        fun parse(staff: Int, json: String): RangeCheck {
            val root = JSONObject(json)
            val notes = root.getJSONArray("notes")
            return RangeCheck(
                staff,
                root.getString("instrument"),
                root.getString("message"),
                (0 until notes.length()).map { notes.getJSONArray(it).let { row -> row.getInt(0) to row.getString(1) } },
            )
        }
    }
}

/** A field of the score's header the Titles window asks for: its name, label and value. */
class TitleField(val name: String, val label: String, val value: String)

/**
 * What the Transpose window offers, as the desktop's: intervals (name, steps, semitones), the
 * keys of the music's mode (name, fifths), and which of them is the music's own.
 */
class TransposeChoices(
    val intervals: List<Triple<String, Int, Int>>,
    val keys: List<Pair<String, Int>>,
    val key: Int,
) {
    companion object {
        fun parse(json: String): TransposeChoices {
            val root = JSONObject(json)
            val intervals = root.getJSONArray("intervals")
            val keys = root.getJSONArray("keys")
            return TransposeChoices(
                (0 until intervals.length()).map {
                    intervals.getJSONArray(it).let { row -> Triple(row.getString(0), row.getInt(1), row.getInt(2)) }
                },
                (0 until keys.length()).map { keys.getJSONArray(it).let { row -> row.getString(0) to row.getInt(1) } },
                root.getInt("key"),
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
