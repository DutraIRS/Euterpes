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
 * Every call runs on one thread of its own: the facade keeps the open score between calls, and
 * the screen never waits on the main thread for an engraving.
 */
object Core {
    private val thread = Executors.newSingleThreadExecutor().asCoroutineDispatcher()
    private lateinit var mobile: PyObject

    /** Start Python and the facade with the app's private folder; returns names and addresses. */
    suspend fun start(context: Context): JSONObject = withContext(thread) {
        if (!Python.isStarted()) Python.start(AndroidPlatform(context))
        mobile = Python.getInstance().getModule("euterpes.mobile")
        JSONObject(mobile.callAttr("bootstrap", context.filesDir.absolutePath).toString())
    }

    /** Call a facade function by name and give back what it returns, as text. */
    suspend fun call(name: String, vararg args: Any?): String = withContext(thread) {
        mobile.callAttr(name, *args).toString()
    }

    /** Call a facade function that returns a number. */
    suspend fun number(name: String, vararg args: Any?): Double = withContext(thread) {
        mobile.callAttr(name, *args).toDouble()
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
