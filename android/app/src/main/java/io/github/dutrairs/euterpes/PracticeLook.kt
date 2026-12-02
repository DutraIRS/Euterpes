package io.github.dutrairs.euterpes

import android.content.Context
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import kotlin.reflect.KProperty

/** The practice effects, in the desktop's order, with their names. */
val Effects = listOf(
    "head" to R.string.effect_head,
    "shake" to R.string.effect_shake,
    "halo" to R.string.effect_halo,
    "glow" to R.string.effect_glow,
    "sparks" to R.string.effect_sparks,
    "stars" to R.string.effect_stars,
    "hearts" to R.string.effect_hearts,
    "fireworks" to R.string.effect_fireworks,
)

/** The palettes of the effects' particles, as the desktop offers them. */
val EffectPalettes = listOf(
    "rainbow" to R.string.palette_rainbow,
    "warm" to R.string.palette_warm,
    "cool" to R.string.palette_cool,
    "pastel" to R.string.palette_pastel,
    "gold" to R.string.palette_gold,
    "custom" to R.string.palette_custom,
)

/** How the cursor can look. */
val CursorStyles = listOf(
    "bar" to R.string.cursor_bar,
    "dot" to R.string.cursor_dot,
    "bounce" to R.string.cursor_bounce,
    "emoji" to R.string.cursor_emoji_style,
    "bounce_emoji" to R.string.cursor_bounce_emoji,
)

/** The emoji offered for the cursor. */
val CursorEmoji = listOf("🎵", "🎶", "⭐", "💜", "🔥", "✨", "🎹", "🎤")

private val ReadyPalettes = mapOf(
    "warm" to listOf(0xFFFF4D4D, 0xFFFF8A3D, 0xFFFFC233, 0xFFFF6FA5),
    "cool" to listOf(0xFF4CC3FF, 0xFF5B8CFF, 0xFF8F6BFF, 0xFF3FE0C5),
    "pastel" to listOf(0xFFFFB3C1, 0xFFFFD6A5, 0xFFFDFFB6, 0xFFCAFFBF, 0xFF9BF6FF, 0xFFBDB2FF),
    "gold" to listOf(0xFFFFD700, 0xFFFFBF00, 0xFFFFF3A3, 0xFFFFE066),
)

/** The colours a custom palette is chosen from. */
val Swatches = listOf(
    0xFFFF5A5F, 0xFFFF8A3D, 0xFFFFC233, 0xFF7ED957, 0xFF3FE0C5, 0xFF4CC3FF, 0xFF5B8CFF, 0xFF8F6BFF, 0xFFFF6FA5, 0xFFFFFFFF,
).map { it.toInt() }

/**
 * How practice looks on the score, as the desktop's Practice options: what it shows of the notes
 * played, the effects of a note hit, their colours, and the cursor.
 */
class PracticeLook(context: Context) {
    private val preferences = context.getSharedPreferences("euterpes", Context.MODE_PRIVATE)

    /** A choice kept between runs. */
    private class Kept<T>(initial: T, private val keep: (T) -> Unit) {
        private var held by mutableStateOf(initial)
        operator fun getValue(owner: Any, property: KProperty<*>): T = held
        operator fun setValue(owner: Any, property: KProperty<*>, value: T) {
            held = value
            keep(value)
        }
    }

    private fun flag(key: String, otherwise: Boolean) = Kept(preferences.getBoolean(key, otherwise)) {
        preferences.edit().putBoolean(key, it).apply()
    }

    private fun word(key: String, otherwise: String) = Kept(preferences.getString(key, otherwise) ?: otherwise) {
        preferences.edit().putString(key, it).apply()
    }

    private fun whole(key: String, otherwise: Int) = Kept(preferences.getInt(key, otherwise)) {
        preferences.edit().putInt(key, it).apply()
    }

    var shadow by flag("practice shadow", true)
    var pulse by flag("practice pulse", true)
    var bars by flag("practice bars", false)

    /** The effects switched on, kept as one line. */
    private var chosen by word("practice effects", "head")
    val effects: Set<String> get() = chosen.split(' ').filter { it.isNotEmpty() }.toSet()

    fun toggle(effect: String, on: Boolean) {
        chosen = (if (on) effects + effect else effects - effect).sorted().joinToString(" ")
    }

    var palette by word("practice palette", "rainbow")
    var first by whole("practice colour 1", Swatches[0])
    var second by whole("practice colour 2", Swatches[2])
    var third by whole("practice colour 3", Swatches[5])

    /** The colours particles take in turn; none for the rainbow. */
    val colours: List<Int>
        get() = if (palette == "custom") {
            listOf(first, second, third)
        } else {
            ReadyPalettes[palette]?.map { it.toInt() }.orEmpty()
        }

    var cursorStyle by word("cursor style", "bar")
    var cursorEmoji by word("cursor emoji", "🎵")
    var cursorSize by whole("cursor size", 100)
}
