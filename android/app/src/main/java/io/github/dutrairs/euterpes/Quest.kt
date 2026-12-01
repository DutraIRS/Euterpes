package io.github.dutrairs.euterpes

import android.content.Context
import android.graphics.BitmapFactory
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateMapOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Rect
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.layout.boundsInRoot
import androidx.compose.ui.layout.onGloballyPositioned
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject

/** What the adventure's card shows, as the facade words it (euterpes/mobile.py, quest_do). */
class QuestCardData(
    val kind: String,
    val kicker: String,
    val title: String,
    val glyph: String,
    val picture: ImageBitmap?,
    val story: List<String>,
    val task: String,
    val hint: String,
    /** The chapter asking for something, or "" on the other cards. */
    val chapter: String,
    val dots: List<String>,
    val primary: Pair<String, String>?,
    val secondary: Pair<String, String>?,
    val close: String,
)

/**
 * Orpheus' Journey, the desktop's adventure: the core runs it (euterpes/core/quest.py); here its
 * progress is kept between runs, its card held for the screen, the open chapter's value read for
 * the core, and the places of the controls it points at gathered.
 */
class Quest(private val state: AppState, context: Context, private val scope: CoroutineScope) {
    private val preferences = context.getSharedPreferences("euterpes", Context.MODE_PRIVATE)

    var card by mutableStateOf<QuestCardData?>(null)
        private set

    /** Whether there is progress to resume or to start over from. */
    var underWay by mutableStateOf(false)
        private set

    /** Where the controls a chapter may point at stand in the window, by name. */
    val targets = mutableStateMapOf<String, Rect>()

    /** Where the card stands, and how often the window was touched outside it. */
    var cardBounds = Rect.Zero
    var touches by mutableIntStateOf(0)
        private set

    fun touched(at: Offset) {
        if (card != null && !cardBounds.contains(at)) touches++
    }

    private val calls = Mutex()

    /** At start-up: offered the first time, and back by itself when it was left under way. */
    fun load() = ask("load", preferences.getString("quest", "").orEmpty())

    /** From Options: resume the one under way, or offer it. */
    fun open() = ask("open")

    fun restart() = ask("restart")

    /** A button of the card. */
    fun press(button: String) = ask(button)

    /** The card again, its hints worded for the screen as it is now. */
    fun reword() {
        if (card != null) ask("show")
    }

    private fun ask(action: String, argument: String = "") {
        scope.launch { calls.withLock { send(action, argument) } }
    }

    private suspend fun send(action: String, argument: String) {
        val json = state.guarded { Core.call("quest_do", action, argument, !state.compact) } ?: return
        val answer = JSONObject(json)
        val saved = answer.getJSONObject("saved").toString()
        preferences.edit().putString("quest", saved).apply()
        underWay = answer.getBoolean("under_way")
        card = answer.optJSONObject("card")?.let { read(it) }
        val message = answer.getString("message")
        if (message.isNotEmpty()) state.flash(message)
    }

    /** Look at what the open chapter watches, and tell the core. */
    suspend fun check() {
        calls.withLock {
            val chapter = card?.chapter ?: return
            val value = value(chapter) ?: return
            if (value == seen && chapter == watching) return // nothing new to tell
            seen = value
            watching = chapter
            send("check", value)
        }
    }

    private var seen = ""
    private var watching = ""

    /** The value a chapter watches, as JSON, or null while the app cannot tell yet. */
    private fun value(chapter: String): String? {
        if (!state.ready || state.sheets == null) return null
        return when (chapter) {
            "silence" -> state.playing.toString()
            "feather" -> JSONObject.quote(state.scoreText)
            "eye" -> state.noteTaps.toString()
            "stones" -> state.staffEdits.toString()
            "crack" -> state.problems.toString()
            "pulse" -> state.metronomeOn.toString()
            "tempo" -> state.tempoPercent.toString()
            "chorus" -> state.practice.running.toString()
            "fork" -> (state.toneOn || state.listening).toString()
            // A sheet fitted to the screen changes its zoom by itself: only one chosen counts.
            "glass" -> if (state.view.fitting) "0" else state.view.zoom.toString()
            "keep" -> state.saves.toString()
            else -> null
        }
    }

    /** The control the open chapter is about; one on another page is reached through its button. */
    fun target(): String? {
        val chapter = card?.chapter?.takeIf { it.isNotEmpty() } ?: return null
        val compact = state.compact
        fun onWrite(there: () -> String) = if (state.page == Page.WRITE) there() else "nav_write"
        val text = { if (state.textShown) "text" else "text_button" }
        val score = { if (compact && state.textView) "text_button" else "score" }
        return when (chapter) {
            "silence" -> "play"
            "feather", "crack" -> onWrite(text)
            "eye" -> onWrite { if (state.editing) score() else "edit" }
            "stones" -> onWrite(score)
            "pulse" -> if (compact) "tempo" else "metronome"
            "tempo" -> "tempo"
            "chorus" -> if (state.page == Page.PRACTICE) "practice_start" else "nav_practice"
            "fork" -> when {
                state.page == Page.TOOLS && state.tool == Tool.TUNER -> "tone"
                compact -> "fork"
                else -> "nav_tools"
            }
            "glass" -> onWrite(score)
            "keep" -> onWrite { if (compact) "more" else "save" }
            else -> null
        }
    }

    /** Make a chapter's task possible, as the desktop does: the Move hand, or the View tab. */
    fun prepare(chapter: String) {
        if (chapter == "stones" && state.page == Page.WRITE && state.armed != MOVE) state.command(MOVE)
        if (chapter == "glass" && !state.compact) state.ribbonTab = AppState.VIEW_TAB
    }

    private suspend fun read(card: JSONObject): QuestCardData {
        val path = card.getString("image")
        val picture = withContext(Dispatchers.IO) {
            if (path.isEmpty()) null else BitmapFactory.decodeFile(path)?.asImageBitmap()
        }
        fun strings(array: JSONArray) = (0 until array.length()).map { array.getString(it) }
        fun button(name: String) = card.optJSONArray(name)?.let { it.getString(0) to it.getString(1) }
        return QuestCardData(
            card.getString("kind"), card.getString("kicker"), card.getString("title"),
            card.getString("glyph"), picture, strings(card.getJSONArray("story")),
            card.getString("task"), card.getString("hint"), card.getString("chapter"),
            strings(card.getJSONArray("dots")), button("primary"), button("secondary"),
            card.getString("close"),
        )
    }
}

/** Marks a control the adventure may point at: where it stands is kept while it is on screen. */
@Composable
fun Modifier.questTarget(state: AppState, name: String): Modifier {
    val targets = state.quest.targets
    DisposableEffect(name) { onDispose { targets.remove(name) } }
    return onGloballyPositioned {
        val bounds = it.boundsInRoot()
        if (targets[name] != bounds) targets[name] = bounds
    }
}
