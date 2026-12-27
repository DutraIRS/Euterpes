package io.github.dutrairs.euterpes

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.geometry.Offset
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Job
import kotlinx.coroutines.launch
import org.json.JSONObject

/**
 * The note held under a finger, moved or about to be written: where it would land, asked of the
 * core as the finger moves, its name, and its sound given to [heard] at each new pitch.
 */
class GhostNote(private val scope: CoroutineScope, private val heard: (Int) -> Unit) {
    /** The sheet and the place on it, or null while no note is held. */
    var place by mutableStateOf<Pair<Int, Offset>?>(null)
        private set
    var name by mutableStateOf("")
        private set
    private var asked: (suspend () -> String?)? = null
    private var following: Job? = null

    /** The finger moved: [ask] says where the note is now. Only the latest is asked for. */
    fun follow(ask: suspend () -> String?) {
        asked = ask
        if (following?.isActive == true) return // it goes on with the latest once its answer is here
        following = scope.launch {
            while (true) {
                val next = asked ?: break
                asked = null
                val read = JSONObject(next() ?: break)
                val found = read.optJSONArray("ghost")
                if (found == null) { // off the music: nothing would be written there
                    place = null
                    name = ""
                    continue
                }
                place = found.getInt(0) to Offset(found.getDouble(1).toFloat(), found.getDouble(2).toFloat())
                val named = read.getString("name")
                if (named != name) {
                    name = named
                    if (!read.isNull("sound")) heard(read.getInt("sound"))
                }
            }
        }
    }

    /** The finger is up, or the gesture is another: no note is held. */
    fun letGo() {
        following?.cancel()
        asked = null
        place = null
        name = ""
    }
}

/** What the fingers do to music shown with writing tools of its own: Write's score, dictation's answer. */
interface StaffTools {
    /** Whether a tap writes a note: then a press held aims it first. */
    val writes: Boolean
    val ghost: GhostNote

    /** A tap on a sheet, in its staff spaces; it takes a note as far away as [reach]. */
    fun tap(page: Int, x: Float, y: Float, hold: Boolean, reach: Float)

    /** A finger held over a sheet, about to write there. */
    fun aim(page: Int, x: Float, y: Float)
}
