package io.github.dutrairs.euterpes

import android.content.Context
import android.graphics.Paint
import android.graphics.Typeface
import com.chaquo.python.PyObject
import com.chaquo.python.Python
import com.chaquo.python.android.AndroidPlatform
import kotlinx.coroutines.asCoroutineDispatcher
import kotlinx.coroutines.withContext
import org.json.JSONObject
import java.util.concurrent.Executors

/**
 * The bridge to Euterpes' Python core, through its Qt-free facade `euterpes.mobile`.
 *
 * Every call that reads or changes what the facade keeps between calls runs on one thread of its
 * own, and the screen never waits on the main thread for an engraving. The slow calls that keep
 * nothing have threads of their own, so the others go on meanwhile.
 */
object Core {
    private val thread = Executors.newSingleThreadExecutor().asCoroutineDispatcher()
    private lateinit var mobile: PyObject

    /**
     * Start Python and the facade with the app's private folder and the language the app's
     * resources are shown in (such as `it_IT` or `pt_BR`), so the words the core gives back
     * (the adventure, messages) match the rest of the app. Returns names and addresses.
     */
    suspend fun start(context: Context): JSONObject = withContext(thread) {
        if (!Python.isStarted()) Python.start(AndroidPlatform(context))
        mobile = Python.getInstance().getModule("euterpes.mobile")
        val locale = context.resources.configuration.locales[0]
        val language = if (locale.country.isEmpty()) locale.language else "${locale.language}_${locale.country}"
        JSONObject(mobile.callAttr("bootstrap", context.filesDir.absolutePath, language).toString())
    }

    /** Call a facade function by name and give back what it returns, as text. */
    suspend fun call(name: String, vararg args: Any?): String = withContext(thread) {
        mobile.callAttr(name, *args).toString()
    }

    /** Call a facade function that returns a number. */
    suspend fun number(name: String, vararg args: Any?): Double = withContext(thread) {
        mobile.callAttr(name, *args).toDouble()
    }

    private val scanner = Executors.newSingleThreadExecutor().asCoroutineDispatcher()

    /**
     * Read the music of a [file], a picture or a PDF whose pages were [drawn] into a folder, with
     * homr's models (`scan_picture`), on a thread of its own: it takes about a minute a page, and
     * keeps no score, so the core's other calls go on meanwhile. One page is read at a time.
     */
    suspend fun scan(context: Context, file: String, drawn: String, follower: ScanFollower): String =
        withContext(scanner) {
            ScanModels.asFiles(context) { models ->
                mobile.callAttr("scan_picture", file, models.absolutePath, drawn, follower).toString()
            }
        }

    /** Remove copies of the scanning models left behind, once no page is being read. */
    suspend fun clearScan(context: Context) = withContext(scanner) { ScanModels.clear(context) }

    /**
     * Listen to a [recording] decoded to WAV (`read_import`), on the same thread as [scan]: it
     * takes a while and keeps no score, so the core's other calls go on meanwhile.
     */
    suspend fun listen(recording: String): String = withContext(scanner) {
        mobile.callAttr("read_import", recording).toString()
    }

    private val previewer = Executors.newSingleThreadExecutor().asCoroutineDispatcher()

    /**
     * A library piece engraved for its preview (`preview_piece`), on a thread of its own: it
     * keeps no score, and Open must not wait behind a long piece's.
     */
    suspend fun preview(path: String, measurer: Measurer): String = withContext(previewer) {
        mobile.callAttr("preview_piece", path, measurer).toString()
    }

    private val sounder = Executors.newSingleThreadExecutor { job ->
        Thread(job, "soundfont").apply { priority = Thread.MIN_PRIORITY }
    }.asCoroutineDispatcher()

    /**
     * Render a sound prepared with `prepare_sound` in the player's soundfont (`render_sound`), on
     * a thread of its own, below the screen's: it takes a while, and the rest goes on meanwhile.
     * Gives back "" when it is written, "cancelled" when a newer one took its place, or why not.
     */
    suspend fun render(token: Int): String = withContext(sounder) {
        mobile.callAttr("render_sound", token).toString()
    }

    private val keyer = Executors.newSingleThreadExecutor { job ->
        Thread(job, "key-sounds").apply { priority = Thread.MIN_PRIORITY }
    }.asCoroutineDispatcher()

    /**
     * The on-screen keys' notes in the chosen soundfont (`key_sounds`), rendered once into
     * [folder] on a thread of its own: it takes half a minute or more, and the score's own
     * render must not wait behind it. Gives back its JSON.
     */
    suspend fun keySounds(folder: String, font: String, preset: String): String = withContext(keyer) {
        mobile.callAttr("key_sounds", folder, font, preset).toString()
    }

    /**
     * Stop every soundfont render, an export's too (`cancel_sound`): the app is going away, and
     * nothing would play or save what they write. Called from the main thread as the window
     * closes, so it waits on nothing: a short thread of its own asks.
     */
    fun stopSounds() {
        if (!::mobile.isInitialized) return
        Thread({ runCatching { mobile.callAttr("cancel_sound", true) } }, "soundfont-stop").start()
    }
}

/**
 * Measures words in the font the score's text is drawn with, for the engraver to break
 * paragraphs and place instrument names by. Python calls [width] through Chaquopy.
 */
class Measurer {
    private val paint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        typeface = Typeface.SERIF
        textSize = MEASURED
    }

    /** How wide [text] of a [size] is, both in staff spaces. */
    fun width(text: String, size: Double): Double = synchronized(paint) {
        paint.measureText(text) * size / MEASURED
    }

    private companion object {
        const val MEASURED = 100f
    }
}
