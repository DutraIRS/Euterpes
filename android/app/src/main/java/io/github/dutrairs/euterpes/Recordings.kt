package io.github.dutrairs.euterpes

import android.content.Context
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import java.io.File

/** A recorded run, as the list shows it. */
class Recording(val folder: String, val name: String, val created: String, val duration: Float)

/** A note of a take that did not go right, and the moment to go to for it. */
class Mistake(val time: Float, val note: String, val verdict: String, val bar: Int?)

/**
 * The recorded runs, as the desktop's window of them: choose one, watch and hear it again, find
 * its mistakes, export its sound, rename it or delete it.
 */
class Recordings(
    private val state: AppState,
    private val context: Context,
    private val scope: CoroutineScope,
) {
    /** Whether the recordings are shown. */
    var open by mutableStateOf(false)
        private set
    var found by mutableStateOf<List<Recording>>(emptyList())
        private set
    var chosen by mutableStateOf<Recording?>(null)
        private set
    var sheets by mutableStateOf<Sheets?>(null)
        private set
    val view = ScoreViewState()
    var mistakes by mutableStateOf<List<Mistake>>(emptyList())
        private set

    /** The moment of the take shown, in its seconds, and where the music was then. */
    var time by mutableFloatStateOf(0f)
        private set
    var position by mutableFloatStateOf(0f)
        private set
    var playing by mutableStateOf(false)
        private set
    var preparing by mutableStateOf(false)
        private set

    val picture = Picture()
    var frame by mutableLongStateOf(0L)
        private set

    private val sound = Player()
    private var ready: String? = null
    private var making: Job? = null
    private var busy = false
    private var shownAt = -1f
    private val measurer = Measurer()

    fun show() {
        open = true
        load()
    }

    fun close() {
        pause()
        open = false
        chosen = null
        sheets = null
        picture.clear()
        sound.release()
        ready = null
    }

    /** List the takes kept now, and choose one: [folder], or the newest. */
    private fun load(folder: String? = null) {
        scope.launch {
            val json = state.guarded { Core.call("recordings") } ?: return@launch
            val rows = JSONArray(json)
            found = (0 until rows.length()).map {
                val row = rows.getJSONObject(it)
                Recording(
                    row.getString("folder"), row.getString("name"), row.getString("created"),
                    row.getDouble("duration").toFloat(),
                )
            }
            val next = found.firstOrNull { it.folder == folder } ?: found.firstOrNull()
            if (next == null) {
                chosen = null
                sheets = null
                mistakes = emptyList()
            } else {
                choose(next)
            }
        }
    }

    fun choose(recording: Recording) {
        pause()
        chosen = recording
        sheets = null
        ready = null
        picture.clear()
        scope.launch {
            val (width, height, _) = if (state.compact) AppState.PHONE_PAPER else state.options.sheet
            val json = state.guarded {
                Core.call("recording_open", recording.folder, width, height, measurer)
            } ?: return@launch
            if (chosen != recording) return@launch
            val read = JSONObject(json)
            sheets = withContext(Dispatchers.Default) { Sheets.parse(read.getJSONObject("sheets").toString()) }
            view.fitting = true
            view.scrollX = 0f
            view.scrollY = 0f
            val rows = read.getJSONArray("mistakes")
            mistakes = (0 until rows.length()).map {
                val row = rows.getJSONObject(it)
                Mistake(
                    row.getDouble("time").toFloat(), row.getString("note"), row.getString("verdict"),
                    if (row.isNull("bar")) null else row.getInt("bar"),
                )
            }
            if (state.practice.look.bars) picture.loadBars(state, scope, replay = true)
            seek(0f)
        }
    }

    fun rename(name: String) {
        val take = chosen ?: return
        scope.launch {
            state.guarded { Core.call("recording_rename", take.folder, name) } ?: return@launch
            load(take.folder)
        }
    }

    fun delete() {
        val take = chosen ?: return
        pause()
        scope.launch {
            state.guarded { Core.call("recording_delete", take.folder) } ?: return@launch
            load()
        }
    }

    fun toggle() {
        if (playing) pause() else play()
    }

    private fun play() {
        val take = chosen ?: return
        if (ready != take.folder) {
            prepare(take)
            return
        }
        if (time >= take.duration) time = 0f
        sound.seek(time)
        sound.play()
        playing = true
    }

    fun pause() {
        playing = false
        sound.pause()
    }

    /** Render the take's sound, then play it. */
    private fun prepare(take: Recording) {
        if (making?.isActive == true) return
        preparing = true
        making = scope.launch {
            state.guarded {
                val json = JSONObject(Core.call("recording_sound", take.folder))
                val file = File(context.cacheDir, "take.wav")
                withContext(Dispatchers.Default) { file.writeBytes(Renderer.wav(takeSound(json))) }
                withContext(Dispatchers.IO) { sound.load(file) }
                ready = take.folder
            }
            preparing = false
            if (ready == chosen?.folder && open) play()
        }
    }

    /** Ask where, then write the take's sound as WAV or MP3. */
    fun export(kind: ExportKind = ExportKind.WAV) {
        val take = chosen ?: return
        val name = take.name.replace(Regex("[\\\\/:*?\"<>|]"), " ").trim()
        state.writeFile("$name.${kind.suffix}", kind.mime) {
            val json = JSONObject(Core.call("recording_sound", take.folder))
            val samples = withContext(Dispatchers.Default) { takeSound(json) }
            if (kind == ExportKind.MP3) state.mp3(samples) else withContext(Dispatchers.Default) { Renderer.wav(samples) }
        }
    }

    /** Show a moment of the take, and go on from there if playing. */
    fun seek(moment: Float) {
        val take = chosen ?: return
        time = moment.coerceIn(0f, take.duration)
        shownAt = -1f
        picture.clearHits()
        if (playing) sound.seek(time)
        update()
    }

    /** Called on every frame: move the replay on to where its sound is. */
    fun tick() {
        if (!open) return
        val now = System.nanoTime()
        picture.spend(now, state.practice.look)
        if (playing || picture.moving) frame = now
        if (playing) {
            val take = chosen ?: return
            time = sound.seconds.coerceAtMost(take.duration)
            if (sound.finished || time >= take.duration) pause()
            update()
        }
    }

    private fun update() {
        if (busy || sheets == null) return
        busy = true
        val at = time
        val since = shownAt
        shownAt = at
        scope.launch {
            val json = state.guarded { Core.call("recording_show", at.toDouble(), since.toDouble()) }
            busy = false
            if (json == null) return@launch
            val read = JSONObject(json)
            position = read.getDouble("seconds").toFloat()
            picture.apply(read, state.practice.look)
            frame = System.nanoTime()
            if (!playing && time != at) update() // a seek came while this one was asked
        }
    }
}
