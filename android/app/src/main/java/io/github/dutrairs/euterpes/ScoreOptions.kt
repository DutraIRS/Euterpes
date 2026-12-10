package io.github.dutrairs.euterpes

import android.content.Context
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.luminance
import androidx.compose.ui.graphics.lerp
import org.json.JSONObject
import kotlin.reflect.KProperty

/** The sheets a score may be laid out on, in millimetres (euterpes/ui/papers.py). */
val Papers = listOf(
    "A3" to (297 to 420), "A4" to (210 to 297), "A5" to (148 to 210),
    "Letter" to (216 to 279), "Legal" to (216 to 356), "Tabloid" to (279 to 432),
)

/** The colour keys of the reading aids (euterpes/core/note_colours.py) and their defaults. */
val NoteColourDefaults = listOf(
    "sharp" to 0xFFD93636, "flat" to 0xFF2F6FE0,
    "name:C" to 0xFFD93636, "name:D" to 0xFFE8832A, "name:E" to 0xFFD4B012,
    "name:F" to 0xFF3AA655, "name:G" to 0xFF2F6FE0, "name:A" to 0xFF7B4FD1,
    "name:B" to 0xFFC64A9A,
).map { it.first to it.second.toInt() }

/**
 * The desktop's options of the score, its names, the program's colours, the text editor,
 * starting up and exporting, kept between runs. A colour of 0 is the theme's own.
 */
class ScoreOptions(context: Context) {
    private val preferences = context.getSharedPreferences("euterpes", Context.MODE_PRIVATE)

    private class Kept<T>(initial: T, private val keep: (T) -> Unit) {
        private var held by mutableStateOf(initial)
        var value: T
            get() = held
            set(chosen) {
                held = chosen
                keep(chosen)
            }
        operator fun getValue(owner: Any, property: KProperty<*>): T = value
        operator fun setValue(owner: Any, property: KProperty<*>, chosen: T) {
            value = chosen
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

    /** How the score is shown: on `pages`, as one `scroll`, or one line that `follow`s. */
    var view by word("score view", PAGES)

    /** In pages: two sheets side by side, as a book's spread. */
    var twoPages by flag("two pages", false)

    /** Notes spaced by time, so the cursor moves at one speed. */
    var constantSpeed by flag("constant speed", false)

    // The paper and the spacing; spaces are kept in tenths of a staff space.
    var paper by word("paper", "A4")
    var landscape by flag("paper sideways", false)
    var customWidth by whole("paper width", 210)
    var customHeight by whole("paper height", 297)
    var margin by whole("page margin", 20)
    var pageScale by whole("printed score size", 100)
    /** Repeat a staff's full name on later lines where the file gives no short name (old key). */
    var repeatInstrumentNames by flag("abbreviate instruments", false)
    var lineSpace by whole("line space", 80)
    var staffSpace by whole("staff space", 70)
    var titleGap by whole("title gap", 12)
    var subtitleGap by whole("subtitle gap", 6)
    var pageNumbers by word("page numbers", "bottom-center")
    var pageNumberStart by whole("page number start", 1)
    var pageNumberOnFirst by flag("page number on first", false)
    var pageHeader by word("page header", "")
    var pageFooter by word("page footer", "")

    internal fun pageDress(sheets: Sheets) = PageDress(
        pageNumbers, pageNumberStart, pageNumberOnFirst, pageHeader, pageFooter,
        sheets.title, sheets.composer,
    )

    /** The sheet's width, height and margin in millimetres. */
    val sheet: Triple<Double, Double, Double>
        get() {
            val (width, height) = Papers.toMap()[paper] ?: (customWidth to customHeight)
            val sides = if (landscape) height to width else width to height
            // A margin leaves at least a third of the narrower side for the music.
            val rim = margin.toDouble().coerceAtMost(minOf(width, height) / 3.0)
            return Triple(sides.first.toDouble(), sides.second.toDouble(), rim)
        }

    // Reading aids and names.
    var colourAccidentals by flag("colour accidentals", false)
    var colourNames by flag("colour note names", false)
    private val chosenColours = NoteColourDefaults.associate { (key, colour) -> key to whole("note colour $key", colour) }

    fun noteColour(key: String): Int = chosenColours[key]?.value ?: 0

    fun chooseNoteColour(key: String, colour: Int) {
        chosenColours[key]?.value = colour
    }

    /** How notes are named: [LETTERS], [GERMAN] or [SOLFEGE]; once a flag kept as "solfege". */
    var noteNames by word("note names", if (preferences.getBoolean("solfege", false)) SOLFEGE else LETTERS)

    // The program's colours and the score's.
    var scoreTheme by word("score theme", "light")
    var accent by whole("accent colour", 0)
    var textColour by whole("text colour", 0)
    var highlight by whole("selection colour", 0)

    // The text editor.
    var editorSize by whole("editor size", 14)
    var editorWrap by flag("editor wrap", false)

    // Starting up and exporting.
    var openLast by flag("open last", false)
    var lastPiece by word("last piece", "")
    var exportCopy by flag("export copy", true)
    var exportWarn by flag("export warn", true)

    /** The choices the core engraves and names notes by (`euterpes.mobile.score_look`). */
    fun look(): String = JSONObject()
        .put("line_space", lineSpace / 10.0)
        .put("staff_space", staffSpace / 10.0)
        .put("page_scale", pageScale)
        .put("repeat_instrument_names", repeatInstrumentNames)
        .put("title_gap", titleGap / 10.0)
        .put("subtitle_gap", subtitleGap / 10.0)
        .put("accidentals", colourAccidentals)
        .put("names", colourNames)
        .put("spelling", noteNames)
        .toString()
}

/**
 * The theme with the player's own accent and text colours over its own, and the shades that go
 * with each worked out from it, as the desktop does (euterpes/ui/theme.py).
 */
fun Palette.customised(chosenAccent: Int, chosenText: Int): Palette {
    var made = this
    if (chosenAccent != 0) {
        val colour = Color(chosenAccent)
        val light = colour.luminance()
        made = made.copy(
            accent = colour,
            accentSubtle = lerp(made.window, colour, 0.2f),
            onAccent = if ((light + 0.05f) / 0.05f >= 1.05f / (light + 0.05f)) Color.Black else Color.White,
        )
    }
    if (chosenText != 0) {
        val colour = Color(chosenText)
        made = made.copy(
            text = colour,
            textSecondary = lerp(made.window, colour, 0.75f),
            textMuted = lerp(made.window, colour, 0.55f),
        )
    }
    return made
}
