package io.github.dutrairs.euterpes

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.geometry.Rect
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.launch
import org.json.JSONArray
import org.json.JSONObject
import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.sin

/** A played note on a sheet: where, how far it reaches (or not yet), and its ledger line. */
class Shadow(val page: Int, val x: Float, val y: Float, val end: Float?, val ledger: Boolean)

/** A duration bar: its event, its sheet and its place there, in staff spaces. */
class LengthBar(val event: Int, val page: Int, val place: Rect)

/**
 * What practice puts on a score, in a run or a recording of one: the verdicts and the notes
 * awaited, the shadow of what was played, the duration bars, and the notes pulsing, shaking and
 * bursting. The measures are the desktop's (euterpes/ui/practice_display.py).
 */
class Picture {
    /** The verdict of each written event judged, and the notes waited for. */
    var marks by mutableStateOf<Map<Int, String>>(emptyMap())
    var awaited by mutableStateOf<Set<Int>>(emptySet())
    var shadows by mutableStateOf<List<Shadow>>(emptyList())
        private set
    var bars by mutableStateOf<List<LengthBar>>(emptyList())
        private set

    /** The notes sounding now and when they began, on the clock, for their pulse. */
    private var sounding: List<Int> = emptyList()
    private var soundingSince = 0L

    /** The notes hit and when, while their effects last. */
    private val hits = HashMap<Int, Pair<Long, String>>()

    /** Whether some effect still moves. */
    val moving: Boolean get() = hits.isNotEmpty()

    /** Take what the core says of a moment: marks, shadow, notes judged and sounding. */
    fun apply(read: JSONObject, look: PracticeLook) {
        read.optJSONObject("marks")?.let { found ->
            marks = found.keys().asSequence().associate { it.toInt() to found.getString(it) }
        }
        read.optJSONArray("shadow")?.let { rows ->
            shadows = (0 until rows.length()).map {
                val r = rows.getJSONArray(it)
                Shadow(
                    r.getInt(0), r.getDouble(1).toFloat(), r.getDouble(2).toFloat(),
                    if (r.isNull(3)) null else r.getDouble(3).toFloat(), r.getInt(4) == 1,
                )
            }
        }
        read.optJSONArray("judged")?.let { judged(it, look) }
        val now = read.optJSONArray("sounding")?.let { rows -> (0 until rows.length()).map(rows::getInt) }.orEmpty()
        if (now != sounding) {
            sounding = now
            soundingSince = System.nanoTime() - (read.optDouble("since", 0.0) * 1e9).toLong()
        }
    }

    private fun judged(rows: JSONArray, look: PracticeLook) {
        val now = System.nanoTime()
        for (i in 0 until rows.length()) {
            val row = rows.getJSONArray(i)
            val verdict = row.getString(0)
            val good = verdict == "correct" || verdict == "early" || verdict == "late"
            if (good && !row.isNull(1) && (look.effects - "head").isNotEmpty()) {
                hits[row.getInt(1)] = now to verdict
            }
        }
    }

    /** Get the bars of the score as it is engraved now: the open one's, or a recording's. */
    fun loadBars(state: AppState, scope: CoroutineScope, replay: Boolean = false) {
        scope.launch {
            val json = state.guarded { Core.call("practice_bars", replay) } ?: return@launch
            val rows = JSONArray(json)
            bars = (0 until rows.length()).map {
                val r = rows.getJSONArray(it)
                fun edge(at: Int) = r.getDouble(at).toFloat()
                LengthBar(r.getInt(0), r.getInt(1), Rect(edge(2), edge(3), edge(4), edge(5)))
            }
        }
    }

    private fun life(look: PracticeLook) = BURST_SECONDS * if ("fireworks" in look.effects) FIREWORK_LIFE else 1f

    /** Forget the effects that are spent. */
    fun spend(now: Long, look: PracticeLook) {
        hits.entries.removeAll { (now - it.value.first) / 1e9 > life(look) }
    }

    /** The notes grown or shaken at [now]: the pulse at the cursor, the awaited chord, the hits. */
    fun moved(now: Long, look: PracticeLook): Map<Int, Moved> {
        val found = HashMap<Int, Moved>()
        val effects = look.effects
        if (look.pulse) {
            val elapsed = (now - soundingSince) / 1e9
            if ("head" in effects && elapsed in 0.0..PULSE_SECONDS) {
                val grow = 1f + PULSE_GROWTH * sin(PI * elapsed / PULSE_SECONDS).toFloat()
                for (event in sounding) found[event] = Moved(grow)
            }
            if (awaited.isNotEmpty()) {
                val breath = 1f + BREATH_GROWTH * (1f - cos(2 * PI * (now / 1e9) / BREATH_SECONDS).toFloat()) / 2f
                for (event in awaited) found[event] = Moved(breath)
            }
        }
        if ("shake" in effects) {
            for ((event, hit) in hits) {
                val p = ((now - hit.first) / 1e9 / BURST_SECONDS).toFloat()
                if (p < 0f || p >= 1f) continue
                val grow = 1f + SHAKE_GROWTH * sin(PI.toFloat() * p)
                val push = SHAKE_REACH * sin(2f * PI.toFloat() * SHAKES * p) * (1f - p)
                found[event] = Moved(grow, push, headOnly = false)
            }
        }
        return found
    }

    /** The bursts to paint at [now]: each note's event, how far along, and its verdict. */
    fun bursting(now: Long, look: PracticeLook): List<Triple<Int, Float, String>> =
        hits.mapNotNull { (event, hit) ->
            val p = ((now - hit.first) / 1e9 / BURST_SECONDS).toFloat()
            if (p >= 0f && p * BURST_SECONDS < life(look)) Triple(event, p, hit.second) else null
        }

    fun clearHits() = hits.clear()

    /** Take everything off the score. */
    fun clear() {
        marks = emptyMap()
        awaited = emptySet()
        shadows = emptyList()
        sounding = emptyList()
        hits.clear()
    }

    private companion object {
        const val BURST_SECONDS = 0.7
        const val PULSE_SECONDS = 0.35
        const val PULSE_GROWTH = 0.7f
        const val SHAKE_GROWTH = 0.5f
        const val SHAKE_REACH = 0.35f
        const val SHAKES = 4
        const val BREATH_SECONDS = 0.9
        const val BREATH_GROWTH = 0.25f
    }
}
